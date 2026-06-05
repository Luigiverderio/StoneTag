from fastapi import APIRouter

from app.config import get_settings
from app.schemas import VersionResponse


router = APIRouter(tags=["version"])


@router.get("/version", response_model=VersionResponse)
def version() -> VersionResponse:
    settings = get_settings()
    return VersionResponse(
        latest_version=settings.app_latest_version,
        minimum_version=settings.app_minimum_version,
        download_url=settings.app_download_url,
    )
