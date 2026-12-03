/*
 * PROJECT: Toilet Homeostat
 * DEVICE:  Counter Sensor Node — cubicle door counter
 * VERSION: 1.1
 *
 * Counts door close events via a mechanical limit switch (V-156-1C25).
 * Saves running total to NVS (survives power loss and reboot).
 * Reports to hub via ESP-NOW on each event.
 * Listens for reset commands from hub via ESP-NOW.
 *
 * CONFIGURATION:
 *   CUBICLE_ID: Change per device (1–9) before flashing
 *
 * WIRING:
 *   Limit switch COM → GND
 *   Limit switch NO  → GPIO7 (internal pull-up)
 *   Door closed = switch depressed = GPIO LOW → count event
 */

#include <esp_now.h>
#include <WiFi.h>
#include <Preferences.h>

// ── Version ───────────────────────────────────────────────────────────────────

#define VERSION         "1.1"

// ── Config ────────────────────────────────────────────────────────────────────

#define CUBICLE_ID      7          // ← CHANGE THIS per device (1–9)
#define SWITCH_PIN      8
#define DEBOUNCE_MS     100
#define CPU_FREQ_MHZ    80

uint8_t HUB_MAC[] = {0xAE, 0x27, 0x6E, 0xAE, 0x09, 0x40};

// ── Packet definitions ────────────────────────────────────────────────────────

// Sensor → Hub
typedef struct {
  uint8_t  cubicle_id;
  uint32_t count;
} CountPacket;

// Hub → Sensor
typedef struct {
  uint8_t  command;    // 0x01 = reset this node, 0xFF = reset all
  uint8_t  target_id;  // cubicle to reset (ignored if command = 0xFF)
} CommandPacket;

// ── State ─────────────────────────────────────────────────────────────────────

Preferences prefs;
uint32_t doorCount = 0;

int lastStableState  = HIGH;
int lastReading      = HIGH;
unsigned long lastChangeTime = 0;

// ── ESP-NOW callbacks ─────────────────────────────────────────────────────────

void onDataReceived(const esp_now_recv_info_t *info, const uint8_t *data, int len) {
  if (len != sizeof(CommandPacket)) return;

  CommandPacket cmd;
  memcpy(&cmd, data, sizeof(cmd));

  bool resetMe = (cmd.command == 0xFF) ||
                 (cmd.command == 0x01 && cmd.target_id == CUBICLE_ID);

  if (resetMe) {
    doorCount = 0;
    prefs.putUInt("count", 0);
    Serial.printf("Cubicle %d — reset by hub.\n", CUBICLE_ID);
  }
}

void onDataSent(const wifi_tx_info_t *info, esp_now_send_status_t status) {
  // Optional: log send success/fail
  // Serial.printf("Send %s\n", status == ESP_NOW_SEND_SUCCESS ? "OK" : "FAIL");
}

// ── Send count to hub ─────────────────────────────────────────────────────────

void reportCount() {
  CountPacket pkt;
  pkt.cubicle_id = CUBICLE_ID;
  pkt.count      = doorCount;
  esp_now_send(HUB_MAC, (uint8_t *)&pkt, sizeof(pkt));
}

// ── Setup ─────────────────────────────────────────────────────────────────────

void setup() {
  setCpuFrequencyMhz(CPU_FREQ_MHZ);
  Serial.begin(115200);
  delay(500);

  Serial.printf("Counter Sensor v%s — Cubicle %d\n", VERSION, CUBICLE_ID);

  pinMode(SWITCH_PIN, INPUT_PULLUP);

  // Load saved count from NVS
  prefs.begin("counter", false);
  doorCount = prefs.getUInt("count", 0);
  Serial.printf("Stored count: %u\n", doorCount);

  // Init WiFi + ESP-NOW (radio stays on)
  WiFi.mode(WIFI_STA);
  if (esp_now_init() != ESP_OK) {
    Serial.println("ESP-NOW init failed.");
    return;
  }
  esp_now_register_recv_cb(onDataReceived);
  esp_now_register_send_cb(onDataSent);

  // Register hub as peer
  esp_now_peer_info_t peer = {};
  memcpy(peer.peer_addr, HUB_MAC, 6);
  peer.channel = 0;
  peer.encrypt = false;
  esp_now_add_peer(&peer);

  Serial.println("ESP-NOW ready.");
}

// ── Loop ──────────────────────────────────────────────────────────────────────

void loop() {
  int reading = digitalRead(SWITCH_PIN);

  if (reading != lastReading) {
    lastChangeTime = millis();
    lastReading = reading;
  }

  if ((millis() - lastChangeTime) > DEBOUNCE_MS) {
    if (reading != lastStableState) {
      lastStableState = reading;

      if (lastStableState == LOW) {
        doorCount++;
        prefs.putUInt("count", doorCount);

        Serial.printf("Cubicle %d — door close #%u\n", CUBICLE_ID, doorCount);

        reportCount();
      }
    }
  }
}
