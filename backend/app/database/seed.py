from datetime import date
from decimal import Decimal
import secrets

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.constants import DEFAULT_SENDER
from app.core.security import hash_password
from app.models.invoice import Invoice, InvoiceItem
from app.models.product import Product
from app.models.user import User
from app.services.invoice_calc import calculate_invoice_totals

ORIGINAL_EXCEL_ITEMS = [
    {"name": "Baby Beds", "quantity": Decimal("160"), "price": Decimal("125.00")},
    {"name": "Aaira Locks-25MM", "quantity": Decimal("36"), "price": Decimal("18.00")},
    {"name": "Liza Locks-45MM", "quantity": Decimal("50"), "price": Decimal("40.00")},
    {"name": "Liza Locks-50MM", "quantity": Decimal("50"), "price": Decimal("60.00")},
    {"name": "Liza Locks-65MM", "quantity": Decimal("25"), "price": Decimal("90.00")},
    {"name": "Liza Locks-Warrior", "quantity": Decimal("5"), "price": Decimal("190.00")},
    {"name": "Elco Locks-75MM", "quantity": Decimal("5"), "price": Decimal("150.00")},
    {"name": "China Locks-20MM", "quantity": Decimal("36"), "price": Decimal("22.00")},
    {"name": "China Locks-25MM", "quantity": Decimal("36"), "price": Decimal("28.00")},
]


def ensure_initial_data(db: Session) -> None:
    """Seed single admin user and original catalogue/reference invoice on empty DB."""
    settings = get_settings()

    user_count = db.scalar(select(func.count(User.id))) or 0
    if user_count == 0:
        initial_pw = settings.admin_password or secrets.token_urlsafe(24)
        db.add(
            User(
                username=settings.admin_username,
                password_hash=hash_password(initial_pw),
            )
        )
        db.commit()

    product_count = db.scalar(select(func.count(Product.id))) or 0
    product_map: dict[str, Product] = {}
    if product_count == 0:
        for item in ORIGINAL_EXCEL_ITEMS:
            prod = Product(
                name=item["name"],
                default_price=item["price"],
                is_active=True,
            )
            db.add(prod)
            product_map[item["name"]] = prod
        db.commit()
        for prod in product_map.values():
            db.refresh(prod)

    invoice_count = db.scalar(select(func.count(Invoice.id))) or 0
    if invoice_count == 0:
        if not product_map:
            for prod in db.scalars(select(Product)).all():
                product_map[prod.name] = prod

        calc = calculate_invoice_totals(
            [
                {
                    "product_id": product_map[it["name"]].id if it["name"] in product_map else None,
                    "item_name": it["name"],
                    "quantity": it["quantity"],
                    "unit_price": it["price"],
                }
                for it in ORIGINAL_EXCEL_ITEMS
            ],
            Decimal("752.00"),
        )
        inv = Invoice(
            invoice_number="RFS_INV_2026_0001",
            document_type="ESTIMATION",
            invoice_date=date(2026, 12, 10),
            receiver_name="Godugula Ganesh PKd",
            sender_name=DEFAULT_SENDER,
            subtotal=calc.subtotal,
            freight_label="Freight",
            freight=calc.freight,
            grand_total=calc.grand_total,
        )
        for ci in calc.items:
            inv.items.append(
                InvoiceItem(
                    product_id=ci.product_id,
                    item_name=ci.item_name,
                    quantity=ci.quantity,
                    unit_price=ci.unit_price,
                    amount=ci.amount,
                    serial_number=ci.serial_number,
                )
            )
        db.add(inv)
        db.commit()
