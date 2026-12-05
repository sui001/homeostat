# Repo map

Where everything in this repo lives, for future Claude sessions (and anyone else). Rewritten 3 Dec 2026 after the
reorganisation. Keep it current when you add a folder, a page or a firmware line.
`CLAUDE.md` holds the working rules for Claude sessions (commit and push to `main`).

**Rule of the repo:** everything homeostat lives here, including the experiments on the way (relays, step
relays, salvaged hard drives, sound). A build goes in `builds/`. An experiment that taught something but isn't a
homeostat goes in `experiments/`. The sim page and its server go in `sim/`. Don't start a new top-level folder
or a separate repo for homeostat work.

## Layout

| Path | What | Dates |
|---|---|---|
| `sim/volkshomeostat.html` | **Der Volkshomöostat**: the homeostat recreation, the hardware link (nodes, fader) and the 4-D view on one page | Nov – Dec 2026 |
| `sim/serve.py` | Serves the sim on the laptop with `/api/node`, `/api/fader`, `/api/version` (`python sim/serve.py`, port 8792) | 3 Dec 2026 |
| `sim/node.py`, `sim/fader.py`, `sim/fader.html` | USB serial bridges to the pot nodes and the fader, and the fader's own page | |
| `sim/model/` | Prof. Thomas Fischer's Python originals (the reference the sim and `unit.h` match) | Nov 2026 |
| `builds/node/` | Pot nodes and the wired four-node ring; `bench/node_v1_N/` one folder per version (current `node_v1_26`; v1.25 removed, never flashed), `flash.ps1`, `print/` needle and foil board (`foilboard_v1_N.py`), `boards/` interactive layouts (strip, grid, foil board), `img/` | 26 Nov – Dec 2026, current |
| `builds/display/` | Pi 3B+ plot display: taps the ring receive-only and draws the sim page's 4-D plot on a 7" HDMI screen (v1.1: time traces), `homeostat_display_v1_N.py` | 4 Dec 2026 |
| `builds/fader/` | TL motorised fader: `homeostat_fader/`, `bench/` bring-up, `flash.ps1` | 22–23 Nov 2026 |
| `builds/cyd/` | Der Volkshomöostat view on a Cheap Yellow Display, `flash.ps1` | 1 Dec 2026 |
| `builds/distributed/` | Homeostat ii: four ESP-NOW equation nodes + PIR node, room scale | May – 20 Nov 2026 |
| `builds/toilet/` | Toilet Homeostat door counters (snapshot from `sui001/door-counter`) | Jun – Aug 2026 |
| `builds/led/` | Homeostat i: `homeostat_v3_final_1.ino` and its write-up (the repo's first README) | 22 May 2026 |
| `experiments/uniselector/` | Uniselector from relays, Finder 26 step-relay Ashby box, diagrams (merged from `sui001/uniselector-reimagined` with history) | 14 Oct – 18 Nov 2026 |
| `experiments/hdd-needle/` | Salvaged HDD voice-coil needle bench tests; `tools/range_view.{py,html}` | 4–5 Nov 2026 |
| `experiments/sound/` | Buzzer, piezo and I2S sketches that make the homeostat audible | Jun – Jul 2026 |
| `kinova/` | Kinova Gen3 strand printer: `arm/` editor, planner, arm sims; `deploy.sh`, `deploy/` service | 23 Nov – Dec 2026 |
| `visualiser/` | Build-log pages (`homeostat_*_build.html`, `img/`), the pot node's build guide and boards journey (`homeostat_pot_node_build_guide.html`, `homeostat_pot_node_boards.html`), earlier sims, and `index.html`, the list of every page | May – Dec 2026 |
| `archive/visualiser-drafts/` | Early visualiser drafts, kept as they were | May – Jul 2026 |
| `_redirects/`, `_config.yml` | Jekyll pages that forward pre-reorganisation URLs | 3 Dec 2026 |
| `version.js`, `version.json` | Version corner tag for Pages | 3 Dec 2026 |

## GitHub Pages

- Repo `sui001/homeostat` (public). Pages: **legacy Jekyll build from `main`, path `/`**, theme Primer (set in
  `_config.yml`). Every file is served; `.md` files render as HTML and a folder's `README.md` is its index. Builds
  take a minute or two after a push. Liquid tags (double curly braces, or a curly brace with a percent sign) in any `.md` file break the build.
- Base URL https://sui001.github.io/homeostat/. The landing page is `README.md`; `visualiser/` lists every page.
- Version tag: `version.json` (Jekyll fills in `site.github.build_revision` and the build time) and `version.js`
  (bottom-right corner, re-checks every minute, says "updated, reload this page"). Every page in `visualiser/` and
  the landing page has it; add `<script src="…/version.js"></script>` to new pages. `sim/volkshomeostat.html` and
  `sim/fader.html` show their own tag from `/api/version` when served by `sim/serve.py` or the Kinova editor.

## Things that depend on paths

- `flash.ps1` in `builds/node`, `builds/fader` and `builds/cyd` works relative to its own folder (`$PSScriptRoot`):
  `powershell -File builds\node\flash.ps1 -Sketch bench\node_v1_24`.
- `kinova/arm/editor.py` imports `node.py` and `fader.py` and serves the sim pages from `sim/` (two folders up) or,
  on armster, from next to itself. `kinova/deploy.sh` copies those four sim files next to `editor.py` on armster,
  which keeps its old layout (`~/homeostat-arm/arm/`, the `homeostat-editor` service).
- The `/sim` route is served by both `sim/serve.py` and the Kinova editor; the page talks to the nodes only when its
  path ends in `/sim`.
- Build-log pages link to `https://github.com/sui001/homeostat/tree/main/...` paths. GitHub doesn't redirect moved
  folders, so fix those links if anything moves again.

## The 3 Dec 2026 reorganisation (old → new)

| Old | New |
|---|---|
| `node/` | `builds/node/` |
| `distributed/` | `builds/distributed/` |
| `cyd/` | `builds/cyd/` |
| `homeostat-arm/fader/` | `builds/fader/` (its README section moved from the arm README to `builds/fader/README.md`) |
| `homeostat_v3_final_1.ino`, `HOMEOSTAT_I.md` (the old front page) | `builds/led/` |
| `homeostat-arm/arm/homeostat.html` → (briefly) `volkshomeostat.html` | `sim/volkshomeostat.html` |
| `homeostat-arm/arm/node.py`, `fader.py`, `fader.html` | `sim/` |
| `homeostat-arm/` (everything else) | `kinova/` |
| `wired/` | `experiments/hdd-needle/` |
| `working/old/to be sorted - hoarding/` sketches | `experiments/sound/` |
| `working/old/to be sorted - hoarding/` HTML drafts | `archive/visualiser-drafts/` (four exact duplicates dropped) |
| private repo `sui001/uniselector-reimagined` | `experiments/uniselector/`, merged with its history; the old repo is untouched |
| private repo `sui001/door-counter` | `builds/toilet/`, a snapshot of `cff0566` without history. Left out: game save files (`USI_*_export.txt`), zip copies and a university login. The hub's AP password is replaced by a placeholder |
| `~/Downloads/Archive/*.py` (Prof. Fischer's models) | `sim/model/` |

Old Pages URLs forward through `_redirects/`: `/node/`, `/distributed/`, `/homeostat-arm/`, `/HOMEOSTAT_I.html`,
`/homeostat-arm/arm/homeostat.html`, `/homeostat-arm/arm/volkshomeostat.html`, `/wired/tools/range_view.html`.
`/visualiser/` was the LED sim until 3 Dec 2026; it is now the list of every page, and the LED sim is at
`/visualiser/homeostat_final.html`. The sim server and the Kinova editor still answer `/homeostat.html`.

Earlier the same day, before the reorganisation, two commits made in the main checkout were pushed along with the
first Pages tidy-up: `bca0ce7` (pot node v1.24) and `d63be21` (sim zoom and pan).

## Outside this repo

- `C:\Users\u4419394\homeostat-arm`: the old standalone repo (no remote), stuck at `78f9c76` (23 Nov). It is stale;
  the work continued here. Safe to delete once you're sure.
- `sui001/uniselector-reimagined` and `sui001/door-counter`: **archived on GitHub (read-only, still private) on
  3 Dec 2026**; their work continues here. The local clones `C:\Users\u4419394\uniselector-reimagined` and
  `C:\Users\u4419394\door-counter` (and a copy at `Documents\GitHub\door counter`) are left as they were.
- `builds/fader/HANDOVER.md` is a private handover note, kept out of git with `.git/info/exclude` in the main
  checkout.
