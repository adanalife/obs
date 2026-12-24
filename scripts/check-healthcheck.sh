#!/usr/bin/env bash
# Asserts healthcheck.sh's verdict for each state it can find the pod in, with
# pgrep, swaymsg and the scene check stubbed. Needs only bash + grep — no
# image build, no OBS.
#
#   scripts/check-healthcheck.sh
#
# healthcheck.sh is the livenessProbe: a false "unhealthy" restarts a pod that
# is on air, and a false "healthy" leaves a dead one there.
set -euo pipefail

cd "$(dirname "$0")/.."
repo=$PWD

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/bin" "$work/assets/venv/bin" "$work/assets/bin"

# pgrep: matches the pattern against $FAKE_PROCS (one process name per line)
# the way `pgrep -x` does — whole name, extended regex.
# shellcheck disable=SC2016 # the stubs' own variables, expanded when they run
printf '#!/bin/sh\n[ "$1" = -x ] || exit 2\nprintf "%%s\\n" "$FAKE_PROCS" | grep -Exq -- "$2"\n' > "$work/bin/pgrep"
# swaymsg: prints $FAKE_TREE, or fails when the compositor is "down".
# shellcheck disable=SC2016
printf '#!/bin/sh\necho ran >> "$CALLS/swaymsg"\n[ -n "${SWAY_DOWN:-}" ] && exit 1\nprintf "%%s\\n" "$FAKE_TREE"\n' > "$work/bin/swaymsg"
# The scene check's interpreter: records its argv, exits as told.
# shellcheck disable=SC2016
printf '#!/bin/sh\nprintf "%%s\\n" "$@" >> "$CALLS/scene-check"\nexit "${SCENE_CHECK_EXIT:-0}"\n' > "$work/assets/venv/bin/python"
chmod +x "$work/bin/pgrep" "$work/bin/swaymsg" "$work/assets/venv/bin/python"

fail() { echo "FAIL: $*" >&2; exit 1; }

clean_tree='{"name": "root", "nodes": [{"name": "OBS 33.0.2 - Profile: ADanaLife - Scenes: Tripbot"}]}'

# Runs the healthcheck in a named state and sets $code, $calls (the directory
# holding one file per stub that ran) and $err (its stderr).
#
#   check <case-name> [VAR=value ...]
check() {
  local name=$1; shift
  calls="$work/$name"
  mkdir -p "$calls"
  code=0
  env -i PATH="$work/bin:$PATH" OBS_ASSETS="$work/assets" CALLS="$calls" \
    FAKE_PROCS=obs FAKE_TREE="$clean_tree" "$@" \
    bash "$repo/healthcheck.sh" 2> "$calls/stderr" || code=$?
  err=$(cat "$calls/stderr")
}

# --- The obs process --------------------------------------------------------
# No OBS means nothing downstream is worth asking.
check no-obs FAKE_PROCS=sway
[[ $code == 1 ]] || fail "no obs process: should be unhealthy, got $code"
[[ ! -e $calls/swaymsg ]] || fail "no obs process: should stop before asking sway"

# The Nix image's wrapper names the process `.obs-wrapped`; missing it there
# restart-loops every healthy pod on that image.
check nix-wrapper FAKE_PROCS=.obs-wrapped
[[ $code == 0 ]] || fail "the Nix wrapper's process name should count as obs, got $code"

# Whole-name match: OBS's helper processes outlive a crashed OBS.
check helpers-only FAKE_PROCS=$'obs-ffmpeg-mux\nobs-browser-page'
[[ $code == 1 ]] || fail "obs helper processes alone should not count as obs, got $code"

# --- The compositor ---------------------------------------------------------
check sway-down SWAY_DOWN=1
[[ $code == 1 ]] || fail "unreachable sway: should be unhealthy, got $code"
[[ ! -e $calls/scene-check ]] || fail "unreachable sway: should not reach the scene check"

# --- The safe-mode dialog ---------------------------------------------------
# Both spacings: swaymsg pretty-prints on a terminal and not through a pipe.
for tree in \
  '{"nodes": [{"name": "OBS Studio Crash Detected"}]}' \
  '{"nodes":[{"name":"Crash Detected"}]}'; do
  check crash-dialog FAKE_TREE="$tree"
  [[ $code == 1 ]] || fail "crash dialog ($tree): should be unhealthy, got $code"
  [[ $err == *"safe-mode dialog"* ]] || fail "crash dialog: should say why on stderr"
  [[ ! -e $calls/scene-check ]] || fail "crash dialog: should not reach the scene check"
done

# Other modals leave the main window working; restarting for one takes a
# watchable stream off air.
check other-dialog FAKE_TREE='{"nodes": [{"name": "Missing Files"}, {"name": "OBS 33.0.2"}]}'
[[ $code == 0 ]] || fail "a Missing Files dialog should be tolerated, got $code"

# The words only count as a window title, not anywhere in the tree.
check crash-elsewhere FAKE_TREE='{"nodes": [{"name": "OBS 33.0.2", "app_id": "Crash Detected"}]}'
[[ $code == 0 ]] || fail "\"Crash Detected\" outside a name field should be ignored, got $code"

# --- The handoff to the scene check -----------------------------------------
# Past the negative checks the verdict is the scene check's, whatever it is.
check clean
[[ $code == 0 ]] || fail "clean tree, scene check passing: should be healthy, got $code"
[[ $(cat "$calls/scene-check") == "$work/assets/bin/obs-scene-check" ]] ||
  fail "clean tree: should run bin/obs-scene-check with the image's python"

check scene-wrong SCENE_CHECK_EXIT=1
[[ $code == 1 ]] || fail "a failing scene check should make the pod unhealthy, got $code"

# The image's default location, which is what the probe runs with.
# shellcheck disable=SC2016 # matching the literal text
grep -q '^OBS_ASSETS="${OBS_ASSETS:-/opt/obs}"$' healthcheck.sh ||
  fail "healthcheck.sh should default OBS_ASSETS to /opt/obs"

echo "healthcheck: all verdicts OK"
