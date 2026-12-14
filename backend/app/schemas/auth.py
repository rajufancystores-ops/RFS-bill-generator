from datetime import datetime
from pydantic import BaseModel, Field, field_validator


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=80)
    password: str = Field(..., min_length=1, max_length=200)


class PinLoginRequest(BaseModel):
    pin: str = Field(..., min_length=1, max_length=20)


class ChangePinRequest(BaseModel):
    current_pin: str = Field(..., min_length=1, max_length=20)
    new_pin: str = Field(..., min_length=4, max_length=4)
    confirm_pin: str = Field(..., min_length=4, max_length=4)

    @field_validator("new_pin", "confirm_pin")
    @classmethod
    def validate_four_digits(cls, v: str) -> str:
        cleaned = v.strip()
        if not (len(cleaned) == 4 and cleaned.isdigit()):
            raise ValueError("PIN must be exactly 4 digits")
        return cleaned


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
