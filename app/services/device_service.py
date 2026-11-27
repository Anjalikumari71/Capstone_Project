from typing import List, Optional, Protocol
from uuid import UUID

from app import events
from app.models import (
    AlertResponse,
    DeviceCreate,
    DeviceResponse,
    DeviceStatus,
    StatusUpdate,
)


class DeviceNotFoundError(LookupError):
    def __init__(self, device_id: UUID) -> None:
        super().__init__(f"Device {device_id} was not found")


class DeviceAlreadyExistsError(LookupError):
    def __init__(self, device_id: UUID) -> None:
        super().__init__(f"Device {device_id} already exists")


class DeviceRepository(Protocol):
    def add_device(self, payload: DeviceCreate) -> DeviceResponse: ...

    def list_devices(self) -> List[DeviceResponse]: ...

    def get_device(self, device_id: UUID) -> Optional[DeviceResponse]: ...

    def update_status(
        self, device_id: UUID, device_status: DeviceStatus
    ) -> Optional[DeviceResponse]: ...

    def save_alert(self, alert: AlertResponse) -> AlertResponse: ...

    def list_alerts(self) -> List[AlertResponse]: ...

    def delete(self, device_id: UUID) -> bool: ...


class DeviceService:
    def __init__(self, repository: DeviceRepository) -> None:
        self._repository = repository

    def register(self, payload: DeviceCreate) -> DeviceResponse:
        if self._repository.get_device(payload.device_id) is not None:
            raise DeviceAlreadyExistsError(payload.device_id)
        device = self._repository.add_device(payload)
        events.publish(events.DeviceCreated(device_id=device.device_id))
        return device

    def list(self) -> List[DeviceResponse]:
        return self._repository.list_devices()

    def get(self, device_id: UUID) -> DeviceResponse:
        device = self._repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(device_id)
        return device

    def update_status(
        self, device_id: UUID, payload: StatusUpdate
    ) -> DeviceResponse:
        current_device = self._repository.get_device(device_id)
        if current_device is None:
            raise DeviceNotFoundError(device_id)

        device = self._repository.update_status(device_id, payload.status)
        if device is None:
            raise DeviceNotFoundError(device_id)
        if current_device.status == "online" and device.status == "offline":
            events.create_offline_alert(self._repository, device_id)
        return device

    def delete_device(self, device_id: UUID) -> None:
        if not self._repository.delete(device_id):
            raise DeviceNotFoundError(device_id)
        events.publish(events.DeviceDeleted(device_id=device_id))
