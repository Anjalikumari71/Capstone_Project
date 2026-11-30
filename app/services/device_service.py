from app.events import DeviceEvent, create_offline_alert, publish
from app.models import DeviceResponse, DeviceStatus
from app.repositories.device_repository import DeviceRepository


class DeviceAlreadyExistsError(Exception):
    pass


class DeviceNotFoundError(Exception):
    pass


class DeviceService:
    def __init__(self, repository: DeviceRepository) -> None:
        self.repository = repository

    def register(self, device: DeviceResponse) -> DeviceResponse:
        if self.repository.get_device(device.device_id) is not None:
            raise DeviceAlreadyExistsError(device.device_id)
        registered = self.repository.add_device(device)
        publish(DeviceEvent("device.created", registered.device_id))
        return registered

    def list(self) -> list[DeviceResponse]:
        return self.repository.list_devices()

    def get(self, device_id: str) -> DeviceResponse:
        device = self.repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(device_id)
        return device

    def update_status(self, device_id: str, status: DeviceStatus) -> DeviceResponse:
        device = self.get(device_id)
        transitioned_offline = device.status == "online" and status == "offline"
        updated = self.repository.update_status(device_id, status)
        if updated is None:
            raise DeviceNotFoundError(device_id)
        if transitioned_offline:
            create_offline_alert(self.repository, device_id)
        publish(DeviceEvent("device.updated", updated.device_id))
        return updated

    def delete_device(self, device_id: str) -> None:
        device = self.repository.delete_device(device_id)
        if device is None:
            raise DeviceNotFoundError(device_id)
        publish(DeviceEvent("device.deleted", device.device_id))