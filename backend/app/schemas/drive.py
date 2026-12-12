from datetime import datetime
from pydantic import BaseModel


class DriveStatusResponse(BaseModel):
    configured: bool
    connected: bool
    email: str | None = None
    folder_id: str | None = None
    folder_name: str = "RFS Invoices"


class DriveFileEntry(BaseModel):
    id: str
    name: str
    mime_type: str | None = None
    size: int | None = None
    modified_time: datetime | None = None
    web_view_link: str | None = None


class DriveFilesResponse(BaseModel):
    connected: bool
    files: list[DriveFileEntry]


class DriveSyncResponse(BaseModel):
    invoice_id: int
    invoice_number: str
    drive_file_id: str
    drive_web_view_link: str | None = None
    drive_synced_at: datetime
