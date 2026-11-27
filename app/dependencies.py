from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.repositories.mysql_device_repository import MySqlDeviceRepository
from app.services.device_service import DeviceRepository, DeviceService


def get_repository(
    request: Request, session: Session = Depends(get_db)
) -> DeviceRepository:
    if request.app.state.repository_backend == "mysql":
        return MySqlDeviceRepository(session)
    return request.app.state.device_repository


def get_device_service(
    repository: DeviceRepository = Depends(get_repository),
) -> DeviceService:
    return DeviceService(repository)
