# Soil Moisture Detection Project

This project is a beginner-friendly embedded systems practice project. The goal is to build a small ESP32-based system that can read soil moisture, decide whether the soil is dry, and eventually control a water pump through a MOSFET.

The project is also an AI-cooperated learning log. The README is written to record not only the final result, but also the thinking process: idea exploration, objectives, required tools, unit tests, integration tests, and future improvements.

## 1. Project Idea

The original idea is simple:

- A plant needs water when the soil becomes dry.
- A soil moisture sensor can convert moisture level into an analog value.
- An ESP32 can read that analog value.
- A MOSFET can be used as an electronic switch to control a higher-power load, such as a 12V water pump.
- Later, RTC or IoT features can be added so the system becomes smarter and easier to monitor.

This project is useful for learning several embedded system basics:

- Reading analog sensor data
- Understanding digital output pins
- Controlling external power devices safely
- Separating low-voltage control circuits from higher-current load circuits
- Building a project step by step instead of wiring everything at once

## 2. Learning Objectives

By completing this project, I want to learn:

- How to upload code to an ESP32 with Arduino IDE
- How to use `Serial Monitor` for debugging
- How to read data from a soil moisture sensor
- How to smooth unstable sensor readings by averaging multiple samples
- How to use a GPIO pin as a digital output
- How a MOSFET works as a switch
- How to test each module independently before combining them
- How to design simple unit tests and integration tests for hardware
- How to document an embedded system project clearly

## 3. Current Project Status

Current repository content:

- `SoilMoistureDetection/SoilMoistureDetection.ino`
  - Current sketch toggles GPIO5 every 2 seconds.
  - This is useful for testing whether the ESP32 can control a MOSFET gate or an LED test circuit.
- `readme.md`
  - Project notes and learning roadmap.
- Pinout image folder
  - ESP32 NodeMCU-32S pinout image
  - IRLZ44N MOSFET pinout image

Current code:

```cpp
int mosfetPin = 5;

void setup() {
  pinMode(mosfetPin, OUTPUT);
}

void loop() {
  digitalWrite(mosfetPin, HIGH);
  delay(2000);
  digitalWrite(mosfetPin, LOW);
  delay(2000);
}
```

This means the project is currently at the MOSFET output test stage, not yet at the complete automatic watering stage.

## 4. Hardware List

Required or planned components:

- NodeMCU-32S ESP32 development board
- Capacitive soil moisture sensor
- 12V water pump
- 12V power supply, for example 12V 2A
- LM2596 buck converter, if a lower voltage rail is needed
- IRLZ44N logic-level MOSFET
- Breadboard
- Jumper wires
- USB cable for ESP32 programming
- Optional DS3231 RTC module
- Optional LED and resistor for safe MOSFET testing before using the pump
- Optional flyback diode for pump protection

## 5. Software Tools

Recommended tools:

- Arduino IDE
- ESP32 board package for Arduino IDE
- USB driver for the ESP32 board, if required by the computer
- Serial Monitor in Arduino IDE

ESP32 setup in Arduino IDE:

1. Open Arduino IDE.
2. Go to `File > Preferences`.
3. Add this URL to `Additional Board Manager URLs`:

```text
https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json
```

4. Go to `Tools > Board > Boards Manager`.
5. Search for `esp32`.
6. Install the ESP32 board package.
7. Select a suitable ESP32 board, such as `ESP32 Dev Module`.

## 6. Important Beginner Notes

### Analog Input

The soil moisture sensor outputs a voltage. The ESP32 reads this voltage as a number using `analogRead()`.

For ESP32 analog input:

- Use an ADC-capable pin.
- GPIO34 is a good input-only ADC pin.
- Do not connect a sensor output above 3.3V to an ESP32 input pin.

Example:

```cpp
int sensorPin = 34;

void setup() {
  Serial.begin(115200);
}

void loop() {
  int value = analogRead(sensorPin);
  Serial.println(value);
  delay(200);
}
```

### Digital Output

The ESP32 can output `HIGH` or `LOW` on a GPIO pin.

- `HIGH` means about 3.3V.
- `LOW` means 0V.
- GPIO pins cannot safely power a motor directly.
- A MOSFET is used so the ESP32 controls the pump indirectly.

### MOSFET Switching

The MOSFET works like an electronic switch.

For an N-channel MOSFET such as IRLZ44N:

- Gate: controlled by ESP32 GPIO
- Drain: connected to the negative side of the load
- Source: connected to ground

Typical low-side switch structure:

```text
12V+  -> pump + terminal
pump - terminal -> MOSFET Drain
MOSFET Source -> 12V/ESP32 common GND
ESP32 GPIO5 -> MOSFET Gate
```

Important:

- The ESP32 GND and 12V power supply GND must be connected together.
- Do not connect the pump directly to an ESP32 GPIO pin.
- Use a flyback diode across the pump if the pump is a DC motor.
- Test with an LED first before testing with the real pump.

## 7. Development Process

### Step 1: Confirm ESP32 Upload Works

Goal:

- Verify that code can be uploaded to the ESP32.
- Verify that `Serial Monitor` works.

Test code:

```cpp
void setup() {
  Serial.begin(115200);
}

void loop() {
  Serial.println("Hello ESP32");
  delay(1000);
}
```

Expected result:

- `Hello ESP32` appears once per second in Serial Monitor.

### Step 2: Read Soil Moisture Sensor

Wiring:

```text
Sensor VCC  -> ESP32 3.3V
Sensor GND  -> ESP32 GND
Sensor AOUT -> ESP32 GPIO34
```

Test code:

```cpp
int sensorPin = 34;

void setup() {
  Serial.begin(115200);
}

void loop() {
  int value = analogRead(sensorPin);
  Serial.println(value);
  delay(200);
}
```

Expected result:

- Sensor value changes when the sensor is in dry soil, wet soil, or water.
- The exact number depends on the sensor and environment.

### Step 3: Average Sensor Readings

Sensor readings can jump around. Averaging makes the value more stable.

```cpp
int sensorPin = 34;

void setup() {
  Serial.begin(115200);
}

int readSensorAvg(int pin) {
  int sum = 0;
  for (int i = 0; i < 10; i++) {
    sum += analogRead(pin);
    delay(10);
  }
  return sum / 10;
}

void loop() {
  int value = readSensorAvg(sensorPin);
  Serial.println(value);
  delay(500);
}
```

Calibration notes:

Write down real values from my own sensor:

| Condition | ADC value      |
| --------- | -------------- |
| Dry air   | To be measured |
| Dry soil  | To be measured |
| Wet soil  | To be measured |
| Water     | To be measured |

These values are important because every sensor can behave differently.

### Step 4: Test MOSFET with LED

Before connecting the pump, use an LED as a safer test load.

Current project code already does this kind of output test:

```cpp
int mosfetPin = 5;

void setup() {
  pinMode(mosfetPin, OUTPUT);
}

void loop() {
  digitalWrite(mosfetPin, HIGH);
  delay(2000);
  digitalWrite(mosfetPin, LOW);
  delay(2000);
}
```

Expected result:

- LED turns on for 2 seconds.
- LED turns off for 2 seconds.
- If connected to MOSFET gate, the MOSFET switches on and off.

### Step 5: Test Pump Control

Only test the pump after the LED/MOSFET test works.

Expected result:

- Pump turns on for a short time.
- Pump turns off.
- ESP32 does not reset.
- MOSFET does not become too hot.
- Power supply can provide enough current.

Suggested safe pump test:

```cpp
int pumpPin = 5;

void setup() {
  pinMode(pumpPin, OUTPUT);
}

void loop() {
  digitalWrite(pumpPin, HIGH);
  delay(1000);
  digitalWrite(pumpPin, LOW);
  delay(5000);
}
```

### Step 6: Combine Sensor and Pump

The system should water only when the soil is dry.

Example logic:

- If sensor value is above dry threshold, start watering.
- If sensor value is below wet threshold, stop watering.
- Use two thresholds to avoid rapid on/off switching.

Example:

```cpp
int sensorPin = 34;
int pumpPin = 5;

int DRY_THRESHOLD = 2100;
int WET_THRESHOLD = 1800;

bool isWatering = false;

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
  pinMode(pumpPin, OUTPUT);
  digitalWrite(pumpPin, LOW);
}

void loop() {
  int value = readSensorAvg(sensorPin);
  Serial.println(value);

  if (!isWatering && value > DRY_THRESHOLD) {
    Serial.println("Start watering");
    digitalWrite(pumpPin, HIGH);
    isWatering = true;
  }

  if (isWatering && value < WET_THRESHOLD) {
    Serial.println("Stop watering");
    digitalWrite(pumpPin, LOW);
    isWatering = false;
  }

  delay(1000);
}
```

## 8. IoT

```
#include <WiFi.h>
#include <HTTPClient.h>

const char* ssid = "你的WiFi";
const char* password = "你的密碼";

int sensorPin = 34;

String serverUrl = "http://你的IP:8000/data";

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
  analogSetAttenuation(ADC_11db);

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
```

## 11. Future Improvements

Possible next steps:

- Add DS3231 RTC so watering can be limited to certain times.
- Add Wi-Fi logging through ESP32.
- Send data to a web dashboard or IoT platform.
- Add manual override button.
- Add OLED display for current moisture value.
- Add pump timeout protection.
- Add deep sleep mode to reduce power consumption.
- Replace breadboard wiring with a more stable soldered prototype.

## 12. Project Log

### 2026-05-02

- Started project folder.
- Prepared ESP32 and MOSFET pinout reference images.
- Wrote early notes for ESP32, soil moisture sensor, MOSFET, pump, and RTC.
- Current Arduino sketch tests GPIO5 output by toggling it every 2 seconds.

### 2026-05-03

- Reorganized README into a beginner-friendly learning document.
- Added project idea, objective, hardware list, software setup, development steps, unit tests, integration tests, safety checklist, and future improvements.

## 13. Next Recommended Task

The next practical task is to finish the MOSFET LED test.

After that:

1. Test the soil moisture sensor alone.
2. Record dry and wet ADC values.
3. Test the pump alone through the MOSFET.
4. Combine sensor reading and pump control.
