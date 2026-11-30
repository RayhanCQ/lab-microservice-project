#include <WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>

const char* WIFI_SSID = "Wokwi-GUEST";
const char* MQTT_HOST = "test.mosquitto.org"; // Ganti dengan broker kampus saat produksi.
const int MQTT_PORT = 1883;
const char* DEVICE_ID = "ESP32-01";
const char* ITEM_ID = "ALAT-001";

WiFiClient wifiClient;
PubSubClient mqtt(wifiClient);
String currentLoanId = "";
bool lastCheckout = HIGH, lastReturn = HIGH;
unsigned long lastPress = 0;

void publishScan(const char* action) {
  StaticJsonDocument<256> doc;
  doc["scan_id"] = String(DEVICE_ID) + "-" + String(millis());
  doc["device_id"] = DEVICE_ID;
  doc["action"] = action;
  doc["item_id"] = ITEM_ID;
  if (String(action) == "checkout") doc["student_id"] = "MHS-001";
  else doc["loan_id"] = currentLoanId;
  char buffer[256];
  serializeJson(doc, buffer);
  mqtt.publish("lab/iot/scans", buffer);
  Serial.println(buffer);
}

void mqttCallback(char* topic, byte* payload, unsigned int length) {
  StaticJsonDocument<384> doc;
  if (deserializeJson(doc, payload, length)) return;
  String topicName = topic;
  if (topicName.startsWith("lab/inventory/")) {
    int available = doc["available"] | 0;
    digitalWrite(2, available > 0 ? HIGH : LOW);
    digitalWrite(15, available > 0 ? LOW : HIGH);
  }
  if (topicName == String("lab/iot/scans/result/") + DEVICE_ID) {
    if (doc["ok"] && doc["action"] == "checkout" && doc["loan_id"].is<const char*>()) currentLoanId = doc["loan_id"].as<String>();
    if (doc["ok"] && doc["action"] == "return") currentLoanId = "";
    Serial.print("Hasil scan: ");
    serializeJson(doc, Serial);
    Serial.println();
  }
}

void reconnectMqtt() {
  while (!mqtt.connected()) {
    if (mqtt.connect(DEVICE_ID)) {
      mqtt.subscribe("lab/inventory/items/ALAT-001/status");
      mqtt.subscribe("lab/iot/scans/result/ESP32-01");
    } else delay(2000);
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(2, OUTPUT); pinMode(15, OUTPUT);
  pinMode(4, INPUT_PULLUP); pinMode(5, INPUT_PULLUP);
  WiFi.begin(WIFI_SSID, "");
  while (WiFi.status() != WL_CONNECTED) delay(250);
  mqtt.setServer(MQTT_HOST, MQTT_PORT);
  mqtt.setCallback(mqttCallback);
}

void loop() {
  if (!mqtt.connected()) reconnectMqtt();
  mqtt.loop();
  bool checkoutPressed = digitalRead(4), returnPressed = digitalRead(5);
  if (millis() - lastPress > 300 && checkoutPressed == LOW && lastCheckout == HIGH) {
    publishScan("checkout"); lastPress = millis();
  }
  if (millis() - lastPress > 300 && returnPressed == LOW && lastReturn == HIGH && currentLoanId.length()) {
    publishScan("return"); lastPress = millis();
  }
  lastCheckout = checkoutPressed; lastReturn = returnPressed;
}
