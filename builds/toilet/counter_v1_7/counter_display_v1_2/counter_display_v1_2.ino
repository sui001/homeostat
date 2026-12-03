/*
 * PROJECT: Toilet Homeostat
 * DEVICE:  Counter Display — ESP32-S3 SuperMini + WeAct 3.7" GDEY037T03 e-paper
 * VERSION: 1.2
 *
 * One of these per door, paired 1:1 with a counter_sensor_v1_5.ino node
 * by CUBICLE_ID. Listens on the shared ESP-NOW broadcast and ignores
 * anything that isn't its own cubicle's packet. Fully wireless, no MAC
 * pairing required. See counter_display_v1_1.ino for the original
 * design notes (unchanged in this version).
 *
 * CHANGED in v1.2: replaced the hand-drawn 7-segment digit renderer
 * with U8g2 bitmap fonts (via U8g2_for_Adafruit_GFX), and added a
 * header line above the count: "this door has been closed:"
 *
 * NEW LIBRARY REQUIRED: U8g2_for_Adafruit_GFX (Oliver Kraus / olikraus)
 * — install alongside GxEPD2 and Adafruit GFX.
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
 * LIBRARIES: GxEPD2 by ZinggJM, Adafruit GFX, U8g2_for_Adafruit_GFX
 */

#include <SPI.h>
#include <WiFi.h>
#include <esp_now.h>
#include "esp_wifi.h"
#include <GxEPD2_BW.h>
#include <Adafruit_GFX.h>
#include <U8g2_for_Adafruit_GFX.h>

// ── Version ───────────────────────────────────────────────────────────────────

#define VERSION "1.2"

// ── Config ────────────────────────────────────────────────────────────────────

#define CUBICLE_ID      5     // ← CHANGE THIS to match the paired sensor node (1-9)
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

U8G2_FOR_ADAFRUIT_GFX u8g2Fonts;

// ── Layout ────────────────────────────────────────────────────────────────────

#define PANEL_W       416
#define PANEL_H       240
#define HEADER_TEXT   "this door has been closed:"
#define HEADER_FONT   u8g2_font_helvR14_tf
#define HEADER_Y      36
#define DIVIDER_Y     50

// Numeral font tiers -- logisoso is a clean rounded geometric digit face,
// standard choice for big legible numbers on e-paper. Drop to a smaller
// size as the digit count grows so it still fits the 416px width.
// (Check github.com/olikraus/u8g2/wiki/fntlistall if you want to retune these.)
const uint8_t* fontForDigits(int numDigits) {
  if (numDigits <= 3) return u8g2_font_logisoso92_tn;
  if (numDigits == 4) return u8g2_font_logisoso62_tn;
  return u8g2_font_logisoso46_tn;
}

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

// ── Rendering ─────────────────────────────────────────────────────────────────

void displayCount(uint32_t count) {
  char buf[12];
  snprintf(buf, sizeof(buf), "%lu", (unsigned long)count);
  int numDigits = strlen(buf);

  display.setFullWindow();
  display.firstPage();
  do {
    display.fillScreen(GxEPD_WHITE);

    u8g2Fonts.setFont(HEADER_FONT);
    int headerW = u8g2Fonts.getUTF8Width(HEADER_TEXT);
    u8g2Fonts.setCursor((PANEL_W - headerW) / 2, HEADER_Y);
    u8g2Fonts.print(HEADER_TEXT);

    display.drawLine(60, DIVIDER_Y, PANEL_W - 60, DIVIDER_Y, GxEPD_BLACK);

    u8g2Fonts.setFont(fontForDigits(numDigits));
    int digitsW = u8g2Fonts.getUTF8Width(buf);
    int digitsH = u8g2Fonts.getFontAscent() - u8g2Fonts.getFontDescent();
    int cursorY = DIVIDER_Y + (PANEL_H - DIVIDER_Y + digitsH) / 2;
    u8g2Fonts.setCursor((PANEL_W - digitsW) / 2, cursorY);
    u8g2Fonts.print(buf);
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
  display.setRotation(3); // landscape, 416x240

  u8g2Fonts.begin(display);
  u8g2Fonts.setFontMode(1);              // transparent background
  u8g2Fonts.setFontDirection(0);         // left to right
  u8g2Fonts.setForegroundColor(GxEPD_BLACK);
  u8g2Fonts.setBackgroundColor(GxEPD_WHITE);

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
