from typing import Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from repositories import (
    get_dashboard_data,
    get_device_control,
    get_daily_stats,
    get_latest_record,
    get_previous_watering_state,
    get_records_since,
    get_summary_stats,
    get_watering_events_since,
    insert_sensor_data,
    update_device_control,
    update_watering_event,
)
from schemas import (
    DailyStats,
    DeviceControl,
    DeviceControlRecord,
    DeviceControlUpdate,
    LoginRequest,
    LoginResponse,
    MoistureRecord,
    SensorData,
    SummaryStats,
    WateringEvent,
)

app = FastAPI(title="Soil Moisture Detection API")

# CORS lets the Web folder, another localhost port, or another device call this API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=False,
    allow_methods=list(settings.cors_methods),
    allow_headers=list(settings.cors_headers),
    expose_headers=["*"],
    max_age=86400,
)


def require_admin_token(x_admin_token: str | None = Header(default=None)):
    if x_admin_token != settings.admin_token:
        raise HTTPException(status_code=401, detail="Invalid admin token")


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/auth/login", response_model=LoginResponse)
def login(credentials: LoginRequest):
    if (
        credentials.username != settings.admin_username
        or credentials.password != settings.admin_password
    ):
        raise HTTPException(status_code=401, detail="Invalid username or password")

    return {"token": settings.admin_token}


@app.post("/data")
def receive_data(data: SensorData):
    # ESP32 posts moisture readings here.
    previous_watering_state = get_previous_watering_state()
    recorded_at = insert_sensor_data(
        data.moisture,
        data.isWatering,
        data.isFanOn,
        data.createdAt,
    )
    update_watering_event(
        data.isWatering,
        previous_state=previous_watering_state,
        event_time=recorded_at,
    )
    return {"status": "ok"}


@app.get("/control", response_model=DeviceControlRecord)
def get_control_state():
    # ESP32 polls this endpoint to decide whether pump/fan should be auto/on/off.
    return get_device_control()


@app.put("/control", response_model=DeviceControlRecord)
def set_control_state(control: DeviceControl, _: None = Depends(require_admin_token)):
    # Admin clients can force devices on/off or return them to auto mode.
    return update_device_control(control.pump, control.fan)


@app.patch("/control", response_model=DeviceControlRecord)
def patch_control_state(control: DeviceControlUpdate, _: None = Depends(require_admin_token)):
    # Partial update for admin clients that only need to change one device.
    current = get_device_control()
    return update_device_control(
        control.pump if control.pump is not None else current["pump"],
        control.fan if control.fan is not None else current["fan"],
    )


@app.get("/data/latest", response_model=Optional[MoistureRecord])
def get_latest_data():
    # Return the newest reading for dashboard summary cards.
    return get_latest_record()


@app.get("/data/range", response_model=list[MoistureRecord])
def get_data_by_range(
    hours: int = Query(1, ge=1, le=24 * 30),
    max_points: int = Query(2000, ge=100, le=10000),
):
    # General range query for charts: 1 hour, 1 day, 5 days, or future ranges.
    return get_records_since(hours, max_points=max_points)


@app.get("/data/last5days", response_model=list[MoistureRecord])
def get_last_5_days_data():
    # Keep this endpoint for compatibility with the current web dashboard.
    return get_records_since(24 * 5, max_points=2000)


@app.get("/dashboard")
def get_dashboard(
    range_hours: int = Query(1, ge=1, le=24 * 30),
    max_points: int = Query(2000, ge=100, le=10000),
    daily_days: int = Query(5, ge=1, le=90),
):
    # One request for the web dashboard avoids repeated network and DB setup time.
    return get_dashboard_data(range_hours, max_points, daily_days)


@app.get("/watering/events", response_model=list[WateringEvent])
def get_watering_events(days: int = Query(5, ge=1, le=90)):
    # Show exact watering start/end records when the pump state changes.
    return get_watering_events_since(days)


@app.get("/stats/summary", response_model=SummaryStats)
def get_stats_summary(hours: int = Query(24, ge=1, le=24 * 30)):
    # Useful for dashboard cards over a chosen period.
    return get_summary_stats(hours)


@app.get("/stats/daily", response_model=list[DailyStats])
def get_stats_daily(days: int = Query(5, ge=1, le=90)):
    # Useful for bar charts: daily average, min/max moisture, and watering count.
    return get_daily_stats(days)
