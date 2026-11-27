from datetime import datetime, UTC
from ipaddress import IPv4Address
from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, field_serializer


DeviceType = Literal["router", "switch", "server"]
DeviceStatus = Literal["online", "offline"]


class DeviceCreate(BaseModel):
    device_id: UUID = Field(default_factory=uuid4)
    name: str = Field(min_length=1)
    device_type: DeviceType
    ip_address: IPv4Address
    status: DeviceStatus = "online"

    class Config:
        example = {
            "example": {
                "name": "edge-router-01",
                "device_type": "router",
                "ip_address": "192.168.1.1",
                "status": "online",
            }
        }
        schema_extra = example
        json_schema_extra = example


class DeviceResponse(BaseModel):
    device_id: UUID
    name: str
    device_type: DeviceType
    ip_address: IPv4Address
    status: DeviceStatus


class StatusUpdate(BaseModel):
    status: DeviceStatus

    class Config:
        example = {"example": {"status": "offline"}}
        schema_extra = example
        json_schema_extra = example


class AlertResponse(BaseModel):
    device_id: UUID
    message: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @field_serializer("timestamp")
    def serialize_timestamp(self, value: datetime) -> str:
        return value.isoformat()
