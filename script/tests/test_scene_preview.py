"""bin/obs-scene-preview is what a placement gets judged from, so it has to put
each source where OBS would: at its scene position, at its scaled size, and
shifted left when a negative scale mirrors it."""

from __future__ import annotations

import http.server
import importlib.machinery
import importlib.util
import pathlib
import threading
import urllib.error
import urllib.request

import pytest

REPO = pathlib.Path(__file__).resolve().parents[2]
loader = importlib.machinery.SourceFileLoader(
    "obs_scene_preview", str(REPO / "bin" / "obs-scene-preview")
)
spec = importlib.util.spec_from_loader(loader.name, loader)
preview = importlib.util.module_from_spec(spec)
loader.exec_module(preview)


def page() -> str:
    template = (REPO / "config" / "Tripbot.json.tmpl").read_text()
    collection = preview.load_scene(template, {"ONSCREENS_URL_BASE": "http://osc"})
    return preview.render(collection, still="/still")


def test_every_main_browser_source_is_an_iframe_on_its_page():
    template = (REPO / "config" / "Tripbot.json.tmpl").read_text()
    collection = preview.load_scene(template, {"ONSCREENS_URL_BASE": "http://osc"})
    urls = [
        s["settings"]["url"]
        for s in collection["sources"]
        if s["id"] == "browser_source"
    ]
    assert urls, "the template has browser sources"
    html = page()
    for url in urls:
        assert f'<iframe src="{url}"' in html


def test_sources_land_where_the_scene_puts_them():
    html = page()
    # leaderboard: unscaled, at its pos
    assert (
        'style="left:1500px;top:60px;width:400px;height:400px"><b>leaderboard' in html
    )
    # GPS: a 256px page mirrored and shrunk to 34px, so its box starts 34px left of pos.x
    assert 'style="left:1504.0px;top:1037px;width:34.0px;height:34.0px"><b>GPS' in html
    # the masks and the dashcam still are fitted to the full canvas
    assert (
        html.count("width:1920.0px;height:1080.0px")
        + html.count("width:1920px;height:1080px")
        >= 2
    )
    assert 'src="/still" width="1920" height="1080"' in html


def test_a_hidden_item_is_left_off_the_page():
    template = (REPO / "config" / "Tripbot.json.tmpl").read_text()
    collection = preview.load_scene(template, {"ONSCREENS_URL_BASE": "http://osc"})
    main = next(s for s in collection["sources"] if s["name"] == "Main")
    next(i for i in main["settings"]["items"] if i["name"] == "GPS")["visible"] = False
    html = preview.render(collection)
    assert "<b>GPS" not in html
    assert "<b>leaderboard" in html


# --- the server: every overlay page is fetched through it ---


class _Onscreens(http.server.BaseHTTPRequestHandler):
    """An onscreens-server that forbids framing, as the real one does."""

    def do_GET(self):
        body = f"page {self.path}".encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def _serve(handler):
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
    return server


@pytest.fixture
def servers(monkeypatch):
    upstream = _serve(_Onscreens)
    monkeypatch.setattr(
        preview.Handler, "upstream", f"http://127.0.0.1:{upstream.server_port}"
    )
    monkeypatch.delenv("SCENE", raising=False)
    proxy = _serve(preview.Handler)
    yield f"http://127.0.0.1:{proxy.server_port}", upstream
    for s in (proxy, upstream):
        s.shutdown()
        s.server_close()


def test_the_page_frames_overlays_through_the_preview_server(servers):
    # An iframe pointed straight at onscreens-server is refused by its framing
    # header and shows nothing, so every src is a path on this server, and the
    # copy served from that path carries no such header.
    base, _ = servers
    page = urllib.request.urlopen(base + "/", timeout=5).read().decode()
    assert '<iframe src="/onscreens/render/gps"' in page
    assert "<iframe" in page and '<iframe src="http' not in page
    with urllib.request.urlopen(base + "/onscreens/render/gps?x=1", timeout=5) as r:
        assert r.read() == b"page /onscreens/render/gps?x=1"
        assert r.headers.get("X-Frame-Options") is None


def test_an_unreachable_onscreens_server_is_a_502_not_a_hung_frame(servers):
    base, upstream = servers
    upstream.shutdown()
    upstream.server_close()
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(base + "/onscreens/render/gps", timeout=5)
    assert e.value.code == 502


def test_every_item_carries_what_edit_mode_needs_to_spell_template_values():
    html = page()
    # GPS: a 256px page, mirrored on x only, placed by scale rather than bounds
    assert (
        'data-name="GPS" data-w="256" data-h="256" data-mx="-1" data-my="1" data-fitted="0"'
        in html
    )
    # the dashcam is fitted to its bounds, so an edit reads back as bounds
    assert 'data-name="Dashcam"' in html and 'data-fitted="1"' in html
    # an image placed by scale is sized in the page, once it has loaded
    assert 'data-name="left overlay" data-w="0"' in html
    assert """querySelectorAll('.item[data-w="0"]')""" in html
    assert "location.hash === '#edit'" in html and 'id="edits"' in html
    # the script's newline escape reaches the page as an escape, not a line
    # break inside a string, which would stop the whole script parsing
    assert r".join('\n')" in html
