from pydantic import BaseModel, EmailStr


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
