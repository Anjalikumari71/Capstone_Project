from copy import deepcopy
from typing import Dict, List, Optional
from uuid import UUID

from app.models import AlertResponse, DeviceCreate, DeviceResponse, DeviceStatus


class InMemoryDeviceRepository:
    """Keep device and alert data in memory for this repository's lifetime."""

    def __init__(self) -> None:
        self._devices: Dict[UUID, DeviceResponse] = {}
        self._alerts: List[AlertResponse] = []

    def add_device(self, payload: DeviceCreate) -> DeviceResponse:
        device = DeviceResponse(**payload.dict())
        self._devices[device.device_id] = deepcopy(device)
        return deepcopy(device)

    def list_devices(self) -> List[DeviceResponse]:
        return deepcopy(list(self._devices.values()))

    def get_device(self, device_id: UUID) -> Optional[DeviceResponse]:
        device = self._devices.get(device_id)
        return deepcopy(device) if device is not None else None

    def delete(self, device_id: UUID) -> bool:
        return self._devices.pop(device_id, None) is not None

    def update_status(
        self, device_id: UUID, device_status: DeviceStatus
    ) -> Optional[DeviceResponse]:
        device = self._devices.get(device_id)
        if device is None:
            return None
        updated_device = deepcopy(device)
        updated_device.status = device_status
        self._devices[device_id] = updated_device
        return deepcopy(updated_device)

    def save_alert(self, alert: AlertResponse) -> AlertResponse:
        self._alerts.append(deepcopy(alert))
        return deepcopy(alert)

    def list_alerts(self) -> List[AlertResponse]:
        return deepcopy(self._alerts)
