from datetime import datetime

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models import MonthlyUsage, Subscription, UsageEvent, User, utc_now


def current_period() -> str:
    return datetime.now().strftime("%Y-%m")


def get_or_create_usage(db: Session, company_id: int, period: str) -> MonthlyUsage:
    usage = (
        db.query(MonthlyUsage)
        .filter(MonthlyUsage.company_id == company_id, MonthlyUsage.period == period)
        .first()
    )
    if usage is not None:
        return usage

    usage = MonthlyUsage(company_id=company_id, period=period, used_images=0)
    db.add(usage)
    db.flush()
    return usage


def get_subscription_or_raise(user: User) -> Subscription:
    subscription = user.company.subscription
    if subscription is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Empresa sem assinatura configurada.",
        )
    if subscription.status != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Assinatura inativa ou bloqueada.",
        )
    return subscription


def reserve_image_quota(db: Session, user: User) -> tuple[MonthlyUsage, int]:
    subscription = get_subscription_or_raise(user)
    period = current_period()
    usage = get_or_create_usage(db, user.company_id, period)
    limit = subscription.plan.monthly_image_limit

    if usage.used_images >= limit:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="Limite mensal de imagens atingido.",
        )

    usage.used_images += 1
    usage.updated_at = utc_now()
    db.flush()
    return usage, limit


def register_usage_event(
    db: Session,
    user: User,
    original_filename: str,
    extracted_code: str | None,
) -> UsageEvent:
    event = UsageEvent(
        company_id=user.company_id,
        user_id=user.id,
        period=current_period(),
        image_count=1,
        original_filename=original_filename,
        extracted_code=extracted_code,
    )
    db.add(event)
    db.flush()
    return event
