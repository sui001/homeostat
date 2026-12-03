# Repo map

Where everything in this repo lives, for future Claude sessions (and anyone else). Written 3 Dec 2026.
Keep it current when you add a folder, a page or a firmware line.

## GitHub Pages

- Repo: `sui001/homeostat`. Pages: **legacy Jekyll build from `main`, path `/`** (no workflow in
  `.github/workflows`). Every file in the repo is served; `.md` files render as HTML through the default
  theme, and the root `README.md` is the home page. Builds take a minute or two after a push.
- Base URL: https://sui001.github.io/homeostat/
- Version tag: `version.json` (Jekyll fills in `site.github.build_revision` and the build time) and
  `version.js` (shows it in the bottom-right corner, re-checks every minute and says "updated, reload this
  page" when a new build lands). Add `<script src="version.js"></script>` (relative to the root) to any new
  page. Older pages in `visualiser/` don't have it yet.

| URL | File | What |
|---|---|---|
| `/homeostat/` | `README.md` | Landing page: each folder, dates, a timeline |
| `/homeostat/visualiser/` | `visualiser/index.html` | List of every page that opens in a browser |
| `/homeostat/visualiser/homeostat_final.html` | same | The LED sim (May 2026) |
| `/homeostat/HOMEOSTAT_I.html` | `HOMEOSTAT_I.md` | Homeostat i write-up (the old front page) |
| `/homeostat/homeostat-arm/arm/homeostat.html` | same | Der Volkshomöostat sim (standalone on Pages) |
| `/homeostat/visualiser/homeostat_*_build.html` | same | Build logs: bench needle, TL fader, pot node |
| `/homeostat/REPO_MAP.html` | this file | |

## Folders

| Path | What | Dates | Notes |
|---|---|---|---|
| `homeostat_v3_final_1.ino` | Homeostat i: LED homeostat on one ESP32-S3, four WS2812 strips | 22 May 2026 | Docs in `HOMEOSTAT_I.md` |
| `visualiser/` | Browser sims and build-log pages; `index.html` lists all pages | May – Dec 2026 | `img/` holds build-log photos |
| `distributed/` | Homeostat ii: four ESP-NOW equation nodes + PIR sensor node, room scale | May – 20 Nov 2026 | Current sketch `homeostat_equation_node_v1_2/` |
| `working/old/to be sorted - hoarding/` | Archive of early sketches and visualiser drafts | committed 3 Jul 2026 | Not maintained |
| `wired/` | HDD voice-coil needle bench tests; `tools/range_view.{py,html}` ToF plot | 4–5 Nov 2026 | No README; build log is `visualiser/homeostat_bench_build.html` |
| `homeostat-arm/` | Kinova Gen3 strand editor/planner (`arm/`), TL motorised fader (`fader/`), sim page `arm/homeostat.html` | 23 Nov – Dec 2026 | Reference implementation of the version pattern: `arm/version.py`, `deploy.sh` |
| `node/` | Motorised-pot nodes and the wired four-node ring; `bench/node_v1_N/` one folder per version, `flash.ps1`, `print/` needle | 26 Nov – Dec 2026 | Current line; v1.24 in progress |
| `cyd/` | Der Volkshomöostat 4-D view on a Cheap Yellow Display, `flash.ps1` | 1 Dec 2026 | |

## Things that depend on paths (don't move without fixing these)

- `node/flash.ps1`, `cyd/flash.ps1`, `homeostat-arm/fader/flash.ps1`: compile sketches by folder name.
- `homeostat-arm/arm/node.py`, `fader.py`, `editor.py`: serve `editor.html`, `fader.html`, `homeostat.html`
  (as `/sim`) from `arm/`, and talk to nodes and the fader over serial.
- `homeostat-arm/arm/make_viewer.py` writes `print_sim.html` from `viewer_template.html`.
- `node/README.md` and the build-log pages link to `https://sui001.github.io/homeostat/visualiser/...`.

## What changed on 3 Dec 2026 (Pages tidy-up), old URL → new URL

| Old | New | Why |
|---|---|---|
| `/homeostat/` showed the Homeostat i write-up (`README.md`) | `/homeostat/` is a landing page for the whole repo; the write-up moved to `HOMEOSTAT_I.md` → `/homeostat/HOMEOSTAT_I.html` | The repo outgrew its first build |
| `/homeostat/visualiser/` opened the LED sim | `/homeostat/visualiser/` lists every page; the LED sim stays at `/homeostat/visualiser/homeostat_final.html` (byte-identical copy that already existed) | So many pages now; one list |
| — | `version.json`, `version.js` added at the root | Version corner tag for Pages |

Nothing else was moved or renamed. The old README's firmware table named `homeostat_v3_final.ino` and
`homeostat_v3_1.ino`, which were never committed; `HOMEOSTAT_I.md` now says so.
