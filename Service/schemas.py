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
