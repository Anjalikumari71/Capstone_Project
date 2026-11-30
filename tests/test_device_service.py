from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.models import AlertResponse, DeviceCreate, DeviceResponse
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)


@pytest.fixture
def service() -> DeviceService:
    return DeviceService(InMemoryDeviceRepository())


def make_device(device_id: str = "device-1", status: str = "online") -> DeviceResponse:
    return DeviceResponse(
        device_id=device_id,
        name="Gateway",
        device_type="router",
        ip_address="192.168.1.1",
        status=status,
    )


def test_register_and_list_devices(service: DeviceService) -> None:
    registered = service.register(make_device())

    assert registered.device_id == "device-1"
    assert service.list() == [registered]


def test_register_rejects_duplicate_ids(service: DeviceService) -> None:
    service.register(make_device())

    with pytest.raises(DeviceAlreadyExistsError):
        service.register(make_device())


def test_missing_device_raises_not_found(service: DeviceService) -> None:
    with pytest.raises(DeviceNotFoundError):
        service.get("missing")


def test_initial_offline_registration_does_not_create_alert(service: DeviceService) -> None:
    service.register(make_device(status="offline"))
    service.update_status("device-1", "offline")

    assert service.repository.list_alerts() == []


def test_online_to_offline_transition_creates_one_alert(service: DeviceService) -> None:
    service.register(make_device())
    service.update_status("device-1", "offline")

    alerts = service.repository.list_alerts()
    assert len(alerts) == 1
    assert alerts[0].device_id == "device-1"
    assert "went offline" in alerts[0].message
    assert alerts[0].timestamp.utcoffset().total_seconds() == 0


def test_repeated_offline_update_does_not_create_another_alert(
    service: DeviceService,
) -> None:
    service.register(make_device())
    service.update_status("device-1", "offline")
    service.update_status("device-1", "offline")

    assert len(service.repository.list_alerts()) == 1


def test_device_create_validates_ipv4() -> None:
    with pytest.raises(ValidationError):
        DeviceCreate(name="Gateway", device_type="router", ip_address="999.1.1.1")


def test_device_create_restricts_device_type() -> None:
    with pytest.raises(ValidationError):
        DeviceCreate(name="Gateway", device_type="firewall", ip_address="192.168.1.1")


def test_repository_returns_device_copies_and_is_instance_scoped() -> None:
    repository = InMemoryDeviceRepository()
    device = DeviceResponse(
        device_id="device-1",
        name="Gateway",
        device_type="router",
        ip_address="192.168.1.1",
    )

    added = repository.add_device(device)

    assert added is not device
    assert repository.get_device(device.device_id) is not added
    assert repository.list_devices()[0] is not added
    assert InMemoryDeviceRepository().list_devices() == []


def test_repository_copies_alerts_on_save_and_list() -> None:
    repository = InMemoryDeviceRepository()
    alert = AlertResponse(
        device_id="device-1",
        message="Device offline",
        timestamp=datetime.now(timezone.utc),
    )

    repository.save_alert(alert)
    alert.message = "Changed input"
    listed_alert = repository.list_alerts()[0]
    listed_alert.message = "Changed output"

    assert repository.list_alerts()[0].message == "Device offline"