from uuid import uuid4

import pytest

from app.models import DeviceCreate, StatusUpdate
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)


@pytest.fixture
def repository() -> InMemoryDeviceRepository:
    return InMemoryDeviceRepository()


@pytest.fixture
def service(repository: InMemoryDeviceRepository) -> DeviceService:
    return DeviceService(repository)


def make_device(**overrides: object) -> DeviceCreate:
    data: dict[str, object] = {
        "name": "edge-router",
        "device_type": "router",
        "ip_address": "192.168.1.1",
    }
    data.update(overrides)
    return DeviceCreate(**data)


def test_register_device(service: DeviceService) -> None:
    payload = make_device()

    registered = service.register(payload)

    assert registered.device_id == payload.device_id
    assert registered.name == payload.name
    assert registered.status == "online"
    assert service.get(payload.device_id) == registered


def test_register_raises_for_duplicate_device_id(service: DeviceService) -> None:
    payload = make_device()
    service.register(payload)

    with pytest.raises(DeviceAlreadyExistsError):
        service.register(payload)


def test_get_raises_for_missing_device(service: DeviceService) -> None:
    with pytest.raises(DeviceNotFoundError):
        service.get(uuid4())


def test_initial_offline_registration_does_not_create_alert(
    service: DeviceService, repository: InMemoryDeviceRepository
) -> None:
    device = service.register(make_device(status="offline"))

    assert device.status == "offline"
    assert repository.list_alerts() == []


def test_online_to_offline_transition_creates_one_alert(
    service: DeviceService, repository: InMemoryDeviceRepository
) -> None:
    device = service.register(make_device())

    updated = service.update_status(
        device.device_id,
        StatusUpdate(status="offline"),
    )

    alerts = repository.list_alerts()
    assert updated.status == "offline"
    assert len(alerts) == 1
    assert alerts[0].device_id == device.device_id
    assert "went offline" in alerts[0].message
    assert alerts[0].timestamp.utcoffset().total_seconds() == 0


def test_repeated_offline_update_does_not_create_another_alert(
    service: DeviceService, repository: InMemoryDeviceRepository
) -> None:
    device = service.register(make_device())
    service.update_status(device.device_id, StatusUpdate(status="offline"))

    service.update_status(device.device_id, StatusUpdate(status="offline"))

    assert len(repository.list_alerts()) == 1
