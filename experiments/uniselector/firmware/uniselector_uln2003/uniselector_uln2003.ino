// gen3d uniselector, option 2, one ULN2003 board
//
// The ESP holds no application logic. It only behaves like a uniselector:
// one coil input, a wiper that steps forward and wraps round, a ratchet that
// can't go faster than it can go, and a position that survives power-off.
// Whatever the thing *does* comes from what is wired to the contacts.
//
// Wiring (board A of docs/images/wiring_uln2003_boards.svg, boards B and C left off):
//   GP1  COIL IN   pull to GND to energise the coil (button, dial, another unit)
//   GP3  -> IN1    STEP coil: the loudest relay/contactor, switches nothing
//   GP4  -> IN2    position relay P1
//   GP5  -> IN3    position relay P2
//   GP6  -> IN4    position relay P3
//   Board + = 12 V, board - = GND = ESP GND. Coil + from JST pin 5.
//
// Behaviour, like a reverse-drive uniselector:
//   press   -> STEP coil pulls in (chunk)
//   release -> STEP coil drops, wiper moves on one position (clack)
//   hold > HOLD_MS -> self-drive: buzzes forward while the input stays closed,
//            which is how a real one homes (wire it back through its own bank)
//
// Serial (115200), for the bench without a button:
//   s   one coil pulse        ?   status
//
// Board: ESP32S3 Dev Module, USB CDC On Boot: Enabled

#include <Preferences.h>

#define VERSION "0.1"

// ---- pins --------------------------------------------------------------
const int COIL_IN  = 1;
const int STEP_PIN = 3;
const int POS_PINS[] = {4, 5, 6};          // add pins here for more positions
const int N_POS = sizeof(POS_PINS) / sizeof(POS_PINS[0]);
const int LED_PIN = 48;                     // onboard RGB, shows position

// ---- feel --------------------------------------------------------------
const uint32_t DEBOUNCE_MS   = 8;
const uint32_t HOLD_MS       = 150;   // held longer than this = self-drive
const uint32_t MIN_PULL_MS   = 30;    // STEP coil stays in at least this long
const uint32_t RELEASE_MS    = 15;    // wiper between contacts (raise to 50 for contactors)
const uint32_t MIN_STEP_MS   = 80;    // ratchet limit; a dial is 100 ms per pulse
const uint32_t DRIVE_PULL_MS = 35;    // self-drive: coil in time per buzz
const uint32_t DRIVE_DROP_MS = 35;    // self-drive: coil out time per buzz

Preferences prefs;
int pos = 0;
uint32_t lastStepAt = 0;

// ---- the wiper ---------------------------------------------------------
void showLed() {
  static const uint8_t col[][3] = {{40, 0, 0}, {0, 40, 0}, {0, 0, 40}, {30, 30, 0}, {30, 0, 30}, {0, 30, 30}};
  const uint8_t *c = col[pos % 6];
  neopixelWrite(LED_PIN, c[0], c[1], c[2]);
}

void wiperTo(int p) {
  for (int i = 0; i < N_POS; i++) digitalWrite(POS_PINS[i], LOW);   // break...
  delay(RELEASE_MS);
  digitalWrite(POS_PINS[p], HIGH);                                     // ...then make
}

// One ratchet tooth. Returns false if the ratchet couldn't keep up.
bool advance() {
  if (millis() - lastStepAt < MIN_STEP_MS) return false;
  lastStepAt = millis();
  pos = (pos + 1) % N_POS;
  wiperTo(pos);
  prefs.putUChar("pos", pos);   // NVS wear-levels; fine for a hobby lifetime
  showLed();
  Serial.printf("step -> P%d\n", pos + 1);
  return true;
}

void coil(bool on) { digitalWrite(STEP_PIN, on ? HIGH : LOW); }

// ---- input -------------------------------------------------------------
// Debounced COIL IN, true while energised (pulled low).
bool coilIn() {
  static bool stable = false, last = false;
  static uint32_t changedAt = 0;
  bool raw = digitalRead(COIL_IN) == LOW;
  if (raw != last) { last = raw; changedAt = millis(); }
  if (millis() - changedAt >= DEBOUNCE_MS) stable = raw;
  return stable;
}

void pulse() {                     // what a short press does
  coil(true);
  delay(MIN_PULL_MS);
  coil(false);
  advance();
}

void selfDrive() {                 // the interrupter: buzz while held
  Serial.println("self-drive");
  while (true) {
    coil(false);
    advance();
    delay(DRIVE_DROP_MS);
    // The new contact takes a moment to close after the relay pulls in,
    // so sample raw after the drop time, not through the debouncer.
    if (digitalRead(COIL_IN) == HIGH) break;
    coil(true);
    delay(DRIVE_PULL_MS);
  }
  coil(false);
  Serial.println("stopped");
}

// ---- setup / loop ------------------------------------------------------
void setup() {
  Serial.begin(115200);
  Serial.setTxTimeoutMs(0);        // don't stall when nothing is reading
  delay(300);
  Serial.println("=== gen3d uniselector v" VERSION " ===");
  Serial.println("Software uniselector: one coil input, stepping wiper on relays, step coil for the noise");
  Serial.println("https://github.com/sui001/uniselector-reimagined/tree/main/firmware/uniselector_uln2003");

  pinMode(COIL_IN, INPUT_PULLUP);
  pinMode(STEP_PIN, OUTPUT); coil(false);
  for (int i = 0; i < N_POS; i++) { pinMode(POS_PINS[i], OUTPUT); digitalWrite(POS_PINS[i], LOW); }

  prefs.begin("unisel", false);
  pos = prefs.getUChar("pos", 0) % N_POS;
  wiperTo(pos);                    // the wiper is where it was left
  showLed();
  Serial.printf("positions: %d, wiper on P%d\n", N_POS, pos + 1);
}

void loop() {
  static bool was = false;
  static uint32_t pressedAt = 0;
  bool now = coilIn();

  if (now && !was) {               // press: armature pulls in
    pressedAt = millis();
    coil(true);
  }
  if (now && millis() - pressedAt >= HOLD_MS) {
    selfDrive();
    while (coilIn()) delay(1);     // let the debouncer catch up
    now = false;
  } else if (!now && was) {        // release: spring drives the wiper
    uint32_t held = millis() - pressedAt;
    if (held < MIN_PULL_MS) delay(MIN_PULL_MS - held);
    coil(false);
    advance();
  }
  was = now;

  if (Serial.available()) {
    char c = Serial.read();
    if (c == 's') pulse();
    else if (c == '?') Serial.printf("v%s, %d positions, wiper on P%d\n", VERSION, N_POS, pos + 1);
  }
}
