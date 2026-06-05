from datetime import datetime

from app.config import Settings
from app.database import SessionLocal
from app.models import Company, Plan, Subscription, User
from app.security import hash_password


def current_period() -> str:
    return datetime.now().strftime("%Y-%m")


def ensure_plans(db) -> dict[str, Plan]:
    plan_specs = {
        "basic": ("Basico", 1000),
        "pro": ("Pro", 4000),
        "enterprise": ("Empresarial", 40000),
    }
    plans: dict[str, Plan] = {}
    for code, (name, monthly_image_limit) in plan_specs.items():
        plan = db.query(Plan).filter(Plan.code == code).first()
        if plan is None:
            plan = Plan(code=code, name=name, monthly_image_limit=monthly_image_limit)
            db.add(plan)
        plans[code] = plan
    db.flush()
    return plans


def bootstrap_database(settings: Settings) -> None:
    db = SessionLocal()
    try:
        plans = ensure_plans(db)

        if not settings.bootstrap_admin_email or not settings.bootstrap_admin_password:
            db.commit()
            return

        company = db.query(Company).filter(Company.name == settings.bootstrap_company_name).first()
        if company is None:
            company = Company(name=settings.bootstrap_company_name)
            db.add(company)
            db.flush()

        plan = plans.get(settings.bootstrap_plan_code) or plans["pro"]
        subscription = db.query(Subscription).filter(Subscription.company_id == company.id).first()
        if subscription is None:
            subscription = Subscription(
                company_id=company.id,
                plan_id=plan.id,
                status="active",
                current_period=current_period(),
            )
            db.add(subscription)

        admin = db.query(User).filter(User.email == settings.bootstrap_admin_email).first()
        if admin is None:
            admin = User(
                company_id=company.id,
                email=settings.bootstrap_admin_email,
                password_hash=hash_password(settings.bootstrap_admin_password),
                name=settings.bootstrap_admin_name,
                role="admin",
            )
            db.add(admin)

        db.commit()
    finally:
        db.close()
