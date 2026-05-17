#include <WiFi.h>
#include <HTTPClient.h>

const char* ssid = "your-wifi-ssid";
const char* password = "your-wifi-password";

int sensorPin = 34;

String serverUrl = "192.168.103.169:8000/data";

int readSensorAvg(int pin) {
  int sum = 0;
  for (int i = 0; i < 10; i++) {
    sum += analogRead(pin);
    delay(10);
  }
  return sum / 10;
}

void setup() {
  Serial.begin(115200);

  WiFi.begin(ssid, password);

  Serial.print("Connecting");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println("\nConnected!");
}

void loop() {
  if (WiFi.status() == WL_CONNECTED) {
    HTTPClient http;

    int moisture = readSensorAvg(sensorPin);

    http.begin(serverUrl);
    http.addHeader("Content-Type", "application/json");

    String json = "{\"moisture\":" + String(moisture) + "}";

    int httpResponseCode = http.POST(json);

    Serial.print("Sent: ");
    Serial.println(moisture);
    Serial.print("Response: ");
    Serial.println(httpResponseCode);

    http.end();
  }

  delay(10000);  // 每10秒傳一次
}
