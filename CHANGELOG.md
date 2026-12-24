# Changelog

All notable changes to the adanalife OBS image are recorded here. The format is
managed by [towncrier](https://towncrier.readthedocs.io): every PR into `main`
adds a fragment under `changelog.d/` (`task changelog:add TYPE=<type>`),
and `task changelog:build VERSION=x.y.z` collates them into this file at release
time.

This image was extracted from the [tripbot](https://github.com/adanalife/tripbot)
monorepo (full git history preserved) and starts a fresh version line at v1.0.0,
published as `ghcr.io/adanalife/obs`. The image content continues from tripbot's
former `adanalife/obs:3.4.1`.

<!-- towncrier release notes start -->

## [v2.26.0] — 2026-12-24

### Changed

- The low quality preset encodes in low-power VAAPI mode, so stage streams take less of the iGPU render engine prod shares. ([#270](https://github.com/adanalife/obs/pull/270))

### Fixed

- Prod twitch and youtube encode on the render engine again: low-power VAAPI encode softened the picture at every keyframe in tree-heavy footage. ([#268](https://github.com/adanalife/obs/pull/268))

### Misc

- Cover the liveness probe: `scripts/check-healthcheck.sh` runs `healthcheck.sh` against stubbed `pgrep`, `swaymsg` and scene check, pinning its verdict for a missing OBS process, the Nix wrapper's process name, an unreachable compositor, the safe-mode crash dialog and the handoff to the scene check. ([#262](https://github.com/adanalife/obs/pull/262))

## [v2.25.1] — 2026-12-24

### Fixed

- The browser-source probe reads each page to the end, so onscreens-server stops logging a broken pipe for every check. ([#263](https://github.com/adanalife/obs/pull/263))

### CI / Tooling

- The image workflow retries a per-arch push that GHCR refuses with `unknown blob`. ([#264](https://github.com/adanalife/obs/pull/264))

## [v2.25.0] — 2026-12-23

### Changed

- Prod youtube loads every overlay through the one full-canvas `HUD` browser source (`OBS_HUD`), as a trial. ([#253](https://github.com/adanalife/obs/pull/253))

### Fixed

- `task scene:preview` sizes an image placed by scale (the corner masks) from the picture, where it drew a `0×0` box. ([#256](https://github.com/adanalife/obs/pull/256))
- obs-browser-refresh restores a browser source that a cut-off reload left on about:blank, from the url it saved before blanking, instead of logging it and waiting for a pod restart; a stranded source with no saved url now fails the run. ([#257](https://github.com/adanalife/obs/pull/257))
- The image's own healthcheck allows 10 s, the livenessProbe's timeout, instead of 3 s: its scene check can wait 5 s on one WebSocket call, so a slow OBS read as unhealthy to Docker before the check could answer. ([#258](https://github.com/adanalife/obs/pull/258))

### CI / Tooling

- A PR opened with labels no longer risks a canceled `gates / gates` run blocking its merge: label events run in their own concurrency group. ([#261](https://github.com/adanalife/obs/pull/261))

### Misc

- Comments in cdk8s/config.py, start-sway.sh and start-novnc.sh match the code: twitch and youtube both run in prod, the iGPU limit is its render engine, stage-1 has a render node, and the noVNC index page is a redirect. ([#259](https://github.com/adanalife/obs/pull/259))

## [v2.24.0] — 2026-12-22

### Added

- `OBS_HUD=true` loads every overlay through one full-canvas `HUD` browser source instead of nine separate ones. It is on for stage and off for prod. ([#248](https://github.com/adanalife/obs/pull/248))

## [v2.23.1] — 2026-12-22

### Fixed

- `/version` reports the image's commit time as `built_at` again; the Nix-built image answered `1970-01-01T00:00:01` because the store pins file mtimes to the epoch. ([#247](https://github.com/adanalife/obs/pull/247))
- `bin/obs-media-restart` restarts only the dashcam unless a source is named, so reconnecting the video no longer starts the music bed's track over on air. ([#249](https://github.com/adanalife/obs/pull/249))

### Security

- `bin/obs-stream-key-rotate` masks every credential it prints, not only the key: a password, a bearer token, and a custom service's ingest URL. ([#250](https://github.com/adanalife/obs/pull/250))

## [v2.23.0] — 2026-12-21

### Changed

- Every OBS runs the Nix build of the image (`flake.nix`), published multi-arch as `:<version>`, `:latest` and `:main`; the Dockerfile build and its workflows are gone. ([#238](https://github.com/adanalife/obs/pull/238))
- Prod twitch encodes with low-power VAAPI (`low_power=1`), as prod youtube does, moving H.264 encode off the iGPU's render engine. ([#246](https://github.com/adanalife/obs/pull/246))

## [v2.22.0] — 2026-12-19

### Added

- `OBS_VAAPI_FFMPEG_OPTS` passes FFmpeg options to the VAAPI encoder; prod youtube sets `low_power=1` to trial fixed-function H.264 encode. ([#241](https://github.com/adanalife/obs/pull/241))

### CI / Tooling

- Tests pin the scene template's internal references: every scene and group item names a defined source, item ids are unique, each scene's id_counter covers its ids, and the scene on air exists. ([#239](https://github.com/adanalife/obs/pull/239))
- Tests pin the exit codes of the `bin/obs-*` operator helpers: a blank source fails the screenshot check, a stream key on the command line never reaches OBS, and a repoint or media restart OBS did not take exits non-zero. ([#239](https://github.com/adanalife/obs/pull/239))
- A failed scheduled lint or security sweep is reported to the alerts channel. ([#240](https://github.com/adanalife/obs/pull/240))

## [v2.21.0] — 2026-12-16

### Added

- A `Reply` browser source at the lower left of the Main scene, showing the tripbot reply onscreen: a command's answer on the platforms whose chat the bot cannot post to. ([#209](https://github.com/adanalife/obs/pull/209))

### Changed

- The Nix build of the image runs OBS 33 (with CEF 7871 and the Mesa/Intel driver stack it loads) from nixos-unstable; everything else stays on the stable branch. ([#237](https://github.com/adanalife/obs/pull/237))

### Fixed

- The Nix image reports its release version (`2.20.0`), not the commit, on release builds. ([#233](https://github.com/adanalife/obs/pull/233))

### CI / Tooling

- Dependabot keeps `flake.lock`'s nixpkgs current for the Nix build of the image. ([#235](https://github.com/adanalife/obs/pull/235))

## [v2.20.0] — 2026-12-14

### Changed

- YouTube's prod OBS runs the Nix build of the image, published as `nix-<version>` with each release. ([#229](https://github.com/adanalife/obs/pull/229))

## [v2.19.1] — 2026-12-12

### Fixed

- obs-browser-refresh checks every browser source even when one fails, logging the failure and exiting non-zero at the end, instead of stopping at the first error. ([#226](https://github.com/adanalife/obs/pull/226))

## [v2.19.0] — 2026-12-10

### Added

- An experimental Nix build of the image (`task image:build:nix`): the same layout and entrypoint assembled from nixpkgs with no base distro, one definition for amd64 and arm64. CI publishes it as `:nix`, and stage's twitch instance runs it. ([#217](https://github.com/adanalife/obs/pull/217))

### Fixed

- obs-browser-refresh retries a reload that OBS refused or timed out on at the next run, instead of counting it as done (which left a blank source alone for an hour and an error page up for good). ([#225](https://github.com/adanalife/obs/pull/225))

## [v2.18.2] — 2026-12-04

### Fixed

- The arm64 image builds again: its runtime stage stays on Ubuntu 24.04, whose libraries the arm64 OBS build links against. ([#221](https://github.com/adanalife/obs/pull/221))

## [v2.18.1] — 2026-12-04

### Fixed

- Browser sources don't draw a scrollbar over the stream when their page fails to load; an error such as a 404 shows as plain text. ([#218](https://github.com/adanalife/obs/pull/218))
- The browser-source refresher reloads a source whose page failed to load (a 404, a refused connection) once its URL answers again, instead of leaving the error page on stream. ([#219](https://github.com/adanalife/obs/pull/219))

### CI / Tooling

- Tests pin the reload memory `obs-browser-refresh` keeps between runs (saved after a partial failure, untouched by `--all`). ([#214](https://github.com/adanalife/obs/pull/214))
- Tests pin the scene preview's framing proxy and its skip of hidden items. ([#214](https://github.com/adanalife/obs/pull/214))

## [v2.18.0] — 2026-11-27

### Added

- A `Weather` browser source at the top-left of the Main scene, showing the clip's conditions icon and temperature from the tripbot weather onscreen. ([#200](https://github.com/adanalife/obs/pull/200))
- `bin/obs-browser-refresh --all` reloads every browser source whatever it is showing, for a page that renders but is stale. ([#204](https://github.com/adanalife/obs/pull/204))
- A `Minimap` browser source at the lower right of the Main scene, showing the tripbot minimap onscreen: a map of the lower 48 with a dot where the van is. ([#210](https://github.com/adanalife/obs/pull/210))
- `task scene:preview` lays the Main scene out in a browser — every overlay at its scene position over a dashcam still — so a placement can be judged without running OBS. ([#212](https://github.com/adanalife/obs/pull/212))

### Fixed

- The browser-source refresh no longer respawns an overlay that is blank by design every five minutes: a source still blank after its reload is left alone until it shows content again, or an hour has passed. ([#204](https://github.com/adanalife/obs/pull/204))
- The arm64 image declares obs-server's port 8080, as the amd64 image does. ([#207](https://github.com/adanalife/obs/pull/207))
- A browser-source reload cut off by its 60-second limit puts the overlay's URL back instead of leaving it on about:blank. ([#211](https://github.com/adanalife/obs/pull/211))

### CI / Tooling

- The test suite's total coverage posts as a `coverage` commit status on every push to main. ([#203](https://github.com/adanalife/obs/pull/203))
- The post-merge cdk8s sync check also runs when `platforms.json` changes, which the synth reads. ([#205](https://github.com/adanalife/obs/pull/205))
- The test workflow no longer re-runs on a release tag, whose commit it already tested on `main`. ([#206](https://github.com/adanalife/obs/pull/206))

## [v2.17.1] — 2026-11-16

### Removed

- obs-server no longer serves `POST /admin/shutdown`. Nothing has called it since the admin panel's "restart OBS" button was retired, and it let any in-cluster pod end the stream with one unauthenticated request. `/health/ready` and `/version` are the whole server now. ([#193](https://github.com/adanalife/obs/pull/193))
- The cdk8s config no longer carries `prefer_rpi5` or the rpi5 affinity and toleration helpers, and `obs_gpu` folds into `gpu`. The rpi5 bias only applied to a software-encoded OBS, and every env that set it also claims the iGPU, so it never reached a manifest; `dist/` is byte-identical. ([#194](https://github.com/adanalife/obs/pull/194))
- Drop the `--disable-shutdown-check` argument from the OBS launch: OBS 32 no longer parses it, and the healthcheck is what recovers from the crash dialog. ([#197](https://github.com/adanalife/obs/pull/197))

### CI / Tooling

- The background-audio check covers an Opus-only album and an album folder holding only cover art. ([#196](https://github.com/adanalife/obs/pull/196))

### Misc

- `bin/obs-scene-check` reads the expected scene only from the file the entrypoint writes; the `OBS_EXPECTED_SCENE` override, which only the tests set, is gone. ([#195](https://github.com/adanalife/obs/pull/195))

## [v2.17.0] — 2026-10-28

### Added

- The `Background Audio` bed now plays through a gentle compressor (2:1 above -18 dB) and a -3 dB limiter, so third-party stations and albums mastered at different levels sit more evenly under the stream and never clip. ([#192](https://github.com/adanalife/obs/pull/192))

## [v2.16.1] — 2026-10-21

### Removed

- `OBS_BACKGROUND_AUDIO` accepts `carhum` or `album`; the hardcoded internet-radio starting bed is gone from the image. Internet radio is tripbot's to tune live over the WebSocket, with its station URLs kept in private config. ([#184](https://github.com/adanalife/obs/pull/184))

### Fixed

- A container that boots onto the SomaFM bed plays from the round-robin `ice.somafm.com` host, the same one tripbot writes on every bed switch, instead of the pinned `ice4` edge. ([#170](https://github.com/adanalife/obs/pull/170))
- The browser-source refresh reports a source left on about:blank by an interrupted reload instead of re-swapping it to about:blank every cycle, and an interrupted reload gap still restores the source's url. ([#185](https://github.com/adanalife/obs/pull/185))
- The starting album track can be an Ogg Opus (`.opus`) file, alongside mp3, flac, m4a and ogg. ([#188](https://github.com/adanalife/obs/pull/188))

### Security

- The image pins obsws-python (1.8.0, what it already shipped) and moves Flask from 3.1.0 to 3.1.3, past 3.1.1's session-signing key fallback fix and onto the version the tests run. ([#187](https://github.com/adanalife/obs/pull/187))

### CI / Tooling

- Test that a `--loop` car-hum render is continuous at the loop point, not merely one crossfade shorter — a plain truncation passed the length check. ([#168](https://github.com/adanalife/obs/pull/168))
- Test `bin/obs-scene-check` the way the liveness probe runs it: an unreachable WebSocket exits 0 (unknown, not unhealthy), a wrong or empty scene exits 1. ([#168](https://github.com/adanalife/obs/pull/168))
- Test which browser sources `bin/obs-browser-refresh` reloads and what the swap writes: only the blank ones, back to their own url, merging into the existing settings. The loop is lifted out of `main()` into `refresh_blank()` so a fake OBS client can drive it. ([#168](https://github.com/adanalife/obs/pull/168))
- Test that `bin/obs-stream-key-rotate` never blocks reading a key from a terminal stdin. ([#168](https://github.com/adanalife/obs/pull/168))
- Changelog fragments are numbered at release time from the squash commit that added them, so a PR no longer gets a CI rename commit pushed onto its branch and runs its checks once. ([#172](https://github.com/adanalife/obs/pull/172))
- Test that `bin/obs-screenshot-check` with `SCREENSHOT_DIR` set writes one PNG per source holding that source's bytes, with a `/` in a source name written as `_`. ([#174](https://github.com/adanalife/obs/pull/174))
- Bound the car-hum loop-point check by the 99.9th-percentile in-file step rather than the largest, so a render that also clicks mid-file no longer hides a clicking seam. ([#174](https://github.com/adanalife/obs/pull/174))
- CI workflows call the org's shared reusable workflows (adanalife/infra) — the per-PR gates, pre-commit, release-please, the weekly super-linter sweep and the cdk8s sweep — instead of carrying their own copies. ([#176](https://github.com/adanalife/obs/pull/176))
- The per-PR gates run with a read-only token instead of the repository's default one, and the weekly lint sweep keeps ruff's pre-0.16 rule set. ([#177](https://github.com/adanalife/obs/pull/177))
- `task changelog:add` takes the entry as a required `MSG="…"` and writes the fragment whole, rather than opening an editor or leaving towncrier's placeholder to fill in. ([#181](https://github.com/adanalife/obs/pull/181))
- Run the changelog fragment-numbering self-test on every PR, so a break shows up in review rather than on the next release PR. ([#182](https://github.com/adanalife/obs/pull/182))

## [v2.16.0] — 2026-09-22

### Added

- The healthcheck now confirms OBS is on the scene it was seeded with and that the scene holds sources — the positive half of a check that was all absence-of-crash. ([#166](https://github.com/adanalife/obs/pull/166))

### CI / Tooling

- A dist invariant refuses the amd64-only dev image tag on the arm64 k3d envs, which previously failed to pull with "no match for platform in manifest". ([#160](https://github.com/adanalife/obs/pull/160))
- The changelog gate now recognizes any release-please branch, not just the single-package one. ([#161](https://github.com/adanalife/obs/pull/161))

### Misc

- The stream-key mask is checked against the property its two examples were examples of: no five consecutive characters of any key reach the output. ([#163](https://github.com/adanalife/obs/pull/163))
- The car-hum docs describe the voicing selector that replaced `!carsound`, and the contract table names the list that actually holds the variant names. ([#165](https://github.com/adanalife/obs/pull/165))

## [v2.15.1] — 2026-09-10

### Fixed

- The `development` env deploys the multi-arch `:latest` release image instead of the amd64-only `:main`, so OBS runs on the arm64 k3d cluster. ([#158](https://github.com/adanalife/obs/pull/158))

### CI / Tooling

- Three new manifest invariants cover the album bed's music share: it mounts at the path `script/background-audio.sh` actually scans (read from the script, so the two cannot drift), it mounts read-only on both the volumeMount and the claim, and every prod OBS claims the `prod-stream` priority class. Each was a rule stated only in a comment; a break in any of them degrades or drops a live stream rather than failing a deploy. ([#153](https://github.com/adanalife/obs/pull/153))
- Re-run the weekly super-linter sweep on push to `main` when its own workflow or `.github/linters/` config changes, so a fixed finding is re-confirmed instead of waiting for the next cron. ([#156](https://github.com/adanalife/obs/pull/156))
- Four more manifest invariants over the synthed OBS deploys: the VAAPI encoder env and the `gpu.intel.com/i915` claim must agree in both directions (a VAAPI pod without the device silently encodes in software at half the quality; an x264 pod holding one can strand a real encoder), a pod claiming the iGPU never also prefers the arm64 rpi5 worker, the noVNC and obs-server ports stay distinct and each Service port targets the container port of its own name, and the music share is mounted exactly where its PreSync volume gate runs — never on a k3d env, which has no node the claim can bind on. ([#157](https://github.com/adanalife/obs/pull/157))

## [v2.15.0] — 2026-09-09

### Changed

- Twitch now starts on the licensed album bed like every other platform — no platform defaults to SomaFM anymore. SomaFM stays fully selectable from the console, `!somafm` and `OBS_BACKGROUND_AUDIO`; it is just no longer where a stream boots, since its edges have refused our IP and a boot that starts there can start on a bed that never plays. The carhum drone remains the automatic fallback when the music share has no tracks. ([#152](https://github.com/adanalife/obs/pull/152))

### CI / Tooling

- The private-notes pre-commit hook now matches prose references as well as `vault/<dir>/` paths. ([#150](https://github.com/adanalife/obs/pull/150))

## [v2.14.0] — 2026-09-07

### Added

- Added an explicit all-rights-reserved `LICENSE`. The repo previously carried no licence file, which already meant the same thing by default; the file removes the ambiguity. ([#135](https://github.com/adanalife/obs/pull/135))

### Changed

- Sync `contract.json` for the `vlc` → `playout` key rename (`playout_http`, `playout_host`; `vlc_*` aliases dropped). ([#136](https://github.com/adanalife/obs/pull/136))
- The browser-source refresher now reloads only sources that are actually dead. Every five minutes it screenshots each browser source and, for any showing a blank frame, swaps its url through `about:blank` and back to respawn the CEF renderer — the move that recovered the crashed overlays by hand. Sources with content on them are left alone, so the hourly unconditional `refreshnocache` (which could not revive a crashed page and once appeared to trigger a crash) is gone. ([#140](https://github.com/adanalife/obs/pull/140))

### Removed

- Drop the libvlc packages from the arm64 images and `vlc_source` from `bin/obs-media-restart`; the container scene collections only use `ffmpeg_source`. ([#144](https://github.com/adanalife/obs/pull/144))

### Fixed

- The release-please changelog build step recovers the PR number for any `changelog.d/+*.md` fragment left unrenamed by a merge that raced `changelog-number.yml`, reading it off the squash commit subject before towncrier collates fragments. ([#134](https://github.com/adanalife/obs/pull/134))
- The contract:sync and platforms:sync tasks now find the sibling tripbot and platform-gateway checkouts when run from a git worktree. ([#137](https://github.com/adanalife/obs/pull/137))
- The PreSync image and volume gate Jobs now set `ttlSecondsAfterFinished: 86400`, so their finished pods are reaped after a day instead of accumulating. ([#145](https://github.com/adanalife/obs/pull/145))
- The release PR is staged (changelog built, `cdk8s/dist` re-synthed, CI fired) on every main push while its branch exists, not only on the runs where release-please itself changed it — the gap that let a release merge with a stale dist and no checks. ([#146](https://github.com/adanalife/obs/pull/146))
- Build the arm64 base image with `-DENABLE_VLC=OFF`, so dropping the `libvlc-dev` build dependency no longer fails OBS's CMake configure step. ([#148](https://github.com/adanalife/obs/pull/148))

### CI / Tooling

- `carhum.py` gets a synthesis smoke test — the fallback bed's renders are now checked for length, sample rate, level and that they are not silence, plus seed reproducibility and the seamless-loop trim. Previously no CI job ran the script at all. ([#125](https://github.com/adanalife/obs/pull/125))
- The release-please fragment-recovery step no longer mistakes towncrier's duplicate-name counter for the fragment type when renaming a placeholder. ([#138](https://github.com/adanalife/obs/pull/138))
- The pull-request gates now name which gate failed, in the checks tab and in the run summary. ([#139](https://github.com/adanalife/obs/pull/139))
- release-please runs on the automation app token, so the release tag fires `release.yml` by itself (no explicit dispatch) and the Discord announcement only fires on a tag push, never on a re-deploy. ([#143](https://github.com/adanalife/obs/pull/143))

### Misc

- Cover the container boot sequence: `scripts/check-entrypoint.sh` renders the real config templates for each preset, platform and encoder and asserts the canvas, stream target, generated portrait scene and encoder profile. ([#126](https://github.com/adanalife/obs/pull/126))
- Lint the boot-path shell scripts with shellcheck in pre-commit. ([#126](https://github.com/adanalife/obs/pull/126))
- Re-synced `contract.json` from tripbot, which now owns the per-platform `gateway-<platform>` Service names and the gateway HTTP port. Additive vocabulary only — obs reads neither key, so this keeps the daily drift gate green. ([#127](https://github.com/adanalife/obs/pull/127))
- `scripts/check-entrypoint.sh` now also runs `script/start-obs.sh`, pinning the supervisord handoff: whether OBS goes live at all, and which scene it goes live on. ([#128](https://github.com/adanalife/obs/pull/128))
- obs-server now has tests. `/version`'s four keys — `tag`, `sha`, `built_at`, `started_at` — are a contract with the console's status table and are asserted as a whole set, so renaming or adding one is a deliberate edit rather than a silent degradation. Also covered: the bake-step-missing and blank-file fallbacks, and `/admin/shutdown` answering 202 before it signals supervisord. ([#129](https://github.com/adanalife/obs/pull/129))
- Reword the entrypoint asset-root comment so codespell stops flagging it. ([#131](https://github.com/adanalife/obs/pull/131))
- Run codespell at commit time via pre-commit, sharing `.github/linters/.codespellrc` with the weekly super-linter sweep. ([#133](https://github.com/adanalife/obs/pull/133))
- Add a pre-commit hook (run in CI too) that fails on any private-notes `vault/<dir>/` path in the tree. ([#141](https://github.com/adanalife/obs/pull/141))
- The contract/platforms sync tasks refuse to copy from a sibling checkout that is behind `origin/main`. ([#142](https://github.com/adanalife/obs/pull/142))
- The four remaining `bin/obs-*` break-glass helpers now have tests. Making them testable meant giving each a `main()` — matching `obs-browser-refresh`, which already had that shape — so all five helpers are now one shape and their decisions are exercised in CI rather than first discovered mid-incident. ([#149](https://github.com/adanalife/obs/pull/149))

## [v2.13.0] — 2026-08-20

### Changed

- The per-platform noVNC tailnet Ingresses are served by the shared Tailscale ProxyGroup instead of a dedicated proxy pod each. The `*.ts.net` hostnames are unchanged. ([#123](https://github.com/adanalife/obs/pull/123))

### Fixed

- `obs-screenshot-check` skips audio-only sources instead of failing on them, and `OBS_SCREENSHOT_SKIP` excludes overlays that are legitimately blank ([#121](https://github.com/adanalife/obs/pull/121))

## [v2.12.0] — 2026-08-19

### Added

- `bin/obs-input-repoint` — reads an OBS source's current input URL (the rollback value), then repoints it at a new one over obs-websocket. Built for swapping the Dashcam source between the MediaMTX relay and vlc-server mid-incident. Runtime-only: the declarative default stays `cdk8s/contract.py`'s `dashcam_rtsp_url()`. ([#99](https://github.com/adanalife/obs/pull/99))
- `bin/obs-screenshot-check` — screenshots every source in the live OBS scene over obs-websocket and fails on the blank ones, turning the manual overlay-debugging trick into a release-acceptance gate. A crashed browser_source comes back as a transparent PNG of a couple hundred bytes; anything under `OBS_SCREENSHOT_MIN_BYTES` (default 1000) is a failure, as is a source that can't be screenshotted at all. Read-only, so it's safe against the live stream. Set `SCREENSHOT_DIR` to keep the PNGs. ([#119](https://github.com/adanalife/obs/pull/119))
- `bin/obs-stream-key-rotate` — swaps the stream key on a running OBS over obs-websocket, so a key rotation no longer needs a pod restart and the stream gap that comes with it. Prints the current settings with the key masked first (the rollback breadcrumb), takes the new key from `$NEW_STREAM_KEY` or stdin rather than argv, and reports whether the output was live during the swap. `--dry-run` reads without writing. Runtime-only: the seeded secret still wins on the next restart. ([#120](https://github.com/adanalife/obs/pull/120))

### CI / Tooling

- The changelog-fragment numbering workflow now fails loudly when it cannot diff against the base commit, instead of reporting success having numbered nothing. ([#116](https://github.com/adanalife/obs/pull/116))
- Schema-validate the synthed `cdk8s/dist/` manifests with kubeconform, in both the PR-time gate and the main-branch synth backstop. ([#118](https://github.com/adanalife/obs/pull/118))

### Misc

- Re-sync `contract.json` from tripbot main, which now carries the NATS Service name and client port. Nothing here reads them; the sync keeps the drift gate green. ([#110](https://github.com/adanalife/obs/pull/110))
- The weekly super-linter sweep reports each validator as its own commit status again, instead of 403ing on every one. ([#114](https://github.com/adanalife/obs/pull/114))
- Drop the last references to `vlc-server` from the README and the in-repo comments. It was retired 2026-07-17 and replaced by [playout](https://github.com/adanalife/playout); the Dashcam source has read from the per-platform MediaMTX relay since [#29](https://github.com/adanalife/obs/pull/29). The README also documented `VLC_URL_BASE`, which that same PR deleted — the env-var table now lists only `ONSCREENS_URL_BASE`. ([#115](https://github.com/adanalife/obs/pull/115))
- The synthed manifests now carry two asserted invariants, checked in CI: no Ingress may publish anything but noVNC, and every OBS Deployment must be born parked at `replicas: 0`. `cdk8s-synth` already proves `dist/` matches the code and says nothing about whether either is right — a flip in one of those values reads as a plausible one-word golden diff. Publishing obs-server would put `POST /admin/shutdown`, which restarts the container feeding the live stream, on a public hostname. ([#117](https://github.com/adanalife/obs/pull/117))

## [v2.11.0] — 2026-08-08

### Changed

- cdk8s now reads service names and OBS container ports from `contract.json`, synced from tripbot via `task contract:sync`, instead of restating them by hand. A CI gate asserts the synced copy matches tripbot main. ([#101](https://github.com/adanalife/obs/pull/101))
- Every platform except Twitch now starts on the licensed album bed rather than the car-hum drone — YouTube, Facebook and Instagram join TikTok, which already did. Twitch keeps SomaFM. The drone remains the automatic fallback when the music share has no tracks, so envs without the PVC are unaffected. Still switchable live from the console. ([#105](https://github.com/adanalife/obs/pull/105))
- cdk8s now reads the per-platform MediaMTX relay's Service name and RTSP port from `contract.json` instead of building them by hand. Rendered manifests are unchanged. ([#109](https://github.com/adanalife/obs/pull/109))

### Fixed

- OBS now waits for its onscreens backend's `/health/ready` before starting, via an initContainer on the Deployment. CEF browser sources paint the overlays once at startup, so painting against an unready backend cached a blank result that persisted until the next refresh. ([#96](https://github.com/adanalife/obs/pull/96))
- Set `runAsNonRoot` on the PreSync image gate pod, so it conforms to the `restricted` PodSecurity profile the pinned namespaces run. ([#97](https://github.com/adanalife/obs/pull/97))
- stage-1 OBS boots at the `low` quality preset (720p30) instead of `high`, so scaling a stage platform up for a rehearsal never costs prod's live encoders one of the minipc's two iGPU slots. Every stage `obs-*` Deployment sits at 0 replicas, so this only changes what a future scale-up comes up as. ([#100](https://github.com/adanalife/obs/pull/100))
- Pull the dashcam RTSP feed over TCP instead of ffmpeg's default UDP — lost RTP packets under node CPU contention truncated frames mid-bitstream, smearing the bottom of the dashcam video with concealment artifacts on every platform. ([#106](https://github.com/adanalife/obs/pull/106))

### CI / Tooling

- The release-please workflow can be triggered manually, so a release branch left on an old base by chore-only merges can be rebased off current `main` without waiting for the next releasable commit. ([#108](https://github.com/adanalife/obs/pull/108))

### Misc

- Describe tiktok's ingest as the account-stable Streamlabs portrait restream target in the cdk8s env config comment. ([#95](https://github.com/adanalife/obs/pull/95))
- Re-sync `contract.json` from tripbot main, which now carries the per-platform MediaMTX service names and the RTSP port. ([#107](https://github.com/adanalife/obs/pull/107))

## [v2.10.1] — 2026-08-05

### Changed

- The album bed now plays from a node-local volume instead of the NAS share. OBS composites video and plays the bed in one process, so a share that stopped answering blocked the whole render pipeline — on 2026-08-05 that took both prod streams dark for 9h41m while OBS reported itself as streaming and encoded zero frames. ([#93](https://github.com/adanalife/obs/pull/93))

### CI / Tooling

- ruff now covers the `bin/` helpers by an explicit path pattern rather than by pre-commit reading their shebangs, so they stay linted if one is ever converted to a `uv run --script` shebang. The comment claiming cdk8s was the only Python in the repo was already untrue — `script/obs_server.py` and both `bin/` helpers are Python too. ([#81](https://github.com/adanalife/obs/pull/81))

## [v2.10.0] — 2026-08-02

### Added

- `car-hum-fallback.flac`, a copy of the idle drone at a distinct path, so tripbot can tell an operator-selected Car Hum bed from the audio watchdog's fallback to it. ([#79](https://github.com/adanalife/obs/pull/79))

## [v2.9.0] — 2026-07-29

### Changed

- TikTok now starts on the licensed album bed instead of the car-hum drone. Still switchable live from the console. ([#76](https://github.com/adanalife/obs/pull/76))

### Fixed

- Park the `Background Audio` scene item off-canvas so album tracks' embedded cover art stops rendering over the dashcam. Hiding the item is not an option — it stops the audio with it. ([#76](https://github.com/adanalife/obs/pull/76))

## [v2.8.2] — 2026-07-29

### Fixed

- A PreSync hook now asserts the `obs-music` claim is mountable before a sync tears the running OBS down. OBS deploys with strategy Recreate, so an unbound claim previously left the replacement pod Pending and the stream off the air; the gate fails the sync instead, leaving the live pod untouched. ([#74](https://github.com/adanalife/obs/pull/74))

## [v2.8.1] — 2026-07-29

### Fixed

- The album background-audio bed now starts only on tracks from album subdirectories of the music share. Loose audio files at the share root — it also holds a 556MB `carsounds.m4a` — could be picked as the starting track. ([#72](https://github.com/adanalife/obs/pull/72))

## [v2.8.0] — 2026-07-29

### Changed

- Background audio is now a single `Background Audio` scene source that plays any of three beds — the SomaFM stream, the license-clean carhum drone, or an album from the mounted music share — replacing the two mutually-exclusive sources with one stripped per platform. `OBS_BACKGROUND_AUDIO` picks the starting bed (`somafm` on twitch, `carhum` elsewhere, as before) and every bed is now available on every platform. ([#70](https://github.com/adanalife/obs/pull/70))

## [v2.7.2] — 2026-07-28

### Fixed

- Pin the VAAPI stream encoder to an explicit H.264 level 4.2. Left on Auto the bitstream signalled level 4.0, which 1080p60 exceeds in either orientation — strict hardware decoders can reject the under-declared stream. ([#68](https://github.com/adanalife/obs/pull/68))

## [v2.7.1] — 2026-07-27

### Fixed

- Stream TikTok at 4000 kbps instead of the high preset's 6000. TikTok's portrait LIVE ingests 6000 kbps cleanly (OBS reports zero congestion) but plays it back black; 4000 renders. Resolution stays 1080p30. ([#65](https://github.com/adanalife/obs/pull/65))

### CI / Tooling

- Collapse the fast per-PR gates (conventional title, changelog fragment, platforms.json contract, cdk8s dist sync) into a single `gates` job in `pr-gates.yml`. Actions bills per job rounded up to the minute, so four short checks cost four minutes; as steps of one job they cost one. ([#67](https://github.com/adanalife/obs/pull/67))

## [v2.7.0] — 2026-07-26

### Changed

- TikTok now streams at 30fps (was 60): TikTok recommends 30fps for non-gaming content and its portrait LIVE is unstable at 60. Framerate is now overridable via `OBS_FPS_COMMON` independent of the quality preset, so TikTok keeps the high preset's 1080p resolution + bitrate at 30fps (a new per-platform `obs_fps` cdk8s override, mirroring `obs_video_bitrate_kbps`). ([#63](https://github.com/adanalife/obs/pull/63))

## [v2.6.0] — 2026-07-25

### Added

- TikTok streaming egress is now enabled on **prod-1** (`obs_streaming`): scaling up prod `obs-tiktok` emits the `obs-tiktok-stream-key` ExternalSecret, so a Streamlabs-minted per-session RTMP server + key (seeded into SSM `k8s/obs/tiktok-stream-{server,key}`, adanalife-prod) takes the prod dashcam live in the 9:16 `Vertical` scene. Mirrors the stage-1 enablement from #59. ([#61](https://github.com/adanalife/obs/pull/61))

## [v2.5.0] — 2026-07-25

### Added

- Portrait canvas support for `tiktok` and `instagram`: these platforms render a generated `Vertical` scene — the whole `Main` scene rotated 90° into a 1080×1920 canvas — so the dashcam stream fits phone-native feeds. `OBS_VERTICAL` forces the mode for testing any platform. ([#57](https://github.com/adanalife/obs/pull/57))
- **TikTok streaming egress.** OBS can now push to TikTok, whose ingest has no built-in OBS service and whose RTMP URL + key are minted per session (via the Streamlabs TikTok API): a new `tiktok` case streams as a raw `rtmp_custom` target, and both the server URL and key ride in the `obs-tiktok-stream-key` secret. Enabled on stage-1 (`obs_streaming`), alongside the existing 9:16 vertical scene. ([#59](https://github.com/adanalife/obs/pull/59))

### Fixed

- **Vertical platforms now actually stream the Vertical scene.** `start-obs.sh` launched OBS with a hardcoded `--scene Main`, which overrode the `current_scene = "Vertical"` the entrypoint sets for tiktok/instagram — so the portrait canvas rendered the landscape Main scene cropped instead of the 90°-rotated Vertical scene. It now selects `Vertical` when `OBS_VERTICAL=true`. ([#60](https://github.com/adanalife/obs/pull/60))

### CI / Tooling

- Harden shared CI workflows: scope token permissions, pin super-linter and setup-uv. ([#55](https://github.com/adanalife/obs/pull/55))

## [v2.4.0] — 2026-07-21

### Changed

- OBS now sources its supported-platform set from platform-gateway's `platforms.json` and synthesizes the full set (instagram/tiktok born parked at `replicas: 0` on prod + stage). ([#53](https://github.com/adanalife/obs/pull/53))

## [v2.3.0] — 2026-07-21

### Changed

- OBS Deployments now birth parked at `replicas: 0` for every platform and env — a platform comes online via the console's per-platform scale-up, which sticks because Argo ignores `.spec.replicas`. Replaces the `parked_platforms`/`manual_replicas` cdk8s knobs (replica count is now runtime-owned). ([#51](https://github.com/adanalife/obs/pull/51))

## [v2.2.0] — 2026-07-17

### Added

- Add a parked prod-1 obs-facebook instance (replicas:0) that VAAPI-encodes to the prod Facebook Live ingest via a persistent stream key when unparked. ([#48](https://github.com/adanalife/obs/pull/48))

## [v2.1.0] — 2026-07-17

### Added

- Facebook Live streaming support: `STREAM_PLATFORM=facebook` points the canvas at Facebook's RTMPS ingest (Car Hum audio bed, like YouTube); stage emits obs-facebook for the ADL Staging Page, parked at replicas:0 like every stage platform (console scale-up brings it online) ([#46](https://github.com/adanalife/obs/pull/46))
- Stage emits playout-facebook (publishing to the mediamtx-facebook relay), parked at replicas:0 like every stage platform (console scale-up brings it online) ([#71](https://github.com/adanalife/obs/pull/71))

### Changed

- Park prod obs-youtube at replicas:0 while the YouTube Data API quota extension is pending, freeing its iGPU VAAPI encoder slot ([#45](https://github.com/adanalife/obs/pull/45))

### Fixed

- The arm64 image installs `flask` in the obs-server venv, matching the amd64 image — obs-server would otherwise crash-loop on arm64 (it imports flask but the venv lacked it). ([#38](https://github.com/adanalife/obs/pull/38))
- Add an Argo PreSync hook that verifies the pinned image exists in the registry before a sync tears down the running pod, preventing an ImagePullBackOff outage when a deploy is synced ahead of its image build. ([#42](https://github.com/adanalife/obs/pull/42))

### Misc

- Release Discord notification links the version to the tagged `CHANGELOG.md` instead of an empty URL. ([#41](https://github.com/adanalife/obs/pull/41))

## [v2.0.0] — 2026-07-16

### Changed

- The Dashcam source reads from the per-platform MediaMTX relay (`rtsp://mediamtx-<platform>:8554/dashcam`, published into by playout) instead of vlc-server, making the A/B's runtime repoint permanent. The vlc-only "Next-frame preview" cover layer (and its `VLC_URL_BASE` config) is removed — playout's concat pipeline has no clip-swap gap to paper over. ([#29](https://github.com/adanalife/obs/pull/29))

### Misc

- Drop `--edit` from the `changelog:add` task so it no longer opens $EDITOR and hangs in non-interactive (Claude/CI) sessions. ([#39](https://github.com/adanalife/obs/pull/39))
- Standardize the towncrier bug-fix fragment type on `fix` (was `fixed`). ([#40](https://github.com/adanalife/obs/pull/40))

## [v1.2.0] — 2026-07-15

### Changed

- Lifted the prod YouTube 3000 kbps bitrate cap — back to the `high` preset's 6000 kbps. The cap targeted a suspected uplink bottleneck; the actual stutter cause was iGPU VAAPI-slot contention from stray stage OBS instances. ([#34](https://github.com/adanalife/obs/pull/34))

## [v1.1.0] — 2026-07-15

### Changed

- **Changelog fragments can be created without knowing the PR number** — write a `+`-placeholder fragment and CI numbers it on push. ([#28](https://github.com/adanalife/obs/pull/28))
- obs-youtube reads the dashcam feed from the MediaMTX relay (`rtsp://mediamtx-youtube:8554/dashcam`, published into by playout) instead of vlc-server; twitch stays on vlc-server until its playout re-cutover. ([#30](https://github.com/adanalife/obs/pull/30))
- Per-platform video bitrate override (`obs_video_bitrate_kbps` in cdk8s → `OBS_VIDEO_BITRATE` env; quality presets now default-if-unset). prod youtube is capped at 3000 kbps — below platform max, deliberately: two full-rate RTMP uploads saturate the home uplink and stutter the viewing path. Lift the cap when the uplink has headroom. ([#32](https://github.com/adanalife/obs/pull/32))

## [v1.0.5] — 2026-07-12

### Removed

- Removed the flag onscreen element from the scene config — it was rendering a 404 page on the stream. ([#26](https://github.com/adanalife/obs/pull/26))

## [v1.0.4] — 2026-07-11

### Changed

- Dashcam RTSP feed in OBS now uses software decoding (`hw_decode` disabled) to avoid the hardware decoder resetting its context on every clip boundary, which showed as a per-clip flash at video transitions. ([#15](https://github.com/adanalife/obs/pull/15))

## [v1.0.3] — 2026-07-03

### Changed

- Stream-key Secrets now sync from SSM Parameter Store instead of AWS Secrets Manager.

### Fixed

- Emoji in browser-source overlays (e.g. the 📍 live-location rotator line) rendered as tofu boxes — the image now ships `fonts-noto-color-emoji` as the fontconfig emoji fallback. ([#17](https://github.com/adanalife/obs/pull/17))
- Raise the SomaFM background-audio source (`Groove Salad Classic`) network buffer from 2 MB to 8 MB so normal edge jitter no longer overruns it and restarts the source mid-stream.

## [v1.0.2] — 2026-06-22

### Added

- Activate prod-1 YouTube streaming (unparked obs-youtube, streaming to the prod YouTube ingest). ([#6](https://github.com/adanalife/obs/pull/6))

## [v1.0.0] — 2026-06-22

### Added

- Standalone cdk8s deployment for the OBS image: self-contained per-env manifests (prod/stage twitch+youtube, dev, local) that no longer depend on the tripbot cdk8s framework. Synth output is parity-verified against the pre-split manifests; the image now resolves from `ghcr.io/adanalife/obs`. ([#1](https://github.com/adanalife/obs/pull/1))
