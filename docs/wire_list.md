# Wire list: Ashby unknown machine on the 5-stud uniselector

Every wire, pin to pin. Tick them off as you go. Diagrams:
[ashby_machine.svg](images/ashby_machine.svg) and [wiring_unit_v03.svg](images/wiring_unit_v03.svg).

## Rails

Three shared strips (breadboard rails or terminal blocks). Everything below
connects to these.

| # | From | To |
|---|---|---|
| 1 | 5 V supply + | +5V rail |
| 2 | 5 V supply − | GND rail |
| 3 | buck IN+ | +5V rail |
| 4 | buck IN− | GND rail |
| 5 | buck OUT+ | +3.3V rail (set the buck to 3.3 V with a meter first) |
| 6 | buck OUT− | GND rail |

## Uniselector unit (D1 mini + 4 relays)

| # | From | To |
|---|---|---|
| 7 | D1 mini **5V** | +5V rail |
| 8 | D1 mini **G** | GND rail |
| 9 | relay A **S** | D1 mini **D1** |
| 10 | relay A **+** | +5V rail |
| 11 | relay A **−** | GND rail |
| 12 | relay B **VCC** | +3.3V rail |
| 13 | relay B **IN** | D1 mini **D2** |
| 14 | relay B **GND** | GND rail |
| 15 | relay C **VCC** | +3.3V rail |
| 16 | relay C **IN** | D1 mini **D6** |
| 17 | relay C **GND** | GND rail |
| 18 | relay D **VCC** | +3.3V rail |
| 19 | relay D **IN** | D1 mini **D7** |
| 20 | relay D **GND** | GND rail |

Relays B, C, D: jumper on HIGH trigger.

## The chain (relay screw terminals)

| # | From | To | |
|---|---|---|---|
| 21 | relay A **COM** | +5V rail | the WIPER, fed with 5 V |
| 22 | relay A **NO** | relay B **COM** | |
| 23 | relay B **NO** | relay C **COM** | |
| 24 | relay C **NO** | relay D **COM** | |

The studs are then: **STUD 1** = A NC, **STUD 2** = B NC, **STUD 3** = C NC,
**STUD 4** = D NC, **STUD 5** = D NO.

## Diodes (the random wiring)

Plain end on the stud, **stripe end on the bus**. A bus is just a junction:
a breadboard strip or a terminal.

| # | Stud (plain end) | Bus (stripe end) |
|---|---|---|
| 25 | STUD 2 (B NC) | bus P |
| 26 | STUD 3 (C NC) | bus Q |
| 27 | STUD 5 (D NO) | bus Q |
| 28 | STUD 3 (C NC) | bus R |
| 29 | STUD 4 (D NC) | bus R |
| 30 | STUD 1 (A NC) | bus U |
| 31 | STUD 5 (D NO) | bus U |

## Lamps (two LEDs per lamp, under one cover)

| # | From | To |
|---|---|---|
| 32 | bus P | 220 Ω → LED 1-up **long leg** |
| 33 | bus Q | 220 Ω → LED 1-down **long leg** |
| 34 | bus R | 220 Ω → LED 2-up **long leg** |
| 35 | bus U | 220 Ω → LED 2-down **long leg** |
| 36 | LED 1-up **short leg** | toggle 1 **up** outer pin |
| 37 | LED 1-down **short leg** | toggle 1 **down** outer pin |
| 38 | LED 2-up **short leg** | toggle 2 **up** outer pin |
| 39 | LED 2-down **short leg** | toggle 2 **down** outer pin |
| 40 | toggle 1 **middle** pin | GND rail |
| 41 | toggle 2 **middle** pin | GND rail |

**Which outer pin is "up":** the one the middle pin connects to when the lever
is up. On most toggles that is the pin on the side *away* from the lever.
Check with a meter on continuity. If a lamp is lit at the start (both up, wiper
on stud 1), swap that toggle's two outer wires.

## SuperMini (flip to pulse)

Header positions, USB at the top:

| # | SuperMini pin | Header position | To |
|---|---|---|---|
| 42 | **5V** | right row 1 | +5V rail |
| 43 | **GND** | right row 2 | GND rail |
| 44 | **GP3** | left row 5 | toggle 1 **up** outer pin (same pin as wire 36) |
| 45 | **GP4** | left row 6 | toggle 2 **up** outer pin (same pin as wire 38) |
| 46 | **GP5** | left row 7 | D1 mini **D5** (COIL IN) |

Unplug the +5V rail wire (42) while the SuperMini is on USB for flashing.

## Count

46 wires, 7 diodes, 4 LEDs, 4 × 220 Ω, 2 toggles, 1 buck.
