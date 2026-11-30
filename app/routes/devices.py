from uuid import uuid4

from fastapi import APIRouter, HTTPException, status

from app.models import AlertResponse, DeviceCreate, DeviceResponse, StatusUpdate
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)


router = APIRouter()
repository = InMemoryDeviceRepository()
service = DeviceService(repository)


@router.get("/devices", response_model=list[DeviceResponse], tags=["devices"])
def list_devices() -> list[DeviceResponse]:
    return service.list()


@router.post(
    "/devices",
    response_model=DeviceResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["devices"],
    responses={409: {"description": "A device with this ID already exists"}},
)
def create_device(data: DeviceCreate) -> DeviceResponse:
    device = DeviceResponse(device_id=str(uuid4()), **data.model_dump())
    try:
        return service.register(device)
    except DeviceAlreadyExistsError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Device already exists") from error


@router.get(
    "/devices/{device_id}",
    response_model=DeviceResponse,
    tags=["devices"],
    responses={404: {"description": "Device not found"}},
)
def get_device(device_id: str) -> DeviceResponse:
    try:
        return service.get(device_id)
    except DeviceNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found") from error


@router.patch(
    "/devices/{device_id}/status",
    response_model=DeviceResponse,
    tags=["devices"],
    responses={404: {"description": "Device not found"}},
)
def update_device(device_id: str, data: StatusUpdate) -> DeviceResponse:
    try:
        return service.update_status(device_id, data.status)
    except DeviceNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found") from error


@router.get("/alerts", response_model=list[AlertResponse], tags=["alerts"])
def list_alerts() -> list[AlertResponse]:
    return repository.list_alerts()


@router.get("/health", response_model=dict[str, str], tags=["health"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}