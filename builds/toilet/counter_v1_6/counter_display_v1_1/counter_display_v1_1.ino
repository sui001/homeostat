/*
 * PROJECT: Toilet Homeostat
 * DEVICE:  Counter Display — ESP32-S3 SuperMini + WeAct 3.7" GDEY037T03 e-paper
 * VERSION: 1.1
 *
 * One of these per door, paired 1:1 with a counter_sensor_v1_5.ino node
 * by CUBICLE_ID — same convention as the sensor nodes ("change this per
 * device before flashing"). No new node-ID scheme needed: the sensor
 * already tags every packet with its cubicle_id, so the display just
 * listens on the shared broadcast and ignores anything that isn't its
 * own number. Fully wireless, no MAC pairing required.
 *
 * The sensor's CountPacket goes out as a broadcast (not just to the hub),
 * so this reaches both the hub's dashboard and this display at once.
 * On boot, this node also broadcasts a targeted poll (CommandPacket,
 * target_id = CUBICLE_ID) so its paired sensor reports back immediately
 * instead of the screen sitting at 0 until the next door event.
 *
 * Only redraws when the count actually changes, and no faster than
 * MIN_REFRESH_MS, since e-paper full refreshes are slow.
 *
 * CONFIGURATION:
 *   CUBICLE_ID: set to the SAME number as the sensor node this display
 *   is paired with (1-9) before flashing.
 *
 * WIRING (WeAct 3.7" GDEY037T03, 240x416):
 *   SDA  (MOSI) -> GPIO5
 *   SCL  (SCK)  -> GPIO6
 *   CS          -> GPIO3
 *   D/C         -> GPIO4
 *   RES         -> GPIO8
 *   BUSY        -> GPIO7
 *   GND         -> GND
 *   VCC         -> 3.3V
 *
 * NOTE: on the ESP32-S3 SuperMini, GPIO2 is the strapping pin to avoid --
 * GPIO3 (used here for CS) is safe for peripherals.
 *
 * LIBRARIES: GxEPD2 by ZinggJM, Adafruit GFX
 */

#include <SPI.h>
#include <WiFi.h>
#include <esp_now.h>
#include "esp_wifi.h"
#include <GxEPD2_BW.h>
#include <Adafruit_GFX.h>

// ── Version ───────────────────────────────────────────────────────────────────

#define VERSION "1.1"

// ── Config ────────────────────────────────────────────────────────────────────

#define CUBICLE_ID      1     // ← CHANGE THIS to match the paired sensor node (1-9)
#define MIN_REFRESH_MS  5000  // don't redraw faster than this even if data floods in
#define WIFI_CHANNEL    1     // must match the hub's AP channel

// ── E-paper wiring ────────────────────────────────────────────────────────────

#define EPD_CS    3
#define EPD_DC    4
#define EPD_RES   8
#define EPD_BUSY  7
#define EPD_MOSI  5
#define EPD_SCK   6

GxEPD2_BW<GxEPD2_370_GDEY037T03, GxEPD2_370_GDEY037T03::HEIGHT> display(
  GxEPD2_370_GDEY037T03(EPD_CS, EPD_DC, EPD_RES, EPD_BUSY)
);

// ── Packet definitions (must match counter_sensor_v1_5.ino) ──────────────────

// Sensor → Hub / Display
typedef struct __attribute__((packed)) {
  uint8_t  cubicle_id;
  uint32_t count;
} CountPacket;

// Hub / Display → Sensor
typedef struct __attribute__((packed)) {
  uint8_t command;    // 0x01 = reset this node, 0xFE = poll, 0xFF = reset all
  uint8_t target_id;  // cubicle id, or 0 = all
} CommandPacket;

uint8_t BROADCAST_MAC[] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};

// ── Seven-segment digit rendering ────────────────────────────────────────────

#define MAX_DIGIT_W 100
#define MIN_DIGIT_W 60
#define SEG_GAP     4

const bool SEGMENTS[10][7] = {
  {1,1,1,0,1,1,1}, // 0
  {0,0,1,0,0,1,0}, // 1
  {1,0,1,1,1,0,1}, // 2
  {1,0,1,1,0,1,1}, // 3
  {0,1,1,1,0,1,0}, // 4
  {1,1,0,1,0,1,1}, // 5
  {1,1,0,1,1,1,1}, // 6
  {1,0,1,0,0,1,0}, // 7
  {1,1,1,1,1,1,1}, // 8
  {1,1,1,1,0,1,1}, // 9
};

void drawSegH(int x, int y, int w, int t, uint16_t color) {
  display.fillRect(x + SEG_GAP, y, w - SEG_GAP * 2, t, color);
}

void drawSegV(int x, int y, int h, int t, uint16_t color) {
  display.fillRect(x, y + SEG_GAP, t, h - SEG_GAP * 2, color);
}

void drawDigit(int x, int y, int w, int h, int t, int d) {
  uint16_t ON  = GxEPD_BLACK;
  uint16_t OFF = GxEPD_WHITE;
  const bool* s = SEGMENTS[d];

  drawSegH(x,       y,               w,   t, s[0] ? ON : OFF);
  drawSegV(x,       y,               h/2, t, s[1] ? ON : OFF);
  drawSegV(x+w-t,   y,               h/2, t, s[2] ? ON : OFF);
  drawSegH(x,       y+h/2-t/2,       w,   t, s[3] ? ON : OFF);
  drawSegV(x,       y+h/2,           h/2, t, s[4] ? ON : OFF);
  drawSegV(x+w-t,   y+h/2,           h/2, t, s[5] ? ON : OFF);
  drawSegH(x,       y+h-t,           w,   t, s[6] ? ON : OFF);
}

// Shrinks digit size to fit the 416px-wide panel once the count grows
// past 3 digits, instead of clipping off the screen edge.
void displayCount(uint32_t count) {
  char buf[12];
  snprintf(buf, sizeof(buf), "%lu", (unsigned long)count);
  int numDigits = strlen(buf);

  int digitW = MAX_DIGIT_W;
  while (digitW > MIN_DIGIT_W && (numDigits * digitW + (numDigits - 1) * 8) > 400) {
    digitW -= 5;
  }
  int digitH = digitW * 9 / 5;      // keep the original 100:180 aspect ratio
  int segT   = digitW * 14 / 100;   // keep the original stroke-to-width ratio

  int totalW = numDigits * digitW + (numDigits - 1) * 8;
  int startX = (416 - totalW) / 2;
  int startY = (240 - digitH) / 2;

  display.setFullWindow();
  display.firstPage();
  do {
    display.fillScreen(GxEPD_WHITE);
    for (int i = 0; i < numDigits; i++) {
      drawDigit(startX + i * (digitW + 8), startY, digitW, digitH, segT, buf[i] - '0');
    }
  } while (display.nextPage());
}

// ── ESP-NOW ───────────────────────────────────────────────────────────────────

volatile uint32_t latestCount = 0;
volatile bool     newData     = false;

void onDataReceived(const esp_now_recv_info_t *info, const uint8_t *data, int len) {
  if (len != sizeof(CountPacket)) return;

  CountPacket pkt;
  memcpy(&pkt, data, sizeof(pkt));

  if (pkt.cubicle_id != CUBICLE_ID) return;  // not our door, ignore

  latestCount = pkt.count;
  newData     = true;
}

void pollMySensor() {
  CommandPacket cmd;
  cmd.command   = 0xFE;
  cmd.target_id = CUBICLE_ID;
  esp_now_send(BROADCAST_MAC, (uint8_t *)&cmd, sizeof(cmd));
}

// ── Setup ─────────────────────────────────────────────────────────────────────

uint32_t      shownCount  = UINT32_MAX;  // forces the first draw in loop()
unsigned long lastRefresh = 0;

void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.printf("Counter Display v%s — Cubicle %d\n", VERSION, CUBICLE_ID);

  SPI.begin(EPD_SCK, -1, EPD_MOSI, EPD_CS);
  display.init(115200, true, 2, false);
  display.setRotation(1); // landscape, 416x240

  displayCount(0);
  shownCount = 0;

  WiFi.mode(WIFI_STA);
  esp_wifi_set_channel(WIFI_CHANNEL, WIFI_SECOND_CHAN_NONE);

  if (esp_now_init() != ESP_OK) {
    Serial.println("ESP-NOW init failed.");
    return;
  }
  esp_now_register_recv_cb(onDataReceived);

  // Register broadcast peer so we can send our own poll request
  esp_now_peer_info_t peer = {};
  memcpy(peer.peer_addr, BROADCAST_MAC, 6);
  peer.channel = 1;
  peer.encrypt = false;
  esp_now_add_peer(&peer);

  Serial.println("ESP-NOW ready.");

  delay(500);
  pollMySensor();  // ask our sensor for its current count instead of showing 0
}

// ── Loop ──────────────────────────────────────────────────────────────────────

void loop() {
  if (newData && (millis() - lastRefresh) > MIN_REFRESH_MS) {
    uint32_t count = latestCount;
    newData = false;

    if (count != shownCount) {
      Serial.printf("Cubicle %d — updating display: %u -> %u\n", CUBICLE_ID, shownCount, count);
      displayCount(count);
      shownCount = count;
    }
    lastRefresh = millis();
  }
}

/*
 * FLASH NOTES:
 *   USB CDC on Boot: Enabled
 *   Upload Speed: 921600
 */
