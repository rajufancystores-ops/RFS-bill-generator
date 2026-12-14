from io import BytesIO
import os

from fastapi.testclient import TestClient
from openpyxl import load_workbook
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Configure test env before importing app modules
os.environ["SECRET_KEY"] = "test-secret-key-for-rfs-pytest-suite-123456"
os.environ["ADMIN_USERNAME"] = "rfs_admin"
os.environ["ADMIN_PASSWORD"] = "StrongTestPass!99"

from app.core.security import hash_password
from app.database.seed import ORIGINAL_EXCEL_ITEMS
from app.database.session import Base, get_db
from app.main import app
from app.models.product import Product
from app.models.user import User


@pytest.fixture()
def client(tmp_path):
    db_file = tmp_path / "test_rfs.db"
    engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False},
        future=True,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    # Seed admin + 9 products into isolated test DB
    db = TestingSessionLocal()
    db.add(User(username="rfs_admin", password_hash=hash_password("StrongTestPass!99")))
    for it in ORIGINAL_EXCEL_ITEMS:
        db.add(Product(name=it["name"], default_price=it["price"], is_active=True))
    db.commit()
    db.close()

    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as tc:
        yield tc
    app.dependency_overrides.clear()


def test_full_end_to_end_workflow(client: TestClient):
    # 1. Health check works unauthenticated
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    # 2. Protected routes reject unauthenticated access
    assert client.get("/api/invoices").status_code == 401
    assert client.get("/api/products").status_code == 401

    # 3. Admin login
    bad_login = client.post(
        "/api/auth/login", json={"username": "rfs_admin", "password": "wrong"}
    )
    assert bad_login.status_code == 401

    login_res = client.post(
        "/api/auth/login",
        json={"username": "rfs_admin", "password": "StrongTestPass!99"},
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    me_res = client.get("/api/auth/me", headers=headers)
    assert me_res.status_code == 200
    assert me_res.json()["username"] == "rfs_admin"

    # 3b. Single-admin PIN login (reject wrong PIN, accept 2402)
    bad_pin = client.post("/api/auth/pin-login", json={"pin": "9999"})
    assert bad_pin.status_code == 401

    pin_res = client.post("/api/auth/pin-login", json={"pin": "2402"})
    assert pin_res.status_code == 200
    assert pin_res.json()["user"]["username"] == "rfs_admin"
    assert pin_res.json()["access_token"]

    # 3c. Change admin PIN (confirm current PIN -> set new PIN)
    wrong_cur = client.post(
        "/api/auth/change-pin",
        headers=headers,
        json={"current_pin": "0000", "new_pin": "5678", "confirm_pin": "5678"},
    )
    assert wrong_cur.status_code == 400

    mismatch_new = client.post(
        "/api/auth/change-pin",
        headers=headers,
        json={"current_pin": "2402", "new_pin": "5678", "confirm_pin": "1111"},
    )
    assert mismatch_new.status_code == 400

    changed_pin = client.post(
        "/api/auth/change-pin",
        headers=headers,
        json={"current_pin": "2402", "new_pin": "5678", "confirm_pin": "5678"},
    )
    assert changed_pin.status_code == 200
    assert client.post("/api/auth/pin-login", json={"pin": "2402"}).status_code == 401
    assert client.post("/api/auth/pin-login", json={"pin": "5678"}).status_code == 200

    # 4. Product catalogue CRUD
    prod_list = client.get("/api/products", headers=headers)
    assert prod_list.status_code == 200
    assert prod_list.json()["total"] == 9

    new_prod = client.post(
        "/api/products",
        headers=headers,
        json={"name": "Brass Padlock 40MM", "default_price": 115.5, "is_active": True},
    )
    assert new_prod.status_code == 201
    prod_id = new_prod.json()["id"]

    # 5. Create invoice using catalogue product + custom item
    create_res = client.post(
        "/api/invoices",
        headers=headers,
        json={
            "invoice_date": "2026-12-12",
            "receiver_name": "Sri Lakshmi Traders",
            "sender_name": "Raju Fancy Stores",
            "freight": 250,
            "items": [
                {
                    "product_id": prod_id,
                    "item_name": "Brass Padlock 40MM",
                    "quantity": 10,
                    "unit_price": 115.5,
                },
                {
                    "product_id": None,
                    "item_name": "Custom Packing Tape",
                    "quantity": 5,
                    "unit_price": 40,
                },
            ],
        },
    )
    assert create_res.status_code == 201
    inv = create_res.json()
    inv_id = inv["id"]
    assert inv["invoice_number"] == "RFS_INV_2026_0001"
    assert inv["document_type"] == "ESTIMATION"
    assert float(inv["subtotal"]) == 1355.0
    assert float(inv["freight"]) == 250.0
    assert float(inv["grand_total"]) == 1605.0

    # Verify updating product price does NOT mutate existing invoice historical snapshot
    upd_prod = client.put(
        f"/api/products/{prod_id}",
        headers=headers,
        json={"default_price": 999.0},
    )
    assert upd_prod.status_code == 200
    fetched_inv = client.get(f"/api/invoices/{inv_id}", headers=headers).json()
    assert float(fetched_inv["items"][0]["unit_price"]) == 115.5

    # 6. Download PDF, JPG & Excel
    pdf_res = client.get(f"/api/invoices/{inv_id}/pdf", headers=headers)
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert "RFS_INV_2026_0001.pdf" in pdf_res.headers["content-disposition"]
    assert pdf_res.content.startswith(b"%PDF-")

    jpg_res = client.get(f"/api/invoices/{inv_id}/jpg", headers=headers)
    assert jpg_res.status_code == 200
    assert jpg_res.headers["content-type"] == "image/jpeg"
    assert "RFS_INV_2026_0001.jpg" in jpg_res.headers["content-disposition"]
    assert jpg_res.content.startswith(b"\xff\xd8\xff")

    xl_res = client.get(f"/api/invoices/{inv_id}/excel", headers=headers)
    assert xl_res.status_code == 200
    wb = load_workbook(BytesIO(xl_res.content))
    assert wb["Invoice"]["B4"].value == "To: Sri Lakshmi Traders"

    # 7. Edit existing invoice (does NOT create a duplicate)
    edit_res = client.put(
        f"/api/invoices/{inv_id}",
        headers=headers,
        json={
            "invoice_date": "2026-12-12",
            "receiver_name": "Sri Lakshmi Traders Updated",
            "sender_name": "Raju Fancy Stores",
            "freight": 300,
            "items": [
                {
                    "product_id": prod_id,
                    "item_name": "Brass Padlock 40MM",
                    "quantity": 10,
                    "unit_price": 120,
                }
            ],
        },
    )
    assert edit_res.status_code == 200
    assert edit_res.json()["id"] == inv_id
    assert float(edit_res.json()["grand_total"]) == 1500.0

    # 8. Duplicate invoice
    dup_res = client.post(f"/api/invoices/{inv_id}/duplicate", headers=headers)
    assert dup_res.status_code == 201
    dup_id = dup_res.json()["id"]
    assert dup_res.json()["invoice_number"] != inv["invoice_number"]

    # 9. History search & Dashboard summary & Backup
    hist_res = client.get("/api/invoices?search=Lakshmi", headers=headers)
    assert hist_res.status_code == 200
    assert hist_res.json()["total"] == 2

    dash_res = client.get("/api/dashboard/summary", headers=headers)
    assert dash_res.status_code == 200
    assert dash_res.json()["total_invoices"] == 2

    backup_res = client.get("/api/invoices/backup", headers=headers)
    assert backup_res.status_code == 200
    assert backup_res.json()["invoice_count"] == 2

    drive_status = client.get("/api/drive/status", headers=headers)
    assert drive_status.status_code == 200
    assert drive_status.json()["connected"] is False

    # 10. Delete invoice & verify persistence
    del_res = client.delete(f"/api/invoices/{dup_id}", headers=headers)
    assert del_res.status_code == 200
    assert client.get(f"/api/invoices/{dup_id}", headers=headers).status_code == 404
    assert client.get("/api/invoices", headers=headers).json()["total"] == 1

    # 11. Custom invoice number, custom document_type (ESTIMATION), and custom freight_label
    custom_res = client.post(
        "/api/invoices",
        headers=headers,
        json={
            "invoice_number": "RFS-EST-9001",
            "document_type": "ESTIMATION",
            "invoice_date": "2026-12-13",
            "receiver_name": "Kiran Hardware",
            "sender_name": "Raju Fancy Stores",
            "freight_label": "Transport",
            "freight": 150,
            "items": [
                {
                    "product_id": None,
                    "item_name": "Door Hinges",
                    "quantity": 10,
                    "unit_price": 50,
                }
            ],
        },
    )
    assert custom_res.status_code == 201
    custom_inv = custom_res.json()
    assert custom_inv["invoice_number"] == "RFS-EST-9001"
    assert custom_inv["document_type"] == "ESTIMATION"
    assert custom_inv["freight_label"] == "Transport"
    assert float(custom_inv["grand_total"]) == 650.0

    # Duplicate custom invoice number should be rejected with 409
    conflict_res = client.post(
        "/api/invoices",
        headers=headers,
        json={
            "invoice_number": "RFS-EST-9001",
            "document_type": "ESTIMATION",
            "invoice_date": "2026-12-13",
            "receiver_name": "Another Store",
            "sender_name": "Raju Fancy Stores",
            "freight_label": "Packing",
            "freight": 0,
            "items": [
                {
                    "product_id": None,
                    "item_name": "Locks",
                    "quantity": 1,
                    "unit_price": 100,
                }
            ],
        },
    )
    assert conflict_res.status_code == 409

    # Editing custom invoice number & labels updates existing invoice
    upd_custom = client.put(
        f"/api/invoices/{custom_inv['id']}",
        headers=headers,
        json={
            "invoice_number": "RFS-EST-9001-REV",
            "document_type": "QUOTATION",
            "invoice_date": "2026-12-13",
            "receiver_name": "Kiran Hardware",
            "sender_name": "Raju Fancy Stores",
            "freight_label": "Hamali",
            "freight": 200,
            "items": [
                {
                    "product_id": None,
                    "item_name": "Door Hinges",
                    "quantity": 10,
                    "unit_price": 50,
                }
            ],
        },
    )
    assert upd_custom.status_code == 200
    assert upd_custom.json()["invoice_number"] == "RFS-EST-9001-REV"
    assert upd_custom.json()["document_type"] == "QUOTATION"
    assert upd_custom.json()["freight_label"] == "Hamali"
    assert float(upd_custom.json()["grand_total"]) == 700.0
