from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import User
from app.schemas import SubscriptionResponse
from app.services.quota import current_period, get_or_create_usage, get_subscription_or_raise


router = APIRouter(prefix="/subscription", tags=["subscription"])


@router.get("/status", response_model=SubscriptionResponse)
def subscription_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SubscriptionResponse:
    subscription = get_subscription_or_raise(current_user)
    period = current_period()
    usage = get_or_create_usage(db, current_user.company_id, period)
    limit = subscription.plan.monthly_image_limit

    return SubscriptionResponse(
        company_name=current_user.company.name,
        plan_code=subscription.plan.code,
        plan_name=subscription.plan.name,
        status=subscription.status,
        period=period,
        monthly_image_limit=limit,
        used_images=usage.used_images,
        remaining_images=max(0, limit - usage.used_images),
    )
