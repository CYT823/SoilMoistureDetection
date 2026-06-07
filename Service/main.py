import hashlib
import hmac
import time
from typing import Optional

from fastapi import Body, Depends, FastAPI, Header, HTTPException, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from image_processing import process_camera_image
from repositories import (
    ensure_camera_control,
    delete_camera_image,
    get_dashboard_data,
    get_camera_image_blob,
    get_camera_image_records,
    get_device_control,
    get_daily_stats,
    get_latest_camera_image_record,
    get_latest_record,
    get_previous_watering_state,
    get_records_since,
    get_summary_stats,
    get_watering_events_since,
    insert_camera_image,
    insert_sensor_data,
    request_camera_capture,
    update_camera_control,
    update_device_control,
    update_watering_event,
)
from schemas import (
    CameraCaptureRequest,
    CameraControlUpdate,
    CameraControlRecord,
    CameraImageRecord,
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


def has_admin_token(x_admin_token: str | None):
    return bool(settings.admin_token) and hmac.compare_digest(
        x_admin_token or "",
        settings.admin_token,
    )


def is_valid_camera_image_signature(image_id: int, expires: int | None, signature: str | None):
    if not settings.admin_token or not expires or not signature:
        return False
    if expires < int(time.time()):
        return False

    message = f"{image_id}:{expires}".encode("utf-8")
    expected = hmac.new(
        settings.admin_token.encode("utf-8"),
        message,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


def with_camera_image_url(record: dict | None):
    if record is None:
        return None

    return {
        **record,
        "image_url": f"/camera/images/{record['id']}",
    }


def build_processed_camera_image_response(
    image_id: int,
    mirror: bool,
    upscale: int,
    sharpen: bool,
    deband: bool,
):
    image = get_camera_image_blob(image_id)
    if image is None:
        raise HTTPException(status_code=404, detail="Camera image not found")

    try:
        processed_image = process_camera_image(
            image["image_data"],
            mirror=mirror,
            upscale=upscale,
            sharpen=sharpen,
            deband=deband,
        )
    except Exception as error:
        raise HTTPException(status_code=422, detail="Could not process camera image") from error

    return Response(
        content=processed_image,
        media_type="image/jpeg",
        headers={
            "Cache-Control": "private, max-age=300",
            "Content-Disposition": f"inline; filename=esp32cam-{image_id}-processed.jpg",
        },
    )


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


@app.get("/camera/control", response_model=CameraControlRecord)
def get_camera_control_state():
    # ESP32-CAM polls this endpoint for manual capture requests and capture cadence.
    return ensure_camera_control()


@app.post("/camera/capture-request", response_model=CameraControlRecord)
def create_camera_capture_request(
    capture_request: CameraCaptureRequest,
    __: None = Depends(require_admin_token),
):
    # Admin clients can ask the ESP32-CAM to capture on its next poll.
    return request_camera_capture(capture_request.flashEnabled)


@app.patch("/camera/control", response_model=CameraControlRecord)
def patch_camera_control_state(
    control: CameraControlUpdate,
    _: None = Depends(require_admin_token),
):
    # Toggle whether scheduled ESP32-CAM captures should use the onboard flash LED.
    current = ensure_camera_control()
    flash_enabled = (
        control.flashEnabled
        if control.flashEnabled is not None
        else current["flash_enabled"]
    )
    return update_camera_control(flash_enabled)


@app.post("/camera/images")
async def receive_camera_image(
    request: Request,
    image_data: bytes = Body(..., media_type="image/jpeg"),
    capture_type: str = Query("scheduled", pattern="^(scheduled|manual|startup|test)$"),
    request_id: int | None = Query(None, ge=0),
    flash_enabled: bool = Query(False),
    content_type: str | None = Header(default=None),
):
    # ESP32-CAM posts raw JPEG bytes here.
    if not image_data:
        raise HTTPException(status_code=400, detail="Image body is empty")
    if len(image_data) > 4 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Image is too large")

    image_id = insert_camera_image(
        image_data=image_data,
        content_type=content_type or "image/jpeg",
        capture_type=capture_type,
        request_id=request_id,
        flash_enabled=flash_enabled,
    )
    record = get_latest_camera_image_record()

    return {
        "status": "ok",
        "id": image_id,
        "image": with_camera_image_url(record),
    }


@app.get("/camera/images/latest", response_model=Optional[CameraImageRecord])
def get_latest_camera_image(
    request: Request,
    _: None = Depends(require_admin_token),
):
    return with_camera_image_url(get_latest_camera_image_record())


@app.get("/camera/images/latest/processed")
def get_latest_processed_camera_image(
    _: None = Depends(require_admin_token),
    mirror: bool = Query(True),
    upscale: int = Query(2, ge=1, le=4),
    sharpen: bool = Query(True),
    deband: bool = Query(True),
):
    record = get_latest_camera_image_record()
    if record is None:
        raise HTTPException(status_code=404, detail="Camera image not found")

    return build_processed_camera_image_response(
        record["id"],
        mirror=mirror,
        upscale=upscale,
        sharpen=sharpen,
        deband=deband,
    )


@app.get("/camera/images", response_model=list[CameraImageRecord])
def get_camera_images(
    request: Request,
    _: None = Depends(require_admin_token),
    limit: int = Query(12, ge=1, le=50),
):
    return [
        with_camera_image_url(record)
        for record in get_camera_image_records(limit=limit)
    ]


@app.get("/camera/images/{image_id}", name="get_camera_image_file")
def get_camera_image_file(
    image_id: int,
    x_admin_token: str | None = Header(default=None),
    expires: int | None = Query(None),
    signature: str | None = Query(None),
):
    if not has_admin_token(x_admin_token) and not is_valid_camera_image_signature(
        image_id,
        expires,
        signature,
    ):
        raise HTTPException(status_code=401, detail="Invalid camera image token")

    image = get_camera_image_blob(image_id)
    if image is None:
        raise HTTPException(status_code=404, detail="Camera image not found")

    return Response(
        content=image["image_data"],
        media_type=image["content_type"],
        headers={
            "Cache-Control": "public, max-age=300",
            "Content-Disposition": f"inline; filename=esp32cam-{image_id}.jpg",
        },
    )


@app.get("/camera/images/{image_id}/processed", name="get_processed_camera_image_file")
def get_processed_camera_image_file(
    image_id: int,
    x_admin_token: str | None = Header(default=None),
    expires: int | None = Query(None),
    signature: str | None = Query(None),
    mirror: bool = Query(True),
    upscale: int = Query(2, ge=1, le=4),
    sharpen: bool = Query(True),
    deband: bool = Query(True),
):
    if not has_admin_token(x_admin_token) and not is_valid_camera_image_signature(
        image_id,
        expires,
        signature,
    ):
        raise HTTPException(status_code=401, detail="Invalid camera image token")

    return build_processed_camera_image_response(
        image_id,
        mirror=mirror,
        upscale=upscale,
        sharpen=sharpen,
        deband=deband,
    )


@app.delete("/camera/images/{image_id}")
def delete_camera_image_file(
    image_id: int,
    _: None = Depends(require_admin_token),
):
    if not delete_camera_image(image_id):
        raise HTTPException(status_code=404, detail="Camera image not found")

    return {"status": "ok"}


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
