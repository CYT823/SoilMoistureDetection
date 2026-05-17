# Smart Plant Environment Control System
## Complete Wiring Reference

---

# Components

- 110V AC to 12V DC Adapter
- NodeMCU-32S (ESP32)
- Capacitive Soil Moisture Sensor
- DS3231 RTC Module
- LM2596 Buck Converter
- 12V Peristaltic Pump
- 12V Fan
- 470uF 16V Capacitor
- 1A Fuse
- IRLZ44N MOSFET x2
- 1N4007 Diode x2
- 330Ω Resistor x2

---

# Important Concept

## Breadboard Power Rails

```text
RED Rail  = 12V+
BLUE Rail = GND
```

All devices must share the same GND (Common Ground).

---

# 1. Main Power Input

```text
110V AC → 12V DC Adapter

Adapter 12V+
   ↓
1A Fuse
   ↓
Breadboard RED Rail (12V+)

Adapter GND
   ↓
Breadboard BLUE Rail (GND)
```

---

# 2. Capacitor Connection

```text
470uF 16V Electrolytic Capacitor

Capacitor LONG leg (+)
   ↓
RED Rail (12V+)

Capacitor SHORT leg (-)
   ↓
BLUE Rail (GND)
```

## Important

- The capacitor negative side usually has a white stripe.
- Incorrect polarity may damage the capacitor.

---

# 3. LM2596 Buck Converter

## LM2596 Input

```text
IN+
   ↓
RED Rail (12V+)

IN-
   ↓
BLUE Rail (GND)
```

## LM2596 Output

```text
OUT+
   ↓
ESP32 VIN / 5V Pin

OUT-
   ↓
ESP32 GND
```

## Important

- LM2596 output MUST be adjusted to 5.0V before connecting.
- NEVER connect LM2596 output to ESP32 3V3.

---

# 4. Soil Moisture Sensor

```text
Sensor VCC
   ↓
ESP32 3V3

Sensor GND
   ↓
ESP32 GND

Sensor AOUT
   ↓
ESP32 GPIO34
```

---

# 5. RTC Module (DS3231)

```text
RTC VCC
   ↓
ESP32 3V3

RTC GND
   ↓
ESP32 GND

RTC SDA
   ↓
ESP32 GPIO21

RTC SCL
   ↓
ESP32 GPIO22
```

---

# 6. Pump Control Circuit

## Pump Positive

```text
Pump +
   ↓
RED Rail (12V+)
```

## Pump Negative

```text
Pump -
   ↓
MOSFET #1 Drain

MOSFET #1 Source
   ↓
BLUE Rail (GND)
```

## MOSFET Gate Control

```text
ESP32 GPIO5
   ↓
330Ω Resistor
   ↓
MOSFET #1 Gate
```

---

# 7. Pump Flyback Diode

```text
1N4007 Diode for Pump

Diode WHITE STRIPE side
   ↓
RED Rail (12V+)

Diode other side
   ↓
MOSFET #1 Drain
```

## Important

The diode is connected in REVERSE direction.

---

# 8. Fan Control Circuit

## Fan Positive

```text
Fan +
   ↓
RED Rail (12V+)
```

## Fan Negative

```text
Fan -
   ↓
MOSFET #2 Drain

MOSFET #2 Source
   ↓
BLUE Rail (GND)
```

## MOSFET Gate Control

```text
ESP32 GPIO18
   ↓
330Ω Resistor
   ↓
MOSFET #2 Gate
```

---

# 9. Fan Flyback Diode

```text
1N4007 Diode for Fan

Diode WHITE STRIPE side
   ↓
RED Rail (12V+)

Diode other side
   ↓
MOSFET #2 Drain
```

---

# 10. IRLZ44N MOSFET Pinout

## Important

Face the MOSFET front side (the side with printed text).

```text
LEFT PIN   = Gate
MIDDLE PIN = Drain
RIGHT PIN  = Source
```

---

# 11. System GPIO Summary

```text
GPIO34 = Soil Moisture Sensor
GPIO5  = Pump MOSFET Control
GPIO18 = Fan MOSFET Control
GPIO21 = RTC SDA
GPIO22 = RTC SCL
```
