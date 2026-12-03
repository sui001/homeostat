/*
 * PROJECT: Toilet Homeostat
 * DEVICE:  Sensor Node — cubicle door counter
 *
 * Counts door close events via a mechanical limit switch (V-156-1C25).
 * Saves running total to NVS (survives power loss and reboot).
 * On each new count, wakes the radio briefly and reports to the
 * aggregator node via ESP-NOW, then kills the radio again.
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

// ── Config ────────────────────────────────────────────────────────────────────

#define CUBICLE_ID      1          // ← CHANGE THIS per device (1–9)
#define SWITCH_PIN      7
#define DEBOUNCE_MS     100
#define CPU_FREQ_MHZ    80

// MAC address of the aggregator node (node 10) — fill this in once you know it
uint8_t AGGREGATOR_MAC[] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF}; // broadcast for now

// ── State ─────────────────────────────────────────────────────────────────────

Preferences prefs;
uint32_t doorCount = 0;

int lastStableState  = HIGH;
int lastReading      = HIGH;
unsigned long lastChangeTime = 0;

// ── ESP-NOW packet ────────────────────────────────────────────────────────────

typedef struct {
  uint8_t  cubicle_id;
  uint32_t count;
} CountPacket;

void reportCount() {
  // Spin up WiFi/ESP-NOW, send, shut back down
  WiFi.mode(WIFI_STA);
  esp_now_init();

  esp_now_peer_info_t peer = {};
  memcpy(peer.peer_addr, AGGREGATOR_MAC, 6);
  peer.channel = 0;
  peer.encrypt = false;
  esp_now_add_peer(&peer);

  CountPacket pkt;
  pkt.cubicle_id = CUBICLE_ID;
  pkt.count      = doorCount;

  esp_now_send(AGGREGATOR_MAC, (uint8_t *)&pkt, sizeof(pkt));
  delay(100); // give it a moment to transmit

  esp_now_deinit();
  WiFi.mode(WIFI_OFF);
}

// ── Setup ─────────────────────────────────────────────────────────────────────

void setup() {
  setCpuFrequencyMhz(CPU_FREQ_MHZ);
  Serial.begin(115200);
  delay(500);

  pinMode(SWITCH_PIN, INPUT_PULLUP);

  // Load saved count from NVS
  prefs.begin("homeostat", false);
  doorCount = prefs.getUInt("count", 0);

  Serial.printf("Cubicle %d online. Stored count: %u\n", CUBICLE_ID, doorCount);

  // Radio off until needed
  WiFi.mode(WIFI_OFF);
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
        prefs.putUInt("count", doorCount); // persist immediately

        Serial.printf("Cubicle %d — door close #%u\n", CUBICLE_ID, doorCount);

        reportCount(); // brief radio burst, then off again
      }
    }
  }
}
