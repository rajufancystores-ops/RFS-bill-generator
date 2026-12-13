from datetime import date
from decimal import Decimal
from io import BytesIO
import re
import zlib

from openpyxl import load_workbook
from PIL import Image
import pytest

from app.database.seed import ORIGINAL_EXCEL_ITEMS
from app.services.excel_generator import generate_invoice_excel
from app.services.invoice_calc import calculate_invoice_totals
from app.services.jpg_generator import PAGE_H, PAGE_W, generate_invoice_jpg
from app.services.pdf_generator import generate_invoice_pdf


def _build_sample_invoice(item_count: int) -> dict:
    raw = []
    for idx in range(item_count):
        if item_count == 9:
            src = ORIGINAL_EXCEL_ITEMS[idx]
            raw.append(
                {
                    "item_name": src["name"],
                    "quantity": src["quantity"],
                    "unit_price": src["price"],
                }
            )
        else:
            raw.append(
                {
                    "item_name": f"RFS Product Item #{idx + 1}",
                    "quantity": Decimal("10") + idx,
                    "unit_price": Decimal("25.00"),
                }
            )
    calc = calculate_invoice_totals(raw, Decimal("752.00"))
    return {
        "invoice_number": f"RFS_INV_2026_{item_count:04d}",
        "invoice_date": date(2026, 12, 10),
        "receiver_name": "Godugula Ganesh PKd",
        "sender_name": "Raju Fancy Stores",
        "subtotal": calc.subtotal,
        "freight": calc.freight,
        "grand_total": calc.grand_total,
        "items": [
            {
                "serial_number": it.serial_number,
                "item_name": it.item_name,
                "quantity": it.quantity,
                "unit_price": it.unit_price,
                "amount": it.amount,
            }
            for it in calc.items
        ],
    }


def _extract_pdf_page_count(pdf_bytes: bytes) -> int:
    # Count ReportLab page objects
    return len(re.findall(rb"/Type\s*/Page\b", pdf_bytes))


def _extract_decompressed_streams(pdf_bytes: bytes) -> str:
    chunks = []
    for match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", pdf_bytes, re.DOTALL):
        raw_stream = match.group(1)
        try:
            chunks.append(zlib.decompress(raw_stream).decode("latin-1", errors="ignore"))
        except zlib.error:
            chunks.append(raw_stream.decode("latin-1", errors="ignore"))
    return "\n".join(chunks)


@pytest.mark.parametrize("count,min_pages", [(1, 1), (7, 1), (9, 1), (15, 2), (20, 2), (35, 3), (50, 3)])
def test_pdf_generation_across_item_counts(count: int, min_pages: int):
    invoice = _build_sample_invoice(count)
    pdf_bytes = generate_invoice_pdf(invoice, page_compression=0)

    assert pdf_bytes.startswith(b"%PDF-")
    assert pdf_bytes.rstrip().endswith(b"%%EOF")
    pages = _extract_pdf_page_count(pdf_bytes)
    assert pages >= min_pages

    # Confirm ReportLab embedded our custom TTF fonts, logo/watermark images, and title
    assert b"PlayfairDisplay-Bold" in pdf_bytes
    assert b"NotoSans-Bold" in pdf_bytes
    assert b"/Subtype /Image" in pdf_bytes
    assert invoice["invoice_number"].encode("ascii") in pdf_bytes
    assert len(pdf_bytes) > 50000


def test_excel_generation_with_all_nine_items():
    invoice = _build_sample_invoice(9)
    xlsx_bytes = generate_invoice_excel(invoice)

    wb = load_workbook(BytesIO(xlsx_bytes), data_only=False)
    ws = wb["Invoice"]

    assert ws["B1"].value == "Raju Fancy Stores"
    assert "9490049030" in str(ws["B3"].value)
    assert "8885022707" in str(ws["B3"].value)
    assert ws["A4"].value == "Date: 10-Dec-2026"
    assert ws["B4"].value == "To: Godugula Ganesh PKd"
    assert ws["D4"].value == "From: Raju Fancy Stores"
    assert ws["E4"].value == "No: RFS_INV_2026_0009"

    # Verify all 9 product rows (rows 8..16)
    expected_names = [item["name"] for item in ORIGINAL_EXCEL_ITEMS]
    actual_names = [ws.cell(row=8 + idx, column=2).value for idx in range(9)]
    assert actual_names == expected_names

    # Verify formulas and totals rows
    assert ws["E8"].value == "=C8*D8"
    assert ws["D17"].value == "Subtotal:"
    assert ws["E17"].value == "=SUM(E8:E16)"
    assert ws["D18"].value == "Freight:"
    assert ws["E18"].value == 752.0
    assert ws["D19"].value == "Total:"
    assert ws["E19"].value == "=E17+E18"
    # Verify logo image embedded
    assert len(ws._images) == 1


def test_custom_type_and_freight_label_in_pdf_and_excel():
    invoice = _build_sample_invoice(2)
    invoice["invoice_number"] = "EST-2026-099"
    invoice["document_type"] = "ESTIMATION"
    invoice["freight_label"] = "Packing & Transport"

    pdf_bytes = generate_invoice_pdf(invoice, page_compression=0)
    assert pdf_bytes.startswith(b"%PDF-")
    assert b"EST-2026-099" in pdf_bytes

    xlsx_bytes = generate_invoice_excel(invoice)
    wb = load_workbook(BytesIO(xlsx_bytes), data_only=False)
    ws = wb["Invoice"]
    assert ws["A5"].value == "ESTIMATION"
    assert ws["D11"].value == "Packing & Transport:"


@pytest.mark.parametrize("count,expect_tall", [(1, False), (9, False), (15, True), (35, True)])
def test_jpg_generation_dynamic_height(count: int, expect_tall: bool):
    invoice = _build_sample_invoice(count)
    invoice["document_type"] = "ESTIMATION" if count == 9 else "INVOICE"
    invoice["freight_label"] = "Transport" if count == 9 else "Freight"
    jpg_bytes = generate_invoice_jpg(invoice)

    assert jpg_bytes.startswith(b"\xff\xd8\xff")
    img = Image.open(BytesIO(jpg_bytes))
    assert img.format == "JPEG"
    assert img.width == PAGE_W
    if expect_tall:
        assert img.height > PAGE_H
    else:
        assert img.height == PAGE_H
