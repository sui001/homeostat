# Uniselector, reimagined

A uniselector is an old telephone exchange part: a switch that steps one
position every time its coil gets a pulse. Real ones are hard to find and
expensive now, and I want one to experiment with. So this project rebuilds
the *behaviour* of one out of parts that are easy to get: an ESP32, a ULN2003
driver board and a handful of relays.

It is not trying to be efficient. A microcontroller doing one ratchet's job is
wasteful on purpose. The point is a similar function: **a physical, mechanical
switching of circuits**, with real metal contacts that click.

The idea came from Professor Thomas Fischer, who put the uniselector in my
head and left it there.

## What a uniselector actually does

A uniselector makes no power of its own. It is a switch that picks **one path**
for current to take.

Whatever you feed into the wiper comes out of whichever stud it is touching.
Feed it 12 V and the chosen stud gets 12 V. Feed it audio and the sound goes to
the chosen speaker. Feed it nothing and nothing comes out. In a telephone
exchange your phone line went into the wiper, and the studs were other
people's lines.

Each step does two jobs in one move: the wiper leaves the old stud (that
circuit opens) and lands on the next one (that circuit closes).

![How a uniselector outputs anything](docs/images/how_it_outputs.svg)

## Rebuilding it from common parts

The rebuild splits into two sides that never share a wire.

- **Control side (blue):** the ESP32 decides, the ULN2003 is the muscle, and the
  relay coils are the magnets. In a real uniselector this is the coil and the
  ratchet.
- **Switched side (green):** the relay contacts are the studs, and a shared bus
  is the wiper. This is the part that does the switching, and it does not know
  there is a microcontroller anywhere.

Each relay sits across the line: coil on one side, contact on the other,
joined only by magnetism. Only one relay is closed at a time, so the "wiper" is
only ever on one stud.

![Both sides at once](docs/images/both_sides.svg)

## The rule: one controller, one component

The ESP holds **no application logic**. It only behaves like a uniselector.
Whatever the thing ends up *doing* comes from what gets wired to its contacts,
the same way it did in an exchange.

| Uniselector property | How the rebuild does it |
|---|---|
| A pulse on the coil steps it one position | One COIL IN pin. Press = coil pulls in, release = wiper moves on |
| Forward only, wraps round | `pos = (pos + 1) % N`. There is no "go back" and no "go to 5" |
| A wiper connecting one common to one stud | One relay closed at a time, contacts on a shared bus |
| Break before make | Old relay off, wait 15 ms, then the new one on |
| The ratchet has a top speed | Pulses less than 80 ms apart are lost |
| Remembers its position with the power off | Position saved to flash, restored on boot |
| Interrupter: buzzes round on its own while the coil is held | Hold COIL IN for more than 150 ms and it self-drives |
| Homing comes from wiring, not a button | No home command. Wire a bank back to COIL IN and it homes itself, like the real one |
| That chunk | A separate STEP relay that clicks on every step and switches nothing |

## What is real and what is pretend

The **switching is real**: metal contacts, physically opening and closing,
carrying whatever you put through them.

The **stepping is pretend**: the ratchet, the speed limit and the memory live in
software. A real uniselector's logic *is* its mechanism. Here they are
separated. That is the trade for using parts off the shelf, and it is worth
keeping an eye on whether it matters for what I want to do with it.

A more mechanical version would be a 28BYJ-48 stepper (the motor that comes with
the ULN2003 board) turning a real rotary wafer switch. That puts a physical
wiper back in.

## Building it

### Build v0.2: what is actually on the bench

A Wemos D1 mini (ESP8266) and three SPDT relay modules, chained into a
4-position selector. No 12 V needed. Firmware:
[`firmware/uniselector_chain_d1mini/`](firmware/uniselector_chain_d1mini/uniselector_chain_d1mini.ino).

![Build v0.2 wiring](docs/images/wiring_d1mini_chain.svg)

### Option 2: ULN2003 stepper board

The ULN2003 boards are the cheap 28BYJ stepper drivers. One board gives you
the STEP coil plus 3 positions. Three boards give a 10-position decade, so a
rotary phone dial's pulses land on the matching contact. The diagram shows
three boards; the firmware currently runs one (board A).

![Option 2 wiring](docs/images/wiring_uln2003_boards.svg)

### Option 1: PCA9685 + ULN2803 (bigger)

15 positions, 2 levels (DPDT relays), and only three ESP pins used.

![Option 1 wiring](docs/images/wiring_pca9685_uln2803.svg)

### Two relays, three positions (what I actually have)

Each SPDT relay already picks between two studs, NC or NO. Chain the second
relay off the first and you get three positions with only ever one path for
current. N relays give N + 1 positions.

![Relay chain](docs/images/relay_chain.svg)

### Sound

Put the loudest relay or contactor you have on STEP and small relays on the
positions. That gives one chunk per step, with the position clicks hidden
underneath it. Contactors need 12 V DC coils under 500 mA for the ULN2003.

## First use: an Ashby unknown machine

Two toggles and two LEDs on a box, with the uniselector hidden inside. Every
flip of either toggle, either way, steps it one stud. The LEDs hang off the
studs through copper, so they are never dark and never the same twice in a row,
and the same toggle positions give different lamps each time they come round.
Someone at the box looks for a rule linking switches to lamps, and the rule is
in a place they cannot see. Ashby's original used 25-position selectors; this
one has 4 studs, so a patient person will crack it sooner.

Firmware: [`firmware/ashby_unknown_machine/`](firmware/ashby_unknown_machine/ashby_unknown_machine.ino).
Toggles on D5 and D7, otherwise the same pins as build v0.2.

![Ashby unknown machine](docs/images/ashby_machine.svg)

## Firmware

[`firmware/uniselector_uln2003/`](firmware/uniselector_uln2003/uniselector_uln2003.ino),
for an ESP32-S3 SuperMini.

- Arduino IDE: board ESP32S3 Dev Module, USB CDC On Boot **Enabled**.
- Wiring: GP1 = COIL IN (button to GND), GP3 = STEP, GP4/5/6 = P1/P2/P3.
- The onboard RGB LED shows the position: red, green, blue.
- Over serial at 115200: `s` = one pulse, `?` = status.
- If you use contactors on the positions, raise `RELEASE_MS` from 15 to 50.
- For more positions, add pins to `POS_PINS`.

## Status

14 Oct 2026: build v0.2 works on the bench. D1 mini plus three chained relays,
four studs, stepping 1 to 4 and back to 1 in order, with a nice little click.
Position memory survives a power cycle.

## Repo

```
docs/images/   diagrams (SVG)
firmware/      ESP32 sketch
tools/         Python scripts that regenerate the diagrams
```
