/*
 * PROJECT: Toilet Homeostat
 * DEVICE:  Counter Sensor Node — cubicle door counter
 * VERSION: 1.5
 *
 * Counts door close events via a mechanical limit switch (V-156-1C25).
 * Saves running total to NVS (survives power loss and reboot).
 * Reports to hub via ESP-NOW on each event.
 * Responds to hub commands: poll, reset single, reset all.
 * Locked to WiFi channel 1 to match hub AP.
 *
 * CHANGED in v1.5: reportCount() now broadcasts instead of unicasting
 * to a hardcoded hub MAC. The hub still receives it exactly as before
 * (ESP-NOW recv doesn't care whether a packet was addressed to it or
 * broadcast), but now this cubicle's paired e-paper display node
 * (counter_display_v1_1.ino, same CUBICLE_ID) can also pick it straight
 * off the air. No MAC address bookkeeping needed for the display pairing,
 * and no more fragility from hardcoding the hub's chip-specific MAC.
 *
 * CONFIGURATION:
 *   CUBICLE_ID: Change per device (1–9) before flashing
 *
 * WIRING:
 *   Limit switch COM → GND
 *   Limit switch NO  → GPIO8 (internal pull-up)
 *   Door closed = switch depressed = GPIO LOW → count event
 */

#include <esp_now.h>
#include <WiFi.h>
#include <Preferences.h>
#include "esp_wifi.h"

// ── Version ───────────────────────────────────────────────────────────────────

#define VERSION        "1.5"

// ── Config ────────────────────────────────────────────────────────────────────

#define CUBICLE_ID     1          // ← CHANGE THIS per device (1–9)
#define SWITCH_PIN     8
#define DEBOUNCE_MS    100
#define CPU_FREQ_MHZ   80

uint8_t BROADCAST_MAC[] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};

// ── Packet definitions ────────────────────────────────────────────────────────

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

// ── State ─────────────────────────────────────────────────────────────────────

Preferences prefs;
uint32_t doorCount = 0;

int lastStableState  = HIGH;
int lastReading      = HIGH;
unsigned long lastChangeTime = 0;

// ── ESP-NOW ───────────────────────────────────────────────────────────────────

void reportCount() {
  CountPacket pkt;
  pkt.cubicle_id = CUBICLE_ID;
  pkt.count      = doorCount;
  esp_now_send(BROADCAST_MAC, (uint8_t *)&pkt, sizeof(pkt));
}

void onDataReceived(const esp_now_recv_info_t *info, const uint8_t *data, int len) {
  if (len != sizeof(CommandPacket)) return;

  CommandPacket cmd;
  memcpy(&cmd, data, sizeof(cmd));

  bool isForMe = (cmd.target_id == CUBICLE_ID || cmd.target_id == 0);

  switch (cmd.command) {

    case 0xFE: // poll — report current count
      if (isForMe) {
        reportCount();
        Serial.printf("Cubicle %d — polled, reported %u\n", CUBICLE_ID, doorCount);
      }
      break;

    case 0x01: // reset specific node
      if (cmd.target_id == CUBICLE_ID) {
        doorCount = 0;
        prefs.putUInt("count", 0);
        Serial.printf("Cubicle %d — reset.\n", CUBICLE_ID);
      }
      break;

    case 0xFF: // reset all
      doorCount = 0;
      prefs.putUInt("count", 0);
      Serial.printf("Cubicle %d — reset all received.\n", CUBICLE_ID);
      break;
  }
}

void onDataSent(const wifi_tx_info_t *info, esp_now_send_status_t status) {
  // Serial.printf("Send %s\n", status == ESP_NOW_SEND_SUCCESS ? "OK" : "FAIL");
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

  // Init WiFi + lock to channel 1 to match hub AP
  WiFi.mode(WIFI_STA);
  esp_wifi_set_channel(1, WIFI_SECOND_CHAN_NONE);

  if (esp_now_init() != ESP_OK) {
    Serial.println("ESP-NOW init failed.");
    return;
  }
  esp_now_register_recv_cb(onDataReceived);
  esp_now_register_send_cb(onDataSent);

  // Register broadcast peer (hub + this cubicle's display both hear it)
  esp_now_peer_info_t peer = {};
  memcpy(peer.peer_addr, BROADCAST_MAC, 6);
  peer.channel = 1;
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
