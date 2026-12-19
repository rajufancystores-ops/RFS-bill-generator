import json
from collections import deque
from datetime import date, datetime, timezone
from io import BytesIO
from urllib.parse import urlencode

import httpx
import jwt
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload, MediaIoBaseUpload
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.constants import DRIVE_FOLDER_NAME
from app.core.security import ALGORITHM, decrypt_secret_text, encrypt_secret_text
from app.models.invoice import Invoice
from app.models.user import User

GOOGLE_AUTH_URI = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URI = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URI = "https://www.googleapis.com/oauth2/v2/userinfo"
DRIVE_FOLDER_MIME = "application/vnd.google-apps.folder"
MONTH_FOLDER_NAMES = (
    "jan",
    "feb",
    "mar",
    "apr",
    "may",
    "jun",
    "jul",
    "aug",
    "sep",
    "oct",
    "nov",
    "dec",
)
DRIVE_SCOPES = [
    "https://www.googleapis.com/auth/drive.file",
    "https://www.googleapis.com/auth/userinfo.email",
    "openid",
]


def create_oauth_state(username: str) -> str:
    """Create a short-lived signed state JWT for Google OAuth callbacks."""
    settings = get_settings()
    payload = {
        "sub": username,
        "purpose": "gdrive_oauth",
        "exp": int(datetime.now(timezone.utc).timestamp()) + 600,
    }
    return jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM)


def verify_oauth_state(state: str) -> str | None:
    """Verify OAuth state JWT and return username if valid."""
    settings = get_settings()
    try:
        payload = jwt.decode(state, settings.secret_key, algorithms=[ALGORITHM])
        if payload.get("purpose") != "gdrive_oauth":
            return None
        return payload.get("sub")
    except jwt.PyJWTError:
        return None


def build_google_auth_url(username: str) -> str:
    """Build the Google OAuth 2.0 consent URL for Drive access."""
    settings = get_settings()
    if not settings.google_drive_configured:
        raise ValueError(
            "Google Drive OAuth is not configured on the server (missing GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET)."
        )
    params = {
        "client_id": settings.google_client_id,
        "redirect_uri": settings.google_redirect_uri,
        "response_type": "code",
        "scope": " ".join(DRIVE_SCOPES),
        "access_type": "offline",
        "prompt": "consent",
        "include_granted_scopes": "true",
        "state": create_oauth_state(username),
    }
    return f"{GOOGLE_AUTH_URI}?{urlencode(params)}"


def exchange_code_and_connect(db: Session, user: User, code: str) -> User:
    """Exchange Google authorization code for tokens, store encrypted credentials, and ensure Drive folder."""
    settings = get_settings()
    if not settings.google_drive_configured:
        raise ValueError("Google Drive OAuth is not configured on the server.")

    resp = httpx.post(
        GOOGLE_TOKEN_URI,
        data={
            "code": code,
            "client_id": settings.google_client_id,
            "client_secret": settings.google_client_secret,
            "redirect_uri": settings.google_redirect_uri,
            "grant_type": "authorization_code",
        },
        timeout=20.0,
    )
    if resp.status_code != 200:
        raise ValueError(f"Failed to connect Google Drive: {resp.text}")
    token_data = resp.json()

    access_token = token_data.get("access_token")
    refresh_token = token_data.get("refresh_token")

    # Preserve existing refresh token if Google omits it on re-consent
    if not refresh_token and user.google_drive_tokens_enc:
        existing_raw = decrypt_secret_text(user.google_drive_tokens_enc)
        if existing_raw:
            refresh_token = json.loads(existing_raw).get("refresh_token")

    email = user.google_drive_email
    if access_token:
        uinfo = httpx.get(
            GOOGLE_USERINFO_URI,
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=15.0,
        )
        if uinfo.status_code == 200:
            email = uinfo.json().get("email") or email

    stored_payload = {
        "token": access_token,
        "refresh_token": refresh_token,
        "token_uri": GOOGLE_TOKEN_URI,
        "client_id": settings.google_client_id,
        "client_secret": settings.google_client_secret,
        "scopes": DRIVE_SCOPES,
    }
    user.google_drive_tokens_enc = encrypt_secret_text(json.dumps(stored_payload))
    user.google_drive_email = email
    db.add(user)
    db.commit()
    db.refresh(user)

    ensure_drive_folder(db, user)
    return user


def _load_credentials(db: Session, user: User) -> Credentials:
    if not user.google_drive_tokens_enc:
        raise ValueError("Google Drive is not connected.")
    raw = decrypt_secret_text(user.google_drive_tokens_enc)
    if not raw:
        raise ValueError("Stored Google Drive credentials could not be decrypted. Please reconnect.")
    data = json.loads(raw)
    creds = Credentials(
        token=data.get("token"),
        refresh_token=data.get("refresh_token"),
        token_uri=data.get("token_uri", GOOGLE_TOKEN_URI),
        client_id=data.get("client_id"),
        client_secret=data.get("client_secret"),
        scopes=data.get("scopes", DRIVE_SCOPES),
    )
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        data["token"] = creds.token
        user.google_drive_tokens_enc = encrypt_secret_text(json.dumps(data))
        db.add(user)
        db.commit()
    return creds


def _ensure_subfolder(service, parent_id: str | None, folder_name: str) -> str:
    """Find or create a Google Drive folder under parent_id (or Drive root when None)."""
    safe_name = folder_name.replace("'", "\\'")
    parent_clause = f"'{parent_id}' in parents and " if parent_id else ""
    query = (
        f"name = '{safe_name}' and {parent_clause}"
        f"mimeType = '{DRIVE_FOLDER_MIME}' and trashed = false"
    )
    found = service.files().list(q=query, fields="files(id, name)", pageSize=1).execute()
    files = found.get("files", [])
    if files:
        return files[0]["id"]

    body: dict[str, object] = {
        "name": folder_name,
        "mimeType": DRIVE_FOLDER_MIME,
    }
    if parent_id:
        body["parents"] = [parent_id]

    created = service.files().create(body=body, fields="id").execute()
    return created["id"]


def ensure_drive_folder(db: Session, user: User) -> str:
    """Ensure the 'RFS Invoices' folder exists in the user's Google Drive and return its folder ID."""
    creds = _load_credentials(db, user)
    service = build("drive", "v3", credentials=creds, cache_discovery=False)

    if user.google_drive_folder_id:
        try:
            meta = (
                service.files()
                .get(fileId=user.google_drive_folder_id, fields="id, trashed")
                .execute()
            )
            if meta and not meta.get("trashed"):
                return user.google_drive_folder_id
        except Exception:
            pass

    folder_id = _ensure_subfolder(service, None, DRIVE_FOLDER_NAME)

    user.google_drive_folder_id = folder_id
    db.add(user)
    db.commit()
    db.refresh(user)
    return folder_id


def ensure_invoice_date_folder(
    db: Session, user: User, invoice_date: date, service=None
) -> str:
    """Ensure 'RFS Invoices/<year>/<month>' exists and return the month folder ID."""
    root_folder_id = ensure_drive_folder(db, user)
    if service is None:
        creds = _load_credentials(db, user)
        service = build("drive", "v3", credentials=creds, cache_discovery=False)

    year_folder_id = _ensure_subfolder(service, root_folder_id, str(invoice_date.year))
    month_name = MONTH_FOLDER_NAMES[invoice_date.month - 1]
    return _ensure_subfolder(service, year_folder_id, month_name)


def _upsert_drive_file(
    service,
    folder_id: str,
    filename: str,
    mime_type: str,
    file_bytes: bytes,
    existing_file_id: str | None = None,
) -> dict:
    media = MediaIoBaseUpload(BytesIO(file_bytes), mimetype=mime_type, resumable=False)
    target_id = existing_file_id
    old_parents: list[str] = []

    if target_id:
        try:
            meta = (
                service.files()
                .get(fileId=target_id, fields="id, parents, trashed")
                .execute()
            )
            if not meta or meta.get("trashed"):
                target_id = None
            else:
                old_parents = meta.get("parents", []) or []
        except Exception:
            target_id = None

    if not target_id:
        safe_name = filename.replace("'", "\\'")
        query = f"name = '{safe_name}' and '{folder_id}' in parents and trashed = false"
        found = service.files().list(q=query, fields="files(id)", pageSize=1).execute()
        files = found.get("files", [])
        if files:
            target_id = files[0]["id"]

    if target_id:
        try:
            update_kwargs: dict[str, object] = {
                "fileId": target_id,
                "body": {"name": filename},
                "media_body": media,
                "fields": "id, webViewLink",
            }
            if folder_id not in old_parents:
                update_kwargs["addParents"] = folder_id
                if old_parents:
                    update_kwargs["removeParents"] = ",".join(old_parents)
            return service.files().update(**update_kwargs).execute()
        except Exception:
            pass

    return (
        service.files()
        .create(
            body={"name": filename, "parents": [folder_id]},
            media_body=media,
            fields="id, webViewLink",
        )
        .execute()
    )


def upload_invoice_pdf_to_drive(
    db: Session, user: User, invoice: Invoice, pdf_bytes: bytes, jpg_bytes: bytes | None = None
) -> Invoice:
    """Upload or update an invoice PDF (and optional JPG) inside 'RFS Invoices/<year>/<month>'."""
    creds = _load_credentials(db, user)
    service = build("drive", "v3", credentials=creds, cache_discovery=False)
    target_date = invoice.invoice_date or datetime.now(timezone.utc).date()
    folder_id = ensure_invoice_date_folder(db, user, target_date, service=service)

    uploaded = _upsert_drive_file(
        service=service,
        folder_id=folder_id,
        filename=f"{invoice.invoice_number}.pdf",
        mime_type="application/pdf",
        file_bytes=pdf_bytes,
        existing_file_id=invoice.drive_file_id,
    )

    if jpg_bytes is not None:
        _upsert_drive_file(
            service=service,
            folder_id=folder_id,
            filename=f"{invoice.invoice_number}.jpg",
            mime_type="image/jpeg",
            file_bytes=jpg_bytes,
        )

    invoice.drive_file_id = uploaded["id"]
    invoice.drive_web_view_link = uploaded.get("webViewLink")
    invoice.drive_synced_at = datetime.now(timezone.utc)
    db.add(invoice)
    db.commit()
    db.refresh(invoice)
    return invoice


def list_drive_invoice_files(db: Session, user: User) -> list[dict]:
    """List saved invoice files from 'RFS Invoices' and its year/month subfolders."""
    creds = _load_credentials(db, user)
    root_folder_id = ensure_drive_folder(db, user)
    service = build("drive", "v3", credentials=creds, cache_discovery=False)

    queue: deque[str] = deque([root_folder_id])
    visited: set[str] = set()
    invoice_files: list[dict] = []

    while queue:
        current_folder_id = queue.popleft()
        if current_folder_id in visited:
            continue
        visited.add(current_folder_id)

        query = f"'{current_folder_id}' in parents and trashed = false"
        result = (
            service.files()
            .list(
                q=query,
                orderBy="modifiedTime desc",
                pageSize=100,
                fields="files(id, name, mimeType, size, modifiedTime, webViewLink)",
            )
            .execute()
        )
        for entry in result.get("files", []):
            if entry.get("mimeType") == DRIVE_FOLDER_MIME:
                queue.append(entry["id"])
            else:
                invoice_files.append(entry)

    invoice_files.sort(key=lambda f: f.get("modifiedTime") or "", reverse=True)
    return invoice_files[:100]


def download_drive_file(db: Session, user: User, file_id: str) -> tuple[bytes, str, str]:
    """Download a file from the user's Google Drive by file ID."""
    creds = _load_credentials(db, user)
    service = build("drive", "v3", credentials=creds, cache_discovery=False)

    meta = service.files().get(fileId=file_id, fields="id, name, mimeType").execute()
    request = service.files().get_media(fileId=file_id)
    buf = BytesIO()
    downloader = MediaIoBaseDownload(buf, request)
    done = False
    while not done:
        _, done = downloader.next_chunk()
    return buf.getvalue(), meta.get("name", "invoice.pdf"), meta.get("mimeType", "application/pdf")


def disconnect_drive(db: Session, user: User) -> None:
    """Disconnect Google Drive for this user."""
    user.google_drive_tokens_enc = None
    user.google_drive_email = None
    user.google_drive_folder_id = None
    db.add(user)
    db.commit()
