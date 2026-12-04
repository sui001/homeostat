# Homeostat pot node

One unit of the four-unit homeostat as an object you can hold. An ESP32 runs the unit's own equation
(what TL is in the browser sim), a motorised rotary pot is its needle, and the same pot is how a hand
gets in: the motor turns the knob to follow the unit's state, and when a hand takes the knob the motor
lets go and the hand becomes the needle. Let go and the unit carries on from where the hand left it.

It follows on from the [TL fader](../fader/README.md) (a slide fader played by the
browser sim over USB). The difference: **the model now runs on the node**, so four nodes wired
together are a homeostat with no laptop at all. The [distributed homeostat](../distributed/README.md)
does the same over ESP-NOW with LEDs for needles; this one starts wired, and with a needle you can
grab.

**Build log:** [A unit you can hold: the pot node](https://sui001.github.io/homeostat/visualiser/homeostat_pot_node_build.html)
(what we did, what went wrong, calibration, holds, the needle).

**Build one:** [Build a pot node](https://sui001.github.io/homeostat/visualiser/homeostat_pot_node_build_guide.html)
(parts, three boards to choose from, wiring, flashing and setup). How the boards got here, breadboard to
printed foil board: [Breadboard to foil](https://sui001.github.io/homeostat/visualiser/homeostat_pot_node_boards.html).
Layouts: [18 × 16 grid](boards/perfboard_grid.html), [20 × 80 strip](boards/perfboard_strip.html),
[foil board](boards/foilboard.html) (`print/foilboard_v1_2.py` makes and checks the STL).

Framing, kept from the fader: the hand outranks the model. A machine that proposes, a person who can
overrule.

Status (27 Nov 2026): **node 1 on the bench.** The pot reads cleanly, the motor holds any angle
within ~1°, calibrated to marks on the faceplate, and **a hand can take the needle**
(`bench/node_v1_7`: push against it and the motor goes slack; leave it still 0.7 s and it holds
there). Needle printable (`print/needle_v1_0.stl`). **TL runs on the node** (`bench/node_v1_8`:
Prof. Thomas Fischer's model in `unit.h`, checked against the browser sim to 6 decimal places) and **links to the sim
page** (`node_v1_9`, `node_v1_10`): plug the node into the laptop running `python sim/serve.py` (or the Kinova layout editor), open
`localhost:8792/sim`, tick *TL node*, and the page runs TR, BR and BL at the node's pace (x0.25 real
time) while the knob is TL's needle and hand. **Node 2 is TR** (`node_v1_11`, the same sketch on
every node: `id N` sets the unit, and each node keeps its unit, calibration and minimum push in
flash). With both on USB, the sim page links every node it hears: the lowest unit keeps the clock,
the others follow it, and the page runs the units with no node. **Node 3 is BR** (on a perf board;
a slower motor, stiff from -36 to -50, so min 600).

Status (1 Dec 2026): **all four nodes on the wired ring, no laptop needed** (`bench/node_v1_21`).
**Node 4 is BL.** The ring starts itself 6 s after power-up and runs at x0.25; a node that is
reflashed or unplugged rejoins at the run's time within 5 s. One USB cable into any node shows all
four on the sim page (*Der Volkshomöostat*, `localhost:8792/sim`), where each unit can be taken out
of the run, calibrated from the page, and put back, and *Disturb* throws every unit to a random
20-48° (`kick`). The sim's timer card counts the ring's pulses and uniselector steps, and can clack
when one steps. Photo of BR's two dry joints against BL: `img/br_vs_bl_joints.jpg`.

Status (5 Dec 2026): **current firmware `bench/node_v1_26`** (not yet flashed on a node). One sketch
for the DevKitC and the ESP32-S3 SuperMini (v1.22+, `-Board supermini`); v1.24 added the coil D knob
and the click relay; v1.26 runs at the default 240 MHz with WiFi and Bluetooth never started, and its
boot line says so (`cpu 240 MHz, radio off`). v1.25 (80 MHz) was never flashed and is gone. v1.24 and
v1.26 nodes share a ring. A SuperMini node is built on a 20 x 80 strip, and a printed foil board
(`print/foilboard_v1_2.py`) is the next board to try: see the build guide and Breadboard to foil above.

Setting up a new node: flash `bench/node_v1_26` (`-Board supermini` for an S3), then over serial `id N` (0 TL, 1 TR, 2 BR, 3 BL),
`lo` / `zero` / `hi` at its three marks, and `min N` if the pot is stiff (node 2 needs 650). Then
fit its push: `u 20` ... `u 50` print deg/s at each duty; `ff0` is the duty where it starts moving
(x10.23 for counts) and `kv` the duty per count/s above that (node 1: 280 / 2.8, node 2: 190 / 4.1,
node 3: 200 / 6.0). Run `u` from about ±25 as well as ±45: a stiff end makes one direction read slow.
`cal` shows what it has saved. On a v1.24+ node with the knob and relay fitted: `knob 1`, then
`relay high` or `relay low`, whichever level made it click on the bench.
Start with one node; it simulates the other three until real ones join.

## Parts (one node)

| Part | Notes |
|---|---|
| ESP32-DevKitC-32E (WROOM-32E), or an ESP32-S3 SuperMini (v1.22+) | same sketch, pins chosen at build: see the SuperMini wiring below |
| Alps 16 mm motorised pot, 100 kΩ linear (RK16812MG-class) | 3 pot pins + 2 motor tabs; motor usually 5 V |
| Adafruit DRV8833 breakout | two H-bridges, only channel A used; 2.7–10.8 V motor supply, silent at 20 kHz |
| 100 nF ceramic | wiper to pot GND (the 100 kΩ track is a high-impedance source for the ADC) |
| 10 µF electrolytic + 0.1 µF ceramic | across VM / GND at the driver (stripe to GND) |
| 10 kΩ | FLT pull-up (GPIO35 has no internal pull-up) |
| 220 Ω | in series with TX on the wired link |
| 100 nF ceramic (optional) | across the motor tabs only, if the motor makes the reading noisy |
| Motor supply | to suit the pot motor (assumed sorted) |

## Wiring

![One node: ESP32, DRV8833, motorised pot](img/node_wiring.svg)

| From | To | Note |
|---|---|---|
| Pot **pin 2** / **pin 3** / **pin 4 (wiper)** | **3V3** / **GND** / **GPIO34** | pot gets **its own three wires** and its own GND pin. Wiper runs 0 → ~1.65 V (see below) |
| 100 nF | wiper ↔ pot GND | right at the pot |
| DRV8833 AIN1 / AIN2 | GPIO25 / GPIO26 | both PWM at 20 kHz |
| DRV8833 SLP | GPIO27 | high = awake; firmware sleeps the driver on a fault |
| DRV8833 FLT | GPIO35 + 10 kΩ to 3V3 | goes low on over-current / over-temperature |
| DRV8833 GND (logic side) | ESP32 GND | |
| DRV8833 AOUT1 / AOUT2 | pot motor + / − | nothing else on these two |
| DRV8833 VM / GND | motor supply + / − | 10 µF + 0.1 µF across them; supply − joins ESP32 GND |
| GPIO17 (TX2) → 220 Ω | next node's RX | wired link OUT |
| GPIO16 (RX2) | previous node's TX | wired link IN |
| GND | every node's GND | one common ground for the link |
| USB | laptop | power, flashing, serial view |

### On an ESP32-S3 SuperMini (v1.22+): one side of the board

The same sketch builds for the S3 SuperMini (`flash.ps1 -Board supermini`), wired from the board's
power side so a node fits the smallest perf board. That header reads, from the USB end:

| SuperMini pin | To | Note |
|---|---|---|
| **5V** | 5 V supply + | not while USB is in as well (the USB 5 V would meet the supply) |
| **GND** | supply −, DRV8833 GND, ring GND, **and the pot's own GND wire** | one pin, so the pot's wire lands on it by itself, not via the motor's ground |
| **3V3** | pot pin 2 | |
| **13** | ring IN (previous node's TX) | |
| **12** → 220 Ω | ring OUT (next node's IN) | |
| **11** | DRV8833 FLT | S3's own pull-up: the 10 kΩ is optional |
| **10** | pot wiper (pin 4) + 100 nF to pot GND | ADC1_CH9 |
| **9** / **8** | DRV8833 AIN1 / AIN2 | 20 kHz PWM |
| **7** (other side, far corner) | DRV8833 SLP | the one pin off this side, straight across from 8; optional (the breakout holds SLP high) |

#### v1.24: a coil D knob and a click relay (other side, next to SLP)

![SuperMini node with the coil D knob and the click relay](img/node_supermini_d_relay.svg)

| SuperMini pin | To | Note |
|---|---|---|
| **6** | coil D knob wiper + 100 nF to GND | a plain 10 kΩ linear pot, ends on 3V3 / GND; ADC1_CH5 |
| **5** | relay board IN | Soldered 1-ch 5 V relay: VCC on the **5 V supply** (not 3V3), GND to GND |

- **Coil D** is the unit's self-feedback, the sim page's D slider. The knob gives −1…+1 in steps of
  0.05, with a dead band at the middle for 0. Whatever moved last wins: the page's slider (`d0`) sets D
  until the knob is next turned. A run starts with the knob's D, not the preset's. The X line carries
  D, so a node simulating this unit uses the same D (v1.23 nodes ignore the extra field).
- **The relay** is only there for its click: its contact end is cut off. It pulses 40 ms on every
  step of this unit's uniselector. Keep the coil, transistor, flyback diode and LED on the piece
  you keep.
- Both are **off until switched on** (saved): `knob 1`, then `relay high` or `relay low`, whichever
  level made it click on the bench (VCC and GND on, touch IN to 3V3, then to GND). If it only clicks
  on GND and 3V3 won't release it, it's an opto board pulled to 5 V: put an NPN between pin and IN.
  `knob?`, `knob r`, `click`, `relayms N` for the rest. On a DevKitC: knob GPIO32, relay GPIO33.
- The one GND pin takes both pots' GND wires directly, not via the driver's or relay's ground.
  One 5 V supply now feeds the board, the motor and the relay coil (~70–90 mA): if a click resets
  the board, put 100–220 µF across the relay's VCC/GND.

None of these are S3 strapping pins (0, 3, 45, 46), and the wiper is on ADC1 so ESP-NOW can still come
later. An S3's ADC gives the same volts ~13% more counts than the DevKitC's, so calibrate each new
node (`lo` / `zero` / `hi`; the defaults are only node 1 scaled). It shows up as Espressif's USB id
303A, like the TL fader: the editor's bridge (`arm/node.py`) asks each 303A port and leaves the
fader to `arm/fader.py`. DevKitC and SuperMini nodes share one ring as long as all run the same version.

**Pins to stay off** on the classic ESP32: GPIO6–11 (flash) and 0/2/5/12/15 (strapping: GPIO12 pulled
high at boot sets the flash to 1.8 V and the board won't start). **Never read an analog value on ADC2**
(GPIO0/2/4/12–15/25–27): it stops working as soon as the radio is on. Using 25–27 as plain digital/PWM
outputs, as here, is fine. GPIO34–39 are input only with no pull-ups. The pot is on ADC1 (GPIO34) so
that ESP-NOW can be added later without moving it.

**Lessons carried over from the fader** (all of these looked like software and weren't):

- Meter every pin before power. Ours (RK16812MG0AF) has a row of 8 on the body (dual gang) and 2
  motor pins at the back. A generic pinout found online (1 dummy, 2 CCW, 3 wiper, 4 CW) was wrong.
  Metered on ours: **pin 4 is the wiper; pin 3 is the CW end of an ~86 k track; pin 2 reaches the
  CCW end only through ~88 k more** (2 ↔ 3 = 174 k, 2 ↔ 4 = 88 k at hard CCW). Pin 1 is open (our
  meter shows open as "0", which misled us once). 5–8 unused.
- So: **3V3 on pin 2, GND on pin 3.** The wiper then runs 0 V (hard CW) to ~1.65 V (hard CCW), raw
  0 → ~1925, in the ADC's most linear range: ~6.4 counts a degree, ±3 counts of noise (~0.5°).
  The other way round (3V3 on 3, GND on 2) reads only 1.67 → 3.3 V, half of it clipped at 4095.
- A meter "0" that should be a resistance: check what the meter shows with the probes apart.
- The wiper cap is the small 0.1 µF ceramic. A 10 µF there makes the reading lag the knob.
- With the board in a breadboard, check nothing sits in the RX/TX (GPIO3/1) rows: it stopped uploads
  ("serial TX path seems to be down") until the board was flashed on USB alone.
- The pot's ground must not carry motor current. Its own wire to its own ESP32 GND pin.
- No capacitor between a motor output and the wiper.
- Motor on its own supply, never the ESP32's USB 5 V (brownout resets mid-move).

## The knob: 100° of travel

The needle uses **100°** of the pot's ≈300°: Ashby's ±45° viable range, plus 5° each side.

```
      −50°  −45°            0°            +45°  +50°
        |·····|─────────────┼─────────────|·····|
      margin  └──── viable (no S2) ───────┘  margin
```

- −45…+45°: the unit's state, as on the sim's dial.
- Past ±45°: the unit is out of its viable range and its uniselector (S2) fires, as in the sim.
- ±50°: hard limit. The motor never drives past it; a reading beyond it is clamped.
- **Calibrated on node 1** (26 Nov, `node_v1_4`+): knob rested on marks drawn on the faceplate, 2 s
  each, ±2 counts: **−50° = 1779, 0° = 1519, +50° = 1229.** The halves differ (260 vs 290 counts:
  the ADC's slight bend plus hand-drawn marks), so degrees are two straight lines meeting at 0 and
  every mark is exact. About 5.5 counts a degree; noise ±2 counts, under 0.5°. Set live with
  `lo` / `zero` / `hi` (or `lo N` …), then copy into the sketch.
- **Speed is the motor's, not ours:** about **28°/s** at full power, matching the datasheet (300° in
  12 ± 3 s). A full −50° → +50° swing takes ~4.5 s; holds land within ~0.5–0.8° with no overshoot
  (`node_v1_6`: KP 4, deadband 6 counts). The homeostat on this node will need a needle that moves at
  this pace (or a unit that runs slower than the browser sim's TL).
- The middle third of the ESP32's ADC range is its most linear part (it bends near 0 V and above
  ≈2.6 V), so using only 100° helps here too.
- Worth a physical stop on the faceplate at ±50° (a pin in the knob's path) so a hand can't wind it
  past the window.

## What the firmware does

Planned as bench sketches first (`bench/node_v1_0` … wiring checks, jog/hold, live tuning, as the fader
went), then `homeostat_node/homeostat_node.ino`.

- **The unit:** integrates its own x every 60 ms (`DT 0.06`), from its own row of the coupling matrix
  and the latest x of the other three. Out of range (`|x|` past ±45°) → S2 randomises its row. No
  reset of x on S2: the system heals by changing its relations, not by erasing the disturbance
  (`distributed/` notes).
- **The needle:** the motor follows x on the knob (PD, aim ahead, rate limit; tuning starts from the
  fader's values). DRV8833 at 20 kHz should remove the fader's 500 Hz hum and its 2 V loss.
- **The hand** (working in `node_v1_7`): knob more than ~4° (`HAND_ERR` 22 counts) from where the
  motor is taking it, and the motor winning back less than 3 counts in 250 ms of pushing → `held`:
  motor off, x = knob. The first 250 ms of any push is never judged (the motor starts slowly), so
  ordinary moves don't trip it. Released after the knob is still (±1°) for 0.7 s; the motor then
  holds where the hand left it. A resting hand counts as letting go, which is harmless. A quick
  flick is just pulled back. Judged by displacement, as on the fader (no touch track). Live tuning:
  `he` `hg` `hm` `still`.
- **The wiper's honesty:** a reading this wiring can't make (above ~1.9 V, i.e. a lost wiper) is
  never driven on, and 0.3 s of it while driving is a fault. A jump of more than ~22° in one
  reading is ignored unless it stays for 8 readings.
- **Modes:** `rest`, `follow`, `held`, `fault` (stuck reading, pushing without moving, or DRV8833 FLT
  low → motor off 3 s, SLP low, retry).
- **Alone:** a unit with no line from its node for 0.5 s is simulated locally, so one node on the
  bench is a whole homeostat with one physical needle. When a real node appears, its unit is handed
  over.

### Wired link: a ring

![Four nodes on a wired ring](img/ring.svg)

Each node's TX goes to the next node's RX, round the four, with one shared GND. No transceivers, no
collisions, no bus arbitration: just UART2 at 115200 and the resistors already in the parts list.

**GPIO17 → GPIO16, not the board's pins marked TX/RX** (those are GPIO1/3, the USB serial). The
order round the ring doesn't matter.

#### The protocol

**A line.** Everything is one line of text, at 115200 8N2:

```
~~X 1 0 4821 106512.240 -12.40 19 0*5C
```

- `~~` is padding. If the motor's electrical spike lands just before a line, it ruins these two
  characters instead of the message.
- `X` is the type, `1` is who sent it (unit TR), `0` is the hop count.
- Then the content, and `*5C`, a checksum. A line whose checksum doesn't match is thrown away.

**Passing it on.** A node passes on every line from another node, adding 1 to the hop count. With
four nodes a line visits the other three and comes back to the one that sent it, which drops it: its
own line coming back is how a node knows the ring is unbroken. A line passed on 4 times is dropped
anyway, so one from a node that has vanished can't circle forever. Because every line reaches every
node, the order round the ring doesn't matter.

**What goes round:**

| Line | From | How often | Carries |
|---|---|---|---|
| `X` | each node | every 40 ms | its unit's model time, deflection x, uniselector position, whether a hand has it |
| `R` | each node | every 250 ms | its real needle: raw reading, angle, mode, whether it's stepped out of the run |
| `G` | the clock keeper | at a run's start, then every 5 s | the run: its number, preset, seed, signed or not, timer period, current time, speed |
| `S` | anyone | once | stop run number N |
| `P` | each node | every 500 ms | a ping, to time the trip round the ring |
| `V` | each node | every 5 s | its firmware version |
| `C` | whoever was told over USB | when needed | a command for one unit, or for all (`@2 out`, `@a speed 0.25`) |

That's roughly 4 KB/s on each wire, well under half of what 115200 baud can carry.

#### How they know about each other

**Nothing announces itself.** A node's identity is just its unit number (0 TL, 1 TR, 2 BR, 3 BL),
saved in its flash with `id N`. A node knows another exists by hearing lines with that unit number on
them.

**Every node runs the whole homeostat.** Each one holds all four units of Prof. Fischer's model, and
they all build the same uniselector tables from the same seed, so they are the same machine. Every
40 ms each node asks, for each other unit, whether it has heard an `X` from it in the last 600 ms:

- **Yes:** that unit's own node is running it. Copy its x and uniselector position; don't calculate
  it here.
- **No:** calculate it here. This is why one node alone on the bench is still a whole homeostat, and
  why a broken ring keeps running: each node simulates whoever it can't hear, and nothing stops.

**One clock.** The lowest-numbered unit heard keeps the clock, usually TL. The others step their
model up to the time in its `X` lines and no further. From v1.23 a follower more than 1 s behind jumps
to the keeper's time (2 Dec: BR sat 20 s behind, and the ring swung slow and wide), and a node whose
wiper faults keeps its unit, and so the clock, running with the motor off.

**Starting.** Six seconds after power-up, a node that hasn't heard a run or a lower-numbered unit
starts one by sending a `G`. The others join it. The keeper repeats the `G` every 5 s with its time and
speed, so a node that resets, is reflashed, or steps out and back in joins at the run's current time.

**The page.** Every node prints `{"ring":[...]}` with all four units to its USB ten times a second, and
passes `@U cmd` from USB on as a `C` line (`@a cmd` for all). So the sim page sees and drives the
whole ring through any one cable.

#### Longer runs

- Bare 3.3 V UART is fine across a table, a metre or two. For room-scale runs: RS-485 (MAX485 /
  SP3485) on the same pins, or CAN (the ESP32's TWAI + SN65HVD230), or ESP-NOW, which the
  `distributed/` nodes already speak.

### USB serial (to the laptop)

Kept close to the fader's protocol so `arm/fader.py` and the sim page can learn to talk to a node:

- Out: `{"version":…}` as the first line at boot, then `{"id","deg","pos","tgt","mode","x":[…4]}`
  every 40 ms, and human lines (`hand on`, `S2 fired`, `FAULT: …`).
- In: `V` (version), live tuning (`kp kd min max speed smooth <n>`), `jog`, `hold`, raw readings for
  bring-up.

### Versions

As everywhere in this repo: a `flash.ps1` (copied from the fader's) writes `version.h` from git
(`commit · dd Mon HH:mm [+N uncommitted]`). The node prints it as its first serial line, and sends it
once on the ring at boot so every node can report what the others are running. Commit before the final
flash.

## Bring-up order (one node)

1. ESP32 alone on USB: flash, see the version line.
2. Pot wiper on GPIO34, motor unpowered: turn by hand, watch raw counts move smoothly 0…4095. Mark the
   ±50° window, set `POS_LOW` / `POS_HIGH`.
3. DRV8833 with motor supply: `jog` each way at low duty. If it drives away from the target, swap
   AOUT1/AOUT2 (or flip `motorReversed`), not the code's sign.
4. `hold` at a few angles; push it by hand and see `hand on` / `held`.
5. The unit running alone (three simulated neighbours), needle following, hand taking over.
6. Jumper OUT to IN: the node should hear its own line come back.
7. Second node, two-node ring (OUT→IN both ways), then four.

## Open questions

- Motor voltage and stall current of this exact pot (sets the supply and `MAX_DUTY`).
- Does this part have a touch-sense terminal? If so, touch is a cleaner hand signal than displacement
  (ESP32 `touchRead` on a touch-capable pin, e.g. GPIO32/33).
- ~~Whether the laptop sim should join the ring as a listener to show all four needles~~: yes, since
  v1.20, through any one node's USB.
- A physical click (buzzer or solenoid) on each node when its uniselector steps.
