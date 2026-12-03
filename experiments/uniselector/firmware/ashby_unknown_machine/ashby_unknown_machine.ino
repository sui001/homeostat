// Ashby unknown machine, on the uniselector reimagined (Wemos D1 mini, ESP8266)
//
// Two toggles, two LEDs, a 4-stud uniselector hidden inside. Every flip of
// either toggle, either way, is one pulse on the uniselector's coil, so it
// steps one stud. The LEDs hang off the studs through copper (and two diodes),
// so what they show is decided by the wiring, not by this code.
// See docs/images/ashby_machine.svg.
//
// The only change from the plain uniselector (uniselector_chain_d1mini): a
// toggle holds its position, so a flip is an *edge*, not a press. Treating it
// as a held coil would make it self-drive forever, so there is no hold mode.
//
// Wiring:
//   D5  toggle 1   COM to D5, one end to G (the other end unused)
//   D7  toggle 2   COM to D7, one end to G
//   D1  relay A    5 V module S pin   (+ to 5V, - to G)
//   D2  relay B    3 V opto module IN (VCC to 3V3, GND to G), jumper HIGH
//   D6  relay C    3 V opto module IN (VCC to 3V3, GND to G), jumper HIGH
//   D0  STEP       optional: MOSFET board PWM1 (GND1 to G), loud coil on OUT1
//   5V feeds the WIPER. Stud 1 -> LED 1, studs 2 + 4 -> LED 2,
//   stud 3 -> two diodes -> both LEDs. 220 ohm under each LED to G.
//
// Serial (115200): s = one step (as if a toggle flipped), ? = status
// Board: LOLIN(WEMOS) D1 R2 & mini   (fqbn esp8266:esp8266:d1_mini)

#include <ESP8266WiFi.h>
#include <EEPROM.h>

#define VERSION "0.1"

// ---- pins --------------------------------------------------------------
const int TOGGLES[] = {D5, D7};
const int N_TOGGLES = sizeof(TOGGLES) / sizeof(TOGGLES[0]);
const int STEP_PIN = D0;
const int RELAY_PINS[] = {D1, D2, D6};       // chain order: A, B, C
const bool RELAY_ACTIVE_HIGH[] = {true, true, true};
const int N_RELAYS = sizeof(RELAY_PINS) / sizeof(RELAY_PINS[0]);
const int N_POS = N_RELAYS + 1;
const int LED = LED_BUILTIN;                 // D4, active low

// ---- feel --------------------------------------------------------------
const uint32_t DEBOUNCE_MS   = 25;    // toggles bounce more than buttons
const uint32_t PULL_MS       = 40;    // STEP coil time per step
const uint32_t RELEASE_MS    = 20;    // gap between relays dropping on wrap
const uint32_t MIN_STEP_MS   = 80;    // ratchet limit
const uint32_t SAVE_AFTER_MS = 3000;

int pos = 0;
uint32_t lastStepAt = 0;
bool dirty = false;

// ---- the wiper ---------------------------------------------------------
void setRelay(int i, bool on) {
  digitalWrite(RELAY_PINS[i], on == RELAY_ACTIVE_HIGH[i] ? HIGH : LOW);
}

void wiperTo(int p) {                         // drop upstream first, then pull in
  for (int i = 0; i < N_RELAYS; i++) {
    if (i >= p) { setRelay(i, false); delay(RELEASE_MS); }
  }
  for (int i = 0; i < p; i++) setRelay(i, true);
}

bool advance() {
  if (millis() - lastStepAt < MIN_STEP_MS) return false;   // ratchet missed it
  lastStepAt = millis();
  digitalWrite(STEP_PIN, HIGH);
  pos = (pos + 1) % N_POS;
  if (pos == 0) wiperTo(0);
  else setRelay(pos - 1, true);
  dirty = true;
  digitalWrite(LED, LOW);
  delay(PULL_MS);
  digitalWrite(STEP_PIN, LOW);
  digitalWrite(LED, HIGH);
  Serial.printf("step -> stud %d\n", pos + 1);
  return true;
}

// ---- memory ------------------------------------------------------------
void savePos() {
  EEPROM.write(0, 0xA5);
  EEPROM.write(1, pos);
  EEPROM.commit();
  dirty = false;
}

int loadPos() {
  if (EEPROM.read(0) != 0xA5) return 0;
  return EEPROM.read(1) % N_POS;
}

// ---- toggles -----------------------------------------------------------
bool stable[N_TOGGLES], lastRaw[N_TOGGLES];
uint32_t changedAt[N_TOGGLES];

// True once per settled flip of toggle i, either direction.
bool flipped(int i) {
  bool raw = digitalRead(TOGGLES[i]);
  if (raw != lastRaw[i]) { lastRaw[i] = raw; changedAt[i] = millis(); }
  if (raw != stable[i] && millis() - changedAt[i] >= DEBOUNCE_MS) {
    stable[i] = raw;
    return true;
  }
  return false;
}

// ---- setup / loop ------------------------------------------------------
void setup() {
  for (int i = 0; i < N_RELAYS; i++) { setRelay(i, false); pinMode(RELAY_PINS[i], OUTPUT); setRelay(i, false); }
  pinMode(STEP_PIN, OUTPUT); digitalWrite(STEP_PIN, LOW);
  pinMode(LED, OUTPUT); digitalWrite(LED, HIGH);
  for (int i = 0; i < N_TOGGLES; i++) {
    pinMode(TOGGLES[i], INPUT_PULLUP);
  }
  delay(20);
  for (int i = 0; i < N_TOGGLES; i++) {       // wherever they sit at power-up is the baseline
    stable[i] = lastRaw[i] = digitalRead(TOGGLES[i]);
    changedAt[i] = millis();
  }

  WiFi.mode(WIFI_OFF);
  WiFi.forceSleepBegin();

  Serial.begin(115200);
  delay(200);
  Serial.println();
  Serial.println("=== Ashby unknown machine v" VERSION " ===");
  Serial.println("Two toggles, two LEDs, a 4-stud relay uniselector inside; every flip steps it");
  Serial.println("https://github.com/sui001/uniselector-reimagined/tree/main/firmware/ashby_unknown_machine");

  EEPROM.begin(16);
  pos = loadPos();
  wiperTo(pos);
  Serial.printf("%d positions, wiper on stud %d\n", N_POS, pos + 1);
}

void loop() {
  for (int i = 0; i < N_TOGGLES; i++) {
    if (flipped(i)) {
      Serial.printf("toggle %d flipped\n", i + 1);
      advance();
    }
  }
  if (dirty && millis() - lastStepAt > SAVE_AFTER_MS) savePos();

  if (Serial.available()) {
    char c = Serial.read();
    if (c == 's') advance();
    else if (c == '?') Serial.printf("v%s, %d positions, wiper on stud %d\n", VERSION, N_POS, pos + 1);
  }
  yield();
}
