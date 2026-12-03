/*
 * PROJECT: Toilet Homeostat
 * DEVICE:  Counter Hub (Node 10) — wall powered
 * VERSION: 1.1
 *
 * Listens for ESP-NOW packets from the 9 cubicle sensor nodes.
 * Updates a running tally per cubicle.
 * Runs a WiFi access point — connect to "ToiletHomeostat" and
 * browse to 192.168.4.1 to see the dashboard.
 *
 * CONFIGURATION:
 *   AP_SSID / AP_PASS: access point name and password
 *   To switch to ANU-Secure instead: comment out AP block,
 *   uncomment WPA2-Enterprise block below.
 *
 * WIRING:
 *   USB power only — no sensors
 *
 * FIRST THING TO DO:
 *   Flash this, open serial monitor, copy the MAC address printed at boot.
 *   Paste it into AGGREGATOR_MAC in counter_sensor_v1_0.ino for all 9 nodes.
 */

#include <esp_now.h>
#include <WiFi.h>
#include <WebServer.h>

// ── Version ───────────────────────────────────────────────────────────────────

#define VERSION "1.1"

// ── AP config (active) ────────────────────────────────────────────────────────

#define AP_SSID  "ToiletHomeostat"
#define AP_PASS  "CHANGE_ME_8+"        // min 8 chars; set to "" for open network

// ── WPA2-Enterprise config (commented out — uncomment to use ANU-Secure) ──────
//
// #include "esp_wpa2.h"
// #include <WiFiClientSecure.h>
// #define WIFI_SSID  "ANU-Secure"
// #define WIFI_USER  "YOUR_UNI_ID@example.edu"
// #define WIFI_PASS  "YOUR_PASSWORD_HERE"

// ── State ─────────────────────────────────────────────────────────────────────

#define NUM_CUBICLES 9

uint32_t counts[NUM_CUBICLES + 1] = {0}; // index 1–9, index 0 unused
unsigned long lastSeen[NUM_CUBICLES + 1] = {0};

WebServer server(80);

// ── ESP-NOW ───────────────────────────────────────────────────────────────────

typedef struct {
  uint8_t  cubicle_id;
  uint32_t count;
} CountPacket;

void onDataReceived(const esp_now_recv_info_t *info, const uint8_t *data, int len) {
  if (len != sizeof(CountPacket)) return;

  CountPacket pkt;
  memcpy(&pkt, data, sizeof(pkt));

  if (pkt.cubicle_id < 1 || pkt.cubicle_id > NUM_CUBICLES) return;

  counts[pkt.cubicle_id]   = pkt.count;
  lastSeen[pkt.cubicle_id] = millis();

  Serial.printf("Received: cubicle %d -> count %u\n", pkt.cubicle_id, pkt.count);
}

// ── Webpage ───────────────────────────────────────────────────────────────────

void handleRoot() {
  uint32_t minCount = UINT32_MAX;
  for (int i = 1; i <= NUM_CUBICLES; i++) {
    if (counts[i] < minCount) minCount = counts[i];
  }

  String html = R"(<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <meta http-equiv="refresh" content="30">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Toilet Homeostat</title>
  <style>
    body { font-family: monospace; background: #111; color: #eee; padding: 2em; max-width: 600px; margin: auto; }
    h1 { font-size: 1.2em; letter-spacing: 0.1em; color: #aaa; margin-bottom: 0.2em; }
    p.sub { color: #555; font-size: 0.8em; margin-top: 0; margin-bottom: 2em; }
    .grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1em; }
    .cubicle { border: 1px solid #333; padding: 1em; text-align: center; border-radius: 4px; }
    .cubicle.least { border-color: #4caf50; background: #1a2e1a; }
    .cubicle .num { font-size: 0.75em; color: #666; }
    .cubicle .count { font-size: 2em; margin: 0.2em 0; }
    .cubicle .label { font-size: 0.7em; color: #555; }
    .cubicle.least .label { color: #4caf50; }
    .footer { margin-top: 2em; font-size: 0.7em; color: #444; }
  </style>
</head>
<body>
  <h1>TOILET HOMEOSTAT</h1>
  <p class="sub">door close events since last reset &mdash; refreshes every 30s</p>
  <div class="grid">
)";

  for (int i = 1; i <= NUM_CUBICLES; i++) {
    bool isLeast    = (counts[i] == minCount);
    bool isAccessible = (i == 9);

    html += "    <div class=\"cubicle";
    if (isLeast) html += " least";
    html += "\">";
    html += "<div class=\"num\">cubicle " + String(i);
    if (isAccessible) html += " &♿";
    html += "</div>";
    html += "<div class=\"count\">" + String(counts[i]) + "</div>";
    html += "<div class=\"label\">";
    if (isLeast) html += "<- least used";
    else html += "&nbsp;";
    html += "</div></div>\n";
  }

  html += R"(  </div>
  <div class="footer">The Homeostat observes. Equilibrium finds itself.</div>
</body>
</html>)";

  server.send(200, "text/html", html);
}

// ── Setup ─────────────────────────────────────────────────────────────────────

void setup() {
  Serial.begin(115200);
  delay(1000);
  Serial.printf("Counter Hub v%s\n", VERSION);

  // ── AP mode (active) ────────────────────────────────────────────────────────
  WiFi.mode(WIFI_AP);
  WiFi.softAP(AP_SSID, AP_PASS);
  Serial.print("Hub MAC: ");
  Serial.println(WiFi.macAddress());
  Serial.print("AP IP:   ");
  Serial.println(WiFi.softAPIP()); // will be 192.168.4.1
  delay(100);  // let AP settle
  Serial.print("Hub MAC: ");
  Serial.println(WiFi.macAddress());
  Serial.printf("Hub MAC: %s\n", WiFi.softAPmacAddress().c_str());

  // ── WPA2-Enterprise mode (commented out) ────────────────────────────────────
  //
  // WiFi.mode(WIFI_STA);
  // Serial.print("Hub MAC: ");
  // Serial.println(WiFi.macAddress());
  // esp_wifi_sta_wpa2_ent_set_identity((uint8_t *)WIFI_USER, strlen(WIFI_USER));
  // esp_wifi_sta_wpa2_ent_set_username((uint8_t *)WIFI_USER, strlen(WIFI_USER));
  // esp_wifi_sta_wpa2_ent_set_password((uint8_t *)WIFI_PASS, strlen(WIFI_PASS));
  // esp_wifi_sta_wpa2_ent_enable();
  // WiFi.begin(WIFI_SSID);
  // Serial.print("Connecting to ANU-Secure");
  // int attempts = 0;
  // while (WiFi.status() != WL_CONNECTED && attempts < 30) {
  //   delay(1000); Serial.print(".");
  //   attempts++;
  // }
  // if (WiFi.status() == WL_CONNECTED) {
  //   Serial.println("\nConnected. IP: " + WiFi.localIP().toString());
  // } else {
  //   Serial.println("\nWiFi failed.");
  // }

  // ── ESP-NOW ─────────────────────────────────────────────────────────────────
  if (esp_now_init() != ESP_OK) {
    Serial.println("ESP-NOW init failed.");
    return;
  }
  esp_now_register_recv_cb(onDataReceived);
  Serial.println("ESP-NOW listening.");

  // ── Web server ──────────────────────────────────────────────────────────────
  server.on("/", handleRoot);
  server.begin();
  Serial.println("Web server started. Browse to http://192.168.4.1");
}

// ── Loop ──────────────────────────────────────────────────────────────────────

void loop() {
  server.handleClient();
}
