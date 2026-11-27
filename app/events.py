import logging
from dataclasses import dataclass
from datetime import datetime, UTC
from typing import TYPE_CHECKING, Union
from uuid import UUID

from app.models import AlertResponse

if TYPE_CHECKING:
    from app.repositories.device_repository import InMemoryDeviceRepository


logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class DeviceCreated:
    device_id: UUID


@dataclass(frozen=True)
class DeviceDeleted:
    device_id: UUID


DeviceEvent = Union[DeviceCreated, DeviceDeleted]


def publish(event: DeviceEvent) -> None:
    logger.info("Device event: %s (device_id=%s)", type(event).__name__, event.device_id)


def create_offline_alert(
    repository: "InMemoryDeviceRepository", device_id: UUID
) -> None:
    alert = AlertResponse(
        device_id=device_id,
        message=f"Device {device_id} went offline.",
        timestamp=datetime.now(UTC),
    )
    repository.save_alert(alert)
