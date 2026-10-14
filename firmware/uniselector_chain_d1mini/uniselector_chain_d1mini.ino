// Uniselector reimagined: relay chain on a Wemos D1 mini (ESP8266)
//
// The board holds no application logic. It only behaves like a uniselector:
// one coil input, a wiper that steps forward and wraps round, a ratchet that
// can't go faster than it can go, and a position that survives power-off.
//
// N SPDT relays chained give N + 1 positions (docs/images/relay_chain.svg):
//   wiper = A COM, stud 1 = A NC, A NO -> B COM, stud 2 = B NC, ...
//   last relay's NO = last stud.
// Position p (0-based) = the first p relays on.
//
// Wiring (docs/images/wiring_unit_v03.svg):
//   D5  COIL IN   button to G. Tap = step, hold > HOLD_MS = self-drive
//   D1  relay A   5 V module S pin   (+ to 5V, - to G)
//   D2  relay B   3 V opto module IN (VCC to 3V3, GND to G), jumper HIGH
//   D6  relay C   3 V opto module IN (VCC to 3V3, GND to G), jumper HIGH
//   D7  relay D   3 V opto module IN (VCC to 3.3 V, GND to G), jumper HIGH
//   D0  STEP      optional: MOSFET board PWM1 (GND1 to G), loud coil on OUT1
//
// Serial (115200): s = one coil pulse, ? = status
// Board: LOLIN(WEMOS) D1 R2 & mini   (fqbn esp8266:esp8266:d1_mini)

#include <ESP8266WiFi.h>
#include <EEPROM.h>

#define VERSION "0.3"

// ---- pins --------------------------------------------------------------
const int COIL_IN  = D5;
const int STEP_PIN = D0;                     // moved off D7 in v0.3 (relay D)
const int RELAY_PINS[] = {D1, D2, D6, D7};   // chain order: A, B, C, D
const bool RELAY_ACTIVE_HIGH[] = {true, true, true, true};
const int N_RELAYS = sizeof(RELAY_PINS) / sizeof(RELAY_PINS[0]);
const int N_POS = N_RELAYS + 1;
const int LED = LED_BUILTIN;                 // D4, active low

// ---- feel --------------------------------------------------------------
const uint32_t DEBOUNCE_MS   = 8;
const uint32_t HOLD_MS       = 150;   // held longer than this = self-drive
const uint32_t MIN_PULL_MS   = 30;    // STEP coil stays in at least this long
const uint32_t RELEASE_MS    = 20;    // gap between relays dropping on wrap
const uint32_t MIN_STEP_MS   = 80;    // ratchet limit; a dial is 100 ms per pulse
const uint32_t DRIVE_PULL_MS = 35;    // self-drive: coil in time per buzz
const uint32_t DRIVE_DROP_MS = 35;    // self-drive: coil out time per buzz
const uint32_t SAVE_AFTER_MS = 3000;  // write flash once it has been still this long

int pos = 0;
uint32_t lastStepAt = 0;
bool dirty = false;

// ---- the wiper ---------------------------------------------------------
void setRelay(int i, bool on) {
  digitalWrite(RELAY_PINS[i], on == RELAY_ACTIVE_HIGH[i] ? HIGH : LOW);
}

// Move the chain to position p. Pulling in goes downstream (A first),
// dropping out goes upstream first (A first too), so the current path never
// passes through a stud it isn't meant to be on.
void wiperTo(int p) {
  for (int i = 0; i < N_RELAYS; i++) {        // drop what should be off, A first
    if (i >= p) { setRelay(i, false); delay(RELEASE_MS); }
  }
  for (int i = 0; i < p; i++) setRelay(i, true);
}

bool advance() {
  if (millis() - lastStepAt < MIN_STEP_MS) return false;   // ratchet missed it
  lastStepAt = millis();
  pos = (pos + 1) % N_POS;
  if (pos == 0) wiperTo(0);                  // wrap: everything drops, A first
  else setRelay(pos - 1, true);              // one more relay pulls in
  dirty = true;
  digitalWrite(LED, LOW); delay(60); digitalWrite(LED, HIGH);   // visible blink per step
  Serial.printf("step -> stud %d\n", pos + 1);
  return true;
}

void coil(bool on) { digitalWrite(STEP_PIN, on ? HIGH : LOW); }

// ---- memory ------------------------------------------------------------
void savePos() {
  EEPROM.write(0, 0xA5);                      // marker: a position was saved
  EEPROM.write(1, pos);
  EEPROM.commit();
  dirty = false;
}

int loadPos() {
  if (EEPROM.read(0) != 0xA5) return 0;
  return EEPROM.read(1) % N_POS;
}

// ---- input -------------------------------------------------------------
bool coilIn() {                               // debounced, true while held
  static bool stable = false, last = false;
  static uint32_t changedAt = 0;
  bool raw = digitalRead(COIL_IN) == LOW;
  if (raw != last) { last = raw; changedAt = millis(); }
  if (millis() - changedAt >= DEBOUNCE_MS) stable = raw;
  return stable;
}

void pulse() {
  coil(true);
  delay(MIN_PULL_MS);
  coil(false);
  advance();
}

void selfDrive() {                            // the interrupter: buzz while held
  Serial.println("self-drive");
  while (true) {
    coil(false);
    advance();
    delay(DRIVE_DROP_MS);
    // a contact wired back to COIL IN takes a moment to close after its relay
    // pulls in, so sample raw after the drop time, not through the debouncer
    if (digitalRead(COIL_IN) == HIGH) break;
    coil(true);
    delay(DRIVE_PULL_MS);
    yield();
  }
  coil(false);
  Serial.println("stopped");
}

// ---- setup / loop ------------------------------------------------------
void setup() {
  for (int i = 0; i < N_RELAYS; i++) { setRelay(i, false); pinMode(RELAY_PINS[i], OUTPUT); setRelay(i, false); }
  pinMode(STEP_PIN, OUTPUT); coil(false);
  pinMode(LED, OUTPUT); digitalWrite(LED, HIGH);
  pinMode(COIL_IN, INPUT_PULLUP);

  WiFi.mode(WIFI_OFF);                        // leave the 3V3 regulator for the coils
  WiFi.forceSleepBegin();

  Serial.begin(115200);
  delay(200);
  Serial.println();
  Serial.println("=== Uniselector reimagined, relay chain v" VERSION " ===");
  Serial.println("Software uniselector: one coil input, chained SPDT relays as the wiper");
  Serial.println("https://github.com/sui001/uniselector-reimagined/tree/main/firmware/uniselector_chain_d1mini");

  EEPROM.begin(16);
  pos = loadPos();
  wiperTo(pos);                               // the wiper is where it was left
  Serial.printf("%d relays, %d positions, wiper on stud %d\n", N_RELAYS, N_POS, pos + 1);
}

void loop() {
  static bool was = false;
  static uint32_t pressedAt = 0;
  bool now = coilIn();

  if (now && !was) {                          // press: armature pulls in
    pressedAt = millis();
    coil(true);
  }
  if (now && millis() - pressedAt >= HOLD_MS) {
    selfDrive();
    while (coilIn()) yield();
    now = false;
  } else if (!now && was) {                   // release: spring drives the wiper
    uint32_t held = millis() - pressedAt;
    if (held < MIN_PULL_MS) delay(MIN_PULL_MS - held);
    coil(false);
    advance();
  }
  was = now;

  if (dirty && millis() - lastStepAt > SAVE_AFTER_MS) savePos();

  if (Serial.available()) {
    char c = Serial.read();
    if (c == 's') pulse();
    else if (c == '?') Serial.printf("v%s, %d positions, wiper on stud %d\n", VERSION, N_POS, pos + 1);
  }
}
