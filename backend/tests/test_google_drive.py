from datetime import date
from decimal import Decimal
import re

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.session import Base
from app.models.invoice import Invoice
from app.models.user import User
from app.services import google_drive


class _FakeExecute:
    def __init__(self, fn):
        self._fn = fn

    def execute(self):
        return self._fn()


class _FakeFilesResource:
    def __init__(self, store: dict[str, dict]):
        self._store = store
        self._seq = 0

    def _next_id(self) -> str:
        self._seq += 1
        return f"id_{self._seq}"

    def list(self, q: str = "", **_kwargs):
        def _run():
            name_match = re.search(r"name = '([^']+)'", q)
            parent_match = re.search(r"'([^']+)' in parents", q)
            mime_match = re.search(r"mimeType = '([^']+)'", q)

            results = []
            for item in self._store.values():
                if item.get("trashed"):
                    continue
                if name_match and item["name"] != name_match.group(1):
                    continue
                if parent_match and parent_match.group(1) not in item.get("parents", []):
                    continue
                if mime_match and item.get("mimeType") != mime_match.group(1):
                    continue
                results.append(dict(item))
            return {"files": results}

        return _FakeExecute(_run)

    def get(self, fileId: str, **_kwargs):
        def _run():
            return dict(self._store[fileId])

        return _FakeExecute(_run)

    def create(self, body: dict, media_body=None, **_kwargs):
        def _run():
            fid = self._next_id()
            mime_type = body.get("mimeType") or (
                media_body.mimetype() if media_body is not None else "application/octet-stream"
            )
            entry = {
                "id": fid,
                "name": body["name"],
                "mimeType": mime_type,
                "parents": list(body.get("parents", [])),
                "trashed": False,
                "size": "128",
                "modifiedTime": f"2027-01-01T00:00:{self._seq:02d}Z",
                "webViewLink": f"https://drive.google.com/file/d/{fid}/view",
            }
            self._store[fid] = entry
            return dict(entry)

        return _FakeExecute(_run)

    def update(
        self,
        fileId: str,
        body: dict,
        media_body=None,
        addParents: str | None = None,
        removeParents: str | None = None,
        **_kwargs,
    ):
        def _run():
            entry = self._store[fileId]
            if "name" in body:
                entry["name"] = body["name"]
            parents = list(entry.get("parents", []))
            if removeParents:
                for p in removeParents.split(","):
                    if p in parents:
                        parents.remove(p)
            if addParents:
                for p in addParents.split(","):
                    if p not in parents:
                        parents.append(p)
            entry["parents"] = parents
            self._seq += 1
            entry["modifiedTime"] = f"2027-02-01T00:00:{self._seq:02d}Z"
            return dict(entry)

        return _FakeExecute(_run)


class _FakeDriveService:
    def __init__(self, store: dict[str, dict]):
        self._files = _FakeFilesResource(store)

    def files(self):
        return self._files


def _make_db_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    return sessionmaker(bind=engine, autocommit=False, autoflush=False)()


def _make_user(db) -> User:
    user = User(
        username="admin",
        password_hash="x",
        admin_pin_hash="y",
        google_drive_tokens_enc="enc",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def _make_invoice(db, number: str, inv_date: date) -> Invoice:
    inv = Invoice(
        invoice_number=number,
        document_type="ESTIMATION",
        invoice_date=inv_date,
        receiver_name="Test Customer",
        sender_name="Raju Fancy Stores",
        subtotal=Decimal("100.00"),
        freight_label="Freight",
        freight=Decimal("0.00"),
        grand_total=Decimal("100.00"),
    )
    db.add(inv)
    db.commit()
    db.refresh(inv)
    return inv


def test_year_month_folder_structure_and_listing(monkeypatch):
    db = _make_db_session()
    user = _make_user(db)
    store: dict[str, dict] = {}
    fake_service = _FakeDriveService(store)

    monkeypatch.setattr(google_drive, "_load_credentials", lambda _db, _user: object())
    monkeypatch.setattr(google_drive, "build", lambda *_args, **_kwargs: fake_service)

    inv_jan = _make_invoice(db, "RFS-001", date(2027, 1, 15))
    inv_feb = _make_invoice(db, "RFS-002", date(2027, 2, 10))

    google_drive.upload_invoice_pdf_to_drive(db, user, inv_jan, b"%PDF-1", b"JPG-1")
    google_drive.upload_invoice_pdf_to_drive(db, user, inv_feb, b"%PDF-2", b"JPG-2")

    folders = {
        v["id"]: v for v in store.values() if v["mimeType"] == google_drive.DRIVE_FOLDER_MIME
    }
    root_folders = [f for f in folders.values() if f["name"] == "RFS Invoices"]
    assert len(root_folders) == 1
    root_id = root_folders[0]["id"]

    year_folders = [f for f in folders.values() if f["name"] == "2027"]
    assert len(year_folders) == 1
    assert year_folders[0]["parents"] == [root_id]
    year_id = year_folders[0]["id"]

    jan_folder = next(f for f in folders.values() if f["name"] == "jan")
    feb_folder = next(f for f in folders.values() if f["name"] == "feb")
    assert jan_folder["parents"] == [year_id]
    assert feb_folder["parents"] == [year_id]

    jan_pdf = store[inv_jan.drive_file_id]
    feb_pdf = store[inv_feb.drive_file_id]
    assert jan_pdf["parents"] == [jan_folder["id"]]
    assert feb_pdf["parents"] == [feb_folder["id"]]

    # Listing returns only the invoice files across nested folders, not folders themselves
    listed = google_drive.list_drive_invoice_files(db, user)
    listed_names = {f["name"] for f in listed}
    assert listed_names == {"RFS-001.pdf", "RFS-001.jpg", "RFS-002.pdf", "RFS-002.jpg"}


def test_resync_moves_invoice_when_date_changes(monkeypatch):
    db = _make_db_session()
    user = _make_user(db)
    store: dict[str, dict] = {}
    fake_service = _FakeDriveService(store)

    monkeypatch.setattr(google_drive, "_load_credentials", lambda _db, _user: object())
    monkeypatch.setattr(google_drive, "build", lambda *_args, **_kwargs: fake_service)

    inv = _make_invoice(db, "RFS-003", date(2027, 1, 5))
    google_drive.upload_invoice_pdf_to_drive(db, user, inv, b"%PDF-1")

    inv.invoice_date = date(2027, 2, 20)
    db.commit()
    google_drive.upload_invoice_pdf_to_drive(db, user, inv, b"%PDF-2")

    feb_folder = next(
        v for v in store.values()
        if v["mimeType"] == google_drive.DRIVE_FOLDER_MIME and v["name"] == "feb"
    )
    assert store[inv.drive_file_id]["parents"] == [feb_folder["id"]]
