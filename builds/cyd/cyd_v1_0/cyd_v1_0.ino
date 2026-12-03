/*
 * PROJECT: Der Volkshomöostat
 * DEVICE:  CYD (ESP32-2432S028R, the "Cheap Yellow Display"): the 4-D view, on its own
 *
 * Prof. Thomas Fischer's homeostat model (unit.h, the same file the pot nodes run) on the CYD's
 * ESP32, with the four deflections drawn as one point in 4-D inside the ±45° tesseract, spinning,
 * as on the sim page. The path takes the colour of whichever uniselectors last stepped, and every
 * step clacks on the speaker header and flashes the RGB LED in that unit's colour. A demo: it runs
 * its own homeostat. Listening to the wired ring (RX on GPIO35, see below) comes next.
 *
 * CONTROLS:
 *   BOOT button, tap:  Disturb (every unit thrown to a random 20-48 deg, as 'kick' on the nodes)
 *   BOOT button, hold: next preset
 *   Serial 115200: kick | p N (preset) | speed F | spin | snd | flip | mad HH | rot N | inv | bgr | mhz N | ?
 *   (rot/inv/bgr/mhz are for the panel variant: ILI9341 or ST7789; kept in flash)
 *
 * WIRING (all on the board):
 *   TFT  SPI (HSPI): SCK 14, MOSI 13, MISO 12, CS 15, DC 2, backlight 21
 *   RGB LED (active low): R 4, G 16, B 17
 *   Speaker header: GPIO26 (DAC, through the board's amplifier)
 *   Free for the ring later: GPIO35 (input only: fine for RX), 22, 27
 */
#include <Arduino.h>
#include <SPI.h>
#include <Adafruit_GFX.h>
#include <Preferences.h>
#include "unit.h"
#include "version.h"

#define VERSION "1.0"

// ---------------- config ----------------
const int PIN_SCK = 14, PIN_MOSI = 13, PIN_MISO = 12, PIN_CS = 15, PIN_DC = 2, PIN_BL = 21;
const int PIN_R = 4, PIN_G = 16, PIN_B = 17, PIN_SPK = 26, PIN_BOOT = 0;
const int W = 320, H = 240, PLOT = 240;            // the 4-D view is the left 240x240; the panel is the rest
const int TRAIL = 1500;                            // path points kept (one every 30 ms of model time: 45 s)
const float SPIN = 0.007f;                         // w-rotation per frame, as the page's 0.003 at its frame rate
const uint32_t HOLD_MS = 900;                      // BOOT held this long: next preset
const uint32_t LED_MS = 150;

// the sim page's unit colours: TL red, TR blue, BR purple, BL green
const uint8_t UCOL[4][3] = {{0xd6, 0x27, 0x28}, {0x1f, 0x77, 0xb4}, {0x94, 0x67, 0xbd}, {0x2c, 0xa0, 0x2c}};
const bool ULED[4][3] = {{1, 0, 0}, {0, 0, 1}, {1, 0, 1}, {0, 1, 0}};

// ---------------- the screen: a bare ILI9341/ST7789 driver and an 8-bit frame ----------------
// Colour index = mask * 16 + level: mask is a set of units (0 = grey), level 0-15 their brightness
// on black. The path in a mix of the units that last stepped, as the page mixes their colours.
SPIClass tftSpi(HSPI);
GFXcanvas8 *fb;
uint16_t pal[256];
uint16_t line565[W];
Preferences prefs;
uint8_t rot = 1; bool inv = false, bgr = true; int mhz = 40;
int mad = 0x60;                // the panel's orientation bits (MX 0x40, MY 0x80, MV 0x20); -1: from rot.
                               // 0x60 (MX|MV) for this CYD's panel: rot 1 (MV alone) showed it mirrored

static inline uint8_t C(int mask, int level) { return (uint8_t)(mask * 16 + constrain(level, 0, 15)); }

void buildPalette() {
  for (int m = 0; m < 16; m++) {
    float r = 0, g = 0, b = 0; int n = 0;
    for (int u = 0; u < 4; u++) if (m & (1 << u)) { r += UCOL[u][0]; g += UCOL[u][1]; b += UCOL[u][2]; n++; }
    if (n) { r /= n; g /= n; b /= n; } else { r = g = b = 220; }
    float lift = m ? 1.25f : 1.0f;                 // the unit colours are dark on black: lift them a little
    for (int l = 0; l < 16; l++) {
      float k = l / 15.0f * lift;
      int R = min(255, (int)(r * k)), G = min(255, (int)(g * k)), B = min(255, (int)(b * k));
      pal[m * 16 + l] = ((R & 0xf8) << 8) | ((G & 0xfc) << 3) | (B >> 3);
    }
  }
}

void tftCmd(uint8_t c, const uint8_t *d = nullptr, int n = 0) {
  tftSpi.beginTransaction(SPISettings(mhz * 1000000, MSBFIRST, SPI_MODE0));
  digitalWrite(PIN_CS, LOW);
  digitalWrite(PIN_DC, LOW); tftSpi.write(c);
  digitalWrite(PIN_DC, HIGH); for (int i = 0; i < n; i++) tftSpi.write(d[i]);
  digitalWrite(PIN_CS, HIGH);
  tftSpi.endTransaction();
}

void tftSetup() {
  static const uint8_t MAD[4] = {0x40, 0x20, 0x80, 0xE0};   // MX | MV | MY | MX+MY+MV: rotations 0-3
  tftCmd(0x01); delay(150);                                // software reset
  tftCmd(0x11); delay(120);                                // out of sleep
  uint8_t px = 0x55; tftCmd(0x3A, &px, 1);                 // 16 bits a pixel
  uint8_t m = (mad >= 0 ? mad : MAD[rot & 3]) | (bgr ? 0x08 : 0); tftCmd(0x36, &m, 1);
  tftCmd(inv ? 0x21 : 0x20);
  tftCmd(0x29);                                            // display on
}

void tftPush() {                                           // the whole frame, palette to RGB565
  uint8_t ca[4] = {0, 0, (W - 1) >> 8, (W - 1) & 0xff}, ra[4] = {0, 0, (H - 1) >> 8, (H - 1) & 0xff};
  tftCmd(0x2A, ca, 4); tftCmd(0x2B, ra, 4);
  tftSpi.beginTransaction(SPISettings(mhz * 1000000, MSBFIRST, SPI_MODE0));
  digitalWrite(PIN_CS, LOW);
  digitalWrite(PIN_DC, LOW); tftSpi.write(0x2C); digitalWrite(PIN_DC, HIGH);
  const uint8_t *p = fb->getBuffer();
  for (int y = 0; y < H; y++) {
    for (int x = 0; x < W; x++) { uint16_t c = pal[*p++]; line565[x] = (c >> 8) | (c << 8); }
    tftSpi.writeBytes((uint8_t *)line565, W * 2);
  }
  digitalWrite(PIN_CS, HIGH);
  tftSpi.endTransaction();
}

// ---------------- the homeostat ----------------
unit::Model model;
int preset = 0;
float speed = 1.0f;                                         // model seconds per real second
bool spin = true, sound = true;
uint8_t lastMask = 0;                                       // units whose uniselectors last stepped (the path's colour)
float tr[TRAIL][4]; uint8_t trc[TRAIL]; int trN = 0, trHead = 0;
int sub = 0;                                                // model steps since the last path point
uint32_t ledOff = 0;
double acc = 0;

void startPreset(int p) {
  preset = (p % unit::NPRESETS + unit::NPRESETS) % unit::NPRESETS;
  const unit::Preset &P = unit::PRESETS[preset];
  model.start(P, P.seed, true);
  trN = trHead = 0; lastMask = 0;
  Serial.printf("preset %d: %s\n", preset, P.name);
}

void disturb() {                                            // as 'kick' on the nodes, every unit at once
  for (int i = 0; i < 4; i++) {
    float d = 20.0f + (esp_random() % 2801) / 100.0f; if (esp_random() & 1) d = -d;
    model.x[i] = d; model.v[i] = 0;
  }
  Serial.printf("disturb: %+.1f %+.1f %+.1f %+.1f\n", model.x[0], model.x[1], model.x[2], model.x[3]);
}

void led(int mask) {                                        // the stepped units' colour; off for 0
  bool r = false, g = false, b = false;
  for (int u = 0; u < 4; u++) if (mask & (1 << u)) { r |= ULED[u][0]; g |= ULED[u][1]; b |= ULED[u][2]; }
  digitalWrite(PIN_R, !r); digitalWrite(PIN_G, !g); digitalWrite(PIN_B, !b);
}

void clack() {                                              // a uniselector's stepping relay: a hit of noise and a thump
  if (!sound) return;
  for (int n = 0; n < 700; n++) {
    float env = expf(-n / 90.0f), thump = sinf(n * 0.045f) * expf(-n / 250.0f);
    int v = 128 + (int)(((int)(esp_random() & 0xff) - 128) * env * 0.9f + thump * 60);
    dacWrite(PIN_SPK, constrain(v, 0, 255));
    delayMicroseconds(25);
  }
  dacWrite(PIN_SPK, 128);
}

void stepModel(int n) {
  while (n-- > 0) {
    int m = model.step();
    if (m > 0) {
      lastMask = m; led(m); ledOff = millis() + LED_MS; clack();
      Serial.printf("t=%7.1f  stepped", model.t);
      for (int u = 0; u < 4; u++) if (m & (1 << u)) Serial.printf(" %s", unit::NAMES[u]);
      Serial.printf("  -> pos %d/%d/%d/%d\n", model.q[0] + 1, model.q[1] + 1, model.q[2] + 1, model.q[3] + 1);
    }
    if (++sub >= 3) {                                       // a path point every 30 ms of model time, as the page's frame
      sub = 0;
      for (int i = 0; i < 4; i++) tr[trHead][i] = model.x[i];
      trc[trHead] = lastMask;
      trHead = (trHead + 1) % TRAIL; if (trN < TRAIL) trN++;
    }
  }
}

// ---------------- the 4-D view, as the page's to3/to2 ----------------
const float EYE = 3.5f * unit::STOP;
float vYaw = 0.5f, vPitch = 0.3f, vXW = 0, vYW = 0.4f;
static inline void turn(float &a, float &b, float ang) {
  float c = cosf(ang), s = sinf(ang), A = a * c - b * s, B = a * s + b * c; a = A; b = B;
}
float cXW, sXW, cYW, sYW, cYa, sYa, cPi, sPi;
void viewTrig() {
  cXW = cosf(vXW); sXW = sinf(vXW); cYW = cosf(vYW); sYW = sinf(vYW);
  cYa = cosf(vYaw); sYa = sinf(vYaw); cPi = cosf(vPitch); sPi = sinf(vPitch);
}
void to2(const float *p, int16_t &X, int16_t &Y) {
  float px = p[0], py = p[1], pz = p[2], pw = p[3], a, b;
  a = px * cXW - pw * sXW; b = px * sXW + pw * cXW; px = a; pw = b;
  a = py * cYW - pw * sYW; b = py * sYW + pw * cYW; py = a; pw = b;
  float k = EYE / (EYE - pw); px *= k; py *= k; pz *= k;
  a = px * cYa - pz * sYa; b = px * sYa + pz * cYa; px = a; pz = b;
  a = py * cPi - pz * sPi; py = a;
  const float sc = PLOT / 2 * 0.92f / 100;
  X = (int16_t)(PLOT / 2 + sc * px); Y = (int16_t)(PLOT / 2 - sc * py);
}

void dashed(int x0, int y0, int x1, int y1, uint8_t c) {
  int dx = abs(x1 - x0), sx = x0 < x1 ? 1 : -1, dy = -abs(y1 - y0), sy = y0 < y1 ? 1 : -1, e = dx + dy, n = 0;
  for (;;) {
    if ((n++ % 6) < 3) fb->drawPixel(x0, y0, c);
    if (x0 == x1 && y0 == y1) break;
    int e2 = 2 * e;
    if (e2 >= dy) { e += dy; x0 += sx; }
    if (e2 <= dx) { e += dx; y0 += sy; }
  }
}

void printAscii(const char *s) { for (; *s; s++) if ((uint8_t)*s < 128) fb->print(*s); }

void drawFrame() {
  fb->fillScreen(0);
  viewTrig();
  // the tesseract: 16 corners at ±45, 32 edges between corners one coordinate apart
  float L = unit::LIMIT;
  for (int a = 0; a < 16; a++)
    for (int k = 0; k < 4; k++) {
      if (a & (1 << k)) continue;
      int b = a | (1 << k);
      float pa[4], pb[4];
      for (int i = 0; i < 4; i++) { pa[i] = (a >> i & 1) ? L : -L; pb[i] = (b >> i & 1) ? L : -L; }
      int16_t x0, y0, x1, y1; to2(pa, x0, y0); to2(pb, x1, y1);
      dashed(x0, y0, x1, y1, C(1, 8));
    }
  // the four axes, labelled in the units' colours
  float o[4] = {0, 0, 0, 0}; int16_t ox, oy; to2(o, ox, oy);
  fb->setTextSize(1);
  for (int k = 0; k < 4; k++) {
    float e[4] = {0, 0, 0, 0}, t[4] = {0, 0, 0, 0}; e[k] = unit::STOP; t[k] = unit::STOP * 1.14f;
    int16_t ex, ey, tx, ty; to2(e, ex, ey); to2(t, tx, ty);
    fb->drawLine(ox, oy, ex, ey, C(0, 6));
    fb->setTextColor(C(1 << k, 15)); fb->setCursor(tx - 5, ty - 3); fb->print(unit::NAMES[k]);
  }
  // the path, oldest dim, newest bright
  if (trN > 1) {
    int start = (trHead - trN + TRAIL) % TRAIL;
    int16_t px, py; to2(tr[start], px, py);
    for (int n = 1; n < trN; n++) {
      int k = (start + n) % TRAIL;
      int16_t x, y; to2(tr[k], x, y);
      fb->drawLine(px, py, x, y, C(trc[k], 4 + 11 * n / trN));
      px = x; py = y;
    }
    fb->fillCircle(px, py, 3, C(0, 15));
  }
  // the panel: each unit's needle, its uniselector, then the timer
  fb->drawFastVLine(PLOT, 0, H, C(0, 4));
  const int X0 = PLOT + 6, BW = W - X0 - 6;
  for (int u = 0; u < 4; u++) {
    int y = 6 + u * 44;
    bool out = fabs(model.x[u]) > unit::LIMIT;
    fb->setTextColor(C(1 << u, 15)); fb->setCursor(X0, y); fb->print(unit::NAMES[u]);
    fb->setTextColor(out ? C(1, 15) : C(0, 13)); fb->setCursor(X0 + 18, y);
    fb->printf("%+5.1f", model.x[u]);
    fb->setTextColor(C(0, 9)); fb->setCursor(X0 + 18, y + 10); fb->printf("pos %2d", model.q[u] + 1);
    int by = y + 24, cx = X0 + BW / 2;
    fb->drawFastHLine(X0, by, BW, C(0, 5));
    for (float m : {-unit::LIMIT, 0.0, unit::LIMIT}) {
      int mx = cx + (int)(m / unit::STOP * BW / 2); fb->drawFastVLine(mx, by - 3, 7, C(0, 7));
    }
    int nx = cx + (int)(model.x[u] / unit::STOP * BW / 2);
    fb->fillRect(nx - 1, by - 6, 3, 13, out ? C(1, 15) : C(1 << u, 15));
  }
  fb->setTextColor(C(0, 11));
  fb->setCursor(X0, 184); fb->printf("t %7.1f", model.t);
  fb->setCursor(X0, 194); fb->printf("pulses %ld", model.pulses);
  fb->setCursor(X0, 204); fb->printf("steps  %ld", model.steps);
  fb->setTextColor(C(0, 6));
  fb->setCursor(X0, 216); fb->printf("p%d x%.4g%s", preset, speed, sound ? "" : " mute");
  // the version tag, bottom left of the view
  fb->setCursor(2, H - 9); fb->print("v" VERSION " "); printAscii(FW_VERSION);
  fb->setTextColor(C(0, 9)); fb->setCursor(2, 2); fb->cp437(true); fb->print("Der Volkshom\x94ostat"); fb->cp437(false);
}

// ---------------- serial and the BOOT button ----------------
void saveDisplay() {
  prefs.putUChar("rot", rot); prefs.putInt("mad", mad); prefs.putBool("inv", inv); prefs.putBool("bgr", bgr); prefs.putInt("mhz", mhz);
}

void handle(String c) {
  c.trim();
  if (c == "kick") disturb();
  else if (c.startsWith("p ")) startPreset(c.substring(2).toInt());
  else if (c.startsWith("speed ")) { speed = constrain(c.substring(6).toFloat(), 0.05f, 8.0f); Serial.printf("speed x%.3g\n", speed); }
  else if (c == "spin") { spin = !spin; Serial.printf("spin %s\n", spin ? "on" : "off"); }
  else if (c == "snd") { sound = !sound; Serial.printf("sound %s\n", sound ? "on" : "off"); }
  else if (c.startsWith("rot ")) { rot = c.substring(4).toInt() & 3; mad = -1; saveDisplay(); tftSetup(); Serial.printf("rot %d\n", rot); }
  else if (c.startsWith("mad ")) { mad = (int)strtol(c.substring(4).c_str(), nullptr, 16) & 0xE0; saveDisplay(); tftSetup(); Serial.printf("mad %02X\n", mad); }
  else if (c == "flip") {          // the next of the four landscape mirrorings: MV, MX|MV, MY|MV, MX|MY|MV
    static const uint8_t F[4] = {0x20, 0x60, 0xA0, 0xE0}; int k = 0;
    while (k < 4 && F[k] != mad) k++;
    mad = F[(k + 1) % 4]; saveDisplay(); tftSetup(); Serial.printf("mad %02X\n", mad); }
  else if (c == "inv") { inv = !inv; saveDisplay(); tftSetup(); Serial.printf("inv %d\n", inv); }
  else if (c == "bgr") { bgr = !bgr; saveDisplay(); tftSetup(); Serial.printf("bgr %d\n", bgr); }
  else if (c.startsWith("mhz ")) { mhz = constrain(c.substring(4).toInt(), 10, 80); saveDisplay(); Serial.printf("spi %d MHz\n", mhz); }
  else if (c == "V" || c == "?") {
    Serial.printf("cyd_v%s %s\n", VERSION, FW_VERSION);
    Serial.println("kick | p N | speed F | spin | snd | flip | mad HH | rot N | inv | bgr | mhz N");
    Serial.printf("rot %d inv %d bgr %d spi %d MHz, free heap %u\n", rot, inv, bgr, mhz, ESP.getFreeHeap());
  }
  else if (c.length()) Serial.printf("? %s\n", c.c_str());
}

String inLine;
bool bootWas = false; uint32_t bootAt = 0; bool bootHeld = false;

void setup() {
  Serial.begin(115200);
  delay(50);
  Serial.printf("cyd_v%s %s\n", VERSION, FW_VERSION);      // the first line: which code this is
  pinMode(PIN_R, OUTPUT); pinMode(PIN_G, OUTPUT); pinMode(PIN_B, OUTPUT); led(0);
  pinMode(PIN_BOOT, INPUT_PULLUP);
  pinMode(PIN_CS, OUTPUT); digitalWrite(PIN_CS, HIGH);
  pinMode(PIN_DC, OUTPUT);
  pinMode(PIN_BL, OUTPUT); digitalWrite(PIN_BL, HIGH);
  dacWrite(PIN_SPK, 128);
  prefs.begin("cyd", false);
  rot = prefs.getUChar("rot", 1); mad = prefs.getInt("mad", 0x60); inv = prefs.getBool("inv", false); bgr = prefs.getBool("bgr", true);
  mhz = prefs.getInt("mhz", 40);
  tftSpi.begin(PIN_SCK, PIN_MISO, PIN_MOSI, -1);
  tftSetup();
  buildPalette();
  fb = new GFXcanvas8(W, H);
  if (!fb->getBuffer()) { Serial.println("FAULT: no memory for the frame"); for (;;) delay(1000); }
  Serial.printf("frame ok, free heap %u; rot %d inv %d bgr %d spi %d MHz\n", ESP.getFreeHeap(), rot, inv, bgr, mhz);
  startPreset(0);
}

uint32_t lastMs = 0, fpsAt = 0; int frames = 0;

void loop() {
  while (Serial.available()) {
    char ch = Serial.read();
    if (ch == '\n' || ch == '\r') { if (inLine.length()) handle(inLine); inLine = ""; }
    else if (inLine.length() < 60) inLine += ch;
  }
  bool down = digitalRead(PIN_BOOT) == LOW;
  uint32_t now = millis();
  if (down && !bootWas) { bootAt = now; bootHeld = false; }
  if (down && !bootHeld && now - bootAt > HOLD_MS) { bootHeld = true; startPreset(preset + 1); }
  if (!down && bootWas && !bootHeld && now - bootAt > 30) disturb();
  bootWas = down;
  if (ledOff && now > ledOff) { led(0); ledOff = 0; }

  float dt = lastMs ? min((now - lastMs) / 1000.0f, 0.1f) : 0; lastMs = now;
  acc += dt * speed;
  int n = (int)(acc / unit::DT); acc -= n * unit::DT;
  stepModel(n);
  if (spin) vXW += SPIN;
  drawFrame();
  tftPush();
  if (++frames, now - fpsAt > 10000) { Serial.printf("%.1f fps, t %.1f\n", frames * 1000.0f / (now - fpsAt), model.t); fpsAt = now; frames = 0; }
}

/*
 * FLASHING
 *   powershell -File builds\cyd\flash.ps1 -Sketch cyd_v1_0 -Port COM59
 * The first serial line is the version. If the picture is mirrored: 'flip' (four ways round); colours
 * negative: 'inv'; red and blue swapped: 'bgr'. All kept in flash.
 */
