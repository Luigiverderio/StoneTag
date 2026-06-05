from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import User
from app.schemas import ExtractResponse
from app.services.llama_cloud import extract_code_with_llama
from app.services.quota import register_usage_event, reserve_image_quota


router = APIRouter(tags=["extract"])


@router.post("/extract", response_model=ExtractResponse)
def extract(
    image: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExtractResponse:
    usage, limit = reserve_image_quota(db, current_user)
    code = extract_code_with_llama(image)
    register_usage_event(db, current_user, image.filename or "imagem", code)
    db.commit()

    return ExtractResponse(
        codigo=code,
        used_images=usage.used_images,
        remaining_images=max(0, limit - usage.used_images),
        monthly_image_limit=limit,
    )
