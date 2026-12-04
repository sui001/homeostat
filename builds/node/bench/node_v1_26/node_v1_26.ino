/*
 * PROJECT: Homeostat pot node, bring-up
 * DEVICE:  ESP32-DevKitC-32E + Adafruit DRV8833 + Alps 16 mm motorised pot (100k)
 *
 * v1.26: the clock back at full speed (240 MHz, the build's default). v1.25's 80 MHz is gone: no point
 *  slowing the node's loop for a few tens of mA. Everything it doesn't use stays off: no WiFi or
 *  Bluetooth is ever started, and no pin is driven that the node doesn't need. The boot line still says
 *  the clock and the radio, so a node shows it. Ring lines unchanged: v1.24 to v1.26 share a ring.
 *
 * v1.25 (never flashed, folder removed; in git at 1c13857): less power for the same node. The CPU runs at 80 MHz, not 240: the model, the ring and the
 *  needle's loop are light work, and it saves roughly 20-35 mA a node (datasheet figures, not yet metered).
 *  80 is the floor: below it the APB clock drops and UART, LEDC and the ADC go wrong. The radio was
 *  already off and stays off: no WiFi or Bluetooth is ever started (the Arduino core frees Bluetooth's
 *  memory at boot when nothing uses it), and the ring is wired. Adding ESP-NOW later turns it on.
 *  The boot line now says the clock and the radio. The ring lines are unchanged: v1.24 and v1.25 nodes
 *  share a ring, so nodes can be reflashed one at a time.
 *
 * v1.24: two things a hand and an ear can find on the node itself.
 *  - The coil D knob: a plain 10k pot, the unit's self-feedback, as the sim page's D slider. Turned,
 *    it sets D here (-1..+1, a dead band at the middle for 0, in steps of 0.05) and says so on the
 *    ring, so a node simulating this unit uses the same D. Whatever moved last wins: 'd0 X' or the
 *    page's slider sets D until the knob is next turned. A run starts with the knob's D, not the
 *    preset's: the knob is a setting someone made, and it stays made. 'knob 1' (saved) turns it on;
 *    a node without one leaves it off, and its floating pin is never read.
 *  - The click: a small 5 V relay (contacts cut off; only its noise is used) pulses RELAY_MS on each
 *    step of this unit's uniselector, so the room hears the unit reorganise, as Ashby's stepping
 *    switches were heard. 'relay high' / 'relay low' (saved) turns it on, for a board that clicks on a
 *    high or a low IN; 'relay off' leaves the pin alone. 'click' tests it.
 *  The X line carries this unit's D as a sixth field: v1.23 nodes read the first five and ignore it,
 *  so a ring can mix the two. The {"ring"} JSON gains D as a twelfth field per unit.
 *
 * v1.23: a follower that falls behind the clock catches up. A follower was only ever kept from running
 * ahead of the clock keeper, never helped to make up time, so a node knocked back (2 Dec: BR, 20 s of
 * model time) stayed that far behind for good, and the other three acted on where its needle had been
 * 20 s before: a delay in the loop, and slow wide swings. Now a follower more than CATCH_UP_S behind
 * jumps to the keeper's time, as a node rejoining the run does, and says so. Units' times off the
 * ring are kept as doubles (a float at t 100000 is good to only 0.008 s, under one step).
 * A node whose wiper failed stopped its whole unit, and when it kept the clock (2 Dec: TL, reset with
 * its pot reading 0) the ring stopped with it, every follower waiting on a clock that no longer moved,
 * and the fault never cleared. Now a faulted node keeps its unit running (motor off), and a wiper
 * fault clears itself once the reading has been good for WIPER_BACK_MS: the needle follows again.
 * The version ends in the board it was built for: 1.23-dev on a DevKitC, 1.23-s3 on an S3 SuperMini,
 * so one source can run on both kinds of node and each says which it is.
 *
 * v1.22: the same sketch on an ESP32-S3 SuperMini, wired almost all from ONE side of the board, so a
 * node fits the smallest perf board. The SuperMini's power side reads 5V GND 3V3 13 12 11 10 9 8: power
 * and six pins, one short of the DevKitC's seven. SLP takes the seventh from the far corner of the other
 * side (GPIO7, straight across the board's end from GPIO8): one header pin there and nothing else.
 * Wire it, or leave it off and the breakout holds SLP high itself ('sleep' / 'wake' then do nothing).
 * FLT uses the S3's own pull-up (the 10k is optional). Built for the classic ESP32 it is v1.21's pins
 * and behaviour, so DevKitC and SuperMini nodes share one ring. The board is chosen at compile time
 * (flash.ps1 -Board supermini). On the S3's native USB the serial never waits for a laptop that isn't
 * reading, so a node on a USB charger runs as one on a laptop does.
 *
 * v1.21: 'kick': a disturbance. The ring, started with every needle near 0, settled at once and sat
 * there (a homeostat at rest has nothing to do), so the sim page has a Disturb button: '@a kick' and
 * every node throws its own unit to a random deflection, 20-48 deg either way, as the page's own run
 * starts. 'kick D' throws it to D. The needle follows at its usual rate; the unit is not held.
 *
 * v1.20: the homeostat without the laptop, and one cable for watching it. The first four-node ring ran
 * (1 Dec: no bad lines, clocks within 0.03 s), but only while a laptop started it. Now:
 *  - the ring starts itself on power-up ('auto', saved, on by default): six seconds after boot, a node
 *    that has heard no run and no lower unit starts one; the rest join it.
 *  - the clock keeper says the run again every 5 s (G, with its time and speed), so a node that was
 *    reset, or stepped 'out' and back 'in', joins the run already going, at its time.
 *  - 'out': this node leaves the run and stays out (to calibrate it); the others simulate its unit.
 *    'in': it rejoins. 'shift': the needle's position now reads 0 (lo and hi move with it).
 *  - every node says its needle on the ring 4 times a second (R), and any node prints the whole ring
 *    as JSON ({"ring":...}) 10 times a second: one node on USB shows the sim page all four.
 *  - '@U cmd' runs a command on unit U's node, round the ring (C); '@a cmd' on every node.
 *  - 'speed' is saved, and the clock keeper's speed is taken up by the rest.
 *  - a wiper reading 0 is a lost contact too (TL's 3V3 joint dropped to 0 and back, 1 Dec).
 *  - linking to the sim page takes a node off the ring.
 *
 * v1.19: two fixes from the first two-node ring (BR and BL). 'ringstop' stopped BR but not BL: the
 * run's number is an unsigned 32-bit random, and BL read it back with toInt(), which tops out at
 * 2^31, so it never matched; now strtoul. And BR's needle lurched: its pot loses contact for a moment
 * at a few places on the track (the same spots every swing, always towards the low-count end and
 * straight back, ~110 counts), and the jump filter let through anything under 120 counts in one
 * reading. A needle moves a tenth of a degree between readings flat out, a hand maybe one, so JUMP
 * is now 30 counts (~5 deg): a glitch is ignored unless it stays JUMP_KEEP readings.
 *
 * v1.18: ready for four. On BL's loopback, wired properly to 17 and 16 (the board's RX/TX pins are
 * UART0, the USB port: looping those silences the board), the ring ran 30 s with the motor driving:
 * no bad lines, none dropped, needle within 0.64 deg of its unit. The "noise" of v1.15-v1.17 was a
 * bare RX pin picking up its own TX next door. So: RX is pulled up, and a node with nothing on its
 * IN hears silence, not an echo; any of a node's own lines coming back (not only its pings) shows
 * the ring whole; 'recovered' no longer counts the '~~' lead, only real junk before a good line.
 *
 * v1.17: a byte to spare. With the motor driven, v1.16 still lost most lines, and the hex showed why:
 * the driver's 20 kHz switching puts spikes on the ring line all the time, and one in the quiet before
 * a line is taken for a start bit, so the line's FIRST byte is read a bit out of step (P 0x50 as
 * A8, A9, AC, 90), the rest fine once the second stop bit brings the receiver back. The first byte is
 * the line's type letter, so the line was lost. Each line now starts with RING_LEAD ('~~'), which the
 * spike eats instead; ringFrame already looks past junk for the type letter. The real cure is on
 * the board (a small capacitor from RX to ground, and one across the motor): see the README.
 *
 * v1.16: lines that survive the motor. The bad lines were whole lines read out of step: a spike from
 * the motor just as a line began was taken for a start bit, and with the bytes back to back the
 * receiver never caught up, so the line came out shifted (P 3 0 43 as A8 9A 02 82 02 A2 92 52), its
 * newline lost and the next line run on behind it; one even parsed as a line from TL. Now: two stop
 * bits, so a receiver knocked out of step falls back in within a byte or two; a checksum on every
 * line ('*' and two hex digits, the XOR of the bytes before it, as NMEA), so a garbled line is
 * dropped, never acted on; and a good line run on behind a garbled one is found by its own
 * checksum and kept ('recovered' in 'ring?'). Every node on the ring needs this version.
 *
 * v1.15: what the bad lines were. On BL's loopback jumper the ring lost lines whenever the motor
 * moved (the ring read open for a moment, the bad count rose), and none with the motor still: noise
 * from the motor on the ring line. 'ring?' now shows the last few bad lines as hex, so flipped bits
 * and missing bytes can be told apart before choosing a fix.
 *
 * v1.14: one clock for the ring. v1.13 stamped what it heard with millis() but judged ages
 * against the loop's 'now', taken a moment earlier, so a line heard this pass was "minus one
 * millisecond" old: unsigned, a few billion. On a loopback jumper the ring read open and whole by
 * turns; running, every other node would have looked unheard. Everything now uses the loop's 'now'.
 *
 * v1.13: the wired ring. The nodes talk to each other on UART2 (TX GPIO17 through 220 R to the
 * next node's RX GPIO16, round all four, one shared ground), so the homeostat runs with no laptop.
 * Every line a node hears from another node it passes on, one hop further; its own line coming
 * back means the ring is whole (and a jumper from 17 to 16 on one node is the first test). Always,
 * running or not: a ping every PING_MS and the firmware version every 5 s, so 'ring?' shows who is
 * on the ring and what each runs. 'ring' starts a run here and sends it round ('G'), so every node
 * starts the same preset, seed and timer; 'ringstop' stops them all ('S'). While running, each
 * node sends its unit every RING_MS ('X': model time, x, uniselector, hand). The lowest unit heard
 * keeps the clock and the others step only as far as its time, as on the sim page; a unit not
 * heard for RING_STALE_MS is simulated here from where it was last heard, so a broken ring slows
 * nothing and a node that comes back takes its unit back.
 *
 * v1.12: a feed-forward that fits the motor. FF0 550 dated from v1.9, when the feed-forward was
 * spiky and mostly off; steady (v1.10 on) it drove the needle at ~15 deg/s while TL usually wants
 * 3-6, so the needle ran ahead, the push eased off, it stalled, and went again: jerky, worst around
 * zero where TL passes most. Measured speed against duty on both nodes (node 1 starts at ~30 %,
 * node 2 at ~20 %; ~2 % duty per deg/s above that), so FF0 and KV now default to node 1's fit and
 * are kept in flash per node like the calibration ('ff0 N' / 'kv X' save as they set). With the
 * lighter push a stiff stretch could stall the needle short of a slow setpoint (node 2 at +38),
 * which the hand check then took for a hand; so behind by LAG_FLOOR, the duty floor applies.
 *
 * v1.11: any unit. A node now knows which unit it is (TL, TR, BR or BL: 'id N', kept in flash)
 * and keeps its own pot calibration in flash ('lo' / 'zero' / 'hi' / 'r' / 'min' save as they set), so
 * the same sketch goes on every node. Linked to the sim page, one node keeps the clock (the
 * master) and the others step only up to the time the page passes on from it, so two or more
 * nodes run one homeostat in lockstep. 'N' now carries all four needles: N t x0 x1 x2 x3.
 *
 * v1.10: smoother needle. v1.9 took the setpoint's speed from whole counts over one 2-3 ms loop,
 * so it read 0 most loops and ~400 counts/s the next: the feed-forward banged between nothing and
 * full duty, which was the jerk. Now the setpoint is a float in counts, its speed is low-passed
 * (SP_TAU), the feed-forward switches on and off with hysteresis, and TL is interpolated between
 * the model's 10 ms steps (each one is 40 ms of real time at x0.25) instead of jumping per step.
 * A steady feed-forward ran the needle a few degrees ahead of TL, and the hand check took that
 * for a hand (error growing while driving) and froze TL: run, pause, run. So the feed-forward
 * eases off when the needle is ahead, and only a push towards the target counts for the hand.
 *
 * v1.9: linked to the sim page. 'link' starts TL here with TR/BR/BL run by the page (through
 * the layout editor's /api/node): the page sends its three needles ('N t x1 x2 x3', ~20 Hz) and
 * this node keeps the clock, integrating TL against them and sending back a JSON line every
 * 50 ms (TL, its uniselector, the hand, the physical needle, model time). The page steps its
 * units to this node's time, so the whole homeostat runs at this node's SPEED. If the page goes
 * quiet for LINK_STALE_MS the model pauses here (no running on with stale neighbours).
 *
 * v1.8: the unit runs here. 'run' starts Prof. Thomas Fischer's four-unit model (unit.h, line for line from the
 * browser sim) with this node as TL: the needle follows TL, TR/BR/BL are simulated until real
 * nodes join. A hand on the knob holds TL where the hand puts it, as dragging TL's dial does in
 * the sim; let go and TL carries on from there, and the other three feel it. The model runs at
 * SPEED x real time (the motor manages ~28 deg/s), and the needle's setpoint is rate-limited
 * with a feed-forward push so it keeps up. Uniselector steps are printed as they happen.
 *
 * v1.7: the hand. In 'follow' the motor holds the needle where it is told, with no time limit.
 * Take the knob and push against it: the motor goes slack and the hand has the needle. Leave
 * the knob still for STILL_MS and the motor takes it back, holding it where the hand left it.
 * The hand outranks the machine: it proposes, a person can overrule. Judged by displacement
 * (no touch track), as on the TL fader: off by more than HAND_ERR and not winning back
 * HAND_GAIN within HAND_MS while driving.
 * Also: a wiper jump filter (a reading the knob couldn't have made is ignored unless it stays)
 * and a fault when the wiper reads where this wiring can't go (a lost wiper reads ~4095).
 *
 * Motor is OFF at boot and only moves when told.
 *
 * CONFIGURATION:
 *   POS_LOW / POS_ZERO / POS_HIGH   counts at the -50 / 0 / +50 deg marks ('lo' / 'zero' / 'hi')
 *   motorReversed        flip with 'r' if + jog makes the counts go DOWN
 *
 * WIRING, ESP32-DevKitC-32E (see builds/node/img/node_wiring.svg):
 *   pot track ends -> 3V3 / GND (own GND pin), wiper -> GPIO34 + 100 nF to pot GND
 *   DRV8833 AIN1 -> GPIO25, AIN2 -> GPIO26, SLP -> GPIO27, FLT -> GPIO35 (+10k to 3V3)
 *   DRV8833 AOUT1/AOUT2 -> pot motor, VM/GND -> motor supply, GND common with ESP32
 *   ring: GPIO17 (TX2) -> 220 R -> next node's GPIO16 (RX2); GPIO16 <- previous node's TX; GND shared by all
 *
 * WIRING, ESP32-S3 SuperMini (v1.22): all on the power side, USB end first:
 *   5V   <- 5 V supply in (not while USB is plugged in as well)
 *   GND  -- supply -, DRV8833 GND, ring GND, and the pot's own GND wire (its own wire to this pin)
 *   3V3  -> pot pin 2
 *   13   <- ring IN  (previous node's TX)
 *   12   -> 220 R -> ring OUT (next node's IN)
 *   11   <- DRV8833 FLT (internal pull-up; 10k to 3V3 optional)
 *   10   <- pot wiper (ADC1_CH9) + 100 nF to pot GND
 *   9    -> DRV8833 AIN1
 *   8    -> DRV8833 AIN2
 *   and on the other side, its far corner:
 *   7    -> DRV8833 SLP (optional: unwired, the breakout holds it high)
 *   6    <- coil D knob wiper (ADC1_CH5) + 100 nF to GND; knob ends on 3V3 / GND (v1.24)
 *   5    -> relay board IN; relay VCC on 5 V, GND to GND (v1.24)
 *   (see builds/node/img/node_supermini_d_relay.svg)
 *
 * v1.24 on a DevKitC: coil D knob wiper -> GPIO32 (ADC1_CH4), relay IN -> GPIO33.
 *
 * SERIAL (115200):
 *   V            version
 *   ?            one status line now
 *   q            stream on/off (every 100 ms: raw, mV, deg, flt, motor)
 *   + / -        jog 150 ms at jog duty, prints counts before/after
 *   j N          jog duty 0-100 % (default 35)
 *   u N          speed test: run N % for 1 s towards the middle, print deg/s
 *   id N         this node is unit N (0 TL, 1 TR, 2 BR, 3 BL), saved      cal  show the saved calibration
 *   link P S G T M  start this unit linked to the sim page: preset P, seed S, signed G (0/1), timer T s,
 *                M 1 = keep the clock, 0 = follow the time in N
 *   ring [P S G T]  start a run on the ring from here: preset P, seed S, signed G, timer T s (all
 *                optional); every node on the ring starts it too.   ringstop  stop it on every node
 *   ring?        the ring: whole or open, who is on it and what each runs
 *   N t x0 x1 x2 x3  all four needles at the clock's time t (keeps the link alive; own one ignored)
 *   d0 X         this unit's coil D (self-feedback), as the page's slider (until the knob is next turned)
 *   knob 1 / 0   the coil D knob on / off (saved)    knob r  reverse its direction (saved)
 *   knob?        the knob's raw reading and the D it gives
 *   relay high / relay low / relay off   the click relay: on, clicking on a high or low IN; or off (saved)
 *   relayms N    click length, ms (default 40, saved)    click   one click now
 *   run [P]      start the unit (preset P 0-5, default 0) from where the knob is; 'stop' to stop
 *   speed X      model time per real second (default 0.25)     period X   uniselector timer, s
 *   seed N       seed for the next 'run' (0 = the preset's)    rate X     setpoint deg/s limit
 *   ff0 N / kv X feed-forward: duty to get moving, duty per count/s of setpoint speed. Saved
 *   tau X        low-pass on the setpoint's speed, s (default 0.08)
 *   lag N        counts behind at which the duty floor applies while moving (default 14)
 *   ahead N      counts ahead of the setpoint at which the feed-forward is gone (default 12)
 *   check        run preset 0 headless 100 frames: compare with homeostatHeadless(0, 100) in the sim
 *   f D          follow: hold D degrees (-50..50) with no time limit; the hand can take over
 *   f            follow from where the needle is now
 *   he N / hg N / hm N / still N   hand: error counts, win-back counts, window ms, release ms
 *   h D          hold at D degrees (-50..50) for 8 s, then coast (no hand detection)
 *   s            stop (coast)      b  brake
 *   r            reverse motor direction
 *   kp X / min N / max N   hold tuning: duty per count of error, duty floor, duty cap (0-1023)
 *   db N         hold deadband in counts (~5.5 counts a degree)
 *   lo / zero / hi  take the current reading as -50 / 0 / +50 deg (lo N etc: set the count). Saved
 *   sleep / wake DRV8833 SLP low / high
 */

#define VERSION_NUM "1.26"            // + the board letter, below
#include "unit.h"
#include <Preferences.h>         // the node's unit and calibration, kept in flash (v1.11)
#if __has_include("version.h")
#include "version.h"            // written by builds/node/flash.ps1 from git
#endif
#ifndef FW_VERSION
#define FW_VERSION "unversioned build"
#endif

// ---- pins (v1.22: two boards, one sketch) ----
#if CONFIG_IDF_TARGET_ESP32S3
// ESP32-S3 SuperMini: everything on the power side's header (5V GND 3V3 13 12 11 10 9 8)
#define BOARD "ESP32-S3 SuperMini"
#define VERSION VERSION_NUM "-s3"
const int PIN_WIPER = 10;   // ADC1_CH9: keeps working when the radio is on
const int PIN_AIN1  = 9;
const int PIN_AIN2  = 8;
const int PIN_SLP   = 7;    // the one pin from the other side (its far corner); -1 if not wired
const bool FLT_PULLUP = true;   // the S3's own pull-up on FLT
const int PIN_FLT   = 11;   // internal pull-up; low = DRV8833 fault
const int PIN_DKNOB = 6;    // v1.24: coil D knob wiper, ADC1_CH5 (other side, next to SLP)
const int PIN_RELAY = 5;    // v1.24: click relay IN (other side, next to the knob)
#else
#define BOARD "ESP32-DevKitC"
#define VERSION VERSION_NUM "-dev"
const int PIN_WIPER = 34;   // ADC1_CH6, input only: keeps working when the radio is on
const int PIN_AIN1  = 25;
const int PIN_AIN2  = 26;
const int PIN_SLP   = 27;
const int PIN_FLT   = 35;   // input only, external 10k pull-up; low = DRV8833 fault
const bool FLT_PULLUP = false;  // GPIO35 has none: the 10k does it
const int PIN_DKNOB = 32;   // v1.24: coil D knob wiper, ADC1_CH4
const int PIN_RELAY = 33;   // v1.24: click relay IN
#endif

// ---- v1.24: the coil D knob ----
// A 10k pot, ends on 3V3 / GND. At 11 dB the ADC tops out near 3.1 V, so the last few degrees of
// the track read 4095: a little dead travel at that end, which the KNOB_END margin matches at the other.
bool  knobOn = false;              // 'knob 1' (saved): a node with no knob never reads its floating pin
bool  knobReversed = false;        // 'knob r' (saved): turn it the other way for + D
const float D_RANGE  = 1.0f;       // the knob spans -D_RANGE..+D_RANGE (the presets use -0.9..+0.4)
const float D_STEP   = 0.05f;      // D moves in these steps, so the knob's noise never reaches the model
const float D_CENTRE = 0.06f;      // this much either side of the middle reads exactly 0
const int   KNOB_END = 80;         // counts at each end that read as the end
const uint32_t KNOB_MS = 20;       // read this often
float knobF = -1;                  // the knob's reading, low-passed (counts)
float knobD = 0;                   // the D the knob last gave (quantised)
uint32_t lastKnob = 0;

// ---- v1.24: the click relay ----
// The contacts are cut off: the relay is only a noise. Each step of this unit's uniselector, one pulse.
enum RelayMode { RELAY_OFF, RELAY_HIGH, RELAY_LOW };
RelayMode relayMode = RELAY_OFF;   // 'relay high' / 'relay low' / 'relay off' (saved)
const char *relayName[] = {"off", "high", "low"};
uint32_t RELAY_MS = 40;            // long enough for the armature to pull in and be heard
uint32_t relayOffAt = 0;           // 0 = not clicking

// ---- motor ----
const uint32_t PWM_FREQ = 20000;   // above hearing
const uint8_t  PWM_BITS = 10;      // duty 0-1023
const int      FULL     = (1 << PWM_BITS) - 1;
int  jogPercent = 35;
bool motorReversed = true;          // v1.3: measured on the bench, + duty = counts up (towards CCW)
const uint32_t JOG_MS  = 150;
const uint32_t HOLD_MS = 8000;     // RK168 is slow by design: ~12 s per 300 deg
float KP = 4.0f;                   // duty per count of error while holding (v1.5: 1.5 was slow on the
                                   // real scale, ~5.5 counts a degree: most moves sat at MIN_DUTY)
int   MIN_DUTY = 500, MAX_DUTY = 1023; // 4.5 V motor on its own 5 V: full duty is in spec
int DEADBAND = 6;                  // counts: ~1 deg on the real scale (v1.6; 15 stopped ~2.7 deg short)

// ---- the needle's window: 100 deg of the pot's ~300 ----
// v1.2: 3V3 on pot pin 2 (behind ~88k), GND on pin 3: wiper runs 0..~1.67 V, raw 0..~1925 over 300 deg.
// CCW = high counts. -50 deg is the CCW side. ~7 counts a degree; set from a hand sweep, refine with marks.
// v1.4: read off the marks on the faceplate, knob resting, 2 s each (+-2 counts).
// The halves differ (260 vs 290 counts), so two straight lines meet at 0: every mark exact.
#if CONFIG_IDF_TARGET_ESP32S3     // v1.22: the S3's ADC reads the same volts as ~13% more counts
int POS_LOW  = 2010;               // rough, from node 1 scaled: calibrate with lo / zero / hi
int POS_ZERO = 1715;
int POS_HIGH = 1390;
#else
int POS_LOW  = 1779;               // -50 deg mark (CCW side)
int POS_ZERO = 1519;               //   0 deg mark
int POS_HIGH = 1229;               // +50 deg mark (CW side)
#endif
const int WINDOW_SLACK = 150;      // counts beyond the window the motor may still push outward

// ---- the hand (v1.7) ----
// ~5.5 counts a degree. The motor is slow (~28 deg/s flat out, a few deg/s near the duty floor),
// so the test is "not winning back", not "losing".
int HAND_ERR  = 22;                // counts (~4 deg) off target before a hand is suspected
int HAND_GAIN = 3;                 // counts the motor must win back per window to clear suspicion
uint32_t HAND_MS  = 250;           // the window
uint32_t STILL_MS = 700;           // knob still this long under a hand = let go
const int STILL_BAND = 6;          // counts (~1 deg): "still", above the +-2 count noise

// ---- the wiper's honesty ----
#if CONFIG_IDF_TARGET_ESP32S3
const int WIPER_MAX = 2600;        // S3: the track tops out ~2180 (1.65 V); above = wiper lost
#else
const int WIPER_MAX = 2300;        // this wiring tops out ~1925 (1.65 V); above = wiper lost
#endif
const int WIPER_MIN = 8;           // a flat 0 is the pot's 3V3 lost, not the far end of the track (v1.20)
const int JUMP      = 30;          // counts (~5 deg) in one reading: not a knob, a contact (v1.19: was 120)
const int JUMP_KEEP = 8;           // ...unless it stays this many readings, then believe it
const uint32_t LOST_MS = 300;      // wiper out of range this long while driving = fault

enum MotorMode { COAST, BRAKE, JOG, HOLD, FOLLOW, HELD, FAULT };
MotorMode mode = COAST;
const char *modeName[] = {"coast", "brake", "jog", "hold", "follow", "held", "fault"};

bool stream = true;
int holdTarget = 0;
uint32_t modeUntil = 0, lastReport = 0;
int lastDuty = 0;
String line;

int pos = -1;                      // the needle, as believed (filtered)
int jumpRun = 0, jumpRef = 0;      // a run of readings far from pos, and where it is
uint32_t lostSince = 0;
bool wiperFault = false; uint32_t goodSince = 0;   // v1.23: a wiper fault clears itself
const uint32_t WIPER_BACK_MS = 2000;   // the wiper reading good this long ends its fault
uint32_t winStart = 0; int winErr = 0;                           // hand window
uint32_t driveSince = 0;           // when the push started: a motor starting from rest is slow,
                                   // so the first HAND_MS of any push is never judged
uint32_t stillSince = 0; int stillRef = 0;                       // held: is the knob still?

// ---- who this node is (v1.11) ----
Preferences prefs;
int ME = 0;                        // unit index: 0 TL, 1 TR, 2 BR, 3 BL ('id N')
bool clockMaster = true;           // linked: this node keeps the clock; else it follows N's t
double clockLimit = 0;             // a follower steps no further than this

extern int FF0; extern float KV;  // declared with the unit below
void saveCal() {
  prefs.putInt("lo", POS_LOW); prefs.putInt("zero", POS_ZERO); prefs.putInt("hi", POS_HIGH);
  prefs.putBool("rev", motorReversed); prefs.putInt("min", MIN_DUTY);
  prefs.putInt("ff0", FF0); prefs.putFloat("kv", KV);
}

// ---- the unit (v1.8) ----
unit::Model model;
bool  unitOn = false;
int   presetIdx = 0;
uint32_t seedOverride = 0;
bool  signedSel = true;            // "uniselector can reverse polarity", ticked by default in the sim
float SPEED   = 0.25f;             // model seconds per real second (the sim's slowest setting)
float SP_RATE = 15.0f;             // deg/s: the needle's setpoint chases TL no faster than this
int   FF0 = 280;                   // feed-forward: duty to get the motor moving (v1.12: measured, node 1; node 2 190)
float KV  = 2.8f;                  // ...plus this much per count/s of setpoint speed (node 1 ~15 duty per deg/s; node 2 4.1)
double spDeg = 0;                  // the needle's setpoint, deg (rate-limited TL)
float spVel = 0;                   // its speed, counts/s, low-passed (for the feed-forward)
float SP_TAU = 0.08f;              // s: the low-pass on that speed ('tau X')
bool  ffOn = false;                // feed-forward engaged (hysteresis: on above FF_ON, off below FF_OFF)
const float FF_ON = 4.0f, FF_OFF = 2.0f;   // counts/s
int LAG_FLOOR = 14;                // counts (~2.5 deg) behind: the duty floor applies even while moving ('lag N')
int AHEAD = 12;                    // counts (~2 deg) ahead of the setpoint: the feed-forward is gone ('ahead N')
double modelAcc = 0;               // model time owed, s
uint32_t lastUnitMs = 0;

// ---- the link to the sim page (v1.9) ----
bool linkOn = false;               // TR/BR/BL come from the page
uint32_t lastN = 0;                // when the page last sent its needles
const uint32_t LINK_STALE_MS = 1000;
uint32_t lastJson = 0;
int lastStepMask = 0;              // TL's last uniselector step, reported once in the JSON

// ---- the wired ring (v1.13) ----
#if CONFIG_IDF_TARGET_ESP32S3
const int PIN_RING_RX = 13, PIN_RING_TX = 12;   // UART2 on the S3, on the power side's header (v1.22)
#else
const int PIN_RING_RX = 16, PIN_RING_TX = 17;   // UART2: in from the previous node, out to the next
#endif
const uint32_t RING_BAUD = 115200;
const uint32_t RING_MS = 40;       // own unit this often while running: 4 nodes x ~32 bytes x 25/s, under half the line
const uint32_t PING_MS = 500;      // own ping, always: the ring test, running or not
const uint32_t RING_STALE_MS = 600;   // a unit not heard this long is simulated here
const uint32_t WHOLE_MS = 1500;    // own ping not back this long: the ring is open
const char *RING_LEAD = "~~";      // sent before every line: a spike before a line spoils these, not the line (v1.17)
const int RING_MAX_HOPS = 4;       // a line passed on this many times is dropped (a loop with no owner)
bool ringOn = false;               // the unit runs with the other nodes over the ring
uint32_t ringEpoch = 0;            // which run: a 'G' for the run already going is ignored
uint32_t heardX[4] = {0, 0, 0, 0};   // when each unit's X was last heard
uint32_t heardAny[4] = {0, 0, 0, 0}; // when each node was last heard at all
double ringT[4] = {0, 0, 0, 0};    // each unit's model time, as last heard (v1.23: double)
const double CATCH_UP_S = 1.0;     // a follower this far behind the clock (model s) jumps to it (v1.23)
String ringVersion[4];
uint32_t ringSeq = 0, lastRingX = 0, lastPing = 0, lastVer = 0;
uint32_t pingSeq = 0, pingSentMs = 0, pingBackMs = 0, pingRtt = 0;
uint32_t ringBad = 0, ringDropped = 0, ringPassed = 0, ringRecovered = 0;
bool ringWhole = false;
String badLines[4]; int badNext = 0;   // the last few lines that would not parse, for 'ring?' (v1.15)
String ringLine;

// ---- v1.20: a ring that starts itself, nodes that step out, one cable to watch it ----
bool ringOut = false;              // 'out': stays out of the run (to calibrate) until 'in'
bool autoRing = true;              // 'auto 0/1' (saved): start or join the ring on power-up
uint32_t autoAt = 0;               // when to decide whether to start one
const uint32_t AUTO_MS = 6000;     // after boot: longer than GRE_MS, so a run going is heard first
const uint32_t GRE_MS = 5000;      // the clock keeper says the run again this often
const uint32_t R_MS = 250;         // each node says its needle this often
uint32_t lastG = 0, lastR = 0, lastRingJson = 0;
struct Peer { int raw = -1; float needle = 0; int mode = 0; bool out = false, on = false; float x = 0; int q = 0; bool held = false;
              float d = 0; bool hasD = false; };   // v1.24: its coil D, if it says
Peer peer[4];                      // the other nodes, as heard on the ring
void handleCommand(String c);

// ---- reading the needle ----
int readRaw() {                    // 16 samples averaged: the 100k track is a soft source
  long sum = 0;
  for (int i = 0; i < 16; i++) sum += analogRead(PIN_WIPER);
  return sum / 16;
}

// one reading through the filter. Returns false while the wiper reads where it can't be.
bool readNeedle() {
  int raw = readRaw();
  if (raw > WIPER_MAX || raw < WIPER_MIN) { if (!lostSince) lostSince = millis(); return false; }
  lostSince = 0;
  if (pos < 0) { pos = raw; return true; }
  if (abs(raw - pos) <= JUMP) { pos = raw; jumpRun = 0; return true; }
  // a jump: believe it only if it stays put
  if (jumpRun > 0 && abs(raw - jumpRef) <= JUMP) jumpRun++;
  else { jumpRun = 1; jumpRef = raw; }
  if (jumpRun >= JUMP_KEEP) {
    Serial.printf("needle re-anchored %d -> %d (a real move, or a contact that stayed)\n", pos, raw);
    pos = raw; jumpRun = 0;
  }
  return true;
}

float rawToDeg(int raw) {          // two lines, -50..0 and 0..+50, meeting at the 0 mark
  bool lowSide = (POS_LOW > POS_ZERO) ? raw >= POS_ZERO : raw <= POS_ZERO;
  if (lowSide) return -50.0f * (raw - POS_ZERO) / float(POS_LOW - POS_ZERO);
  return 50.0f * (raw - POS_ZERO) / float(POS_HIGH - POS_ZERO);
}

float degToRawF(float d) {         // the same, unrounded: counts as a float
  if (d <= 0) return POS_ZERO + -d / 50.0f * (POS_LOW - POS_ZERO);
  return POS_ZERO + d / 50.0f * (POS_HIGH - POS_ZERO);
}
int degToRaw(float d) { return int(lroundf(degToRawF(d))); }

// ---- v1.24: the coil D knob ----
int readKnobRaw() { long s = 0; for (int i = 0; i < 8; i++) s += analogRead(PIN_DKNOB); return s / 8; }

// counts -> D, unquantised: the ends' margins read as the ends, the middle's dead band as 0
float knobToD(float raw) {
  float f = constrain((raw - KNOB_END) / float(4095 - 2 * KNOB_END), 0.0f, 1.0f);
  if (knobReversed) f = 1.0f - f;
  float u = f * 2.0f - 1.0f;                                   // -1..+1
  if (fabsf(u) < D_CENTRE) return 0;
  u = (u > 0 ? 1 : -1) * (fabsf(u) - D_CENTRE) / (1.0f - D_CENTRE);
  return u * D_RANGE;
}

float quantiseD(float d) { return roundf(d / D_STEP) * D_STEP + 0.0f; }   // + 0: no "-0.00"

// The knob is a setting, not a signal: D changes only when the knob has really been turned (more
// than most of a step from the D it last gave), and only then does it take D from 'd0' or the page.
void serviceKnob(uint32_t now, bool force) {
  if (!knobOn || (!force && now - lastKnob < KNOB_MS)) return;
  lastKnob = now;
  int raw = readKnobRaw();
  knobF = knobF < 0 ? raw : knobF + (raw - knobF) * 0.3f;
  float d = knobToD(knobF);
  if (!force && fabsf(d - knobD) < D_STEP * 0.75f) return;
  knobD = quantiseD(d);
  model.D[ME] = knobD;
  Serial.printf("coil D knob: %s D %+.2f\n", unit::NAMES[ME], knobD);
}

// ---- v1.24: the click relay ----
void relayWrite(bool on) {
  if (relayMode == RELAY_OFF) return;
  digitalWrite(PIN_RELAY, on == (relayMode == RELAY_HIGH) ? HIGH : LOW);
}

void setRelayMode(RelayMode m) {
  if (relayMode != RELAY_OFF) relayWrite(false);
  relayMode = m; relayOffAt = 0;
  if (m == RELAY_OFF) { pinMode(PIN_RELAY, INPUT); return; }   // not ours to drive: leave the pin alone
  pinMode(PIN_RELAY, OUTPUT);
  relayWrite(false);
}

void click(uint32_t now) {         // one pulse: the armature pulls in, and drops out RELAY_MS later
  if (relayMode == RELAY_OFF) return;
  relayWrite(true);
  relayOffAt = (now + RELAY_MS) | 1;
}

void serviceRelay(uint32_t now) {
  if (relayOffAt && (int32_t)(now - relayOffAt) >= 0) { relayWrite(false); relayOffAt = 0; }
}

// ---- driving it ----
// signed duty: + = forward. Slow decay (one input held high, the other PWM'd inverted):
// gentler at low speed than fast decay, which suits a small geared pot motor.
void drive(int duty) {
  duty = constrain(duty, -FULL, FULL);
  if (motorReversed) duty = -duty;
  lastDuty = duty;
  if (duty > 0) {
    ledcWrite(PIN_AIN1, FULL);
    ledcWrite(PIN_AIN2, FULL - duty);
  } else if (duty < 0) {
    ledcWrite(PIN_AIN1, FULL + duty);
    ledcWrite(PIN_AIN2, FULL);
  } else {
    ledcWrite(PIN_AIN1, 0);
    ledcWrite(PIN_AIN2, 0);
  }
}

void coast() { drive(0); mode = COAST; }
void brake() { ledcWrite(PIN_AIN1, FULL); ledcWrite(PIN_AIN2, FULL); lastDuty = 0; mode = BRAKE; }

// would this duty push the needle further out of its window?
bool pushingOut(int raw, int duty) {
  int lo = min(POS_LOW, POS_HIGH) - WINDOW_SLACK;
  int hi = max(POS_LOW, POS_HIGH) + WINDOW_SLACK;
  // duty > 0 is assumed to raise counts (that is what 'r' is for)
  return (raw > hi && duty > 0) || (raw < lo && duty < 0);
}

void report(const char *tag) {
  int raw = readRaw();
  bool tracking = (mode == HOLD || mode == FOLLOW);
  Serial.printf("%s raw %4d  mV %4d  deg %6.1f  tgt %6.1f  flt %s  motor %s %d\n", tag, raw,
                analogReadMilliVolts(PIN_WIPER), rawToDeg(pos >= 0 ? pos : raw),
                tracking ? rawToDeg(holdTarget) : NAN,
                digitalRead(PIN_FLT) ? "ok" : "LOW", modeName[mode], lastDuty);
}

// the motor's push towards a target: P with a floor, kept inside the window
int pushTowards(int target, int raw) {
  int err = target - raw;
  // feed-forward while the setpoint is moving (the unit running): push at the speed it is going
  int ff = 0;
  if (!unitOn) ffOn = false;
  else if (fabsf(spVel) > FF_ON) ffOn = true;
  else if (fabsf(spVel) < FF_OFF) ffOn = false;
  if (ffOn) {
    ff = (spVel > 0 ? 1 : -1) * int(FF0 + KV * fabsf(spVel));
    // ahead of the setpoint (err against the way it is going): ease off, and by AHEAD counts
    // ahead stop pushing on, so the needle waits for TL instead of running away from it
    if ((err > 0) != (spVel > 0)) ff = int(ff * max(0.0f, 1.0f - abs(err) / float(AHEAD)));
  }
  if (!ffOn && abs(err) < DEADBAND) return 0;
  int duty = constrain(ff + int(KP * err), -MAX_DUTY, MAX_DUTY);
  if (!ffOn && abs(duty) < MIN_DUTY) duty = duty > 0 ? MIN_DUTY : -MIN_DUTY;
  // behind by LAG_FLOOR while the setpoint creeps: the light feed-forward can stall on a stiff
  // stretch of the track, so push towards the target at least MIN_DUTY (v1.12)
  if (ffOn && abs(err) >= LAG_FLOOR && (duty > 0) == (err > 0) && abs(duty) < MIN_DUTY) duty = err > 0 ? MIN_DUTY : -MIN_DUTY;
  if (pushingOut(raw, duty)) return 0;
  return duty;
}

// ---- the unit ----
void printStep(int mask) {
  if (mask <= 0) return;
  String who;
  for (int i = 0; i < unit::N; i++) if (mask & (1 << i)) { if (who.length()) who += ", "; who += unit::NAMES[i]; }
  Serial.printf("t=%6.1f  pulse  stepped %s  -> pos %d/%d/%d/%d%s\n", model.t, who.c_str(),
                model.q[0] + 1, model.q[1] + 1, model.q[2] + 1, model.q[3] + 1,
                (mask & (1 << ME)) ? "   <- this unit reorganised" : "");
}

void startUnit(int p) {
  presetIdx = constrain(p, 0, unit::NPRESETS - 1);
  const unit::Preset &pr = unit::PRESETS[presetIdx];
  model.start(pr, seedOverride ? seedOverride : pr.seed, signedSel);
  model.x[ME] = constrain(rawToDeg(pos), -unit::STOP, unit::STOP);   // this unit starts where the knob is
  if (knobOn) model.D[ME] = knobD;  // v1.24: the coil D knob's setting, not the preset's
  spDeg = model.x[ME]; spVel = 0; modelAcc = 0; lastUnitMs = millis();
  unitOn = true;
  startFollow(degToRaw(spDeg));
  Serial.printf("unit running: preset %d (%s), seed %lu, D %.2f/%.2f/%.2f/%.2f%s, timer %.1f s, x%.2f real time. %s from the knob at %.1f\n",
                presetIdx, pr.name, (unsigned long)(seedOverride ? seedOverride : pr.seed),
                model.D[0], model.D[1], model.D[2], model.D[3], knobOn ? " (this unit's from its knob)" : "",
                model.period, SPEED, unit::NAMES[ME], model.x[ME]);
}

void stopUnit() { unitOn = false; linkOn = false; ringOn = false; model.held[ME] = false; spVel = 0; ffOn = false; }

// link P S G T M: this unit here, the rest on the page (or on other nodes, through the page).
// Same preset, seed, polarity and timer as the page. M 1: this node keeps the clock.
void startLink(String args) {
  int p = 0; unsigned long s = 0; int g = 1; float per = 0; int m = 1;
  sscanf(args.c_str(), "%d %lu %d %f %d", &p, &s, &g, &per, &m);
  clockMaster = m != 0; clockLimit = 0;
  seedOverride = s; signedSel = g != 0;
  bool quiet = stream; stream = false;
  startUnit(p);
  if (per > 0) { model.period = per; model.nextPulse = per; }
  for (int i = 0; i < unit::N; i++) model.remote[i] = i != ME;
  linkOn = true; ringOn = false; lastN = millis();   // v1.20: the page has it, not the ring
  Serial.printf("linked: %s here, the rest through the page. x%.2f real time, %s\n", unit::NAMES[ME], SPEED,
                clockMaster ? "keeping the clock" : "following the clock");
  (void)quiet;
}

// N t x0 x1 x2 x3: all four needles at the clock's time t. This node's own is ignored. A follower
// steps up to t; the master keeps the clock, so t is only for the record there.
void takeNeighbours(String args) {
  float t, x[4];
  if (sscanf(args.c_str(), "%f %f %f %f %f", &t, &x[0], &x[1], &x[2], &x[3]) == 5 && linkOn) {
    for (int i = 0; i < unit::N; i++) if (i != ME) model.x[i] = x[i];
    if (t > clockLimit) clockLimit = t;
    lastN = millis();
  }
}

// ---- the ring (v1.13) ----
void noteBad(const String &l) {     // keep it as text and hex: a flipped bit shows, a lost byte shows
  ringBad++;
  String h = "\"";
  for (unsigned i = 0; i < l.length() && i < 48; i++) { char c = l[i]; h += (c >= 32 && c < 127) ? c : '.'; }
  h += "\"  ";
  for (unsigned i = 0; i < l.length() && i < 48; i++) { char b[4]; snprintf(b, sizeof b, "%02X ", (uint8_t)l[i]); h += b; }
  badLines[badNext] = String(millis() / 1000.0f, 1) + " s  " + h; badNext = (badNext + 1) % 4;
}

uint8_t ringSum(const char *p, int n) { uint8_t c = 0; for (int i = 0; i < n; i++) c ^= (uint8_t)p[i]; return c; }

void ringSend(const String &l) {     // never blocks: a full buffer drops the line (the next is 40 ms away)
  char t[6]; snprintf(t, sizeof t, "*%02X\n", ringSum(l.c_str(), l.length()));   // v1.16: every line checksummed
  String out = String(RING_LEAD) + l + t;   // v1.17: bytes for the spike to eat
  if (Serial2.availableForWrite() >= (int)out.length()) Serial2.print(out);
  else ringDropped++;
}

// a run started here or heard on the ring: the same preset, seed, polarity and timer on every node
void startRing(int p, unsigned long seed, int g, float per, uint32_t epoch, bool announce) {
  seedOverride = seed; signedSel = g != 0;
  bool quiet = stream; stream = false;
  startUnit(p);
  stream = quiet;
  if (per > 0) { model.period = per; model.nextPulse = per; }
  for (int i = 0; i < unit::N; i++) { model.remote[i] = false; heardX[i] = 0; ringT[i] = 0; }
  ringOn = true; ringEpoch = epoch; clockMaster = true; clockLimit = 0;
  if (announce) {
    char b[80];
    snprintf(b, sizeof b, "G %d 0 %lu %d %lu %d %.2f 0 %.2f", ME, (unsigned long)epoch, p, seed, g, model.period, SPEED);
    lastG = millis();
    ringSend(b);
  }
  Serial.printf("ring run %s: preset %d, seed %lu, timer %.1f s, x%.2f real time. %s here; the others on their nodes when heard\n",
                announce ? "started here and sent round" : "heard on the ring", p, seed, model.period, SPEED, unit::NAMES[ME]);
}

void stopRing(bool announce) {
  if (announce && ringOn) { char b[40]; snprintf(b, sizeof b, "S %d 0 %lu", ME, (unsigned long)ringEpoch); ringSend(b); }
  stopUnit(); coast();
  Serial.printf("ring run stopped%s. motor off\n", announce ? " here and sent round" : " (heard on the ring)");
}

void ringTake(const String &l, uint32_t now);
// what came off the ring up to a newline: the frame in it whose checksum holds. Noise can put junk
// in front of a line, or eat its newline so a garbled line and a good one arrive as one; the good
// one starts at its own type letter and ends at the '*'. Anything else is dropped as bad (v1.16).
void ringFrame(const String &raw, uint32_t now) {
  int star = raw.lastIndexOf('*');
  if (star < 2 || star + 3 > (int)raw.length()) { noteBad(raw); return; }
  char hx[3] = {raw[star + 1], raw[star + 2], 0}, *end;
  uint8_t want = (uint8_t)strtol(hx, &end, 16);
  if (*end) { noteBad(raw); return; }
  const char *c = raw.c_str();
  for (int i = 0; i + 1 < star; i++) {
    if (!c[i] || !strchr("PVXGSRC", c[i]) || c[i + 1] != ' ') continue;
    if (ringSum(c + i, star - i) == want) {
      bool junk = false;
      for (int k = 0; k < i; k++) if (c[k] != '~') junk = true;   // the lead is expected; anything else was noise (v1.18)
      if (junk) ringRecovered++;
      ringTake(raw.substring(i, star), now); return;
    }
  }
  noteBad(raw);
}

// one line off the ring: "<type> <from> <hops> ...". Pass on what is not ours, act on it.
void ringTake(const String &l, uint32_t now) {
  char type = 0; int from = -1, hops = -1, n = 0;
  if (sscanf(l.c_str(), "%c %d %d%n", &type, &from, &hops, &n) < 3 || from < 0 || from >= unit::N || hops < 0) { noteBad(l); return; }
  String rest = l.substring(n); rest.trim();
  if (from == ME) {                // ours, back round the ring: the ring is whole. Not passed on.
    if (type == 'P' && (uint32_t)strtoul(rest.c_str(), nullptr, 10) == pingSeq) pingRtt = now - pingSentMs;
    pingBackMs = now;              // any of our own lines back round shows the ring whole (v1.18)
    return;
  }
  if (hops + 1 < RING_MAX_HOPS) { ringSend(String(type) + " " + from + " " + (hops + 1) + " " + rest); ringPassed++; }
  heardAny[from] = now;
  if (type == 'V') ringVersion[from] = rest;
  else if (type == 'X') {
    unsigned long seq; double t; float x, d = 0; int q, held;
    int nf = sscanf(rest.c_str(), "%lu %lf %f %d %d %f", &seq, &t, &x, &q, &held, &d);
    if (nf < 5) { noteBad(l); return; }
    Peer &pp = peer[from]; pp.x = x; pp.q = constrain(q, 0, unit::POS - 1); pp.held = held; ringT[from] = t;
    if (nf >= 6) { pp.d = d; pp.hasD = true; }   // v1.24: its coil D (a v1.23 node sends none)
    if (!ringOn) return;
    heardX[from] = now;
    model.x[from] = x; model.q[from] = constrain(q, 0, unit::POS - 1);
    if (nf >= 6) model.D[from] = d;  // so simulating it here, if it goes quiet, uses its own D
  }
  else if (type == 'G') {           // v1.20: also every 5 s from the clock keeper, with its time and speed
    unsigned long ep, seed; int p, g; float per, gs = 0; double gt = 0;
    int nf = sscanf(rest.c_str(), "%lu %d %lu %d %f %lf %f", &ep, &p, &seed, &g, &per, &gt, &gs);
    if (nf < 5) { noteBad(l); return; }
    if (linkOn || ringOut) return;   // linked to the sim page, or stepped out: not ours to join
    if (nf >= 7 && gs > 0 && fabsf(gs - SPEED) > 0.001f) { SPEED = gs; Serial.printf("ring: speed x%.2f, as the clock keeper runs\n", SPEED); }
    if (!ringOn || ep != ringEpoch) {
      startRing(p, seed, g, per, ep, false);
      if (gt > 0) joinAt(gt);
    }
  }
  else if (type == 'R') {
    int raw, md, out, on; float nd;
    if (sscanf(rest.c_str(), "%d %f %d %d %d", &raw, &nd, &md, &out, &on) != 5) { noteBad(l); return; }
    Peer &pp = peer[from]; pp.raw = raw; pp.needle = nd; pp.mode = constrain(md, 0, 6); pp.out = out; pp.on = on;
  }
  else if (type == 'C') {           // "C from hops to cmd": a command for one node (to 0-3) or all (9)
    int to = -1, k = 0;
    if (sscanf(rest.c_str(), "%d %n", &to, &k) < 1 || k <= 0) { noteBad(l); return; }
    if (to == ME || to == 9) {
      Serial.printf("ring: from %s: %s\n", unit::NAMES[from], rest.c_str() + k);
      handleCommand(rest.substring(k));
    }
  }
  else if (type == 'S') {
    if (ringOn && (uint32_t)strtoul(rest.c_str(), nullptr, 10) == ringEpoch) stopRing(false);   // v1.19: unsigned
  }
}

// a run already going: take up its time, with its timer pulses on the same beat (v1.20)
void joinAt(double T) {
  model.t = T;
  model.nextPulse = (floor(T / model.period) + 1) * model.period;
  Serial.printf("ring: joined the run at t %.1f\n", T);
}

// before each pass of the model: who is on their own node, and whose clock to follow
void ringRoles(uint32_t now) {
  int master = ME;
  for (int i = 0; i < unit::N; i++) {
    if (i == ME) continue;
    bool fresh = heardX[i] && now - heardX[i] < RING_STALE_MS;
    if (fresh != model.remote[i])
      Serial.printf(fresh ? "ring: %s heard, its node runs it\n" : "ring: %s not heard, simulating it here\n", unit::NAMES[i]);
    model.remote[i] = fresh;
    if (fresh && i < master) master = i;
  }
  bool was = clockMaster;
  clockMaster = master == ME;
  if (clockMaster != was) Serial.printf("ring: %s\n", clockMaster ? "keeping the clock" : "following the clock");
  if (!clockMaster) clockLimit = ringT[master];
}

void ringStatus() {
  uint32_t now = millis();
  if (pingBackMs && now - pingBackMs < WHOLE_MS) Serial.printf("ring whole: my own ping comes back in %lu ms\n", (unsigned long)pingRtt);
  else Serial.printf("ring open: my own ping %s\n", pingBackMs ? "has stopped coming back" : "has never come back");
  for (int i = 0; i < unit::N; i++) {
    if (i == ME) { Serial.printf("  %s  this node  node_v%s %s%s\n", unit::NAMES[i], VERSION, FW_VERSION, ringOn ? (clockMaster ? "  (keeps the clock)" : "  (follows the clock)") : ""); continue; }
    if (!heardAny[i]) { Serial.printf("  %s  not heard\n", unit::NAMES[i]); continue; }
    Serial.printf("  %s  heard %.1f s ago  %s", unit::NAMES[i], (now - heardAny[i]) / 1000.0f, ringVersion[i].length() ? ringVersion[i].c_str() : "(version not heard yet)");
    if (ringOn) Serial.printf("  %s t %.2f", model.remote[i] ? "on its node" : "simulated here", ringT[i]);
    Serial.println();
  }
  Serial.printf("  %s; lines passed on %lu, bad %lu, recovered %lu, dropped %lu\n", ringOn ? "running on the ring" : "not running",
                (unsigned long)ringPassed, (unsigned long)ringBad, (unsigned long)ringRecovered, (unsigned long)ringDropped);
  for (int k = 0; k < 4; k++) { const String &b = badLines[(badNext + k) % 4]; if (b.length()) Serial.printf("  bad at %s\n", b.c_str()); }
}

void ringService(uint32_t now) {
  while (Serial2.available()) {
    char ch = Serial2.read();
    if (ch == '\n') { if (ringLine.length()) ringFrame(ringLine, now); ringLine = ""; }
    else if (ch != '\r') { ringLine += ch; if (ringLine.length() > 120) { noteBad(ringLine); ringLine = ""; } }
  }
  if (now - lastPing >= PING_MS) {
    lastPing = now; pingSeq++; pingSentMs = now;
    ringSend(String("P ") + ME + " 0 " + pingSeq);
  }
  if (lastVer == 0 || now - lastVer >= 5000) { lastVer = now ? now : 1; ringSend(String("V ") + ME + " 0 node_v" + VERSION + " " + FW_VERSION); }
  bool whole = pingBackMs && now - pingBackMs < WHOLE_MS;
  if (whole != ringWhole) {
    ringWhole = whole;
    if (whole) Serial.printf("ring whole: my own ping came back in %lu ms\n", (unsigned long)pingRtt);
    else Serial.println("ring open: my own ping stopped coming back");
  }
  if (now - lastR >= R_MS) {         // v1.20: where this needle is, running or not
    lastR = now;
    char b[64];
    snprintf(b, sizeof b, "R %d 0 %d %.1f %d %d %d", ME, pos, rawToDeg(pos), (int)mode, ringOut ? 1 : 0, unitOn ? 1 : 0);
    ringSend(b);
  }
  if (ringOn && clockMaster && now - lastG >= GRE_MS) {   // v1.20: the run, again, for anyone joining
    lastG = now;
    char b[100];
    snprintf(b, sizeof b, "G %d 0 %lu %d %lu %d %.2f %.3f %.2f", ME, (unsigned long)ringEpoch, presetIdx,
             (unsigned long)seedOverride, signedSel ? 1 : 0, model.period, model.t, SPEED);
    ringSend(b);
  }
  if (ringOn && now - lastRingX >= RING_MS) {
    lastRingX = now;
    char b[80];
    snprintf(b, sizeof b, "X %d 0 %lu %.3f %.2f %d %d %.2f", ME, (unsigned long)++ringSeq, model.t, model.x[ME], model.q[ME],
             mode == HELD ? 1 : 0, model.D[ME]);   // v1.24: + coil D
    ringSend(b);
  }
}

void sendJson(uint32_t now) {
  bool fresh = now - lastN < LINK_STALE_MS;
  Serial.printf("{\"u\":%d,\"master\":%s,\"t\":%.3f,\"x\":%.2f,\"v\":%.2f,\"q\":%d,\"held\":%s,\"needle\":%.2f,\"sp\":%.2f,"
                "\"mode\":\"%s\",\"speed\":%.2f,\"period\":%.2f,\"d\":%.2f,\"link\":\"%s\",\"stepped\":%d}\n",
                ME, clockMaster ? "true" : "false", model.t, model.x[ME], model.v[ME], model.q[ME], mode == HELD ? "true" : "false",
                rawToDeg(pos), spDeg, modeName[mode], SPEED, model.period, model.D[ME],
                ringOn ? (ringWhole ? "ring" : "ring open") : (fresh ? "ok" : "waiting"), lastStepMask);
  lastStepMask = 0;
}

// v1.20: the whole ring as this node hears it, for the sim page: one USB cable shows all four.
// Per unit: [u, heard, t, x, q, held, needle, raw, mode, out, on, D]; heard 0 = nothing for 2 s.
// D (v1.24) is null for a node that doesn't say it (v1.23 and older).
void sendRingJson(uint32_t now) {
  String js = "{\"ring\":[";
  for (int i = 0; i < unit::N; i++) {
    char b[140];
    if (i == ME)
      snprintf(b, sizeof b, "[%d,1,%.2f,%.2f,%d,%d,%.1f,%d,%d,%d,%d,%.2f]", i, model.t, model.x[i], model.q[i], mode == HELD ? 1 : 0,
               rawToDeg(pos), pos, (int)mode, ringOut ? 1 : 0, unitOn ? 1 : 0, model.D[ME]);
    else {
      const Peer &q = peer[i];
      int h = heardAny[i] && now - heardAny[i] < 2000;
      char dd[12]; if (q.hasD) snprintf(dd, sizeof dd, "%.2f", q.d); else strcpy(dd, "null");
      snprintf(b, sizeof b, "[%d,%d,%.2f,%.2f,%d,%d,%.1f,%d,%d,%d,%d,%s]", i, h, ringT[i], q.x, q.q, q.held ? 1 : 0,
               q.needle, q.raw, q.mode, q.out ? 1 : 0, q.on ? 1 : 0, dd);
    }
    js += b; if (i < unit::N - 1) js += ",";
  }
  js += "],\"whole\":"; js += ringWhole ? "true" : "false";
  js += ",\"on\":"; js += ringOn ? "true" : "false";
  js += ",\"u\":"; js += ME; js += "}";
  Serial.println(js);
}

// one pass: hand -> TL, run the model the time owed, TL -> the needle's setpoint
void runUnit(uint32_t now) {
  float dt = (now - lastUnitMs) / 1000.0f; lastUnitMs = now;
  if (dt > 0.1f) dt = 0.1f;
  bool hand = (mode == HELD);
  model.held[ME] = hand;
  if (hand) { model.x[ME] = constrain(rawToDeg(pos), -unit::STOP, unit::STOP); model.v[ME] = 0; }
  bool paused = linkOn && now - lastN > LINK_STALE_MS;   // the page went quiet: wait for it
  if (!paused) modelAcc += dt * SPEED;
  if (ringOn) ringRoles(now);
  bool follower = (linkOn || ringOn) && !clockMaster;
  if (ringOn && follower && clockLimit - model.t > CATCH_UP_S) {   // fallen behind the run: rejoin it (v1.23)
    Serial.printf("ring: %.1f s behind the clock: ", clockLimit - model.t);
    joinAt(clockLimit);
    modelAcc = 0;
  }
  while (modelAcc >= unit::DT && (!follower || model.t + unit::DT <= clockLimit + 1e-6)) {
    int m = model.step();
    if (m > 0 && (m & (1 << ME))) { lastStepMask = m; click(now); }   // v1.24: heard, as a stepping switch
    if (!linkOn) printStep(m);
    else if (m > 0 && (m & (1 << ME))) Serial.printf("%s reorganised: uniselector to pos %d\n", unit::NAMES[ME], model.q[ME] + 1);
    modelAcc -= unit::DT;
  }
  if (follower && modelAcc > unit::DT) modelAcc = unit::DT;      // waiting for the clock: owe no more than a step

  // TL between model steps: where it is plus how far it has come in the time owed (< one DT)
  double target = constrain(model.x[ME] + model.v[ME] * modelAcc, -unit::STOP, unit::STOP);
  if (hand) { spDeg = model.x[ME]; spVel = 0; return; }   // the hand is the setpoint
  if (dt <= 0) return;
  double maxStep = SP_RATE * dt, before = spDeg;
  spDeg += constrain(target - spDeg, -maxStep, maxStep);
  float v = (degToRawF(spDeg) - degToRawF(before)) / dt;          // counts/s, unrounded
  spVel += (v - spVel) * min(1.0f, dt / SP_TAU);
  if (mode == FOLLOW) holdTarget = degToRaw(spDeg);
}

void checkModel() {               // compare: window.homeostatHeadless(0, 100) in the sim
  static unit::Model m;
  m.start(unit::PRESETS[0], unit::PRESETS[0].seed, true);
  for (int f = 0; f < 100; f++) for (int r = 0; r < 3; r++) m.step();
  Serial.printf("check preset 0, 100 frames: x %.6f %.6f %.6f %.6f  t %.2f\n", m.x[0], m.x[1], m.x[2], m.x[3], m.t);
  Serial.printf("check sched[0][0] %.6f %.6f %.6f %.6f  sched[3][24] %.6f %.6f %.6f %.6f\n",
                m.schedule[0][0][0], m.schedule[0][0][1], m.schedule[0][0][2], m.schedule[0][0][3],
                m.schedule[3][24][0], m.schedule[3][24][1], m.schedule[3][24][2], m.schedule[3][24][3]);
}

void startFollow(int target) {
  // a target outside the needle's +-50 deg is brought to the nearest edge
  int lo = min(POS_LOW, POS_HIGH), hi = max(POS_LOW, POS_HIGH);
  holdTarget = constrain(target, lo, hi);
  mode = FOLLOW;
  winStart = 0; driveSince = 0;
}

void jog(int sign) {
  int before = readRaw();
  if (pushingOut(before, sign)) { Serial.println("jog refused: already past the window that way"); return; }
  mode = JOG;
  drive(sign * jogPercent * FULL / 100);
  uint32_t t = millis();
  while (millis() - t < JOG_MS) {
    if (!digitalRead(PIN_FLT)) break;
    delay(2);
  }
  coast();
  delay(60);
  int after = readRaw();
  Serial.printf("jog %c %d%%: %d -> %d (%+d counts)%s\n", sign > 0 ? '+' : '-', jogPercent,
                before, after, after - before,
                abs(after - before) < 10 ? "  [didn't move: more duty, or check motor wiring/supply]" : "");
}

// how fast does the needle actually go? run at a fixed duty for 1 s, heading for the middle
void speedTest(int pct) {
  int before = readRaw();
  int mid = POS_ZERO;
  int sign = before > mid ? -1 : +1;
  mode = JOG;
  drive(sign * pct * FULL / 100);
  uint32_t t = millis();
  while (millis() - t < 1000) {
    int raw = readRaw();
    if (!digitalRead(PIN_FLT) || pushingOut(raw, sign)) break;
    delay(2);
  }
  uint32_t ms = millis() - t;
  coast();
  delay(80);
  int after = readRaw();
  float dps = (rawToDeg(after) - rawToDeg(before)) * 1000.0f / ms;
  Serial.printf("speed %d%%: %.1f -> %.1f deg in %lu ms = %.1f deg/s\n", pct,
                rawToDeg(before), rawToDeg(after), ms, dps);
}

void handleCommand(String c) {
  c.trim();
  if (c == "V") { Serial.printf("node_v%s %s  unit %s\n", VERSION, FW_VERSION, unit::NAMES[ME]);
                  Serial.printf("{\"version\":\"node_v%s %s\",\"u\":%d}\n", VERSION, FW_VERSION, ME); }
  else if (c == "?") report("status");
  else if (c == "q") { stream = !stream; Serial.printf("stream %s\n", stream ? "on" : "off"); }
  else if (c == "+") jog(+1);
  else if (c == "-") jog(-1);
  else if (c.startsWith("j ")) { jogPercent = constrain(c.substring(2).toInt(), 0, 100); Serial.printf("jog duty %d%%\n", jogPercent); }
  else if (c.startsWith("h ")) {
    float d = constrain(c.substring(2).toFloat(), -50.0f, 50.0f);
    holdTarget = degToRaw(d); mode = HOLD; modeUntil = millis() + HOLD_MS;
    Serial.printf("hold %.1f deg (raw %d) for %lu ms\n", d, holdTarget, HOLD_MS);
  }
  else if (c.startsWith("N ")) takeNeighbours(c.substring(2));
  else if (c.startsWith("link ")) startLink(c.substring(5));
  else if (c == "ring?") ringStatus();
  else if (c == "ringstop") stopRing(true);
  else if (c == "ring" || c.startsWith("ring ")) {
    int p = presetIdx; unsigned long sd = 0; int g = 1; float per = 0;
    if (c.length() > 5) sscanf(c.c_str() + 5, "%d %lu %d %f", &p, &sd, &g, &per);
    p = constrain(p, 0, unit::NPRESETS - 1);
    if (!sd) sd = unit::PRESETS[p].seed;
    linkOn = false;
    startRing(p, sd, g, per, esp_random() | 1, true);
  }
  else if (c.startsWith("d0 ")) { model.D[ME] = c.substring(3).toFloat(); }   // holds until the knob is next turned
  else if (c == "knob?") {
    if (!knobOn) Serial.printf("coil D knob off ('knob 1' to use it on GPIO%d)\n", PIN_DKNOB);
    else { int raw = readKnobRaw(); Serial.printf("coil D knob: raw %d (%d mV), D %+.2f from it, %+.2f in the model%s\n", raw,
                                                  analogReadMilliVolts(PIN_DKNOB), knobD, model.D[ME], knobReversed ? ", reversed" : ""); }
  }
  else if (c == "knob r") { knobReversed = !knobReversed; prefs.putBool("knobr", knobReversed); serviceKnob(millis(), true);
                            Serial.printf("coil D knob reversed %d (saved)\n", knobReversed); }
  else if (c.startsWith("knob ")) {
    knobOn = c.substring(5).toInt() != 0; prefs.putBool("knob", knobOn);
    if (knobOn) { analogSetPinAttenuation(PIN_DKNOB, ADC_11db); knobF = -1; serviceKnob(millis(), true); }
    Serial.printf("coil D knob %s (saved)\n", knobOn ? "on: it sets this unit's D" : "off");
  }
  else if (c == "relay off" || c == "relay high" || c == "relay low") {
    setRelayMode(c == "relay high" ? RELAY_HIGH : c == "relay low" ? RELAY_LOW : RELAY_OFF);
    prefs.putInt("relay", (int)relayMode);
    Serial.printf("click relay %s (saved)%s\n", relayName[relayMode], relayMode == RELAY_OFF ? "" : ": 'click' to hear it");
  }
  else if (c.startsWith("relayms ")) { RELAY_MS = constrain(c.substring(8).toInt(), 5, 500); prefs.putUInt("relayms", RELAY_MS);
                                       Serial.printf("click %lu ms (saved)\n", (unsigned long)RELAY_MS); }
  else if (c == "click") { if (relayMode == RELAY_OFF) Serial.println("click relay off: 'relay high' or 'relay low' first");
                           else { click(millis()); Serial.printf("click (%s, %lu ms)\n", relayName[relayMode], (unsigned long)RELAY_MS); } }
  else if (c.startsWith("id ")) {
    int n = c.substring(3).toInt();
    if (n >= 0 && n < unit::N) { stopUnit(); ME = n; prefs.putInt("id", ME); Serial.printf("this node is unit %d, %s (saved)\n", ME, unit::NAMES[ME]);
                                 Serial.printf("{\"version\":\"node_v%s %s\",\"u\":%d}\n", VERSION, FW_VERSION, ME); }
    else Serial.println("id 0-3: 0 TL, 1 TR, 2 BR, 3 BL");
  }
  else if (c == "cal") Serial.printf("unit %s  lo %d  zero %d  hi %d  reversed %d  min %d  ff0 %d  kv %.2f\n", unit::NAMES[ME], POS_LOW, POS_ZERO, POS_HIGH, motorReversed, MIN_DUTY, FF0, KV);
  else if (c == "run") startUnit(presetIdx);
  else if (c.startsWith("run ")) startUnit(c.substring(4).toInt());
  else if (c == "stop") { stopUnit(); coast(); Serial.println("unit stopped, motor off"); }
  else if (c.startsWith("speed ")) { SPEED = constrain(c.substring(6).toFloat(), 0.05f, 8.0f); prefs.putFloat("spd", SPEED); Serial.printf("SPEED x%.2f (saved)\n", SPEED); }
  else if (c.startsWith("period ")) { model.period = c.substring(7).toFloat(); Serial.printf("timer %.1f s\n", model.period); }
  else if (c.startsWith("seed ")) { seedOverride = c.substring(5).toInt(); Serial.printf("seed %lu for the next run\n", (unsigned long)seedOverride); }
  else if (c.startsWith("rate ")) { SP_RATE = c.substring(5).toFloat(); Serial.printf("SP_RATE %.1f deg/s\n", SP_RATE); }
  else if (c.startsWith("ff0 ")) { FF0 = c.substring(4).toInt(); saveCal(); Serial.printf("FF0 %d (saved)\n", FF0); }
  else if (c.startsWith("lag ")) { LAG_FLOOR = max(1, (int)c.substring(4).toInt()); Serial.printf("LAG_FLOOR %d\n", LAG_FLOOR); }
  else if (c.startsWith("ahead ")) { AHEAD = max(1, (int)c.substring(6).toInt()); Serial.printf("AHEAD %d\n", AHEAD); }
  else if (c.startsWith("tau ")) { SP_TAU = max(0.005f, c.substring(4).toFloat()); Serial.printf("SP_TAU %.3f s\n", SP_TAU); }
  else if (c.startsWith("kv ")) { KV = c.substring(3).toFloat(); saveCal(); Serial.printf("KV %.2f (saved)\n", KV); }
  else if (c == "check") checkModel();
  else if (c == "f") { stopUnit(); startFollow(pos); Serial.printf("follow %.1f deg (here)\n", rawToDeg(holdTarget)); }
  else if (c.startsWith("f ")) {
    float d = constrain(c.substring(2).toFloat(), -50.0f, 50.0f);
    stopUnit();
    startFollow(degToRaw(d));
    Serial.printf("follow %.1f deg (raw %d)\n", d, holdTarget);
  }
  else if (c.startsWith("he ")) { HAND_ERR = c.substring(3).toInt(); Serial.printf("HAND_ERR %d\n", HAND_ERR); }
  else if (c.startsWith("hg ")) { HAND_GAIN = c.substring(3).toInt(); Serial.printf("HAND_GAIN %d\n", HAND_GAIN); }
  else if (c.startsWith("hm ")) { HAND_MS = c.substring(3).toInt(); Serial.printf("HAND_MS %lu\n", HAND_MS); }
  else if (c.startsWith("still ")) { STILL_MS = c.substring(6).toInt(); Serial.printf("STILL_MS %lu\n", STILL_MS); }
  else if (c.startsWith("u ")) speedTest(constrain(c.substring(2).toInt(), 0, 100));
  else if (c.startsWith("db ")) { DEADBAND = max(1, (int)c.substring(3).toInt()); Serial.printf("DEADBAND %d\n", DEADBAND); }
  else if (c.startsWith("kp ")) { KP = c.substring(3).toFloat(); Serial.printf("KP %.2f\n", KP); }
  else if (c.startsWith("min ")) { MIN_DUTY = constrain(c.substring(4).toInt(), 0, FULL); saveCal(); Serial.printf("MIN_DUTY %d (saved)\n", MIN_DUTY); }
  else if (c.startsWith("max ")) { MAX_DUTY = constrain(c.substring(4).toInt(), 0, FULL); Serial.printf("MAX_DUTY %d\n", MAX_DUTY); }
  else if (c == "s") { coast(); Serial.println("coast"); }
  else if (c == "b") { brake(); Serial.println("brake"); }
  else if (c == "r") { motorReversed = !motorReversed; coast(); saveCal(); Serial.printf("motorReversed %d (saved)\n", motorReversed); }
  else if (c == "lo" || c.startsWith("lo ")) { POS_LOW = c.length() > 3 ? c.substring(3).toInt() : readRaw(); saveCal(); Serial.printf("POS_LOW = %d (-50 deg, saved)\n", POS_LOW); }
  else if (c == "zero" || c.startsWith("zero ")) { POS_ZERO = c.length() > 5 ? c.substring(5).toInt() : readRaw(); saveCal(); Serial.printf("POS_ZERO = %d (0 deg, saved)\n", POS_ZERO); }
  else if (c == "hi" || c.startsWith("hi ")) { POS_HIGH = c.length() > 3 ? c.substring(3).toInt() : readRaw(); saveCal(); Serial.printf("POS_HIGH = %d (+50 deg, saved)\n", POS_HIGH); }
  else if (c == "kick" || c.startsWith("kick ")) {   // v1.21: a disturbance to this unit
    if (!unitOn || mode == HELD) Serial.println("kick: the unit isn't running here (or a hand has it)");
    else {
      float d;
      if (c.length() > 5) d = c.substring(5).toFloat();
      else { d = 20.0f + (esp_random() % 2801) / 100.0f; if (esp_random() & 1) d = -d; }
      d = constrain(d, -unit::STOP, unit::STOP);
      model.x[ME] = d; model.v[ME] = 0;
      Serial.printf("kick: %s thrown to %+.1f deg\n", unit::NAMES[ME], d);
    }
  }
  else if (c == "out") { ringOut = true; stopUnit(); coast(); Serial.println("out of the ring run: the others simulate this unit. 'in' to rejoin"); }
  else if (c == "in") { ringOut = false; Serial.println("in: joins the ring run when it next hears it (within 5 s)"); }
  else if (c.startsWith("auto ")) { autoRing = c.substring(5).toInt() != 0; prefs.putBool("auto", autoRing);
                                    Serial.printf("auto ring %s (saved)\n", autoRing ? "on: starts or joins the ring on power-up" : "off"); }
  else if (c == "shift") { int d = readRaw() - POS_ZERO; POS_LOW += d; POS_ZERO += d; POS_HIGH += d; saveCal();
                           Serial.printf("shifted %+d counts: lo %d  zero %d  hi %d (saved). The needle here reads 0 now\n", d, POS_LOW, POS_ZERO, POS_HIGH); }
  else if (c.startsWith("@")) {     // '@U cmd' on unit U's node, round the ring; '@a cmd' on every node (v1.20)
    int sp = c.indexOf(' ');
    String who = sp > 1 ? c.substring(1, sp) : "", cmd = sp > 1 ? c.substring(sp + 1) : "";
    cmd.trim();
    int to = who == "a" ? 9 : (who.length() == 1 && isDigit(who[0]) ? who.toInt() : -1);
    if (to < 0 || (to > 3 && to != 9) || !cmd.length() || cmd[0] == '@') Serial.println("@U command (U 0-3), or @a command for every node");
    else {
      if (to != ME) ringSend(String("C ") + ME + " 0 " + to + " " + cmd);
      if (to == ME || to == 9) handleCommand(cmd);
    }
  }
  else if ((c == "sleep" || c == "wake") && PIN_SLP < 0) Serial.println("no SLP wire on this board: 's' stops the motor");
  else if (c == "sleep") { coast(); digitalWrite(PIN_SLP, LOW); Serial.println("driver asleep"); }
  else if (c == "wake") { digitalWrite(PIN_SLP, HIGH); Serial.println("driver awake"); }
  else if (c.length()) Serial.printf("? unknown '%s'\n", c.c_str());
}

void setup() {
  Serial.begin(115200);
#if ARDUINO_USB_CDC_ON_BOOT
  Serial.setTxTimeoutMs(0);         // v1.22: native USB: drop output nobody reads, never stall the needle
#endif
  delay(300);
  prefs.begin("node", false);       // a new board has none: node 1's numbers until it is calibrated
  ME = constrain(prefs.getInt("id", 0), 0, unit::N - 1);
  POS_LOW = prefs.getInt("lo", POS_LOW); POS_ZERO = prefs.getInt("zero", POS_ZERO); POS_HIGH = prefs.getInt("hi", POS_HIGH);
  motorReversed = prefs.getBool("rev", motorReversed);
  MIN_DUTY = prefs.getInt("min", MIN_DUTY);
  FF0 = prefs.getInt("ff0", FF0); KV = prefs.getFloat("kv", KV);   // a stiffer pot needs a firmer floor (node 2: 650)
  autoRing = prefs.getBool("auto", true); SPEED = prefs.getFloat("spd", SPEED);
  knobOn = prefs.getBool("knob", false); knobReversed = prefs.getBool("knobr", false);   // v1.24
  RELAY_MS = prefs.getUInt("relayms", RELAY_MS);
  int savedRelay = constrain(prefs.getInt("relay", RELAY_OFF), (int)RELAY_OFF, (int)RELAY_LOW);
  Serial.printf("node_v%s %s  unit %s\n", VERSION, FW_VERSION, unit::NAMES[ME]);   // first line: which code, which unit
  Serial.printf("{\"version\":\"node_v%s %s\",\"u\":%d}\n", VERSION, FW_VERSION, ME);   // the same, for the editor's bridge
  Serial.printf("cpu %lu MHz, radio off (wired ring, no WiFi or Bluetooth started)\n", (unsigned long)getCpuFrequencyMhz());   // v1.25; v1.26 leaves the clock at the default 240
  Serial.printf("board %s: wiper GPIO%d, AIN1/2 GPIO%d/%d, SLP GPIO%d, FLT GPIO%d, ring in/out GPIO%d/%d\n",
                BOARD, PIN_WIPER, PIN_AIN1, PIN_AIN2, PIN_SLP, PIN_FLT, PIN_RING_RX, PIN_RING_TX);
  Serial.printf("calibration: lo %d  zero %d  hi %d  reversed %d  min %d  ff0 %d  kv %.2f%s\n", POS_LOW, POS_ZERO, POS_HIGH, motorReversed, MIN_DUTY, FF0, KV,
                prefs.isKey("zero") ? "" : "  (defaults: not calibrated on this node yet)");
  Serial.printf("coil D knob %s (GPIO%d), click relay %s (GPIO%d, %lu ms)\n", knobOn ? "on" : "off", PIN_DKNOB,
                relayName[savedRelay], PIN_RELAY, (unsigned long)RELAY_MS);

  setRelayMode((RelayMode)savedRelay);                   // v1.24: idle level first, before anything can click
  analogReadResolution(12);
  analogSetPinAttenuation(PIN_WIPER, ADC_11db);          // 0..~3.1 V
  if (knobOn) { analogSetPinAttenuation(PIN_DKNOB, ADC_11db); serviceKnob(millis(), true); }
  pinMode(PIN_FLT, FLT_PULLUP ? INPUT_PULLUP : INPUT);
  if (PIN_SLP >= 0) { pinMode(PIN_SLP, OUTPUT); digitalWrite(PIN_SLP, HIGH); }
  Serial2.setRxBufferSize(1024);
  Serial2.setTxBufferSize(1024);
  Serial2.begin(RING_BAUD, SERIAL_8N2, PIN_RING_RX, PIN_RING_TX);   // the wired ring (v1.13); two stop bits (v1.16)
  gpio_pullup_en((gpio_num_t)PIN_RING_RX);   // nothing on IN reads idle, not the TX pin next door (v1.18)
  ledcAttach(PIN_AIN1, PWM_FREQ, PWM_BITS);
  ledcAttach(PIN_AIN2, PWM_FREQ, PWM_BITS);
  coast();

  Serial.println("motor off. 'f 0' to follow 0 deg; push the knob and the hand takes over. '?' for status, 'ring?' for the ring");
  report("boot");
  Serial.printf("auto ring %s, x%.2f real time%s\n", autoRing ? "on" : "off", SPEED, autoRing ? ": starts or joins the ring in 6 s ('auto 0' to stay still)" : "");
  autoAt = millis() + AUTO_MS;
}

void loop() {
  while (Serial.available()) {
    char ch = Serial.read();
    if (ch == '\n' || ch == '\r') { if (line.length()) handleCommand(line); line = ""; }
    else line += ch;
  }

  if (!digitalRead(PIN_FLT) && mode != FAULT && mode != COAST && mode != HELD) {
    coast(); mode = FAULT;
    Serial.println("FAULT: DRV8833 FLT low (over-current or over-temperature). motor off");
  }

  bool good = readNeedle();
  uint32_t now = millis();
  ringService(now);
  serviceKnob(now, false);         // v1.24
  serviceRelay(now);

  // a lost wiper: never drive on a reading this wiring can't make
  if (!good && (mode == HOLD || mode == FOLLOW) && now - lostSince > LOST_MS) {
    coast(); mode = FAULT; wiperFault = true;
    Serial.println("FAULT: wiper reads out of range (lost contact on pot pin 4 / the wiper pin?). motor off");
  }
  if (mode == FAULT && wiperFault) {   // v1.23: the wiper back and the driver happy: follow again
    if (!good || !digitalRead(PIN_FLT)) goodSince = 0;
    else if (!goodSince) goodSince = now;
    else if (now - goodSince > WIPER_BACK_MS) {
      wiperFault = false; goodSince = 0;
      if (unitOn) startFollow(degToRaw(spDeg)); else { coast(); mode = COAST; }
      Serial.println("wiper back: fault cleared, motor on");
    }
  }

  if (mode == HOLD && good) {
    int err = holdTarget - pos;
    if (now > modeUntil) { coast(); Serial.printf("hold done: target %d, at %d (%+d)\n", holdTarget, pos, -err); }
    else drive(pushTowards(holdTarget, pos));
  }

  if (unitOn && (good || mode == FAULT)) runUnit(now);   // v1.23: a fault no longer stops the unit (or the ring's clock)

  if (mode == FOLLOW && good) {
    int err = abs(holdTarget - pos);
    int duty = pushTowards(holdTarget, pos);
    drive(duty);
    // the hand: off by more than HAND_ERR, driving the whole window, and not winning back
    if (duty == 0) driveSince = 0;
    else if (driveSince == 0) driveSince = now;
    // only a push TOWARDS the target can be resisted by a hand: a needle that ran on past its
    // setpoint is the motor's own overshoot, not a hand (v1.10)
    bool towards = (duty > 0) == (holdTarget > pos);
    if (duty == 0 || !towards || err <= HAND_ERR || now - driveSince < HAND_MS) winStart = 0;
    else if (winStart == 0) { winStart = now; winErr = err; }
    else if (now - winStart >= HAND_MS) {
      if (winErr - err < HAND_GAIN) {
        coast(); mode = HELD;
        stillRef = pos; stillSince = now;
        Serial.printf("hand on at %.1f deg (%.1f off, won back %d counts in %lu ms). motor slack\n",
                      rawToDeg(pos), rawToDeg(pos) - rawToDeg(holdTarget), winErr - err, HAND_MS);
      } else { winStart = now; winErr = err; }
    }
  }

  if (mode == HELD && good) {
    if (abs(pos - stillRef) > STILL_BAND) { stillRef = pos; stillSince = now; }
    else if (now - stillSince >= STILL_MS) {
      startFollow(pos);
      Serial.printf("hand off at %.1f deg: holding there\n", rawToDeg(holdTarget));
    }
  }

  if ((linkOn || ringOn) && now - lastJson >= 50) { lastJson = now; sendJson(now); }
  if (now - lastRingJson >= 100) { lastRingJson = now; sendRingJson(now); }
  if (autoAt && (int32_t)(now - autoAt) >= 0) {   // v1.20: no run heard since boot, and no lower unit: start one
    autoAt = 0;
    bool lower = false;
    for (int i = 0; i < ME; i++) if (heardAny[i] && now - heardAny[i] < 2000) lower = true;
    if (autoRing && !ringOn && !linkOn && !ringOut && !unitOn && mode == COAST) {
      if (lower) Serial.println("auto: a lower unit is on the ring; it starts the run");
      else { Serial.println("auto: no ring run heard and no lower unit: starting one"); handleCommand("ring"); }
    }
  }
  if (stream && millis() - lastReport >= 100) {
    lastReport = millis();
    if (unitOn)
      Serial.printf("unit t %6.1f  TL %+6.1f TR %+6.1f BR %+6.1f BL %+6.1f  pos %d/%d/%d/%d  needle %+6.1f sp %+6.1f  %s %d\n",
                    model.t, model.x[0], model.x[1], model.x[2], model.x[3],
                    model.q[0] + 1, model.q[1] + 1, model.q[2] + 1, model.q[3] + 1,
                    rawToDeg(pos), spDeg, modeName[mode], lastDuty);
    else report("pot");
  }
  delay(2);
}

/*
 * FLASH:  powershell -File builds\node\flash.ps1 -Sketch bench\node_v1_26                    (DevKitC)
 *         powershell -File builds\node\flash.ps1 -Sketch bench\node_v1_26 -Board supermini   (S3 SuperMini)
 *   DevKitC: "ESP32 Dev Module" (esp32:esp32:esp32), a CP210x COM port.
 *   SuperMini: "ESP32S3 Dev Module", USB CDC on boot (esp32:esp32:esp32s3:CDCOnBoot=cdc), USB id 303A.
 *   If upload stalls at "Connecting...", hold BOOT, tap RESET, let go of BOOT.
 *   Then over serial: id N, lo / zero / hi at the marks (an S3's counts are not a DevKitC's), min, ff0, kv.
 *   v1.24, a node with the coil D knob and the relay (once each, saved):
 *     knob 1        then 'knob?' while turning it: D runs -1..+1 with 0 at the middle; 'knob r' if backwards
 *     relay high    (or 'relay low': whichever level made it click on the bench), then 'click'
 */
