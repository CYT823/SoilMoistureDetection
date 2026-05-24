from datetime import date, datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field


class SensorData(BaseModel):
    moisture: int = Field(ge=0)
    isWatering: Optional[bool] = None
    isFanOn: Optional[bool] = None
    createdAt: Optional[datetime] = None


class MoistureRecord(BaseModel):
    id: int
    moisture: int
    is_watering: Optional[bool]
    is_fan_on: Optional[bool]
    created_at: datetime


class DeviceControl(BaseModel):
    pump: Literal["auto", "on", "off"] = "auto"
    fan: Literal["auto", "on", "off"] = "auto"


class DeviceControlUpdate(BaseModel):
    pump: Optional[Literal["auto", "on", "off"]] = None
    fan: Optional[Literal["auto", "on", "off"]] = None


class DeviceControlRecord(DeviceControl):
    updated_at: datetime


class CameraControlRecord(BaseModel):
    capture_requested: bool
    request_id: int
    capture_interval_seconds: int
    flash_enabled: bool
    requested_flash_enabled: bool
    updated_at: datetime
    last_captured_at: Optional[datetime]


class CameraCaptureRequest(BaseModel):
    reason: str = "manual"
    flashEnabled: bool = False


class CameraControlUpdate(BaseModel):
    flashEnabled: Optional[bool] = None


class CameraImageRecord(BaseModel):
    id: int
    image_url: str
    capture_type: str
    request_id: Optional[int]
    flash_enabled: bool
    content_type: str
    image_size: int
    captured_at: datetime


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    token: str


class WateringEvent(BaseModel):
    id: int
    started_at: datetime
    ended_at: Optional[datetime]
    duration_seconds: Optional[int]


class SummaryStats(BaseModel):
    range_hours: int
    reading_count: int
    average_moisture: Optional[float]
    minimum_moisture: Optional[int]
    maximum_moisture: Optional[int]
    latest_moisture: Optional[int]
    watering_call_count: int
    watering_total_seconds: int


class DailyStats(BaseModel):
    record_date: date
    reading_count: int
    average_moisture: Optional[float]
    minimum_moisture: Optional[int]
    maximum_moisture: Optional[int]
    watering_call_count: int
    watering_total_seconds: int
