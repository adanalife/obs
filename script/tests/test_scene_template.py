"""config/Tripbot.json.tmpl is the scene every stream goes on air with, and it
is edited by hand: adding an overlay means a new source, a new scene item, a
fresh item id and a bumped id_counter, in four different places of one JSON
file. Nothing reads it back before OBS does, on a live pod — so the references
it has to keep consistent with itself are pinned here."""

from __future__ import annotations

import collections
import json
import pathlib
import re

REPO = pathlib.Path(__file__).resolve().parents[2]
TEMPLATE = REPO / "config" / "Tripbot.json.tmpl"


def collection() -> dict:
    # The entrypoint fills the ${VAR} placeholders with envsubst; any value
    # does here, since only names and ids are under test.
    return json.loads(re.sub(r"\$\{\w+\}", "0", TEMPLATE.read_text()))


def scenes(coll) -> list[dict]:
    return [s for s in coll["sources"] if s["id"] == "scene"]


def containers(coll) -> list[dict]:
    """Everything that holds scene items: the scenes and the groups."""
    return scenes(coll) + coll.get("groups", [])


def duplicates(values) -> list:
    return [v for v, n in collections.Counter(values).items() if n > 1]


def test_the_template_has_scenes_with_items():
    # Guards the tests below against passing over nothing.
    coll = collection()
    assert {s["name"] for s in scenes(coll)} >= {"Main"}
    assert all(c["settings"]["items"] for c in containers(coll))


def test_every_item_names_a_defined_source():
    coll = collection()
    defined = {s["name"] for s in coll["sources"] + coll.get("groups", [])}
    dangling = [
        f"{c['name']} -> {item['name']}"
        for c in containers(coll)
        for item in c["settings"]["items"]
        if item["name"] not in defined
    ]
    assert not dangling, f"items naming a source the template never defines: {dangling}"


def test_source_names_are_unique():
    # Sources are addressed by name everywhere: the scene items here, the
    # bin/ helpers, and every obs-websocket caller.
    coll = collection()
    names = [s["name"] for s in coll["sources"] + coll.get("groups", [])]
    assert not duplicates(names)


def test_item_ids_are_unique_within_each_scene_and_group():
    for c in containers(collection()):
        ids = [item["id"] for item in c["settings"]["items"]]
        assert not duplicates(ids), f"{c['name']} reuses item ids {duplicates(ids)}"


def test_each_scenes_id_counter_covers_its_item_ids():
    # The counter is where the next item id comes from, so one left behind the
    # highest id in use hands an existing id to the next item added.
    for scene in scenes(collection()):
        highest = max(item["id"] for item in scene["settings"]["items"])
        assert scene["settings"]["id_counter"] >= highest, scene["name"]


def test_the_scene_on_air_and_the_scene_order_are_defined_scenes():
    coll = collection()
    defined = {s["name"] for s in scenes(coll)}
    assert coll["current_scene"] in defined
    assert coll["current_program_scene"] in defined
    assert {entry["name"] for entry in coll["scene_order"]} == defined


def test_the_dashcam_source_the_repoint_helper_defaults_to_is_a_media_source():
    # bin/obs-input-repoint writes the "input" setting of DEFAULT_SOURCE, which
    # only an ffmpeg_source has.
    source = re.search(
        r'^DEFAULT_SOURCE = "(.+)"$',
        (REPO / "bin" / "obs-input-repoint").read_text(),
        re.M,
    ).group(1)
    kinds = {s["name"]: s["id"] for s in collection()["sources"]}
    assert kinds.get(source) == "ffmpeg_source"
