from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.security import create_access_token, hash_password, verify_password
from app.database.session import get_db
from app.models.user import User
from app.schemas.auth import LoginRequest, TokenResponse, UserResponse

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _to_user_response(user: User) -> UserResponse:
    return UserResponse(
        id=user.id,
        username=user.username,
        google_drive_connected=bool(user.google_drive_tokens_enc),
        google_drive_email=user.google_drive_email,
        created_at=user.created_at,
    )


@router.post("/auto-login", response_model=TokenResponse)
def auto_login(db: Session = Depends(get_db)) -> TokenResponse:
    """Issue a session token directly for the single shop-owner admin account."""
    user = db.scalar(select(User).order_by(User.id.asc()))
    if not user:
        settings = get_settings()
        user = User(
            username=settings.admin_username,
            password_hash=hash_password(settings.admin_password or "rfs-single-admin"),
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    token = create_access_token(subject=user.username)
    return TokenResponse(access_token=token, user=_to_user_response(user))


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
    return {"message": "Logged out successfully"}


@router.get("/me", response_model=UserResponse)
def me(current_user: User = Depends(get_current_user)) -> UserResponse:
    return _to_user_response(current_user)
