/*
 * PROJECT: Toilet Homeostat
 * DEVICE:  Counter Hub (Node 10) — wall powered
 * VERSION: 1.5
 *
 * Listens for ESP-NOW packets from the 9 cubicle sensor nodes.
 * On boot, broadcasts a poll command so all nodes report immediately.
 * Updates a running tally per cubicle.
 * Runs a WiFi access point — connect to "ToiletHomeostat" and
 * browse to 192.168.4.1 to see the dashboard.
 *
 * Webpage buttons:
 *   Reset Hub         — zeroes hub display only, nodes untouched
 *   Reset All Nodes   — zeroes all node NVS counts + hub display
 *   Reset (per tile)  — zeroes that cubicle's NVS count + hub display for that tile
 *
 * CONFIGURATION:
 *   AP_SSID / AP_PASS: access point name and password
 *   To switch to ANU-Secure: comment out AP block, uncomment WPA2-Enterprise block.
 *
 * WIRING:
 *   USB power only — no sensors
 */

#include <esp_now.h>
#include <WiFi.h>
#include <WebServer.h>

// ── Version ───────────────────────────────────────────────────────────────────

#define VERSION "1.5"

// ── AP config (active) ────────────────────────────────────────────────────────

#define AP_SSID  "ToiletHomeostat"
#define AP_PASS  "CHANGE_ME_8+"

// ── WPA2-Enterprise config (commented out — uncomment to use ANU-Secure) ──────
//
// #include "esp_wpa2.h"
// #include <WiFiClientSecure.h>
// #define WIFI_SSID  "ANU-Secure"
// #define WIFI_USER  "YOUR_UNI_ID@example.edu"
// #define WIFI_PASS  "YOUR_PASSWORD_HERE"

// ── State ─────────────────────────────────────────────────────────────────────

#define NUM_CUBICLES 9

uint32_t counts[NUM_CUBICLES + 1] = {0};
unsigned long lastSeen[NUM_CUBICLES + 1] = {0};

WebServer server(80);

// ── Packet definitions ────────────────────────────────────────────────────────

// Sensor → Hub
typedef struct __attribute__((packed)) {
  uint8_t  cubicle_id;
  uint32_t count;
} CountPacket;

// Hub → Sensor
typedef struct __attribute__((packed)) {
  uint8_t command;    // 0x01 = reset specific, 0xFE = poll, 0xFF = reset all
  uint8_t target_id;  // cubicle id, or 0 = all
} CommandPacket;

// ── ESP-NOW ───────────────────────────────────────────────────────────────────

uint8_t BROADCAST_MAC[] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};

void sendCommand(uint8_t command, uint8_t target_id) {
  CommandPacket cmd;
  cmd.command   = command;
  cmd.target_id = target_id;
  esp_now_send(BROADCAST_MAC, (uint8_t *)&cmd, sizeof(cmd));
}

void pollAllNodes() {
  sendCommand(0xFE, 0);
  Serial.println("Poll broadcast sent.");
}

void onDataReceived(const esp_now_recv_info_t *info, const uint8_t *data, int len) {
  if (len != sizeof(CountPacket)) return;

  CountPacket pkt;
  memcpy(&pkt, data, sizeof(pkt));

  if (pkt.cubicle_id < 1 || pkt.cubicle_id > NUM_CUBICLES) return;

  counts[pkt.cubicle_id]   = pkt.count;
  lastSeen[pkt.cubicle_id] = millis();

  Serial.printf("Received: cubicle %d -> count %u\n", pkt.cubicle_id, pkt.count);
}

// ── Web handlers ──────────────────────────────────────────────────────────────

void redirectHome() {
  server.send(200, "text/html",
    "<html><head><meta http-equiv='refresh' content='0;url=/'></head><body></body></html>");
}

void handleResetHub() {
  for (int i = 1; i <= NUM_CUBICLES; i++) counts[i] = 0;
  Serial.println("Hub counts reset.");
  redirectHome();
}

void handleResetAll() {
  for (int i = 1; i <= NUM_CUBICLES; i++) counts[i] = 0;
  sendCommand(0xFF, 0);
  Serial.println("Reset all nodes sent.");
  redirectHome();
}

void handleResetOne() {
  if (!server.hasArg("id")) { redirectHome(); return; }
  int id = server.arg("id").toInt();
  if (id < 1 || id > NUM_CUBICLES) { redirectHome(); return; }

  counts[id] = 0;
  sendCommand(0x01, id);
  Serial.printf("Reset cubicle %d sent.\n", id);
  redirectHome();
}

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
    .cubicle { border: 1px solid #333; padding: 1em; text-align: center; border-radius: 4px; position: relative; }
    .cubicle.least { border-color: #4caf50; background: #1a2e1a; }
    .cubicle .num { font-size: 0.75em; color: #666; }
    .cubicle .count { font-size: 2em; margin: 0.2em 0; }
    .cubicle .label { font-size: 0.7em; color: #555; }
    .cubicle.least .label { color: #4caf50; }
    .cubicle .reset-one { display: block; margin-top: 0.6em; font-family: monospace;
           font-size: 0.65em; padding: 0.3em 0.6em; border: 1px solid #333;
           background: none; color: #444; cursor: pointer; border-radius: 2px;
           text-decoration: none; }
    .cubicle .reset-one:hover { border-color: #c0392b; color: #c0392b; }
    .controls { margin-top: 2em; display: flex; gap: 1em; flex-wrap: wrap; }
    .btn { font-family: monospace; font-size: 0.85em; padding: 0.6em 1.2em;
           border: 1px solid #555; background: #1a1a1a; color: #aaa;
           cursor: pointer; border-radius: 3px; text-decoration: none; }
    .btn:hover { border-color: #aaa; color: #eee; }
    .btn.danger { border-color: #c0392b; color: #c0392b; }
    .btn.danger:hover { background: #2a1a1a; }
    .footer { margin-top: 2em; font-size: 0.7em; color: #444; }
  </style>
</head>
<body>
  <h1>TOILET HOMEOSTAT</h1>
  <p class="sub">door close events since last reset &mdash; refreshes every 30s</p>
  <div class="grid">
)";

  for (int i = 1; i <= NUM_CUBICLES; i++) {
    bool isLeast      = (counts[i] == minCount);
    bool isAccessible = (i == 9);

    html += "    <div class=\"cubicle";
    if (isLeast) html += " least";
    html += "\">";
    html += "<div class=\"num\">cubicle " + String(i);
    if (isAccessible) html += " ♿";
    html += "</div>";
    html += "<div class=\"count\">" + String(counts[i]) + "</div>";
    html += "<div class=\"label\">";
    if (isLeast) html += "<- least used";
    else html += "&nbsp;";
    html += "</div>";
    html += "<a class=\"reset-one\" href=\"/reset-one?id=" + String(i) + "\">reset</a>";
    html += "</div>\n";
  }

  html += R"(  </div>
  <div class="controls">
    <a class="btn" href="/reset-hub">Reset Hub</a>
    <a class="btn danger" href="/reset-all">Reset All Nodes</a>
  </div>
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
  Serial.printf("Hub MAC: %s\n", WiFi.softAPmacAddress().c_str());
  Serial.printf("AP Channel: %d\n", WiFi.channel());
  Serial.print("AP IP:   ");
  Serial.println(WiFi.softAPIP());

  // ── WPA2-Enterprise mode (commented out) ────────────────────────────────────
  //
  // WiFi.mode(WIFI_STA);
  // Serial.printf("Hub MAC: %s\n", WiFi.macAddress().c_str());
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

  // Register broadcast peer
  esp_now_peer_info_t peer = {};
  memcpy(peer.peer_addr, BROADCAST_MAC, 6);
  peer.channel = 0;
  peer.encrypt = false;
  esp_now_add_peer(&peer);

  Serial.println("ESP-NOW ready.");

  // Poll all nodes on boot
  delay(500);
  pollAllNodes();

  // ── Web server ──────────────────────────────────────────────────────────────
  server.on("/", handleRoot);
  server.on("/reset-hub", handleResetHub);
  server.on("/reset-all", handleResetAll);
  server.on("/reset-one", handleResetOne);
  server.begin();
  Serial.println("Web server started. Browse to http://192.168.4.1");
}

// ── Loop ──────────────────────────────────────────────────────────────────────

void loop() {
  server.handleClient();
}
