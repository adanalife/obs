"""bin/obs-browser-refresh runs every five minutes on every OBS pod, so what it
decides to touch matters as much as how it judges a frame: a uniform frame is
blank, a single differing pixel is not, whatever the bit depth Qt writes — and
only the blank browser sources get their renderer respawned, by a swap that
hands each one its own url back."""

from __future__ import annotations

import base64
import importlib.machinery
import importlib.util
import json
import pathlib
import struct
import sys
import time
import types

import pytest

SCRIPT = pathlib.Path(__file__).resolve().parents[2] / "bin" / "obs-browser-refresh"
loader = importlib.machinery.SourceFileLoader("obs_browser_refresh", str(SCRIPT))
spec = importlib.util.spec_from_loader(loader.name, loader)
refresh = importlib.util.module_from_spec(spec)
loader.exec_module(refresh)


@pytest.fixture(autouse=True)
def _urls_answer(monkeypatch):
    """Every source's url answers unless a test says otherwise, so no test
    reaches the network."""
    monkeypatch.setattr(refresh, "url_ok", lambda url: True)


def bmp(pixels: list[bytes], width: int, bpp: int) -> bytes:
    """A minimal BMP: 14-byte file header + 40-byte BITMAPINFOHEADER + rows,
    padded to four bytes like a real writer does."""
    stride = bpp // 8
    row_len = -(-width * stride // 4) * 4
    height = len(pixels) // width
    rows = b""
    for r in range(height):
        row = b"".join(pixels[r * width : (r + 1) * width])
        rows += row.ljust(row_len, b"\0")
    header = struct.pack("<2sIHHI", b"BM", 54 + len(rows), 0, 0, 54)
    info = struct.pack(
        "<IiiHHIIiiII", 40, width, height, 1, bpp, 0, len(rows), 2835, 2835, 0, 0
    )
    return header + info + rows


@pytest.mark.parametrize("bpp", [24, 32])
def test_uniform_frame_is_blank(bpp):
    px = b"\0" * (bpp // 8)
    assert refresh.is_blank(bmp([px] * 6, width=3, bpp=bpp))


@pytest.mark.parametrize("bpp", [24, 32])
def test_one_lit_pixel_is_not_blank(bpp):
    px = b"\0" * (bpp // 8)
    lit = b"\xff" + b"\0" * (bpp // 8 - 1)
    frame = [px] * 5 + [lit]
    assert not refresh.is_blank(bmp(frame, width=3, bpp=bpp))


def test_uniform_nonblack_frame_is_blank():
    # Blank means uniform, not black: a solid color frame is still a dead page.
    px = b"\x10\x20\x30\xff"
    assert refresh.is_blank(bmp([px] * 4, width=2, bpp=32))


def test_rejects_non_bmp():
    with pytest.raises(ValueError):
        refresh.is_blank(b"\x89PNG" + b"\0" * 40)


def test_decode_screenshot_strips_data_uri():
    assert refresh.decode_screenshot("data:image/bmp;base64,Qk0=") == b"BM"


# --- refresh_blank: which sources get the swap, and what the swap writes ---


class _Reply(dict):
    def __getattr__(self, k):
        try:
            return self[k]
        except KeyError as e:
            raise AttributeError(k) from e


BLANK = bmp([b"\0\0\0\xff"] * 4, width=2, bpp=32)
LIT = bmp([b"\0\0\0\xff"] * 3 + [b"\xff\0\0\xff"], width=2, bpp=32)


class _Client:
    """Every browser source's url, and the frame it renders; a source with no
    url is file-backed. Every call is recorded in order, so a test can assert
    what happened between two writes and not only that both happened."""

    def __init__(self, inputs, urls, frames):
        self.inputs, self.urls, self.frames = inputs, urls, frames
        self.calls = []

    def get_input_list(self):
        return _Reply(inputs=[{"inputName": n, "inputKind": k} for n, k in self.inputs])

    def get_input_settings(self, name):
        url = self.urls.get(name)
        return _Reply(input_settings={"url": url} if url else {"local_file": "x.html"})

    def get_source_screenshot(self, name, fmt, width, height, quality):
        self.calls.append(("shot", name))
        data = base64.b64encode(self.frames[name]).decode()
        return _Reply(image_data=f"data:image/{fmt};base64,{data}")

    def set_input_settings(self, name, settings, overlay):
        self.calls.append(("write", name, settings, overlay))

    def sleep(self, seconds):
        self.calls.append(("sleep", seconds))


def _scene():
    return _Client(
        inputs=[
            ("left rotating", "browser_source"),
            ("right rotating", "browser_source"),
            ("Dashcam", "ffmpeg_source"),
        ],
        urls={
            "left rotating": "http://onscreens/left",
            "right rotating": "http://onscreens/right",
        },
        frames={"left rotating": LIT, "right rotating": BLANK},
    )


def test_only_the_blank_browser_sources_are_reloaded():
    # The lit one is left alone: a swap on a source with content is a visible
    # flicker on the stream, every five minutes, for nothing.
    client = _scene()
    assert refresh.refresh_blank(client, sleep=client.sleep) == (2, 1)
    assert [c for c in client.calls if c[0] == "write"] == [
        ("write", "right rotating", {"url": refresh.BLANK_URL}, True),
        ("write", "right rotating", {"url": "http://onscreens/right"}, True),
    ]


def test_the_source_sits_on_about_blank_for_the_gap_before_its_own_url_returns():
    # about:blank, then the gap CEF needs to tear the renderer down, then the
    # url the source had — not a url from another source, and never a
    # replacing write, which would drop the source's size and css.
    client = _scene()
    refresh.refresh_blank(client, sleep=client.sleep)
    assert client.calls[client.calls.index(("shot", "right rotating")) + 1 :] == [
        ("write", "right rotating", {"url": refresh.BLANK_URL}, True),
        ("sleep", refresh.RELOAD_GAP_S),
        ("write", "right rotating", {"url": "http://onscreens/right"}, True),
    ]


def test_a_media_source_is_neither_screenshotted_nor_touched():
    client = _scene()
    refresh.refresh_blank(client, sleep=client.sleep)
    assert not [c for c in client.calls if c[1] == "Dashcam"]


def test_a_file_backed_browser_source_is_skipped_before_the_screenshot():
    # No url means nothing to swap back to; a screenshot of it would only cost
    # a round-trip and, if blank, a swap that leaves it on about:blank.
    client = _Client(
        inputs=[("Slate", "browser_source")], urls={}, frames={"Slate": BLANK}
    )
    assert refresh.refresh_blank(client, sleep=client.sleep) == (1, 0)
    assert client.calls == []


def test_no_browser_sources_means_nothing_checked():
    client = _Client(inputs=[("Dashcam", "ffmpeg_source")], urls={}, frames={})
    assert refresh.refresh_blank(client, sleep=client.sleep) == (0, 0)


def _stranded():
    return _Client(
        inputs=[
            ("left rotating", "browser_source"),
            ("right rotating", "browser_source"),
        ],
        urls={
            "left rotating": refresh.BLANK_URL,
            "right rotating": "http://onscreens/right",
        },
        frames={"left rotating": BLANK, "right rotating": LIT},
    )


def test_a_stranded_source_with_no_url_on_record_fails_the_run_unswapped(capsys):
    # Swapping it would screenshot blank and "restore" about:blank, every
    # cycle, while reading as a successful reload.
    client = _stranded()
    with pytest.raises(RuntimeError, match="left rotating"):
        refresh.refresh_blank(client, sleep=client.sleep)
    assert _writes(client) == []
    assert "stranded" in capsys.readouterr().err
    # The source after it was still checked.
    assert ("shot", "right rotating") in client.calls


def test_a_stranded_source_gets_its_recorded_url_back():
    client = _stranded()
    reloads = {}
    urls = {"left rotating": "http://onscreens/left"}
    result = refresh.refresh_blank(
        client, sleep=client.sleep, reloads=reloads, now=lambda: 50.0, urls=urls
    )
    assert result == (2, 1)
    assert _writes(client) == [
        ("write", "left rotating", {"url": "http://onscreens/left"}, True)
    ]
    # Counted as its reload, so a page blank by design is not swapped next cycle.
    assert reloads == {"left rotating": 50.0}
    # about:blank never replaces the url on record.
    assert urls["left rotating"] == "http://onscreens/left"


def test_a_url_is_saved_before_its_source_is_blanked():
    client = _scene()
    urls, saved_at = {}, []

    def remember():
        saved_at.append((dict(urls), len(_writes(client))))

    refresh.refresh_blank(client, sleep=client.sleep, urls=urls, remember=remember)
    # Once per newly seen url, and right rotating's before either of its writes.
    assert saved_at == [
        ({"left rotating": "http://onscreens/left"}, 0),
        (
            {
                "left rotating": "http://onscreens/left",
                "right rotating": "http://onscreens/right",
            },
            0,
        ),
    ]
    refresh.refresh_blank(client, sleep=client.sleep, urls=urls, remember=remember)
    assert len(saved_at) == 2


def test_an_interrupted_gap_still_restores_the_url():
    client = _scene()

    def interrupted(seconds):
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        refresh.refresh_blank(client, sleep=interrupted)
    assert [c for c in client.calls if c[0] == "write"][-1] == (
        "write",
        "right rotating",
        {"url": "http://onscreens/right"},
        True,
    )


# --- reloads: a source that stays blank after its reload is left alone ---


def test_a_source_still_blank_after_its_reload_is_not_reloaded_again():
    # An overlay between shows is blank by design; a fresh renderer every
    # cycle is 288 respawns a day for a page that is working.
    client, reloads, clock = _scene(), {}, [1000.0]
    run = lambda: refresh.refresh_blank(  # noqa: E731
        client, sleep=client.sleep, reloads=reloads, now=lambda: clock[0]
    )
    assert run() == (2, 1)
    clock[0] += refresh.RETRY_S - 1
    assert run() == (2, 0)
    assert reloads == {"right rotating": 1000.0}


def test_a_still_blank_source_is_retried_once_the_wait_has_passed():
    # The first reload may have landed while the page was unreachable.
    client, reloads = _scene(), {"right rotating": 1000.0}
    assert refresh.refresh_blank(
        client,
        sleep=client.sleep,
        reloads=reloads,
        now=lambda: 1000.0 + refresh.RETRY_S,
    ) == (2, 1)
    assert reloads == {"right rotating": 1000.0 + refresh.RETRY_S}


def test_content_forgets_the_reload_so_the_next_blank_frame_reloads_at_once():
    client, reloads = _scene(), {"right rotating": 1000.0}
    args = {"sleep": client.sleep, "reloads": reloads, "now": lambda: 1001.0}
    client.frames["right rotating"] = LIT
    assert refresh.refresh_blank(client, **args) == (2, 0)
    assert reloads == {}
    client.frames["right rotating"] = BLANK
    assert refresh.refresh_blank(client, **args) == (2, 1)


def test_load_reloads_reads_what_was_saved_and_shrugs_off_a_bad_file(tmp_path):
    path = tmp_path / "state.json"
    assert refresh.load_reloads(path) == {}
    path.write_text('{"GPS": 12.5}')
    assert refresh.load_reloads(path) == {"GPS": 12.5}
    path.write_text("[1, 2")
    assert refresh.load_reloads(path) == {}
    path.write_text("[1, 2]")
    assert refresh.load_reloads(path) == {}


def test_force_reloads_every_source_unseen_and_remembers_nothing():
    # The by-hand run: a page that renders but is stale screenshots as
    # content, so judging frames would pass it by.
    client, reloads = _scene(), {"right rotating": 1000.0}
    assert refresh.refresh_blank(
        client, sleep=client.sleep, reloads=reloads, force=True
    ) == (2, 2)
    assert not [c for c in client.calls if c[0] == "shot"]
    assert [c[1] for c in client.calls if c[0] == "write"] == [
        "left rotating",
        "left rotating",
        "right rotating",
        "right rotating",
    ]
    assert reloads == {"right rotating": 1000.0}


# --- failing: an error page isn't blank, so its url's recovery reloads it ---


def test_a_failing_url_is_remembered_and_left_alone():
    # Reloading onto a 404 would only load the 404 again.
    client, failing = _scene(), {}
    assert refresh.refresh_blank(
        client,
        sleep=client.sleep,
        failing=failing,
        probe=lambda url: url != "http://onscreens/right",
    ) == (2, 0)
    assert failing == {"right rotating": 1}
    assert ("shot", "right rotating") not in client.calls


def test_a_url_that_keeps_failing_is_counted_run_by_run():
    client, failing = _scene(), {"right rotating": 1}
    refresh.refresh_blank(
        client,
        sleep=client.sleep,
        failing=failing,
        probe=lambda url: url != "http://onscreens/right",
    )
    assert failing == {"right rotating": 2}


def test_a_recovered_url_reloads_its_source_even_with_content_on_it():
    # The 404 text is content: the screenshot alone would leave it up forever.
    client, failing = _scene(), {"left rotating": refresh.CONFIRM_RUNS}
    assert refresh.refresh_blank(
        client, sleep=client.sleep, failing=failing, probe=lambda url: True
    ) == (2, 2)
    assert failing == {}
    assert ("shot", "left rotating") not in client.calls
    assert [c[1] for c in _writes(client)][:2] == ["left rotating"] * 2


def test_a_url_that_failed_one_run_is_a_blip_and_its_page_is_left_on_air():
    # The page was loaded before the blip and polls its way back; a reload
    # would blink it on stream for nothing.
    client, failing = _scene(), {"left rotating": 1}
    refresh.refresh_blank(
        client, sleep=client.sleep, failing=failing, probe=lambda url: True
    )
    assert failing == {}
    assert ("shot", "left rotating") in client.calls
    assert "left rotating" not in [c[1] for c in _writes(client)]


class _Refusing(_Client):
    """A scene whose every write fails, as a websocket that times out would."""

    def set_input_settings(self, name, settings, overlay):
        raise OSError("websocket timed out")


@pytest.mark.parametrize(
    "frame, failing",
    [(BLANK, {}), (LIT, {"left rotating": 2})],
    ids=["blank", "recovered"],
)
def test_a_swap_that_fails_is_owed_to_the_next_run(frame, failing):
    # Remembering the reload before it lands would leave a blank source alone
    # for RETRY_S, and an error page up for good.
    urls = {"left rotating": "http://onscreens/left"}
    scene = [("left rotating", "browser_source")], urls, {"left rotating": frame}
    reloads, was_failing = {}, dict(failing)
    with pytest.raises(RuntimeError):
        refresh.refresh_blank(_Refusing(*scene), reloads=reloads, failing=failing)
    assert (reloads, failing) == ({}, was_failing)

    client = _Client(*scene)
    assert refresh.refresh_blank(
        client, sleep=client.sleep, reloads=reloads, failing=failing
    ) == (1, 1)
    assert len(_writes(client)) == 2


def test_url_ok_reads_the_status_and_shrugs_off_an_unreachable_host():
    import http.server
    import threading

    served = threading.Event()

    class _Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            self.send_response(404 if self.path == "/weather" else 200)
            self.end_headers()
            if self.path == "/page":
                # More than the socket buffers hold, so the write only
                # completes if the client reads it.
                self.wfile.write(b"x" * (8 << 20))
                served.set()

        def log_message(self, *args):
            pass

    server = http.server.HTTPServer(("127.0.0.1", 0), _Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        url_ok = loader_url_ok()
        assert url_ok(f"{base}/ok")
        assert not url_ok(f"{base}/weather")
        # A probe that hangs up mid-page makes the server log a broken pipe.
        assert url_ok(f"{base}/page")
        assert served.wait(5)
    finally:
        server.shutdown()
        server.server_close()
    assert not url_ok(base)  # closed now: refused
    assert not url_ok("not a url")


def loader_url_ok():
    """The real url_ok, from under the autouse stub."""
    fresh = importlib.util.module_from_spec(spec)
    loader.exec_module(fresh)
    return fresh.url_ok


# --- main: what one run leaves behind for the next ---


class _Flaky(_Client):
    """A scene whose named source fails its screenshot, as a dropped websocket would."""

    broken = "right rotating"

    def get_source_screenshot(self, name, *args):
        if name == self.broken:
            raise OSError("websocket closed")
        return super().get_source_screenshot(name, *args)


def test_a_failing_source_does_not_stop_the_sources_after_it(capsys):
    client = _Flaky(
        inputs=[
            ("right rotating", "browser_source"),
            ("left rotating", "browser_source"),
        ],
        urls={
            "left rotating": "http://onscreens/left",
            "right rotating": "http://onscreens/right",
        },
        frames={"left rotating": BLANK, "right rotating": BLANK},
    )
    reloads = {}
    with pytest.raises(RuntimeError, match="right rotating"):
        refresh.refresh_blank(
            client, sleep=client.sleep, reloads=reloads, probe=lambda u: True
        )
    assert list(reloads) == ["left rotating"]
    assert {c[1] for c in _writes(client)} == {"left rotating"}
    assert "websocket closed" in capsys.readouterr().err


@pytest.fixture
def run_main(monkeypatch, tmp_path):
    """Runs main() against a scene client, with the reload memory in tmp_path
    and no real gap between the two writes of a swap."""
    state = tmp_path / "reloads.json"
    monkeypatch.setattr(refresh, "STATE_PATH", str(state))
    monkeypatch.setattr(refresh, "FAILING_PATH", str(tmp_path / "failing.json"))
    monkeypatch.setattr(refresh, "URLS_PATH", str(tmp_path / "urls.json"))
    # load_reloads binds the path as its default, so the read is pointed there too.
    monkeypatch.setattr(refresh.load_reloads, "__defaults__", (str(state),))
    monkeypatch.setattr(refresh, "RELOAD_GAP_S", 0)

    def run(client, *argv):
        class _Connected:
            def __init__(self, **kwargs):
                pass

            def __enter__(self):
                return client

            def __exit__(self, *exc):
                return False

        monkeypatch.setitem(
            sys.modules, "obsws_python", types.SimpleNamespace(ReqClient=_Connected)
        )
        monkeypatch.setattr(sys, "argv", ["obs-browser-refresh", *argv])
        return refresh.main()

    run.state = state
    return run


def _writes(client):
    return [c for c in client.calls if c[0] == "write"]


def test_the_next_run_remembers_what_this_one_reloaded(run_main):
    # Each cycle is a fresh process, so the once-only reload holds only if one
    # run saves its reloads and the next one reads them back.
    first, second = _scene(), _scene()
    assert run_main(first) == 0
    assert len(_writes(first)) == 2
    assert list(json.loads(run_main.state.read_text())) == ["right rotating"]
    assert run_main(second) == 0
    assert _writes(second) == []


def test_a_run_that_fails_partway_still_saves_the_reloads_it_made(run_main):
    client = _Flaky(
        inputs=[
            ("left rotating", "browser_source"),
            ("right rotating", "browser_source"),
        ],
        urls={
            "left rotating": "http://onscreens/left",
            "right rotating": "http://onscreens/right",
        },
        frames={"left rotating": BLANK, "right rotating": BLANK},
    )
    assert run_main(client) == 1
    assert len(_writes(client)) == 2
    assert list(json.loads(run_main.state.read_text())) == ["left rotating"]


def test_all_reloads_every_source_and_leaves_the_saved_reloads_alone(run_main):
    saved = json.dumps({"right rotating": time.time()})
    run_main.state.write_text(saved)
    client = _scene()
    assert run_main(client, "--all") == 0
    assert len(_writes(client)) == 4
    assert run_main.state.read_text() == saved


def test_a_failure_seen_by_one_run_is_reloaded_by_the_run_that_sees_it_recover(
    run_main, monkeypatch
):
    monkeypatch.setattr(refresh, "url_ok", lambda url: not url.endswith("left"))
    for _ in range(refresh.CONFIRM_RUNS):
        down = _scene()
        assert run_main(down) == 0
        assert "left rotating" not in [c[1] for c in _writes(down)]
    monkeypatch.setattr(refresh, "url_ok", lambda url: True)
    back = _scene()
    assert run_main(back) == 0
    assert "left rotating" in [c[1] for c in _writes(back)]


def test_a_rollout_caught_by_one_run_reloads_nothing_the_next(run_main, monkeypatch):
    monkeypatch.setattr(refresh, "url_ok", lambda url: False)
    assert run_main(_scene()) == 0
    monkeypatch.setattr(refresh, "url_ok", lambda url: True)
    back = _scene()
    assert run_main(back) == 0
    assert "left rotating" not in [c[1] for c in _writes(back)]


class _Stranding(_Client):
    """The restore half of a swap never lands, and the source stays blanked."""

    def set_input_settings(self, name, settings, overlay):
        super().set_input_settings(name, settings, overlay)
        if settings["url"] != refresh.BLANK_URL:
            raise OSError("websocket closed")
        self.urls[name] = refresh.BLANK_URL


def test_a_swap_cut_off_in_one_run_is_restored_by_the_next(run_main):
    # Each cycle is a fresh process: the url has to reach disk before the blank.
    first = _Stranding(
        inputs=[("right rotating", "browser_source")],
        urls={"right rotating": "http://onscreens/right"},
        frames={"right rotating": BLANK},
    )
    assert run_main(first) == 1
    second = _stranded()
    second.urls = {"right rotating": refresh.BLANK_URL}
    second.inputs = [("right rotating", "browser_source")]
    assert run_main(second) == 0
    assert _writes(second) == [
        ("write", "right rotating", {"url": "http://onscreens/right"}, True)
    ]
