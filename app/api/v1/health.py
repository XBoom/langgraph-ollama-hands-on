from fastapi import APIRouter, Depends

from app.api.deps import settings_dep
from app.core.config import Settings
from app.schemas.chat import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def health(settings: Settings = Depends(settings_dep)) -> HealthResponse:
    return HealthResponse(status="ok", app=settings.app_name)
