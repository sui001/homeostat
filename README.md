# Homeostat

Rebuilding W. Ross Ashby's homeostat (1948) in several forms, and the experiments on the way: LEDs, a browser
sim, salvaged hard drives, relays and step relays standing in for uniselectors, ESP32 units with motorised needles
you can take hold of, a robot arm and a cheap touchscreen. Built by Sui with Prof. Thomas Fischer, whose 4-D
homeostat model the later builds run.

**[Der Volkshomöostat, the sim →](https://sui001.github.io/homeostat/sim/volkshomeostat.html)** ·
**[every page that opens in a browser →](https://sui001.github.io/homeostat/visualiser/)** ·
[where everything lives (REPO_MAP.md)](REPO_MAP.md)

```
sim/          the sim page, its server for the hardware, Prof. Fischer's Python models
builds/       the homeostats: led (i), distributed (ii), node (the wired ring), fader, cyd, toilet
experiments/  hdd-needle, uniselector (relays and step relays), sound
kinova/       the Kinova arm extruding the homeostat's 4-D path as a strand
visualiser/   build logs and the earlier browser sims
archive/      early drafts, kept as they were
```

---

## The sim

### [Der Volkshomöostat](sim/README.md) · `sim/` · Nov – Dec 2026

One page with three things on it: the recreation of Ashby's homeostat (Prof. Fischer's four-unit model, with dials,
uniselectors you can hear, Disturb and coil D), the link to the hardware (pot nodes and the TL fader over USB) and
the Der Volkshomöostat view, the four deflections as one point spinning inside a tesseract. It runs on its own in a
browser; `python sim/serve.py` connects it to the nodes. `sim/model/` holds Prof. Fischer's Python originals.

---

## Builds

### [Pot nodes and the wired ring](builds/node/README.md) · `builds/node/` · 26 Nov – Dec 2026, current

One homeostat unit per ESP32, with a motorised rotary pot as its needle and its hand control: the motor turns the
knob to follow the unit, and a hand on the knob takes over. Each node runs the model itself, so four wired in a
ring are a homeostat with no laptop. The ring has run since v1.21 (1 Dec); v1.22–v1.24 move to the ESP32-S3
SuperMini, harden the clock, and add a coil D knob and a click relay.
Build log: [A unit you can hold](https://sui001.github.io/homeostat/visualiser/homeostat_pot_node_build.html).

### [TL fader](builds/fader/README.md) · `builds/fader/` · 22–23 Nov 2026

A motorised slide fader that plays unit TL of the sim over USB: it follows TL's needle, and a hand on it becomes
the needle. The first unit you could take hold of; the pot nodes grew out of it.
Build log: [TL's needle](https://sui001.github.io/homeostat/visualiser/homeostat_tl_fader_build.html).

### [Cheap Yellow Display](https://github.com/sui001/homeostat/tree/main/builds/cyd) · `builds/cyd/` · 1 Dec 2026

The Der Volkshomöostat view on a CYD (ESP32-2432S028R): the model runs on the board and draws its 4-D path, with a
clack and an LED flash when a uniselector steps. v1.0 is a standalone demo; listening to the wired ring is next.

### [Distributed units (Homeostat ii)](builds/distributed/README.md) · `builds/distributed/` · May – 20 Nov 2026

A room-scale homeostat: four equation nodes in the corners of a room and a PIR sensor node, five ESP32-S3s talking
over ESP-NOW, LED strips for needles. v1.2 (20 Nov) brought the dappled, breathing display from the Glade.

### [Toilet Homeostat](builds/toilet/README.md) · `builds/toilet/` · Jun – Aug 2026

Door counters for a row of toilet cubicles: a sensor per door, a hub with its own WiFi page, e-paper displays on
the doors. A homeostat in name and spirit. Brought in from its own repo on 3 Dec 2026.

### [Homeostat i: the LED homeostat](builds/led/README.md) · `builds/led/` · 22 May 2026

Where it began: four coupled equations and a random uniselector on one ESP32-S3 Supermini, shown on four WS2812
strips, with a button to knock it. How it works, wiring and tuning are in its README.

---

## Experiments

### [Uniselector, reimagined](experiments/uniselector/README.md) · `experiments/uniselector/` · 14 Oct – 18 Nov 2026

Real uniselectors are rare and expensive, so this rebuilds the behaviour from common parts: a chain of relays
stepped by a D1 mini, then Finder step relays (26.04) clicking through an "Ashby box" with no microcontroller at
all. Wiring diagrams and firmware. Brought in from its own repo, with its history, on 3 Dec 2026.

### [Salvaged hard-drive needle](https://github.com/sui001/homeostat/tree/main/experiments/hdd-needle) · `experiments/hdd-needle/` · 4–5 Nov 2026

The first physical needle: a salvaged hard-drive arm driven through a motor shield, with a ToF sensor reading where
it is, so it can hold any position. It proved a needle could hold, then the work moved to faders and pots.
Build log: [The first needle](https://sui001.github.io/homeostat/visualiser/homeostat_bench_build.html).

### [Sound](experiments/sound/README.md) · `experiments/sound/` · Jun – Jul 2026

The homeostat made audible on one board: buzzers that click faster as the units are agitated, piezo tones, and four
sine voices over I2S that sit in a chord at rest and clash while hunting.

---

## The Kinova strand

### [Kinova strand printer](kinova/README.md) · `kinova/` · 23 Nov – Dec 2026

A layout editor and planner for extruding the homeostat's 3-D path as a free-standing strand with a Kinova Gen3 arm,
without the arm or the hot end hitting strand already printed. It runs as a service on the arm's Pi (armster) and
takes paths exported from the sim. [Saved arm sims](https://sui001.github.io/homeostat/visualiser/#kinova-strand-saved-arm-sims).

---

## Timeline

| When | What |
|---|---|
| 22 May 2026 | Homeostat i: LED firmware on an ESP32-S3 |
| 24 May 2026 | The LED sim in the browser; distributed units started |
| Jun – Aug 2026 | Sound experiments; the Glade; the Toilet Homeostat |
| 14 Oct 2026 | Uniselector rebuilt from a relay chain |
| 3–5 Nov 2026 | Ashby's unit redrawn; the salvaged hard-drive needle |
| 18 Nov 2026 | Finder step relays clicking in the Ashby box |
| 20 Nov 2026 | Distributed nodes v1.2, dappled display |
| 22–23 Nov 2026 | TL motorised fader; the Kinova strand editor |
| 26–27 Nov 2026 | Pot nodes 1–3: hand takeover, the model on the node |
| 1 Dec 2026 | Four-node ring, Der Volkshomöostat, CYD v1.0 |
| 2–3 Dec 2026 | Pot nodes on the S3 SuperMini, coil D knob and click relay (v1.24); the repo reorganised |

---

Concept: W. Ross Ashby. Model and theoretical grounding: Prof. Thomas Fischer (his Python models in `sim/model/`
are his). Build, firmware and pages: Sui. Code assistance: Claude (Anthropic). Licence: [GPL-3.0](LICENSE).

<script src="version.js"></script>
