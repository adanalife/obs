#!/usr/bin/env bash
# Supervisor program: periodic dead-browser-source reload.
#
# Runs as its own supervisor program so failures get restarted and its
# logs land in kubectl logs alongside the other programs. Each cycle
# screenshots every browser_source and respawns the renderer of any that
# shows a blank frame — a crashed CEF page, or one that loaded before
# onscreens-server was up. Sources with content on them are left alone.
# A source that stays blank after its reload (an overlay between shows) is
# left alone too, until it shows content again or an hour has passed.
# A source whose url failed (a 404, a refused connection) is reloaded once
# the url answers again, since the error page it loaded isn't blank.
# A source left on about:blank by a reload that was cut off gets its own
# url back from the copy the previous cycles saved.
#
# Connects via obs-websocket on localhost:4455, so it depends on OBS being
# up and listening. A cycle that can't reach it (OBS not up yet, or
# restarting) logs and waits for the next one; the loop itself never exits.
set -euo pipefail

# The first check waits for OBS and the overlays to come up, so a page still
# loading isn't mistaken for a dead one; after that, every five minutes.
sleep 120
while :; do
  # SIGINT, not timeout's default SIGTERM: Python unwinds on it, so a run cut
  # off mid-reload still puts the source's url back instead of leaving the
  # overlay on about:blank. -k is the backstop if that restore hangs too.
  OBS_WEBSOCKET_HOST=localhost OBS_WEBSOCKET_PORT=4455 \
    timeout -s INT -k 15 60 /opt/obs/venv/bin/python /opt/obs/bin/obs-browser-refresh \
    || echo "[browser-refresh] failed (will retry next cycle)" >&2
  sleep 300
done
