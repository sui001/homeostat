# Homeostat

Rebuilding W. Ross Ashby's homeostat (1947) in several forms: LEDs, a browser sim, ESP32 nodes with
motorised needles you can take hold of, a hard-drive voice coil, a robot arm and a cheap touchscreen.
Built by Sui with Thomas (Prof. Thomas Fischer, whose 4-D homeostat model the later builds run).

**[Every page that opens in a browser →](https://sui001.github.io/homeostat/visualiser/)** (sims, build
logs, tools). The original LED sim is at
[visualiser/homeostat_final.html](https://sui001.github.io/homeostat/visualiser/homeostat_final.html).

For a map of where everything lives (written for future Claude sessions, useful to anyone):
[REPO_MAP.md](REPO_MAP.md).

---

## The work, by folder

### [Pot nodes and the wired ring](node/README.md) · `node/` · 26 Nov – Dec 2026, current

One homeostat unit per ESP32, with a motorised rotary pot as its needle and its hand control: the
motor turns the knob to follow the unit, and a hand on the knob takes over. Each node runs Prof. Fischer's
model itself, so four wired in a ring are a homeostat with no laptop. Four nodes are running as a ring
(v1.21, 1 Dec); v1.22–v1.23 (2 Dec) move to the ESP32-S3 SuperMini and harden the clock, and v1.24 is
on the bench. Build log: [A unit you can hold](https://sui001.github.io/homeostat/visualiser/homeostat_pot_node_build.html).

### [Kinova arm and the TL fader](homeostat-arm/README.md) · `homeostat-arm/` · 23 Nov – 2 Dec 2026

Two things share this folder. A layout editor and planner for extruding the 3-D path of the 4-D model
as a free-standing strand with a Kinova Gen3 arm (runs as a service on the arm's Pi), and the TL fader,
a motorised slide fader that plays unit TL of the browser sim. It also holds
**[Der Volkshomöostat](https://sui001.github.io/homeostat/homeostat-arm/arm/volkshomeostat.html)**
(`arm/volkshomeostat.html`), one page that holds three things: the recreation of Ashby's homeostat
(Prof. Fischer's model, four dials), the arm experiments (send the path to the strand editor, play TL on
the fader) and the Der Volkshomöostat 4-D view. The pot nodes link to it over USB.
Fader build log: [TL's needle](https://sui001.github.io/homeostat/visualiser/homeostat_tl_fader_build.html).

### [Cheap Yellow Display](https://github.com/sui001/homeostat/tree/main/cyd) · `cyd/` · 1 Dec 2026

Der Volkshomöostat's 4-D view on a CYD (ESP32-2432S028R): the model runs on the board, and its four
deflections are drawn as one point spinning inside a tesseract, with a clack and an LED flash when a
uniselector steps. v1.0 is a standalone demo; listening to the wired ring is next.

### [Hard-drive voice-coil bench](https://github.com/sui001/homeostat/tree/main/wired) · `wired/` · 4–5 Nov 2026

The first physical needle: a salvaged hard-drive arm driven through a motor shield, with a ToF sensor
reading where it is, so it can hold any position. Bench sketches (sweep, sense, hold) and a live range
page. It proved a needle could hold, then the work moved to the faders and pots.
Build log: [The first needle](https://sui001.github.io/homeostat/visualiser/homeostat_bench_build.html).

### [Distributed units (Homeostat ii)](distributed/README.md) · `distributed/` · May – 20 Nov 2026

A room-scale homeostat: four equation nodes in the corners of a room and a PIR sensor node, five
ESP32-S3s talking over ESP-NOW, LED strips for needles. Started in May; v1.2 (20 Nov) brought the
dappled, breathing display from the Glade visualiser.

### [Visualisers and build logs](https://sui001.github.io/homeostat/visualiser/) · `visualiser/` · May – Dec 2026

The browser side: the LED sim (May), the Glade and audio visualisers (Aug), the redrawn unit schematic
(Nov), and the build-log pages for the bench needle, the TL fader and the pot node. Its index lists
every page in the repo that opens in a browser.

### [Working archive](https://github.com/sui001/homeostat/tree/main/working) · `working/` · committed 3 Jul 2026

`working/old/to be sorted - hoarding/`: earlier sketches and visualiser drafts kept as they were
(buzzer, I2S and piezo audio tests, dual and quad active versions). Not maintained; the newer versions
live in the folders above.

### [Homeostat i: the LED homeostat](HOMEOSTAT_I.md) · `homeostat_v3_final_1.ino` · 22 May 2026

Where it began: four coupled equations and a random uniselector on one ESP32-S3 Supermini, shown on
four WS2812 strips, with a button to knock it. The write-up that used to be this page (how it works,
wiring, tuning) is now [HOMEOSTAT_I.md](HOMEOSTAT_I.md).

---

## Timeline

| When | What |
|---|---|
| 22 May 2026 | Homeostat i: LED firmware on an ESP32-S3 (`homeostat_v3_final_1.ino`) |
| 24 May 2026 | Browser LED sim (`visualiser/`); distributed units started |
| Jul – Aug 2026 | Audio and piezo experiments (`working/`), the Glade and audio visualisers |
| 3 Nov 2026 | Ashby's unit redrawn as a modern schematic |
| 4–5 Nov 2026 | Hard-drive voice-coil needle on the bench (`wired/`) |
| 20 Nov 2026 | Distributed nodes v1.1–v1.2, dappled display |
| 23 Nov 2026 | Kinova strand editor and the TL motorised fader (`homeostat-arm/`) |
| 26–27 Nov 2026 | Pot nodes 1–3: hand takeover, the model on the node, the sim page link |
| 1 Dec 2026 | Four-node ring (v1.21), Der Volkshomöostat sim page, CYD v1.0 |
| 2 Dec 2026 | Pot node v1.22–v1.23 on the ESP32-S3 SuperMini; v1.24 on the bench |

---

Concept: W. Ross Ashby (1947). Model and theoretical grounding: Prof. Thomas Fischer. Build, firmware
and pages: Sui. Code assistance: Claude (Anthropic). Licence: [GPL-3.0](LICENSE).

<script src="version.js"></script>
