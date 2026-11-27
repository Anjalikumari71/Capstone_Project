from datetime import UTC, datetime
from typing import List, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import Alert as AlertRecord
from app.db.models import Device as DeviceRecord
from app.models import AlertResponse, DeviceCreate, DeviceResponse, DeviceStatus
from app.services.device_service import DeviceAlreadyExistsError


class MySqlDeviceRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add_device(self, payload: DeviceCreate) -> DeviceResponse:
        device = DeviceRecord(
            device_id=payload.device_id,
            name=payload.name,
            device_type=payload.device_type,
            ip_address=str(payload.ip_address),
            status=payload.status,
        )
        try:
            self._session.add(device)
            self._session.commit()
            self._session.refresh(device)
        except IntegrityError as error:
            self._session.rollback()
            raise DeviceAlreadyExistsError(payload.device_id) from error
        except Exception:
            self._session.rollback()
            raise
        return self._to_device_response(device)

    def list_devices(self) -> List[DeviceResponse]:
        try:
            devices = self._session.scalars(select(DeviceRecord)).all()
        except Exception:
            self._session.rollback()
            raise
        return [self._to_device_response(device) for device in devices]

    def get_device(self, device_id: UUID) -> Optional[DeviceResponse]:
        try:
            device = self._session.get(DeviceRecord, device_id)
        except Exception:
            self._session.rollback()
            raise
        return self._to_device_response(device) if device is not None else None

    def update_status(
        self, device_id: UUID, device_status: DeviceStatus
    ) -> Optional[DeviceResponse]:
        try:
            device = self._session.get(DeviceRecord, device_id)
            if device is None:
                return None
            device.status = device_status
            self._session.commit()
            self._session.refresh(device)
        except Exception:
            self._session.rollback()
            raise
        return self._to_device_response(device)

    def save_alert(self, alert: AlertResponse) -> AlertResponse:
        record = AlertRecord(
            device_id=alert.device_id,
            message=alert.message,
            timestamp=alert.timestamp,
        )
        try:
            self._session.add(record)
            self._session.commit()
            self._session.refresh(record)
        except Exception:
            self._session.rollback()
            raise
        return self._to_alert_response(record)

    def list_alerts(self) -> List[AlertResponse]:
        try:
            alerts = self._session.scalars(select(AlertRecord)).all()
        except Exception:
            self._session.rollback()
            raise
        return [self._to_alert_response(alert) for alert in alerts]

    def delete(self, device_id: UUID) -> bool:
        try:
            device = self._session.get(DeviceRecord, device_id)
            if device is None:
                return False
            self._session.delete(device)
            self._session.commit()
        except Exception:
            self._session.rollback()
            raise
        return True

    @staticmethod
    def _to_device_response(device: DeviceRecord) -> DeviceResponse:
        return DeviceResponse(
            device_id=device.device_id,
            name=device.name,
            device_type=device.device_type,
            ip_address=device.ip_address,
            status=device.status,
        )

    @staticmethod
    def _to_alert_response(alert: AlertRecord) -> AlertResponse:
        timestamp = alert.timestamp
        if timestamp.tzinfo is None or timestamp.utcoffset() is None:
            timestamp = timestamp.replace(tzinfo=UTC)
        return AlertResponse(
            device_id=alert.device_id,
            message=alert.message,
            timestamp=timestamp,
        )
