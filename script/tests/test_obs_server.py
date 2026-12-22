"""Tests for obs-server, the HTTP shim that lets the console treat OBS
like its sibling Go services.

The point of most of them is `/version`: its four keys are a cross-repo
contract with the console's status table, and renaming one degrades the
console silently.
"""

from __future__ import annotations

import time

import pytest

import obs_server


@pytest.fixture
def client():
    obs_server.app.config["TESTING"] = True
    return obs_server.app.test_client()


@pytest.fixture
def version_files(tmp_path, monkeypatch):
    """Point the bake-time version files at a tmp dir and hand back the paths,
    so a test can create, omit, or blank either one."""
    version, sha = tmp_path / "version", tmp_path / "sha"
    monkeypatch.setattr(obs_server, "VERSION_FILE", version)
    monkeypatch.setattr(obs_server, "SHA_FILE", sha)
    monkeypatch.setattr(obs_server, "BUILT_AT_FILE", tmp_path / "built_at")
    return version, sha


def test_ready_answers_ok(client):
    resp = client.get("/health/ready")
    assert resp.status_code == 200
    assert resp.get_data(as_text=True) == "OK\n"


def test_version_carries_exactly_the_four_contract_keys(client, version_files):
    """The shape the console parses identically across all four services. The
    assertion is on the whole key set, not a subset: an added key is as much a
    contract change as a renamed one, and should be a deliberate edit here."""
    version, sha = version_files
    version.write_text("2.13.0\n")
    sha.write_text("abc1234\n")

    body = client.get("/version").get_json()

    assert set(body) == {"tag", "sha", "built_at", "started_at"}
    assert body["tag"] == "2.13.0"
    assert body["sha"] == "abc1234"
    # started_at is what the console's uptime ticker counts from, so it has to
    # parse as a timestamp rather than merely be present.
    assert body["started_at"].startswith(
        time.strftime("%Y", time.gmtime(obs_server.started_at))
    )
    assert body["built_at"] == ""


def test_built_at_is_the_stamped_commit_time_not_a_file_mtime(client, version_files):
    """A Nix-built image pins every file's mtime to the epoch, so the version
    file's mtime reads as 1970. The build stamps the commit's time instead."""
    version, _ = version_files
    version.write_text("2.13.0\n")
    built_at = version.parent / "built_at"

    built_at.write_text("1766102400\n")
    assert client.get("/version").get_json()["built_at"] == "2025-12-19T00:00:00+00:00"

    # No commit to read (0), or a file that isn't a time: empty, not 1970.
    for contents in ["0\n", "", "soon\n"]:
        built_at.write_text(contents)
        assert client.get("/version").get_json()["built_at"] == "", contents


def test_version_falls_back_when_the_bake_step_did_not_run(client, version_files):
    """A run with no /etc/tripbot/* files still answers the full
    shape — the console renders a row for it rather than erroring on a 500."""
    body = client.get("/version").get_json()

    assert set(body) == {"tag", "sha", "built_at", "started_at"}
    assert body["tag"] == "dev"
    assert body["sha"] == ""
    # No stamped build time is said as empty rather than as a fabricated time.
    assert body["built_at"] == ""


@pytest.mark.parametrize("contents", ["", "   ", "\n", "\t\n  "])
def test_a_blank_version_file_reads_as_the_default(version_files, contents):
    """Whitespace-only is deliberately treated as missing: a bake step that ran
    but wrote nothing is not a version, and `tag: " "` would render as a blank
    cell in the console with no hint that anything was wrong."""
    version, _ = version_files
    version.write_text(contents)

    assert obs_server._read_or_default(version, "dev") == "dev"
