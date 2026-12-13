from datetime import datetime
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=80)
    password: str = Field(..., min_length=1, max_length=200)


class PinLoginRequest(BaseModel):
    pin: str = Field(..., min_length=1, max_length=20)


class UserResponse(BaseModel):
    id: int
    username: str
    google_drive_connected: bool = False
    google_drive_email: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
