import os
from functools import lru_cache
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")


def _normalize_database_url(raw_url: str) -> str:
    url = raw_url.strip()
    if url.startswith("postgres://"):
        url = "postgresql+psycopg2://" + url[len("postgres://") :]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg2://" + url[len("postgresql://") :]
    return url


class Settings:
    """Application settings loaded from environment variables."""

    def __init__(self) -> None:
        self.app_name: str = "RFS – Raju Fancy Stores Invoice System"
        self.database_url: str = _normalize_database_url(
            os.getenv("DATABASE_URL", f"sqlite:///{(BASE_DIR / 'rfs_local.db').as_posix()}")
        )
        self.secret_key: str = os.getenv("SECRET_KEY", "")
        if not self.secret_key:
            # Only fallback in non-production local testing; production must set SECRET_KEY.
            if os.getenv("RENDER") or os.getenv("ENV", "").lower() == "production":
                raise RuntimeError("SECRET_KEY environment variable must be set in production.")
            self.secret_key = "dev-only-insecure-secret-key-set-SECRET_KEY-in-prod"

        self.token_expire_minutes: int = int(os.getenv("TOKEN_EXPIRE_MINUTES", "1440"))
        self.frontend_url: str = os.getenv("FRONTEND_URL", "http://localhost:5173")
        self.backend_url: str = os.getenv("BACKEND_URL", "http://localhost:8000")
        self.admin_username: str = os.getenv("ADMIN_USERNAME", "admin").strip() or "admin"
        self.admin_password: str = os.getenv("ADMIN_PASSWORD", "")
        self.admin_pin: str = os.getenv("ADMIN_PIN", "2402").strip() or "2402"

        self.google_client_id: str = os.getenv("GOOGLE_CLIENT_ID", "").strip()
        self.google_client_secret: str = os.getenv("GOOGLE_CLIENT_SECRET", "").strip()
        self.google_redirect_uri: str = os.getenv(
            "GOOGLE_REDIRECT_URI",
            f"{self.backend_url.rstrip('/')}/api/drive/callback",
        ).strip()

    @property
    def cors_origins(self) -> list[str]:
        origins = [o.strip().rstrip("/") for o in self.frontend_url.split(",") if o.strip()]
        for dev_origin in ("http://localhost:5173", "http://127.0.0.1:5173"):
            if dev_origin not in origins:
                origins.append(dev_origin)
        return origins

    @property
    def google_drive_configured(self) -> bool:
        return bool(self.google_client_id and self.google_client_secret)


@lru_cache
def get_settings() -> Settings:
    return Settings()
