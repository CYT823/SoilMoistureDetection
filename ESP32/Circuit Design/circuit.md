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

---

# 12. ESP32-CAM Power And Integration

The ESP32-CAM should be powered from 5V, not from the NodeMCU-32S 3V3 pin.
It can share the same 12V adapter if the 12V line is stepped down through an
LM2596 buck converter.

## Recommended Power Path

```text
Adapter 12V+
   ->
1A Fuse
   ->
Breadboard RED Rail (12V+)
   ->
LM2596 IN+

Adapter GND
   ->
Breadboard BLUE Rail (GND)
   ->
LM2596 IN-

LM2596 OUT+
   ->
ESP32-CAM 5V

LM2596 OUT-
   ->
ESP32-CAM GND
```

## Common Ground

```text
NodeMCU-32S GND
   ->
Breadboard BLUE Rail (GND)
   ->
ESP32-CAM GND
```

The NodeMCU-32S and ESP32-CAM do not need a signal wire between them for the
current design. They communicate indirectly through the backend API over WiFi.

## Capacitor

Place the 470uF 16V capacitor across the 12V rail as already shown, or add
another capacitor near the ESP32-CAM 5V/GND input if camera captures cause
brownouts or corrupted images.

## Important Checks

- Adjust LM2596 output to 5.0V with a multimeter before connecting ESP32-CAM.
- Never connect LM2596 OUT+ to ESP32-CAM 3V3.
- Keep all grounds connected together.
- Use short wires for ESP32-CAM 5V and GND where possible.
- The ESP32-CAM onboard flash LED uses GPIO4 and can draw a noticeable current
  spike. If flash captures cause resets or corrupted photos, add a capacitor
  near ESP32-CAM 5V/GND and make sure the LM2596 can supply enough current.
