#include <WiFi.h>
#include <HTTPClient.h>

const char* ssid = "your-wifi-ssid";
const char* password = "your-wifi-password";

const String serverUrl = "https://soilservice.zeabur.app/data";

const int sensorPin = 34;
const int pumpPin = 5;

const int DRY_THRESHOLD = 2100;
const int WET_THRESHOLD = 1800;

// Use separate intervals so pump control stays responsive while IoT upload is slower.
const unsigned long WATERING_CHECK_INTERVAL_MS = 1000;
const unsigned long IOT_SEND_INTERVAL_MS = 10000;

bool isWatering = false;
unsigned long lastWateringCheck = 0;
unsigned long lastIotSend = 0;

int readSensorAvg(int pin) {
  // Average several ADC samples to reduce noisy sensor readings.
  int sum = 0;
  for (int i = 0; i < 10; i++) {
    sum += analogRead(pin);
    delay(10);
  }
  return sum / 10;
}

void connectWiFi() {
  // Connect ESP32 to Wi-Fi before sending data to the FastAPI service.
  WiFi.begin(ssid, password);

  Serial.print("Connecting to WiFi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println();
  Serial.print("Connected. IP address: ");
  Serial.println(WiFi.localIP());
}

bool updateWateringState(int moisture) {
  Serial.print("Moisture: ");
  Serial.println(moisture);

  // Start watering only when the soil is drier than the dry threshold.
  if (!isWatering && moisture > DRY_THRESHOLD) {
    Serial.println("Start watering");
    digitalWrite(pumpPin, HIGH);
    isWatering = true;
    return true;
  }

  // Stop watering only after the soil becomes wetter than the wet threshold.
  if (isWatering && moisture < WET_THRESHOLD) {
    Serial.println("Stop watering");
    digitalWrite(pumpPin, LOW);
    isWatering = false;
    return true;
  }

  return false;
}

void sendMoistureData(int moisture) {
  // Reconnect if Wi-Fi drops before sending the HTTP request.
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("WiFi disconnected. Reconnecting...");
    connectWiFi();
  }

  HTTPClient http;
  http.begin(serverUrl);
  http.addHeader("Content-Type", "application/json");

  // Send both the moisture value and whether the pump is currently on.
  String json = "{\"moisture\":" + String(moisture) + ",\"isWatering\":" + String(isWatering ? "true" : "false") + "}";

  int httpResponseCode = http.POST(json);

  Serial.print("Sent IoT data: ");
  Serial.println(json);
  Serial.print("HTTP response: ");
  Serial.println(httpResponseCode);

  http.end();
}

void setup() {
  Serial.begin(115200);
  analogSetAttenuation(ADC_11db);

  pinMode(pumpPin, OUTPUT);
  digitalWrite(pumpPin, LOW);

  connectWiFi();
}

void loop() {
  unsigned long now = millis();

  // Check watering state regularly.
  if (now - lastWateringCheck >= WATERING_CHECK_INTERVAL_MS) {
    int moisture = readSensorAvg(sensorPin);
    bool wateringStateChanged = updateWateringState(moisture);
    lastWateringCheck = now;

    // Send immediately on pump transitions so short watering events are recorded.
    if (wateringStateChanged) {
      sendMoistureData(moisture);
      lastIotSend = now;
    }
  }

  // Upload sensor data less often to avoid too many HTTP requests.
  if (now - lastIotSend >= IOT_SEND_INTERVAL_MS) {
    int moisture = readSensorAvg(sensorPin);
    sendMoistureData(moisture);
    lastIotSend = now;
  }
}
