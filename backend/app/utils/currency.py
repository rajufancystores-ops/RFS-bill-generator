from datetime import date
from decimal import Decimal, ROUND_HALF_UP

MONEY_QUANT = Decimal("0.01")
QTY_QUANT = Decimal("0.001")


def round_money(value: Decimal | int | float | str) -> Decimal:
    """Round a monetary value to 2 decimal places using half-up rounding."""
    return Decimal(str(value)).quantize(MONEY_QUANT, rounding=ROUND_HALF_UP)


def format_indian_digits(integer_part: str) -> str:
    """Format a non-negative integer string using the Indian numbering system (e.g. 1,23,456)."""
    if len(integer_part) <= 3:
        return integer_part
    last_three = integer_part[-3:]
    rest = integer_part[:-3]
    groups = []
    while len(rest) > 2:
        groups.append(rest[-2:])
        rest = rest[:-2]
    if rest:
        groups.append(rest)
    groups.reverse()
    return ",".join(groups) + "," + last_three


def format_inr(value: Decimal | int | float | str, with_suffix: bool = False) -> str:
    """Format a monetary amount with Indian Rupee symbol and Indian comma grouping."""
    dec = round_money(value)
    sign = "-" if dec < 0 else ""
    dec = abs(dec)
    int_str, frac_str = f"{dec:.2f}".split(".")
    grouped = format_indian_digits(int_str)
    if frac_str == "00":
        formatted = f"{sign}₹{grouped}"
    else:
        formatted = f"{sign}₹{grouped}.{frac_str}"
    return f"{formatted}/-" if with_suffix else formatted


def format_quantity(value: Decimal | int | float | str) -> str:
    """Format quantity cleanly without unnecessary trailing decimal zeros."""
    dec = Decimal(str(value)).quantize(QTY_QUANT, rounding=ROUND_HALF_UP)
    normalized = format(dec.normalize(), "f")
    if "." in normalized:
        normalized = normalized.rstrip("0").rstrip(".")
    return normalized


def format_invoice_date(value: date) -> str:
    """Format invoice date matching the approved template: 10-Dec-2026."""
    return value.strftime("%d-%b-%Y")
