from datetime import date
from decimal import Decimal
import pytest

from app.database.seed import ORIGINAL_EXCEL_ITEMS
from app.services.invoice_calc import calculate_invoice_totals
from app.utils.currency import format_inr, format_invoice_date, format_quantity


def test_original_nine_items_exact_totals():
    raw_items = [
        {
            "item_name": item["name"],
            "quantity": item["quantity"],
            "unit_price": item["price"],
        }
        for item in ORIGINAL_EXCEL_ITEMS
    ]
    calc = calculate_invoice_totals(raw_items, Decimal("752"))
    assert len(calc.items) == 9
    assert calc.subtotal == Decimal("31398.00")
    assert calc.freight == Decimal("752.00")
    assert calc.grand_total == Decimal("32150.00")


def test_decimal_prices_and_quantities():
    calc = calculate_invoice_totals(
        [
            {"item_name": "Ribbon Roll", "quantity": "2.5", "unit_price": "45.55"},
            {"item_name": "Fancy Clips", "quantity": "3", "unit_price": "19.99"},
        ],
        "12.35",
    )
    assert calc.items[0].amount == Decimal("113.88")
    assert calc.items[1].amount == Decimal("59.97")
    assert calc.subtotal == Decimal("173.85")
    assert calc.grand_total == Decimal("186.20")


def test_invalid_invoice_inputs_rejected():
    with pytest.raises(ValueError):
        calculate_invoice_totals([], 0)

    with pytest.raises(ValueError):
        calculate_invoice_totals(
            [{"item_name": "   ", "quantity": 1, "unit_price": 10}],
            0,
        )

    with pytest.raises(ValueError):
        calculate_invoice_totals(
            [{"item_name": "Lock", "quantity": 0, "unit_price": 10}],
            0,
        )

    with pytest.raises(ValueError):
        calculate_invoice_totals(
            [{"item_name": "Lock", "quantity": 2, "unit_price": -5}],
            0,
        )

    with pytest.raises(ValueError):
        calculate_invoice_totals(
            [{"item_name": "Lock", "quantity": 2, "unit_price": 10}],
            -1,
        )


def test_indian_currency_and_date_formatting():
    assert format_inr(125) == "₹125"
    assert format_inr(2000) == "₹2,000"
    assert format_inr(20000) == "₹20,000"
    assert format_inr(32150, with_suffix=True) == "₹32,150/-"
    assert format_inr(Decimal("123456.50")) == "₹1,23,456.50"
    assert format_quantity(Decimal("160.000")) == "160"
    assert format_quantity(Decimal("2.500")) == "2.5"
    assert format_invoice_date(date(2026, 12, 10)) == "10-Dec-2026"
