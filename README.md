# obs

The OBS container that streams the [A Dana Life](https://twitch.tv/ADanaLife_)
dashcam slow-TV broadcast. It runs a headless [OBS Studio](https://obsproject.com)
that composites the dashcam video plus the onscreen overlays and pushes the
result to Twitch / YouTube. The dashcam feed arrives over RTSP from the
per-platform [MediaMTX](https://github.com/bluenviron/mediamtx) relay that
[playout](https://github.com/adanalife/playout) publishes into.

This image was extracted from the [tripbot](https://github.com/adanalife/tripbot)
monorepo (with full git history) and published as `ghcr.io/adanalife/obs`. The
Go side of the system — the chat bot, the `onscreens-server`, and the OBS
**watchdog/websocket client** (`pkg/obs` in tripbot) — stays in tripbot. This
repo owns only the OBS *image* and its deployment.

## What's in the image

A headless OBS Studio, driven entirely by baked-in config and supervised helper
processes:

- **OBS Studio** — the nixpkgs build on both arches, which carries the
  CEF-backed `browser_source` the overlays need.
- **Display stack** — `sway` (headless Wayland compositor) + `wayvnc` + noVNC, so
  OBS's OpenGL composite hits the host iGPU (VAAPI encode) and the desktop is
  reachable in a browser.
- **`supervisor`** manages OBS, sway, wayvnc, noVNC, the five-minute
  browser-source refresh (respawns the renderer of any browser source showing a
  blank frame, or whose url has recovered from an error), and a small Flask `obs-server` exposing `/health/ready`
  and `/version`.
- **Scene/profile templates** (`config/`) rendered at startup from env vars.
- **Background audio beds** — one `Background Audio` scene source, playing one of
  three beds: a license-clean car-interior drone rendered at build time
  (`carhum/`), an album from the mounted music share, or internet radio. The
  starting bed (drone or album) is selected by `OBS_BACKGROUND_AUDIO`; tripbot
  switches beds live from the admin console, and is the only way onto the radio
  bed — it sets the station URL over the WebSocket.
  The source is audio-only in intent but OBS renders any video its file carries
  (album tracks embed cover art), so its scene item is parked off-canvas —
  hiding it would stop the audio too.

## Layout

| Path | What |
| --- | --- |
| `flake.nix` | the image, built from nixpkgs for amd64 and arm64 (OBS and its graphics stack from `nixos-unstable`, the rest from the stable branch; `flake.lock` pins both, bumped weekly by Dependabot) |
| `config/` | OBS scene + profile templates (`*.tmpl` rendered by `entrypoint.sh`) |
| `script/` | in-image startup scripts (sway, wayvnc, noVNC, obs-server) |
| `scripts/` | repo tooling, not baked into the image (`check-changelog-fragment.sh`, the pre-push changelog guard; `number-fragments.sh`, which numbers fragments at release) — note the near-identical name to `script/` above |
| `supervisor/` | per-process supervisord configs |
| `bin/` | `obs-browser-refresh`, `obs-scene-check` (both in the image), `obs-screenshot-check`, `obs-media-restart`, `obs-input-repoint`, `obs-stream-key-rotate` (Python helpers, obs-websocket) |
| `carhum/` | car-hum FLAC generator (build-time only) |
| `assets/` | Twitch overlay PNGs baked into the image |
| `desktop-profiles/` | reference OBS Studio profiles for local desktop (macOS/Windows) |
| `cdk8s/` | the Kubernetes deployment (synthesized into `cdk8s/dist/`) |

## Build & smoke-test locally

Needs Docker running; Nix runs inside a container, so the host needs no Nix.

```sh
task image:build          # the image for Docker's own arch → obs:dev
task image:smoke          # build, run (no STREAM_KEY), wait for the healthcheck
task carhum:render        # render the FLAC variants into carhum/out/ (numpy/scipy/ffmpeg)
```

## Configuration

The deployment sets these at runtime (see `cdk8s/`); the image runs headless
without them (the healthcheck only needs OBS + the Wayland session up):

| Env var | Purpose |
| --- | --- |
| `STREAM_KEY` | the platform's ingest key (per env + platform) |
| `STREAM_PLATFORM` | `twitch` (default), `youtube`, `facebook`, `tiktok`, or `instagram` — selects the ingest service, the default background-audio bed, and the canvas orientation (`tiktok`/`instagram` are portrait); see `entrypoint.sh` |
| `OBS_BACKGROUND_AUDIO` | starting background-audio bed: `carhum` or `album`. Unset → `album` on every platform (falling back to `carhum` when the music share has no tracks). Only the *starting* bed — tripbot rewrites the source live |
| `OBS_VERTICAL` | force portrait output (`true`/`false`); overrides the per-platform default so any platform can be tested vertical. Portrait renders a generated `Vertical` scene — `Main` rotated 90° CW into a 1080×1920 canvas |
| `OBS_WEBSOCKET_PASSWD` | obs-websocket auth (tripbot's watchdog connects with it) |
| `OBS_QUALITY_PRESET` | encoder quality preset (`low` on stage) |
| `OBS_STREAM_ENCODER` | encoder selection (e.g. VAAPI vs x264) |
| `OBS_HUD` | `true` loads every overlay through one full-canvas `HUD` browser source (`/onscreens/render/hud`) instead of one source per overlay. Unset → one per overlay. Set per platform with `obs_hud` in `cdk8s/config.py` |
| `OBS_VAAPI_FFMPEG_OPTS` | extra FFmpeg options for the VAAPI encoder (e.g. `low_power=1`). Unset → `low_power=1` on the `low` preset, none on `high` |
| `DASHCAM_RTSP_URL` | the per-platform MediaMTX relay the dashcam arrives on (`rtsp://mediamtx-<platform>:8554/dashcam`) |
| `ONSCREENS_URL_BASE` | the onscreens HTTP base for browser sources |

## The tripbot contract (the one coupling that survives the split)

tripbot drives the `Background Audio` source over the OBS WebSocket — the audio
watchdog swaps it to a local bed when the playing one goes silent, `!carsound`
picks a drone, and the console's bed selector switches between all three. Three
**hand-maintained contracts** hold that together; change one side → update the
other:

| Contract | Here | In tripbot |
| --- | --- | --- |
| Source name | `Background Audio` in `config/Tripbot.json.tmpl` | `BackgroundAudioInputName` |
| Car-hum variants | `carhum/render-variants.sh` + the `carhum` derivation in `flake.nix` | the `Voicings` list in `pkg/obs/beds` |
| Bed names + paths | `set_background_audio` in `script/background-audio.sh` | the bed registry in `pkg/obs/beds` |

(Same shape as the eventbus contracts shared with tripbot-console.)

## Releasing

Trunk-based `main` + [release-please](https://github.com/googleapis/release-please), with towncrier changelog fragments:

1. Feature PRs target `main` (squash-merge, conventional title); each adds a
   fragment (`task changelog:add TYPE=<type> MSG="…"` — no PR number needed, the release
   numbers it from the squash commit) or carries the `skip-changelog` label.
2. `image.yml` floats `ghcr.io/adanalife/obs:main` on every main push — what
   stage deploys.
3. `release-please.yml` maintains a standing release PR that bumps the version +
   the prod pin (`cdk8s/versions.yaml`) from the conventional commits, numbers and
   collates the `changelog.d/` fragments into `CHANGELOG.md`, and re-synths `cdk8s/dist/`
   on the PR branch.
4. **To ship: squash-merge the release PR.** That tags `vX.Y.Z`, creates the
   GitHub Release, and the tag fires `image.yml` to publish `:<version>` and
   `:latest` to GHCR. No manual version/changelog steps — the version follows from the commit
   types (`feat:` → minor, `fix:` → patch, `feat!:`/`BREAKING CHANGE` → major).
