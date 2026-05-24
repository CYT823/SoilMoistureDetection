#include "esp_camera.h"
#include <WiFi.h>
#include <WebServer.h>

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

// Optional: add your WiFi credentials to test the camera from a browser.
// Leave these empty if you only want the Serial Monitor camera test.
const char* WIFI_SSID = "309_2.4G";
const char* WIFI_PASSWORD = "44926588";

WebServer server(80);
unsigned long lastCaptureTestAt = 0;

bool wifiEnabled() {
  return strlen(WIFI_SSID) > 0;
}

void testFlashLed() {
  Serial.println("Testing flash LED on GPIO4...");

  for (int i = 0; i < 3; i++) {
    digitalWrite(FLASH_LED_GPIO, HIGH);
    delay(200);
    digitalWrite(FLASH_LED_GPIO, LOW);
    delay(200);
  }
}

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
  // Conservative clock and frame settings make the first hardware test more stable.
  config.xclk_freq_hz = 10000000;
  config.pixel_format = PIXFORMAT_JPEG;
  config.grab_mode = CAMERA_GRAB_WHEN_EMPTY;
  config.fb_location = CAMERA_FB_IN_DRAM;

  if (psramFound()) {
    config.frame_size = FRAMESIZE_QVGA;
    config.jpeg_quality = 12;
    config.fb_count = 1;
    Serial.println("PSRAM found. Using stable QVGA test frames.");
  } else {
    config.frame_size = FRAMESIZE_QVGA;
    config.jpeg_quality = 12;
    config.fb_count = 1;
    Serial.println("PSRAM not found. Using QVGA test frames.");
  }

  esp_err_t err = esp_camera_init(&config);
  if (err != ESP_OK) {
    Serial.printf("Camera init failed: 0x%x\n", err);
    return false;
  }

  sensor_t* sensor = esp_camera_sensor_get();
  sensor->set_framesize(sensor, FRAMESIZE_QVGA);

  Serial.println("Camera init OK.");
  return true;
}

bool captureOnce() {
  camera_fb_t* frame = esp_camera_fb_get();

  if (!frame) {
    Serial.println("Capture failed.");
    return false;
  }

  Serial.printf(
    "Capture OK: %u bytes, %u x %u\n",
    frame->len,
    frame->width,
    frame->height);

  esp_camera_fb_return(frame);
  return true;
}

void handleRoot() {
  String html = "<!doctype html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'>";
  html += "<title>ESP32-CAM Test</title></head><body>";
  html += "<h1>ESP32-CAM Test</h1>";
  html += "<p>If you can see the image below, WiFi and camera capture are working.</p>";
  html += "<img src='/capture' style='width:100%;max-width:640px'><br>";
  html += "<button onclick='location.reload()'>Capture Again</button>";
  html += "</body></html>";
  server.send(200, "text/html", html);
}

void handleCapture() {
  camera_fb_t* frame = esp_camera_fb_get();

  if (!frame) {
    server.send(500, "text/plain", "Camera capture failed");
    return;
  }

  WiFiClient client = server.client();
  server.sendHeader("Content-Disposition", "inline; filename=capture.jpg");
  server.setContentLength(frame->len);
  server.send(200, "image/jpeg", "");
  client.write(frame->buf, frame->len);
  esp_camera_fb_return(frame);
}

void connectWiFiAndStartServer() {
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  Serial.print("Connecting to WiFi");
  unsigned long startedAt = millis();

  while (WiFi.status() != WL_CONNECTED && millis() - startedAt < 20000) {
    delay(500);
    Serial.print(".");
  }

  Serial.println();

  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("WiFi connection failed. Serial camera test will continue.");
    return;
  }

  server.on("/", handleRoot);
  server.on("/capture", handleCapture);
  server.begin();

  Serial.print("WiFi connected. Open this URL in a browser: http://");
  Serial.println(WiFi.localIP());
}

void setup() {
  pinMode(FLASH_LED_GPIO, OUTPUT);
  digitalWrite(FLASH_LED_GPIO, LOW);

  Serial.begin(115200);
  delay(1000);

  Serial.println();
  Serial.println("ESP32-CAM hardware test starting...");
  testFlashLed();

  if (!initCamera()) {
    Serial.println("Check 5V power, GND, camera ribbon cable, and selected board.");
    return;
  }

  captureOnce();

  if (wifiEnabled()) {
    connectWiFiAndStartServer();
  } else {
    Serial.println("WiFi credentials are empty. Browser test skipped.");
  }
}

void loop() {
  if (WiFi.status() == WL_CONNECTED) {
    server.handleClient();
  }

  if (millis() - lastCaptureTestAt >= 10000) {
    lastCaptureTestAt = millis();
    captureOnce();
  }
}
