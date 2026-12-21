from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_admin_user
from app.models import Company, MonthlyUsage, Plan, Subscription, UsageEvent, User
from app.schemas import (
    AdminCompanyCreate,
    AdminCompanyResponse,
    AdminPasswordReset,
    AdminPlanCreate,
    AdminPlanResponse,
    AdminPlanUpdate,
    AdminSubscriptionResponse,
    AdminSubscriptionUpdate,
    AdminUsageResponse,
    AdminUserCreate,
    AdminUserResponse,
    AdminUserUpdate,
)
from app.security import hash_password
from app.services.quota import current_period


router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(get_current_admin_user)],
)


def normalize_code(value: str) -> str:
    return value.strip().lower()


def normalize_email(value: str) -> str:
    return value.strip().lower()


def normalize_name(value: str) -> str:
    return value.strip()


def get_company_or_404(db: Session, company_id: int) -> Company:
    company = db.get(Company, company_id)
    if company is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Empresa nao encontrada.",
        )
    return company


def get_plan_or_404(db: Session, plan_id: int) -> Plan:
    plan = db.get(Plan, plan_id)
    if plan is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Plano nao encontrado.",
        )
    return plan


def get_user_or_404(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario nao encontrado.",
        )
    return user


def serialize_subscription(subscription: Subscription | None) -> AdminSubscriptionResponse | None:
    if subscription is None:
        return None
    return AdminSubscriptionResponse(
        id=subscription.id,
        plan_id=subscription.plan_id,
        plan_code=subscription.plan.code,
        plan_name=subscription.plan.name,
        monthly_image_limit=subscription.plan.monthly_image_limit,
        status=subscription.status,
        current_period=subscription.current_period,
    )


def serialize_company(company: Company) -> AdminCompanyResponse:
    return AdminCompanyResponse(
        id=company.id,
        name=company.name,
        created_at=company.created_at,
        user_count=len(company.users),
        subscription=serialize_subscription(company.subscription),
    )


def serialize_plan(plan: Plan) -> AdminPlanResponse:
    return AdminPlanResponse(
        id=plan.id,
        code=plan.code,
        name=plan.name,
        monthly_image_limit=plan.monthly_image_limit,
        is_active=plan.is_active,
    )


def serialize_user(user: User) -> AdminUserResponse:
    return AdminUserResponse(
        id=user.id,
        company_id=user.company_id,
        company_name=user.company.name,
        email=user.email,
        name=user.name,
        role=user.role,
        is_active=user.is_active,
        created_at=user.created_at,
    )


def company_name_exists(db: Session, name: str, exclude_company_id: int | None = None) -> bool:
    query = db.query(Company).filter(func.lower(Company.name) == name.lower())
    if exclude_company_id is not None:
        query = query.filter(Company.id != exclude_company_id)
    return query.first() is not None


def plan_code_exists(db: Session, code: str, exclude_plan_id: int | None = None) -> bool:
    query = db.query(Plan).filter(func.lower(Plan.code) == code.lower())
    if exclude_plan_id is not None:
        query = query.filter(Plan.id != exclude_plan_id)
    return query.first() is not None


def email_exists(db: Session, email: str, exclude_user_id: int | None = None) -> bool:
    query = db.query(User).filter(func.lower(User.email) == email.lower())
    if exclude_user_id is not None:
        query = query.filter(User.id != exclude_user_id)
    return query.first() is not None


@router.get("/companies", response_model=list[AdminCompanyResponse])
def list_companies(db: Session = Depends(get_db)) -> list[AdminCompanyResponse]:
    companies = db.query(Company).order_by(Company.name.asc()).all()
    return [serialize_company(company) for company in companies]


@router.post("/companies", response_model=AdminCompanyResponse, status_code=status.HTTP_201_CREATED)
def create_company(payload: AdminCompanyCreate, db: Session = Depends(get_db)) -> AdminCompanyResponse:
    name = normalize_name(payload.name)
    if company_name_exists(db, name):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ja existe uma empresa com esse nome.",
        )

    company = Company(name=name)
    db.add(company)
    db.commit()
    db.refresh(company)
    return serialize_company(company)


@router.delete("/companies/{company_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_company(company_id: int, db: Session = Depends(get_db)) -> None:
    company = get_company_or_404(db, company_id)

    has_users = db.query(User.id).filter(User.company_id == company.id).first() is not None
    if has_users:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Esta empresa possui usuarios. Exclua ou desative os usuarios antes de remover a empresa.",
        )

    has_usage_history = (
        db.query(UsageEvent.id).filter(UsageEvent.company_id == company.id).first() is not None
        or db.query(MonthlyUsage.id).filter(MonthlyUsage.company_id == company.id).first() is not None
    )
    if has_usage_history:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Esta empresa possui historico de uso. Mantenha a empresa cadastrada para preservar o historico.",
        )

    if company.subscription is not None:
        db.delete(company.subscription)

    db.delete(company)
    db.commit()


@router.get("/users", response_model=list[AdminUserResponse])
def list_users(db: Session = Depends(get_db)) -> list[AdminUserResponse]:
    users = db.query(User).join(Company).order_by(Company.name.asc(), User.email.asc()).all()
    return [serialize_user(user) for user in users]


@router.post("/users", response_model=AdminUserResponse, status_code=status.HTTP_201_CREATED)
def create_user(payload: AdminUserCreate, db: Session = Depends(get_db)) -> AdminUserResponse:
    company = get_company_or_404(db, payload.company_id)
    email = normalize_email(payload.email)
    if email_exists(db, email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ja existe um usuario com esse email.",
        )

    user = User(
        company_id=company.id,
        email=email,
        password_hash=hash_password(payload.password),
        name=normalize_name(payload.name),
        role=payload.role,
        is_active=payload.is_active,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return serialize_user(user)


@router.patch("/users/{user_id}", response_model=AdminUserResponse)
def update_user(
    user_id: int,
    payload: AdminUserUpdate,
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db),
) -> AdminUserResponse:
    user = get_user_or_404(db, user_id)
    updates = payload.model_dump(exclude_unset=True)

    if user.id == current_admin.id:
        if updates.get("is_active") is False:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Voce nao pode desativar o proprio usuario admin.",
            )
        if updates.get("role") == "user":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Voce nao pode remover o proprio papel de admin.",
            )

    if "company_id" in updates:
        company = get_company_or_404(db, updates["company_id"])
        user.company_id = company.id
    if "email" in updates and updates["email"] is not None:
        email = normalize_email(updates["email"])
        if email_exists(db, email, exclude_user_id=user.id):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Ja existe outro usuario com esse email.",
            )
        user.email = email
    if "name" in updates and updates["name"] is not None:
        user.name = normalize_name(updates["name"])
    if "role" in updates and updates["role"] is not None:
        user.role = updates["role"]
    if "is_active" in updates and updates["is_active"] is not None:
        user.is_active = updates["is_active"]

    db.commit()
    db.refresh(user)
    return serialize_user(user)


@router.post("/users/{user_id}/reset-password", response_model=AdminUserResponse)
def reset_user_password(
    user_id: int,
    payload: AdminPasswordReset,
    db: Session = Depends(get_db),
) -> AdminUserResponse:
    user = get_user_or_404(db, user_id)
    user.password_hash = hash_password(payload.password)
    db.commit()
    db.refresh(user)
    return serialize_user(user)


@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
    user_id: int,
    current_admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db),
) -> None:
    user = get_user_or_404(db, user_id)

    if user.id == current_admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Voce nao pode excluir o proprio usuario admin.",
        )

    has_usage_history = (
        db.query(UsageEvent.id)
        .filter(UsageEvent.user_id == user.id)
        .first()
        is not None
    )
    if has_usage_history:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Este usuario ja possui historico de uso. Desative o usuario para preservar o historico.",
        )

    db.delete(user)
    db.commit()


@router.get("/plans", response_model=list[AdminPlanResponse])
def list_plans(db: Session = Depends(get_db)) -> list[AdminPlanResponse]:
    plans = db.query(Plan).order_by(Plan.name.asc()).all()
    return [serialize_plan(plan) for plan in plans]


@router.post("/plans", response_model=AdminPlanResponse, status_code=status.HTTP_201_CREATED)
def create_plan(payload: AdminPlanCreate, db: Session = Depends(get_db)) -> AdminPlanResponse:
    code = normalize_code(payload.code)
    if plan_code_exists(db, code):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ja existe um plano com esse codigo.",
        )

    plan = Plan(
        code=code,
        name=normalize_name(payload.name),
        monthly_image_limit=payload.monthly_image_limit,
        is_active=payload.is_active,
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return serialize_plan(plan)


@router.patch("/plans/{plan_id}", response_model=AdminPlanResponse)
def update_plan(
    plan_id: int,
    payload: AdminPlanUpdate,
    db: Session = Depends(get_db),
) -> AdminPlanResponse:
    plan = get_plan_or_404(db, plan_id)
    updates = payload.model_dump(exclude_unset=True)

    if "code" in updates and updates["code"] is not None:
        code = normalize_code(updates["code"])
        if plan_code_exists(db, code, exclude_plan_id=plan.id):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Ja existe outro plano com esse codigo.",
            )
        plan.code = code
    if "name" in updates and updates["name"] is not None:
        plan.name = normalize_name(updates["name"])
    if "monthly_image_limit" in updates and updates["monthly_image_limit"] is not None:
        plan.monthly_image_limit = updates["monthly_image_limit"]
    if "is_active" in updates and updates["is_active"] is not None:
        plan.is_active = updates["is_active"]

    db.commit()
    db.refresh(plan)
    return serialize_plan(plan)


@router.delete("/plans/{plan_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_plan(plan_id: int, db: Session = Depends(get_db)) -> None:
    plan = get_plan_or_404(db, plan_id)
    has_subscriptions = db.query(Subscription.id).filter(Subscription.plan_id == plan.id).first() is not None
    if has_subscriptions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Este plano esta vinculado a uma assinatura. Inative o plano se ele nao deve mais ser vendido.",
        )

    db.delete(plan)
    db.commit()


@router.patch("/companies/{company_id}/subscription", response_model=AdminCompanyResponse)
def update_company_subscription(
    company_id: int,
    payload: AdminSubscriptionUpdate,
    db: Session = Depends(get_db),
) -> AdminCompanyResponse:
    company = get_company_or_404(db, company_id)
    plan = get_plan_or_404(db, payload.plan_id)
    if not plan.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Nao e possivel assinar um plano inativo.",
        )

    if company.subscription is None:
        subscription = Subscription(
            company_id=company.id,
            plan_id=plan.id,
            status=payload.status,
            current_period=current_period(),
        )
        db.add(subscription)
    else:
        company.subscription.plan_id = plan.id
        company.subscription.status = payload.status

    db.commit()
    db.refresh(company)
    return serialize_company(company)


@router.get("/usage", response_model=list[AdminUsageResponse])
def list_usage(
    company_id: int | None = Query(default=None),
    period: str = Query(default_factory=current_period, pattern=r"^\d{4}-\d{2}$"),
    db: Session = Depends(get_db),
) -> list[AdminUsageResponse]:
    companies_query = db.query(Company).order_by(Company.name.asc())
    if company_id is not None:
        companies_query = companies_query.filter(Company.id == company_id)

    rows: list[AdminUsageResponse] = []
    for company in companies_query.all():
        usage = (
            db.query(MonthlyUsage)
            .filter(MonthlyUsage.company_id == company.id, MonthlyUsage.period == period)
            .first()
        )
        used_images = usage.used_images if usage is not None else 0
        plan = company.subscription.plan if company.subscription is not None else None
        monthly_image_limit = plan.monthly_image_limit if plan is not None else 0
        rows.append(
            AdminUsageResponse(
                company_id=company.id,
                company_name=company.name,
                period=period,
                plan_name=plan.name if plan is not None else None,
                monthly_image_limit=monthly_image_limit,
                used_images=used_images,
                remaining_images=max(0, monthly_image_limit - used_images),
            )
        )
    return rows
