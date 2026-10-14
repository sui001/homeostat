# Wire list: Ashby unknown machine (2 switches, 2 LEDs) on the 5-stud uniselector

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

## The random wiring (studs to LEDs)

| # | From | To |
|---|---|---|
| 25 | STUD 2 (relay B NC) | LED 1 point |
| 26 | STUD 5 (relay D NO) | LED 1 point |
| 27 | STUD 4 (relay D NC) | LED 2 point |
| 28 | STUD 3 (relay C NC) | diode, **stripe end** to LED 1 point |
| 29 | STUD 3 (relay C NC) | diode, **stripe end** to LED 2 point |

STUD 1 (relay A NC) is left unconnected, so stud 1 is dark. An "LED point" is
just a junction: a breadboard strip or a terminal.

| Stud | LED 1 | LED 2 |
|---|---|---|
| 1 | off | off |
| 2 | ON | off |
| 3 | ON | ON |
| 4 | off | ON |
| 5 | ON | off |

## LEDs

| # | From | To |
|---|---|---|
| 30 | LED 1 point | 220 Ω → LED 1 **long leg** |
| 31 | LED 1 **short leg** | GND rail |
| 32 | LED 2 point | 220 Ω → LED 2 **long leg** |
| 33 | LED 2 **short leg** | GND rail |

## Switches (3-pin)

| # | From | To |
|---|---|---|
| 34 | switch 1 **middle** pin | GND rail |
| 35 | switch 1 **one outer** pin | SuperMini **GP3** |
| 36 | switch 2 **middle** pin | GND rail |
| 37 | switch 2 **one outer** pin | SuperMini **GP4** |

The other outer pin on each switch is unused. Either outer pin works.

## SuperMini (flip to pulse)

Header positions, USB at the top:

| # | SuperMini pin | Header position | To |
|---|---|---|---|
| 38 | **5V** | right row 1 | +5V rail |
| 39 | **GND** | right row 2 | GND rail |
| 40 | **GP3** | left row 5 | switch 1 outer pin (wire 35) |
| 41 | **GP4** | left row 6 | switch 2 outer pin (wire 37) |
| 42 | **GP5** | left row 7 | D1 mini **D5** (COIL IN) |

Unplug the +5V rail wire (38) while the SuperMini is on USB for flashing.

## Count

42 wires, 2 diodes, 2 LEDs, 2 × 220 Ω, 2 switches, 1 buck.
