# Soil Moisture Detection

Smart plant monitoring and environment control system built around an ESP32, soil moisture sensor, pump, fan, web dashboard, backend API, and LINE Bot.

The system reads soil moisture from the ESP32, stores readings in a backend database, visualizes recent trends in the Web dashboard, and allows simple remote control of the pump and fan from both the dashboard and LINE Bot.
An ESP32-CAM can also periodically upload plant photos and accept manual capture requests through the same backend.

## System Overview

```mermaid
flowchart LR
    Sensor[Soil Moisture Sensor] --> ESP32[ESP32]
    RTC[DS3231 RTC] --> ESP32
    ESP32 --> Pump[12V Pump]
    ESP32 --> Fan[12V Fan]
    ESP32 -->|POST readings| Service[FastAPI Service]
    ESP32 -->|GET control state| Service
    Service --> DB[(MySQL)]
    Web[Web Dashboard] -->|read data| Service
    Web -->|login and control| Service
    LineBot[LINE Bot] -->|status, trends, control| Service
    ESP32CAM[ESP32-CAM] -->|POST photos / poll camera control| Service
```

## Main Components

- `ESP32/SoilMoistureDetection/SoilMoistureDetection.ino`
  - Reads soil moisture from GPIO34.
  - Controls pump on GPIO5 and fan on GPIO18.
  - Uses DS3231 RTC for local schedules.
  - Syncs RTC with NTP using Taipei time, UTC+8.
  - Uploads readings to the backend.
  - Polls backend remote-control state.
  - Reads WiFi credentials from a local ignored `Secrets.h` file.

- `ESP32/ESP32CameraMonitor/ESP32CameraMonitor.ino`
  - Periodically captures QVGA JPEG photos from an AI Thinker ESP32-CAM.
  - Uses VGA JPEG when PSRAM is available, with QVGA fallback for stability.
  - Uploads photos to the backend `/camera/images` endpoint.
  - Polls `/camera/control` for manual capture requests from the dashboard or LINE Bot.
  - Supports manual flash captures and optional flash for scheduled captures.
  - Reads WiFi and API base URL from a local ignored `Secrets.h` file.

- `Service/`
  - FastAPI backend for readings, dashboard data, watering events, and remote-control state.
  - Stores data in MySQL.
  - Keeps Taipei wall-clock timestamps.
  - Provides lightweight admin login and token-protected control updates.

- `Web/`
  - Static dashboard using ECharts.
  - Shows latest moisture, pump state, fan state, and recent trend.
  - Loads data manually through the Overview update button after initial load/range switch.
  - Uses backend login before showing remote-control controls.

- `LineBot/`
  - LINE webhook service.
  - Replies with current status, watering history, 24-hour summary, and a compact recent trend chart.
  - Supports pump/fan remote-control commands through the backend API.

- `Docs/`
  - `Docs/experiment-notes.md`: original learning-log README.
  - `ESP32/線路/circuit.md`: circuit wiring reference.

## ESP32 Behavior

The ESP32 runs the local automation loop. Current watering logic is schedule-based:

- Watering slots: `00:00`, `08:00`, `16:00`.
- If raw moisture is `1900` or higher, the pump runs for 5 seconds.
- If raw moisture is below `1900`, the pump runs for 10 seconds.
- Each slot is handled only once.

Fan automation remains schedule-based:

- `10:00-12:00`
- `15:00-17:00`
- `20:00-22:00`

Remote control can override local automatic behavior:

- `auto`: ESP32 uses local schedule logic.
- `on`: device is forced on.
- `off`: device is forced off.

## Moisture Normalization

Raw sensor values are normalized for display:

- `>= 2100` means `0%`.
- `<= 1600` means `100%`.
- Values between `1600` and `2100` are scaled linearly.

This is currently applied in the Web dashboard and LINE Bot so raw data remains available in the database.

## Backend API

Common read endpoints:

```text
GET  /health
GET  /data/latest
GET  /data/range?hours=1&max_points=1000
GET  /stats/summary?hours=1
GET  /stats/daily?days=5
GET  /watering/events?days=5
GET  /control
GET  /camera/control
GET  /camera/images
GET  /camera/images/latest
GET  /camera/images/{image_id}
```

Device endpoints:

```text
POST /camera/images
POST  /auth/login
POST  /camera/capture-request
PUT   /control
PATCH /control
PATCH /camera/control
DELETE /camera/images/{image_id}
```

`PUT /control` and `PATCH /control` require:

```text
X-Admin-Token: <ADMIN_TOKEN>
```

`POST /camera/capture-request` also requires `X-Admin-Token`. The ESP32-CAM
uploads image bytes directly with `Content-Type: image/jpeg`.
`PATCH /camera/control` toggles whether scheduled captures use the ESP32-CAM
flash LED. `Service/camera_schema.sql` includes a daily cleanup event that
deletes camera images older than 7 days.
Camera image listing, latest metadata, raw image reads, and deletion are admin
protected. LINE Bot image replies use short-lived signed image URLs.

This is intentionally lightweight. It prevents casual control from static frontend source code, but it is not a full production security model.

## Web Dashboard Flow

```mermaid
sequenceDiagram
    participant User
    participant Web
    participant Service

    User->>Web: Open dashboard
    Web->>Service: GET latest, range, summary
    Service-->>Web: Overview data
    User->>Web: Switch 1 hour / 5 hours
    Web->>Service: GET selected range
    Service-->>Web: New range data
    User->>Web: Click Update
    Web->>Service: GET latest, range, summary
    Service-->>Web: Refreshed overview
    User->>Web: Login
    Web->>Service: POST /auth/login
    Service-->>Web: Admin token
    User->>Web: Change pump/fan mode
    Web->>Service: PATCH /control with token
```

## LINE Bot Commands

Examples:

```text
help
status
moisture
control
pump on
pump off
pump auto
fan on
fan off
fan auto
watering
trend
summary
```

Chinese command aliases are also supported, such as:

```text
狀態
濕度
控制
水泵 開
水泵 關
水泵 自動
風扇 開
風扇 關
風扇 自動
澆水
趨勢
摘要
```

## Circuit Summary

The hardware design uses a shared 12V rail for pump/fan power and a buck converter for the ESP32.

GPIO summary:

```text
GPIO34 = Soil moisture analog input
GPIO5  = Pump MOSFET gate
GPIO18 = Fan MOSFET gate
GPIO21 = DS3231 SDA
GPIO22 = DS3231 SCL
```

Important wiring notes:

- ESP32 GND, 12V adapter GND, sensor GND, RTC GND, and MOSFET source ground must be common.
- Pump and fan are switched with IRLZ44N MOSFETs.
- Flyback diodes are placed across pump and fan loads.
- LM2596 output must be adjusted to 5V before powering the ESP32 VIN/5V pin.

See `ESP32/線路/circuit.md` for the full wiring reference.

## Environment Variables

ESP32 local secret:

```text
ESP32/SoilMoistureDetection/Secrets.h
```

Create it from:

```text
ESP32/SoilMoistureDetection/Secrets.example.h
```

Service:

For local development, create:

```text
Service/local_config.py
```

from:

```text
Service/local_config.example.py
```

Deployments can use environment variables instead:

```text
MYSQL_HOST
MYSQL_PORT
MYSQL_USER
MYSQL_PASSWORD
MYSQL_DATABASE
CORS_ORIGINS
CORS_METHODS
CORS_HEADERS
ADMIN_USERNAME
ADMIN_PASSWORD
ADMIN_TOKEN
```

LineBot:

For local development, create:

```text
LineBot/local_config.py
```

from:

```text
LineBot/local_config.example.py
```

Deployments can use environment variables instead:

```text
LINE_CHANNEL_SECRET
LINE_CHANNEL_ACCESS_TOKEN
SOIL_API_BASE_URL
SOIL_API_ADMIN_TOKEN
```

`SOIL_API_ADMIN_TOKEN` should match the backend `ADMIN_TOKEN`.

## Data Flow

```mermaid
sequenceDiagram
    participant ESP32
    participant Service
    participant DB as MySQL
    participant Client as Web or LineBot

    ESP32->>Service: POST /data
    Service->>DB: Insert moisture reading
    Service->>DB: Update watering event if pump state changed
    ESP32->>Service: GET /control
    Service-->>ESP32: pump/fan mode
    Client->>Service: GET /data/latest or /data/range
    Service->>DB: Query readings
    Service-->>Client: Dashboard/status data
```

## Development Notes

The original experiment-style project notes were moved to:

```text
Docs/experiment-notes.md
```

They are still useful for setup history, basic ESP32 testing, and hardware learning notes.
