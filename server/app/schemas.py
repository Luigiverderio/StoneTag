from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: int
    email: EmailStr
    name: str
    role: str
    company_id: int
    company_name: str


class SubscriptionResponse(BaseModel):
    company_name: str
    plan_code: str
    plan_name: str
    status: str
    period: str
    monthly_image_limit: int
    used_images: int
    remaining_images: int


class VersionResponse(BaseModel):
    latest_version: str
    minimum_version: str
    download_url: str


class ExtractResponse(BaseModel):
    codigo: str
    used_images: int
    remaining_images: int
    monthly_image_limit: int


class AdminPlanResponse(BaseModel):
    id: int
    code: str
    name: str
    monthly_image_limit: int
    is_active: bool


class AdminPlanCreate(BaseModel):
    code: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=80)
    monthly_image_limit: int = Field(ge=1)
    is_active: bool = True


class AdminPlanUpdate(BaseModel):
    code: str | None = Field(default=None, min_length=1, max_length=40)
    name: str | None = Field(default=None, min_length=1, max_length=80)
    monthly_image_limit: int | None = Field(default=None, ge=1)
    is_active: bool | None = None


class AdminSubscriptionResponse(BaseModel):
    id: int
    plan_id: int
    plan_code: str
    plan_name: str
    monthly_image_limit: int
    status: str
    current_period: str


class AdminCompanyResponse(BaseModel):
    id: int
    name: str
    created_at: datetime
    user_count: int
    subscription: AdminSubscriptionResponse | None


class AdminCompanyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class AdminUserResponse(BaseModel):
    id: int
    company_id: int
    company_name: str
    email: EmailStr
    name: str
    role: str
    is_active: bool
    created_at: datetime


class AdminUserCreate(BaseModel):
    company_id: int
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    name: str = Field(min_length=1, max_length=120)
    role: Literal["admin", "user"] = "user"
    is_active: bool = True


class AdminUserUpdate(BaseModel):
    company_id: int | None = None
    email: EmailStr | None = None
    name: str | None = Field(default=None, min_length=1, max_length=120)
    role: Literal["admin", "user"] | None = None
    is_active: bool | None = None


class AdminPasswordReset(BaseModel):
    password: str = Field(min_length=8, max_length=128)


class AdminSubscriptionUpdate(BaseModel):
    plan_id: int
    status: Literal["active", "blocked", "expired"] = "active"


class AdminUsageResponse(BaseModel):
    company_id: int
    company_name: str
    period: str
    plan_name: str | None
    monthly_image_limit: int
    used_images: int
    remaining_images: int
