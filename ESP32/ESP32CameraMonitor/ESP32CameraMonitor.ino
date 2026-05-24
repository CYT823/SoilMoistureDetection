#include "esp_camera.h"
#include <HTTPClient.h>
#include <WiFi.h>
#include "Secrets.h"

// ESP32-CAM AI Thinker module pin map.
#define PWDN_GPIO_NUM     32
#define RESET_GPIO_NUM    -1
#define XCLK_GPIO_NUM      0
#define SIOD_GPIO_NUM     26
#define SIOC_GPIO_NUM     27

#define Y9_GPIO_NUM       35
#define Y8_GPIO_NUM       34
#define Y7_GPIO_NUM       39
#define Y6_GPIO_NUM       36
#define Y5_GPIO_NUM       21
#define Y4_GPIO_NUM       19
#define Y3_GPIO_NUM       18
#define Y2_GPIO_NUM        5
#define VSYNC_GPIO_NUM    25
#define HREF_GPIO_NUM     23
#define PCLK_GPIO_NUM     22

#define FLASH_LED_GPIO     4

const unsigned long DEFAULT_CAPTURE_INTERVAL_MS = 10UL * 60UL * 1000UL;
const unsigned long CONTROL_POLL_INTERVAL_MS = 5000;
const unsigned long WIFI_RETRY_INTERVAL_MS = 10000;
const framesize_t HIGH_QUALITY_FRAME_SIZE = FRAMESIZE_CIF;
const int HIGH_QUALITY_JPEG_QUALITY = 12;

unsigned long captureIntervalMs = DEFAULT_CAPTURE_INTERVAL_MS;
unsigned long lastCaptureAt = 0;
unsigned long lastControlPollAt = 0;
unsigned long lastWifiAttemptAt = 0;
long lastHandledRequestId = -1;
bool scheduledFlashEnabled = false;

String apiBaseUrl = SOIL_API_BASE_URL;

bool initCamera() {
  camera_config_t config;
  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer = LEDC_TIMER_0;
  config.pin_d0 = Y2_GPIO_NUM;
  config.pin_d1 = Y3_GPIO_NUM;
  config.pin_d2 = Y4_GPIO_NUM;
  config.pin_d3 = Y5_GPIO_NUM;
  config.pin_d4 = Y6_GPIO_NUM;
  config.pin_d5 = Y7_GPIO_NUM;
  config.pin_d6 = Y8_GPIO_NUM;
  config.pin_d7 = Y9_GPIO_NUM;
  config.pin_xclk = XCLK_GPIO_NUM;
  config.pin_pclk = PCLK_GPIO_NUM;
  config.pin_vsync = VSYNC_GPIO_NUM;
  config.pin_href = HREF_GPIO_NUM;
  config.pin_sscb_sda = SIOD_GPIO_NUM;
  config.pin_sscb_scl = SIOC_GPIO_NUM;
  config.pin_pwdn = PWDN_GPIO_NUM;
  config.pin_reset = RESET_GPIO_NUM;
  config.xclk_freq_hz = 10000000;
  config.pixel_format = PIXFORMAT_JPEG;
  config.grab_mode = CAMERA_GRAB_WHEN_EMPTY;
  config.fb_location = CAMERA_FB_IN_DRAM;
  config.frame_size = HIGH_QUALITY_FRAME_SIZE;
  config.jpeg_quality = HIGH_QUALITY_JPEG_QUALITY;
  config.fb_count = 1;

  esp_err_t err = esp_camera_init(&config);
  if (err != ESP_OK) {
    Serial.printf("Camera init failed: 0x%x\n", err);
    return false;
  }

  sensor_t* sensor = esp_camera_sensor_get();
  sensor->set_framesize(sensor, HIGH_QUALITY_FRAME_SIZE);
  sensor->set_brightness(sensor, 0);
  sensor->set_contrast(sensor, 0);
  sensor->set_saturation(sensor, 0);
  sensor->set_gain_ctrl(sensor, 1);
  sensor->set_exposure_ctrl(sensor, 1);
  sensor->set_aec2(sensor, 1);

  Serial.println("Camera init OK. Using stable CIF quality.");
  return true;
}

void connectWiFi() {
  if (WiFi.status() == WL_CONNECTED) {
    return;
  }

  unsigned long now = millis();
  if (lastWifiAttemptAt != 0 && now - lastWifiAttemptAt < WIFI_RETRY_INTERVAL_MS) {
    return;
  }

  lastWifiAttemptAt = now;
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  Serial.print("Connecting to WiFi");
  unsigned long startedAt = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - startedAt < 12000) {
    delay(500);
    Serial.print(".");
  }
  Serial.println();

  if (WiFi.status() == WL_CONNECTED) {
    Serial.print("WiFi connected. IP: ");
    Serial.println(WiFi.localIP());
  } else {
    Serial.println("WiFi connection failed. Will retry.");
  }
}

String buildImageUrl(const char* captureType, long requestId, bool flashEnabled) {
  String url = apiBaseUrl + "/camera/images?capture_type=" + String(captureType);
  url += "&flash_enabled=" + String(flashEnabled ? "true" : "false");
  if (requestId >= 0) {
    url += "&request_id=" + String(requestId);
  }
  return url;
}

bool captureAndUpload(const char* captureType, long requestId, bool flashEnabled) {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("Skip capture upload: WiFi is disconnected.");
    return false;
  }

  if (flashEnabled) {
    Serial.println("Flash enabled for this capture.");
    digitalWrite(FLASH_LED_GPIO, HIGH);
    delay(700);
  }

  camera_fb_t* frame = esp_camera_fb_get();
  if (!frame) {
    Serial.println("Capture failed.");
    digitalWrite(FLASH_LED_GPIO, LOW);
    return false;
  }

  HTTPClient http;
  String url = buildImageUrl(captureType, requestId, flashEnabled);

  http.begin(url);
  http.addHeader("Content-Type", "image/jpeg");
  int responseCode = http.POST(frame->buf, frame->len);

  Serial.printf(
    "Capture upload %s: %u bytes, HTTP %d\n",
    captureType,
    frame->len,
    responseCode);

  http.end();
  esp_camera_fb_return(frame);
  digitalWrite(FLASH_LED_GPIO, LOW);
  return responseCode >= 200 && responseCode < 300;
}

String getJsonValue(const String& json, const String& key) {
  String marker = "\"" + key + "\":";
  int start = json.indexOf(marker);
  if (start < 0) {
    return "";
  }

  start += marker.length();
  while (start < json.length() && json[start] == ' ') {
    start++;
  }

  if (json[start] == '"') {
    int end = json.indexOf('"', start + 1);
    return end < 0 ? "" : json.substring(start + 1, end);
  }

  int end = start;
  while (end < json.length() && json[end] != ',' && json[end] != '}') {
    end++;
  }

  return json.substring(start, end);
}

bool pollCameraControl() {
  if (WiFi.status() != WL_CONNECTED) {
    return false;
  }

  HTTPClient http;
  http.begin(apiBaseUrl + "/camera/control");
  int responseCode = http.GET();

  if (responseCode != 200) {
    Serial.printf("Control poll failed: HTTP %d\n", responseCode);
    http.end();
    return false;
  }

  String payload = http.getString();
  http.end();

  long requestId = getJsonValue(payload, "request_id").toInt();
  unsigned long intervalSeconds = getJsonValue(payload, "capture_interval_seconds").toInt();
  bool captureRequested = getJsonValue(payload, "capture_requested") == "true";
  bool requestedFlashEnabled = getJsonValue(payload, "requested_flash_enabled") == "true";
  scheduledFlashEnabled = getJsonValue(payload, "flash_enabled") == "true";

  if (intervalSeconds > 0) {
    captureIntervalMs = intervalSeconds * 1000UL;
  }

  if (captureRequested && requestId > lastHandledRequestId) {
    Serial.printf("Manual capture request received: %ld\n", requestId);
    if (captureAndUpload("manual", requestId, requestedFlashEnabled)) {
      lastHandledRequestId = requestId;
      lastCaptureAt = millis();
      return true;
    }
  }

  return false;
}

void setup() {
  pinMode(FLASH_LED_GPIO, OUTPUT);
  digitalWrite(FLASH_LED_GPIO, LOW);

  Serial.begin(115200);
  delay(1000);

  Serial.println();
  Serial.println("ESP32-CAM monitor starting...");

  if (!initCamera()) {
    Serial.println("Camera failed. Check camera ribbon, power, and board selection.");
    return;
  }

  connectWiFi();

  if (WiFi.status() == WL_CONNECTED && captureAndUpload("startup", -1, scheduledFlashEnabled)) {
    lastCaptureAt = millis();
  }
}

void loop() {
  connectWiFi();

  unsigned long now = millis();
  bool capturedManually = false;
  if (now - lastControlPollAt >= CONTROL_POLL_INTERVAL_MS) {
    lastControlPollAt = now;
    capturedManually = pollCameraControl();
  }

  now = millis();
  if (!capturedManually && now - lastCaptureAt >= captureIntervalMs) {
    if (captureAndUpload("scheduled", -1, scheduledFlashEnabled)) {
      lastCaptureAt = now;
    }
  }
}
