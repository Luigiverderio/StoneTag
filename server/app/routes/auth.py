from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import LoginRequest, TokenResponse
from app.security import authenticate_user, create_access_token


router = APIRouter(prefix="/auth", tags=["auth"])


def create_token_for_credentials(db: Session, email: str, password: str) -> TokenResponse:
    user = authenticate_user(db, email, password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email ou senha invalidos.",
        )

    return TokenResponse(access_token=create_access_token(str(user.id)))


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    return create_token_for_credentials(db, payload.email, payload.password)


@router.post("/token", response_model=TokenResponse)
def swagger_token(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
) -> TokenResponse:
    return create_token_for_credentials(db, form_data.username, form_data.password)
