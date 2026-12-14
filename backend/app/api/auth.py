import hmac

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.security import create_access_token, hash_password, verify_password
from app.database.session import get_db
from app.models.user import User
from app.schemas.auth import (
    ChangePinRequest,
    LoginRequest,
    PinLoginRequest,
    TokenResponse,
    UserResponse,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _to_user_response(user: User) -> UserResponse:
    return UserResponse(
        id=user.id,
        username=user.username,
        google_drive_connected=bool(user.google_drive_tokens_enc),
        google_drive_email=user.google_drive_email,
        created_at=user.created_at,
    )


def _get_or_create_single_admin(db: Session) -> User:
    user = db.scalar(select(User).order_by(User.id.asc()))
    if not user:
        settings = get_settings()
        user = User(
            username=settings.admin_username,
            password_hash=hash_password(settings.admin_password or settings.admin_pin),
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    return user


def _verify_admin_pin(user: User, candidate_pin: str) -> bool:
    if user.admin_pin_hash:
        return verify_password(candidate_pin, user.admin_pin_hash)
    settings = get_settings()
    return hmac.compare_digest(candidate_pin, settings.admin_pin)


@router.post("/pin-login", response_model=TokenResponse)
def pin_login(payload: PinLoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """Authenticate the single shop-owner admin using their stored or default PIN code."""
    user = _get_or_create_single_admin(db)
    entered_pin = payload.pin.strip()
    if not _verify_admin_pin(user, entered_pin):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect PIN code. Please try again.",
        )
    token = create_access_token(subject=user.username)
    return TokenResponse(access_token=token, user=_to_user_response(user))


@router.post("/change-pin")
def change_pin(
    payload: ChangePinRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, str]:
    """Verify the current PIN and store a new hashed 4-digit PIN in PostgreSQL."""
    if not _verify_admin_pin(current_user, payload.current_pin.strip()):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current PIN is incorrect.",
        )
    if payload.new_pin != payload.confirm_pin:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New PIN and confirmation PIN do not match.",
        )
    current_user.admin_pin_hash = hash_password(payload.new_pin)
    db.add(current_user)
    db.commit()
    return {"message": "Admin PIN updated successfully."}


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    user = db.scalar(select(User).where(User.username == payload.username.strip()))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )
    token = create_access_token(subject=user.username)
    return TokenResponse(access_token=token, user=_to_user_response(user))


@router.post("/logout")
def logout(_: User = Depends(get_current_user)) -> dict[str, str]:
    return {"message": "Locked successfully"}


@router.get("/me", response_model=UserResponse)
def me(current_user: User = Depends(get_current_user)) -> UserResponse:
    return _to_user_response(current_user)
