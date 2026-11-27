from typing import Dict, List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from app.dependencies import get_device_service, get_repository
from app.models import AlertResponse, DeviceCreate, DeviceResponse, StatusUpdate
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceRepository,
    DeviceNotFoundError,
    DeviceService,
)


router = APIRouter()
system_router = APIRouter()


@router.post(
    "",
    response_model=DeviceResponse,
    status_code=status.HTTP_201_CREATED,
    responses={409: {"description": "A device with this ID already exists"}},
)
def create_device(
    payload: DeviceCreate,
    service: DeviceService = Depends(get_device_service),
) -> DeviceResponse:
    try:
        return service.register(payload)
    except DeviceAlreadyExistsError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error


@router.get("", response_model=List[DeviceResponse])
def list_devices(
    service: DeviceService = Depends(get_device_service),
) -> List[DeviceResponse]:
    return service.list()


@router.get(
    "/{device_id}",
    response_model=DeviceResponse,
    responses={404: {"description": "Device not found"}},
)
def get_device(
    device_id: UUID, service: DeviceService = Depends(get_device_service)
) -> DeviceResponse:
    try:
        return service.get(device_id)
    except DeviceNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error


@router.patch(
    "/{device_id}/status",
    response_model=DeviceResponse,
    responses={404: {"description": "Device not found"}},
)
def update_device_status(
    device_id: UUID,
    payload: StatusUpdate,
    service: DeviceService = Depends(get_device_service),
) -> DeviceResponse:
    try:
        return service.update_status(device_id, payload)
    except DeviceNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error


@system_router.get("/alerts", response_model=List[AlertResponse])
def list_alerts(
    repository: DeviceRepository = Depends(get_repository),
) -> List[AlertResponse]:
    return repository.list_alerts()


@system_router.get("/health", response_model=Dict[str, str])
def health() -> Dict[str, str]:
    return {"status": "ok"}
