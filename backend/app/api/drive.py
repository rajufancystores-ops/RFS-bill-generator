from datetime import datetime
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_current_user
from app.api.invoices import _invoice_to_dict
from app.core.config import get_settings
from app.core.constants import DRIVE_FOLDER_NAME
from app.database.session import get_db
from app.models.invoice import Invoice
from app.models.user import User
from app.schemas.drive import (
    DriveFileEntry,
    DriveFilesResponse,
    DriveStatusResponse,
    DriveSyncResponse,
)
from app.services.google_drive import (
    build_google_auth_url,
    disconnect_drive,
    download_drive_file,
    exchange_code_and_connect,
    list_drive_invoice_files,
    upload_invoice_pdf_to_drive,
    verify_oauth_state,
)
from app.services.jpg_generator import generate_invoice_jpg
from app.services.pdf_generator import generate_invoice_pdf

router = APIRouter(prefix="/api/drive", tags=["Google Drive"])


@router.get("/status", response_model=DriveStatusResponse)
def drive_status(current_user: User = Depends(get_current_user)) -> DriveStatusResponse:
    settings = get_settings()
    return DriveStatusResponse(
        configured=settings.google_drive_configured,
        connected=bool(current_user.google_drive_tokens_enc),
        email=current_user.google_drive_email,
        folder_id=current_user.google_drive_folder_id,
        folder_name=DRIVE_FOLDER_NAME,
    )


@router.get("/auth-url")
def get_drive_auth_url(current_user: User = Depends(get_current_user)) -> dict[str, str]:
    try:
        url = build_google_auth_url(current_user.username)
        return {"auth_url": url}
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("/callback")
def drive_oauth_callback(
    code: str | None = Query(default=None),
    state: str | None = Query(default=None),
    error: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    frontend_base = settings.frontend_url.split(",")[0].strip().rstrip("/")
    if error:
        return RedirectResponse(url=f"{frontend_base}/drive?error={quote(error)}")
    if not code or not state:
        return RedirectResponse(url=f"{frontend_base}/drive?error=missing_oauth_params")

    username = verify_oauth_state(state)
    if not username:
        return RedirectResponse(url=f"{frontend_base}/drive?error=invalid_oauth_state")

    user = db.scalar(select(User).where(User.username == username))
    if not user:
        return RedirectResponse(url=f"{frontend_base}/drive?error=user_not_found")

    try:
        exchange_code_and_connect(db, user, code)
    except Exception as exc:
        return RedirectResponse(url=f"{frontend_base}/drive?error={quote(str(exc))}")

    return RedirectResponse(url=f"{frontend_base}/drive?connected=1")


@router.post("/disconnect")
def disconnect_google_drive(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, str]:
    disconnect_drive(db, current_user)
    return {"message": "Google Drive disconnected"}


@router.post("/sync/{invoice_id}", response_model=DriveSyncResponse)
def sync_invoice_to_drive(
    invoice_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DriveSyncResponse:
    if not current_user.google_drive_tokens_enc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please connect your Google Drive account first.",
        )
    invoice = db.scalar(
        select(Invoice)
        .options(selectinload(Invoice.items))
        .where(Invoice.id == invoice_id)
    )
    if not invoice:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found")

    inv_dict = _invoice_to_dict(invoice)
    pdf_bytes = generate_invoice_pdf(inv_dict)
    jpg_bytes = generate_invoice_jpg(inv_dict)
    try:
        updated = upload_invoice_pdf_to_drive(db, current_user, invoice, pdf_bytes, jpg_bytes)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Google Drive upload failed: {exc}",
        )
    return DriveSyncResponse(
        invoice_id=updated.id,
        invoice_number=updated.invoice_number,
        drive_file_id=updated.drive_file_id or "",
        drive_web_view_link=updated.drive_web_view_link,
        drive_synced_at=updated.drive_synced_at or datetime.now(),
    )


@router.get("/files", response_model=DriveFilesResponse)
def get_drive_files(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DriveFilesResponse:
    if not current_user.google_drive_tokens_enc:
        return DriveFilesResponse(connected=False, files=[])

    try:
        raw_files = list_drive_invoice_files(db, current_user)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Could not fetch files from Google Drive: {exc}",
        )

    entries = []
    for f in raw_files:
        mod_time = f.get("modifiedTime")
        parsed_mod = datetime.fromisoformat(mod_time.replace("Z", "+00:00")) if mod_time else None
        entries.append(
            DriveFileEntry(
                id=f["id"],
                name=f.get("name", "Invoice.pdf"),
                mime_type=f.get("mimeType"),
                size=int(f["size"]) if f.get("size") else None,
                modified_time=parsed_mod,
                web_view_link=f.get("webViewLink"),
            )
        )
    return DriveFilesResponse(connected=True, files=entries)


@router.get("/files/{file_id}/download")
def download_from_drive(
    file_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    if not current_user.google_drive_tokens_enc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Google Drive is not connected.",
        )
    try:
        content, filename, mime_type = download_drive_file(db, current_user, file_id)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Google Drive download failed: {exc}",
        )
    return Response(
        content=content,
        media_type=mime_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
