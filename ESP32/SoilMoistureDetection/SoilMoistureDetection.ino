#include <WiFi.h>
#include <HTTPClient.h>
#include <Wire.h>
#include <time.h>
#include "RTClib.h"
#include "Secrets.h"

RTC_DS3231 rtc;

// =====================
// WiFi Config
// =====================

const char* ssid = WIFI_SSID;
const char* password = WIFI_PASSWORD;

const String serverBaseUrl = "https://soilservice.zeabur.app";
const String dataUrl = serverBaseUrl + "/data";
const String controlUrl = serverBaseUrl + "/control";

// =====================
// GPIO Config
// =====================

const int sensorPin = 34;
const int pumpPin = 5;
const int fanPin = 18;

// =====================
// Moisture Threshold
// =====================

const int WATERING_THRESHOLD = 1900;

// =====================
// Timing
// =====================

const unsigned long WATERING_CHECK_INTERVAL_MS = 1000;
const unsigned long IOT_SEND_INTERVAL_MS = 10000;
const unsigned long REMOTE_CONTROL_INTERVAL_MS = 5000;
const unsigned long NTP_SYNC_INTERVAL_MS = 24UL * 60UL * 60UL * 1000UL;
const unsigned long NTP_RETRY_INTERVAL_MS = 10UL * 60UL * 1000UL;
const unsigned long WATERING_DURATION_ABOVE_THRESHOLD_MS = 5000;
const unsigned long WATERING_DURATION_BELOW_THRESHOLD_MS = 10000;

const long GMT_OFFSET_SEC = 8 * 3600;
const int DAYLIGHT_OFFSET_SEC = 0;

// =====================
// State Variables
// =====================

enum RemoteMode {
  MODE_AUTO,
  MODE_FORCE_OFF,
  MODE_FORCE_ON
};

bool isWatering = false;
bool isFanOn = false;

RemoteMode pumpMode = MODE_AUTO;
RemoteMode fanMode = MODE_AUTO;

unsigned long lastWateringCheck = 0;
unsigned long lastIotSend = 0;
unsigned long lastRemoteControlCheck = 0;
unsigned long lastNtpSync = 0;
unsigned long lastNtpSyncAttempt = 0;
unsigned long scheduledWateringStartedAt = 0;
unsigned long scheduledWateringDurationMs = 0;

bool scheduledWateringActive = false;
long lastWateringSlotKey = -1;

// =====================
// Sensor Read
// =====================

int readSensorAvg(int pin) {

  int sum = 0;

  for (int i = 0; i < 10; i++) {
    sum += analogRead(pin);
    delay(10);
  }

  return sum / 10;
}

// =====================
// Time Format
// =====================

String twoDigits(int value) {
  return value < 10 ? "0" + String(value) : String(value);
}

String formatDateTime(DateTime dateTime) {
  return String(dateTime.year()) + "-" +
         twoDigits(dateTime.month()) + "-" +
         twoDigits(dateTime.day()) + " " +
         twoDigits(dateTime.hour()) + ":" +
         twoDigits(dateTime.minute()) + ":" +
         twoDigits(dateTime.second());
}

// =====================
// Time Sync
// =====================

bool syncRtcWithNtp() {
  if (WiFi.status() != WL_CONNECTED) {
    return false;
  }

  configTime(
    GMT_OFFSET_SEC,
    DAYLIGHT_OFFSET_SEC,
    "pool.ntp.org",
    "time.google.com",
    "time.cloudflare.com");

  struct tm timeInfo;
  if (!getLocalTime(&timeInfo, 10000)) {
    Serial.println("NTP sync failed");
    return false;
  }

  rtc.adjust(DateTime(
      timeInfo.tm_year + 1900,
      timeInfo.tm_mon + 1,
      timeInfo.tm_mday,
      timeInfo.tm_hour,
      timeInfo.tm_min,
      timeInfo.tm_sec));

  Serial.print("RTC synced with NTP: ");
  Serial.println(formatDateTime(rtc.now()));

  return true;
}

void ensureTimeSynced() {
  unsigned long nowMillis = millis();
  bool neverSynced = lastNtpSync == 0;
  bool syncDue = neverSynced || nowMillis - lastNtpSync >= NTP_SYNC_INTERVAL_MS;
  bool retryAllowed = lastNtpSyncAttempt == 0 || nowMillis - lastNtpSyncAttempt >= NTP_RETRY_INTERVAL_MS;

  if (syncDue && retryAllowed) {
    lastNtpSyncAttempt = nowMillis;

    if (syncRtcWithNtp()) {
      lastNtpSync = nowMillis;
    }
  }
}

// =====================
// WiFi
// =====================

void connectWiFi() {

  WiFi.begin(ssid, password);

  Serial.print("Connecting to WiFi");

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println();
  Serial.print("Connected. IP: ");
  Serial.println(WiFi.localIP());
}

void ensureWiFiConnected() {
  if (WiFi.status() == WL_CONNECTED) {
    return;
  }

  Serial.println("WiFi disconnected. Reconnecting...");
  connectWiFi();
}

// =====================
// Device Output
// =====================

bool setPumpState(bool turnOn) {
  if (isWatering == turnOn) {
    return false;
  }

  digitalWrite(pumpPin, turnOn ? HIGH : LOW);
  isWatering = turnOn;

  Serial.println(turnOn ? "Pump ON" : "Pump OFF");
  return true;
}

bool setFanState(bool turnOn) {
  if (isFanOn == turnOn) {
    return false;
  }

  digitalWrite(fanPin, turnOn ? HIGH : LOW);
  isFanOn = turnOn;

  Serial.println(turnOn ? "Fan ON" : "Fan OFF");
  return true;
}

// =====================
// Remote Control
// =====================

RemoteMode parseMode(String response, String key, RemoteMode currentMode) {
  response.toLowerCase();

  String keyToken = "\"" + key + "\"";
  int keyIndex = response.indexOf(keyToken);
  if (keyIndex < 0) {
    return currentMode;
  }

  int colonIndex = response.indexOf(":", keyIndex);
  if (colonIndex < 0) {
    return currentMode;
  }

  int valueStart = colonIndex + 1;
  while (valueStart < response.length() && response.charAt(valueStart) == ' ') {
    valueStart++;
  }

  if (response.startsWith("\"on\"", valueStart) || response.startsWith("true", valueStart)) {
    return MODE_FORCE_ON;
  }

  if (response.startsWith("\"off\"", valueStart) || response.startsWith("false", valueStart)) {
    return MODE_FORCE_OFF;
  }

  if (response.startsWith("\"auto\"", valueStart) || response.startsWith("null", valueStart)) {
    return MODE_AUTO;
  }

  return currentMode;
}

bool applyRemoteMode(RemoteMode mode, bool isPump) {
  if (mode == MODE_FORCE_ON) {
    return isPump ? setPumpState(true) : setFanState(true);
  }

  if (mode == MODE_FORCE_OFF) {
    return isPump ? setPumpState(false) : setFanState(false);
  }

  return false;
}

bool fetchRemoteControl() {
  ensureWiFiConnected();

  HTTPClient http;
  http.setTimeout(3000);
  http.begin(controlUrl);

  int httpResponseCode = http.GET();
  if (httpResponseCode != HTTP_CODE_OK) {
    Serial.print("Remote control unavailable. HTTP Response: ");
    Serial.println(httpResponseCode);
    http.end();
    return false;
  }

  String response = http.getString();
  http.end();

  RemoteMode nextPumpMode = parseMode(response, "pump", pumpMode);
  RemoteMode nextFanMode = parseMode(response, "fan", fanMode);

  bool changed = false;
  changed = changed || (pumpMode != nextPumpMode);
  changed = changed || (fanMode != nextFanMode);

  pumpMode = nextPumpMode;
  fanMode = nextFanMode;

  changed = applyRemoteMode(pumpMode, true) || changed;
  changed = applyRemoteMode(fanMode, false) || changed;

  Serial.print("Remote control payload: ");
  Serial.println(response);

  return changed;
}

// =====================
// Watering Logic
// =====================

bool isWateringHour(int hour) {
  return hour == 0 || hour == 8 || hour == 16;
}

long wateringSlotKey(DateTime dateTime) {
  return dateTime.year() * 1000000L +
         dateTime.month() * 10000L +
         dateTime.day() * 100L +
         dateTime.hour();
}

bool updateWateringState(int moisture, unsigned long nowMillis) {
  if (pumpMode != MODE_AUTO) {
    scheduledWateringActive = false;
    return applyRemoteMode(pumpMode, true);
  }

  if (scheduledWateringActive) {
    if (nowMillis - scheduledWateringStartedAt >= scheduledWateringDurationMs) {
      scheduledWateringActive = false;
      return setPumpState(false);
    }

    return false;
  }

  DateTime now = rtc.now();
  if (!isWateringHour(now.hour()) || now.minute() != 0) {
    return false;
  }

  long currentSlotKey = wateringSlotKey(now);
  if (currentSlotKey == lastWateringSlotKey) {
    return false;
  }

  lastWateringSlotKey = currentSlotKey;

  scheduledWateringActive = true;
  scheduledWateringStartedAt = nowMillis;
  scheduledWateringDurationMs = moisture >= WATERING_THRESHOLD
                                  ? WATERING_DURATION_ABOVE_THRESHOLD_MS
                                  : WATERING_DURATION_BELOW_THRESHOLD_MS;

  Serial.print("Scheduled watering started for ");
  Serial.print(scheduledWateringDurationMs / 1000);
  Serial.println(" seconds");
  return setPumpState(true);
}

// =====================
// Fan Schedule
// =====================

bool shouldFanRun(int hour) {

  // 10:00 ~ 12:00
  if (hour >= 10 && hour < 12) {
    return true;
  }

  // 15:00 ~ 17:00
  if (hour >= 15 && hour < 17) {
    return true;
  }

  // 20:00 ~ 22:00
  if (hour >= 20 && hour < 22) {
    return true;
  }

  return false;
}

// =====================
// Fan Control
// =====================

bool updateFanState() {
  if (fanMode != MODE_AUTO) {
    return applyRemoteMode(fanMode, false);
  }

  DateTime now = rtc.now();
  return setFanState(shouldFanRun(now.hour()));
}

// =====================
// IoT Upload
// =====================

void sendMoistureData(int moisture) {
  ensureWiFiConnected();

  DateTime now = rtc.now();
  String createdAt = formatDateTime(now);

  HTTPClient http;
  http.setTimeout(5000);
  http.begin(dataUrl);
  http.addHeader("Content-Type", "application/json");

  String json = String("{") +
                "\"moisture\":" + String(moisture) + "," +
                "\"isWatering\":" + String(isWatering ? "true" : "false") + "," +
                "\"isFanOn\":" + String(isFanOn ? "true" : "false") + "," +
                "\"createdAt\":\"" + createdAt + "\"" +
                "}";

  int httpResponseCode = http.POST(json);

  Serial.println(json);

  Serial.print("HTTP Response: ");
  Serial.println(httpResponseCode);

  http.end();
}

// =====================
// Setup
// =====================

void setup() {

  Serial.begin(115200);

  pinMode(pumpPin, OUTPUT);
  pinMode(fanPin, OUTPUT);

  digitalWrite(pumpPin, LOW);
  digitalWrite(fanPin, LOW);

  // RTC
  if (!rtc.begin()) {

    Serial.println("RTC not found");

    while (1)
      ;
  }

  if (rtc.lostPower()) {
    Serial.println("RTC lost power");
  }

  connectWiFi();

  lastNtpSyncAttempt = millis();
  if (syncRtcWithNtp()) {
    lastNtpSync = millis();
  }

  Serial.println("System Started");
}

// =====================
// Main Loop
// =====================

void loop() {

  unsigned long nowMillis = millis();

  ensureTimeSynced();

  // ===== Remote Control Check =====

  if (nowMillis - lastRemoteControlCheck >= REMOTE_CONTROL_INTERVAL_MS) {
    bool remoteChanged = fetchRemoteControl();
    lastRemoteControlCheck = nowMillis;

    if (remoteChanged) {
      int moisture = readSensorAvg(sensorPin);
      sendMoistureData(moisture);
      lastIotSend = nowMillis;
    }
  }

  // ===== Moisture Check =====

  if (nowMillis - lastWateringCheck >= WATERING_CHECK_INTERVAL_MS) {

    int moisture = readSensorAvg(sensorPin);

    Serial.print("Moisture: ");
    Serial.println(moisture);

    bool wateringChanged = updateWateringState(moisture, nowMillis);
    bool fanChanged = updateFanState();

    lastWateringCheck = nowMillis;

    // Upload immediately if state changes.
    if (wateringChanged || fanChanged) {

      sendMoistureData(moisture);

      lastIotSend = nowMillis;
    }
  }

  // ===== Regular IoT Upload =====

  if (nowMillis - lastIotSend >= IOT_SEND_INTERVAL_MS) {

    int moisture = readSensorAvg(sensorPin);

    sendMoistureData(moisture);

    lastIotSend = nowMillis;
  }
}
