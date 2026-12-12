from dataclasses import dataclass
from decimal import Decimal

from app.utils.currency import QTY_QUANT, round_money


@dataclass(frozen=True)
class CalculatedItem:
    serial_number: int
    product_id: int | None
    item_name: str
    quantity: Decimal
    unit_price: Decimal
    amount: Decimal


@dataclass(frozen=True)
class CalculatedInvoice:
    items: list[CalculatedItem]
    subtotal: Decimal
    freight: Decimal
    grand_total: Decimal


def calculate_invoice_totals(
    raw_items: list[dict],
    raw_freight: Decimal | int | float | str,
) -> CalculatedInvoice:
    """Validate line items and compute exact Decimal subtotal, freight, and grand total."""
    if not raw_items:
        raise ValueError("Invoice must contain at least one product item.")

    freight = round_money(raw_freight)
    if freight < Decimal("0.00"):
        raise ValueError("Freight cannot be negative.")

    calculated_items: list[CalculatedItem] = []
    subtotal = Decimal("0.00")

    for idx, entry in enumerate(raw_items, start=1):
        name = str(entry.get("item_name", "")).strip()
        if not name:
            raise ValueError(f"Item on row {idx} must have a product name.")

        qty = Decimal(str(entry.get("quantity", 0))).quantize(QTY_QUANT)
        if qty <= Decimal("0"):
            raise ValueError(f"Quantity for '{name}' must be greater than zero.")

        unit_price = round_money(entry.get("unit_price", 0))
        if unit_price < Decimal("0.00"):
            raise ValueError(f"Price for '{name}' cannot be negative.")

        amount = round_money(qty * unit_price)
        subtotal = round_money(subtotal + amount)

        product_id = entry.get("product_id")
        calculated_items.append(
            CalculatedItem(
                serial_number=idx,
                product_id=int(product_id) if product_id is not None else None,
                item_name=name,
                quantity=qty,
                unit_price=unit_price,
                amount=amount,
            )
        )

    grand_total = round_money(subtotal + freight)
    return CalculatedInvoice(
        items=calculated_items,
        subtotal=subtotal,
        freight=freight,
        grand_total=grand_total,
    )
