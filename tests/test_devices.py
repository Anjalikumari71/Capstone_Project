from fastapi.testclient import TestClient

from app import events
from app.main import create_app
from app.models import AlertResponse, DeviceCreate, StatusUpdate
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)


def test_device_lifecycle() -> None:
    client = TestClient(create_app())

    created = client.post(
        "/devices",
        json={
            "name": "sensor-1",
            "device_type": "server",
            "ip_address": "192.168.1.10",
        },
    )
    assert created.status_code == 201
    device = created.json()
    assert device["device_id"]
    assert device["name"] == "sensor-1"
    assert device["device_type"] == "server"
    assert device["ip_address"] == "192.168.1.10"
    assert device["status"] == "online"

    device_id = device["device_id"]
    assert client.get(f"/devices/{device_id}").json()["device_id"] == device_id
    assert len(client.get("/devices").json()) == 1
    updated = client.patch(
        f"/devices/{device_id}/status",
        json={"status": "offline"},
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "offline"


def test_create_requires_device_fields() -> None:
    client = TestClient(create_app())

    response = client.post(
        "/devices",
        json={"name": "sensor-1", "device_type": "server"},
    )

    assert response.status_code == 422


def test_create_rejects_invalid_device_type_and_ipv4() -> None:
    client = TestClient(create_app())

    invalid_type = client.post(
        "/devices",
        json={
            "name": "sensor-1",
            "device_type": "firewall",
            "ip_address": "192.168.1.10",
        },
    )
    invalid_ip = client.post(
        "/devices",
        json={
            "name": "sensor-1",
            "device_type": "router",
            "ip_address": "2001:db8::1",
        },
    )

    assert invalid_type.status_code == 422
    assert invalid_ip.status_code == 422


def test_repository_returns_copies_and_resets_per_instance() -> None:
    repository = InMemoryDeviceRepository()
    created = repository.add_device(
        DeviceCreate(
            name="router-1",
            device_type="router",
            ip_address="192.168.1.1",
        )
    )
    created.name = "changed"
    fetched = repository.get_device(created.device_id)
    assert fetched is not None
    assert fetched.name == "router-1"

    listed = repository.list_devices()
    listed[0].name = "also changed"
    assert repository.get_device(created.device_id).name == "router-1"

    alert = AlertResponse(device_id=created.device_id, message="Device is offline")
    repository.save_alert(alert)
    alert.message = "changed"
    saved_alerts = repository.list_alerts()
    assert saved_alerts[0].message == "Device is offline"
    saved_alerts[0].message = "also changed"
    assert repository.list_alerts()[0].message == "Device is offline"

    assert InMemoryDeviceRepository().list_devices() == []
    assert InMemoryDeviceRepository().list_alerts() == []


def test_service_register_detects_duplicate_device_ids() -> None:
    service = DeviceService(InMemoryDeviceRepository())
    payload = DeviceCreate(
        name="router-1",
        device_type="router",
        ip_address="192.168.1.1",
    )
    service.register(payload)

    try:
        service.register(payload)
    except DeviceAlreadyExistsError:
        pass
    else:
        raise AssertionError("Expected duplicate device registration to fail")


def test_offline_alert_hook_only_runs_on_online_to_offline_transition(
    monkeypatch,
) -> None:
    service = DeviceService(InMemoryDeviceRepository())
    calls = []
    monkeypatch.setattr(
        events,
        "create_offline_alert",
        lambda repository, device_id: calls.append((repository, device_id)),
    )
    initially_offline = DeviceCreate(
        name="router-1",
        device_type="router",
        ip_address="192.168.1.1",
        status="offline",
    )
    offline_device = service.register(initially_offline)
    assert calls == []
    service.update_status(
        offline_device.device_id,
        StatusUpdate(status="offline"),
    )
    assert calls == []

    online_device = service.register(
        DeviceCreate(
            name="server-1",
            device_type="server",
            ip_address="192.168.1.2",
        )
    )
    service.update_status(
        online_device.device_id,
        StatusUpdate(status="offline"),
    )
    service.update_status(
        online_device.device_id,
        StatusUpdate(status="offline"),
    )
    assert len(calls) == 1
    assert isinstance(calls[0][0], InMemoryDeviceRepository)
    assert calls[0][1] == online_device.device_id


def test_offline_transition_creates_one_utc_alert() -> None:
    client = TestClient(create_app())

    initially_offline = client.post(
        "/devices",
        json={
            "name": "router-offline",
            "device_type": "router",
            "ip_address": "192.168.1.1",
            "status": "offline",
        },
    )
    assert initially_offline.status_code == 201
    assert client.get("/alerts").json() == []

    registered = client.post(
        "/devices",
        json={
            "name": "server-online",
            "device_type": "server",
            "ip_address": "192.168.1.2",
        },
    )
    assert registered.status_code == 201
    device_id = registered.json()["device_id"]

    for _ in range(2):
        response = client.patch(
            f"/devices/{device_id}/status",
            json={"status": "offline"},
        )
        assert response.status_code == 200

    alerts = client.get("/alerts").json()
    assert len(alerts) == 1
    assert alerts[0]["device_id"] == device_id
    assert f"Device {device_id} went offline." == alerts[0]["message"]
    assert alerts[0]["timestamp"].endswith("+00:00")


def test_service_get_and_update_status_raise_for_missing_device() -> None:
    service = DeviceService(InMemoryDeviceRepository())
    missing_id = DeviceCreate(
        name="router-1",
        device_type="router",
        ip_address="192.168.1.1",
    ).device_id

    for operation in (
        lambda: service.get(missing_id),
        lambda: service.update_status(missing_id, StatusUpdate(status="offline")),
    ):
        try:
            operation()
        except DeviceNotFoundError:
            continue
        raise AssertionError("Expected missing device operation to fail")


def test_health_and_openapi_expose_six_requested_endpoints() -> None:
    client = TestClient(create_app())

    assert client.get("/health").json() == {"status": "ok"}

    paths = client.get("/openapi.json").json()["paths"]
    operations = {
        (path, method)
        for path, methods in paths.items()
        for method in methods
    }
    assert operations == {
        ("/devices", "get"),
        ("/devices", "post"),
        ("/devices/{device_id}", "get"),
        ("/devices/{device_id}/status", "patch"),
        ("/alerts", "get"),
        ("/health", "get"),
    }

    schemas = client.get("/openapi.json").json()["components"]["schemas"]
    assert schemas["DeviceCreate"]["example"] == {
        "name": "edge-router-01",
        "device_type": "router",
        "ip_address": "192.168.1.1",
        "status": "online",
    }
    assert schemas["StatusUpdate"]["example"] == {"status": "offline"}

    assert "409" in paths["/devices"]["post"]["responses"]
    assert "404" in paths["/devices/{device_id}"]["get"]["responses"]
    assert "404" in paths["/devices/{device_id}/status"]["patch"]["responses"]
    assert paths["/devices"]["post"]["responses"]["201"]
    assert paths["/devices/{device_id}/status"]["patch"]["responses"]["200"]
