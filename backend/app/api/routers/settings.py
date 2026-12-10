from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import AdminUser, get_settings_service, require_admin
from app.schemas.settings import SettingsRead, SettingsUpdate
from app.services.settings_service import SettingsService

router = APIRouter(prefix="/settings", tags=["settings"], dependencies=[Depends(require_admin)])

Service = Annotated[SettingsService, Depends(get_settings_service)]


def read_settings(service: SettingsService) -> SettingsRead:
    return SettingsRead(
        pass_threshold=service.pass_threshold(),
        average_strategy=service.average_strategy_name(),
    )


@router.get("")
def get_system_settings(service: Service) -> SettingsRead:
    return read_settings(service)


@router.put("")
def update_system_settings(
    data: SettingsUpdate, service: Service, admin: AdminUser
) -> SettingsRead:
    """Change the pass threshold and the average-grade formula; records who changed them."""
    service.update(data.pass_threshold, data.average_strategy, updated_by=admin)
    return read_settings(service)
