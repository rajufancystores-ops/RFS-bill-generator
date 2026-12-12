import re
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.invoice import Invoice

INVOICE_NUM_PATTERN = re.compile(r"^RFS_INV_(\d{4})_(\d+)$")


def generate_next_invoice_number(db: Session, invoice_date: date | None = None) -> str:
    """Generate the next sequential invoice number for the given year (e.g. RFS_INV_2026_0001)."""
    year = (invoice_date or date.today()).year
    prefix = f"RFS_INV_{year}_"
    existing_numbers = db.scalars(
        select(Invoice.invoice_number).where(Invoice.invoice_number.like(f"{prefix}%"))
    ).all()

    max_seq = 0
    for num in existing_numbers:
        match = INVOICE_NUM_PATTERN.match(num)
        if match and int(match.group(1)) == year:
            max_seq = max(max_seq, int(match.group(2)))

    return f"{prefix}{max_seq + 1:04d}"
