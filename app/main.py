from fastapi import FastAPI

from app.config import DEVICE_REPOSITORY
from app.repositories.device_repository import InMemoryDeviceRepository
from app.routes.devices import router as devices_router, system_router


def create_app(repository_backend: str = DEVICE_REPOSITORY) -> FastAPI:
    if repository_backend not in {"memory", "mysql"}:
        raise ValueError("repository_backend must be either 'memory' or 'mysql'")

    application = FastAPI(title="Device Service")
    repository = InMemoryDeviceRepository()
    application.state.repository_backend = repository_backend
    application.state.device_repository = repository
    application.include_router(devices_router, prefix="/devices", tags=["devices"])
    application.include_router(system_router, tags=["system"])
    return application


app = create_app()
