import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Literal

from app.models import AlertResponse
from app.repositories.device_repository import DeviceRepository


logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class DeviceEvent:
    event_type: Literal["device.created", "device.updated", "device.deleted"]
    device_id: str


def publish(event: DeviceEvent) -> None:
    logger.info("Device event: %s (device_id=%s)", event.event_type, event.device_id)


def create_offline_alert(repository: DeviceRepository, device_id: str) -> None:
    alert = AlertResponse(
        device_id=device_id,
        message=f"Device {device_id} went offline.",
        timestamp=datetime.now(timezone.utc),
    )
    repository.save_alert(alert)