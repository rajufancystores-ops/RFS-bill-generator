from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, dashboard, drive, invoices, products
from app.core.config import get_settings
from app.database.seed import ensure_initial_data
from app.database.session import Base, SessionLocal, engine
import app.models  # noqa: F401


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        ensure_initial_data(db)
    finally:
        db.close()
    yield


settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Invoice management API for Raju Fancy Stores (RFS)",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(products.router)
app.include_router(invoices.router)
app.include_router(drive.router)


@app.get("/health", tags=["Health"])
def health_check() -> dict[str, str]:
    """Lightweight liveness check without unnecessary database queries."""
    return {"status": "ok", "service": "rfs-invoice-api"}
