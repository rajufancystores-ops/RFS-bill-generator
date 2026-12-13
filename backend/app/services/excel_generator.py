from io import BytesIO
from pathlib import Path

from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from app.core.constants import BUSINESS_NAME, PHONE_DISPLAY, TAGLINE
from app.utils.currency import format_invoice_date

LOGO_PATH = Path(__file__).resolve().parents[1] / "assets" / "rfs-logo.png"


def generate_invoice_excel(invoice_data: dict) -> bytes:
    """Generate a formatted, editable A4-landscape OpenPyXL workbook for an invoice."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Invoice"

    # Page setup for clean A4 landscape printing
    ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0

    # Column widths across A..E
    col_widths = {"A": 10, "B": 42, "C": 14, "D": 16, "E": 20}
    for col_letter, width in col_widths.items():
        ws.column_dimensions[col_letter].width = width

    # Colors & styles
    ivory_fill = PatternFill(start_color="FDF9F0", end_color="FDF9F0", fill_type="solid")
    beige_fill = PatternFill(start_color="F9F1DF", end_color="F9F1DF", fill_type="solid")
    freight_fill = PatternFill(start_color="F8EBD2", end_color="F8EBD2", fill_type="solid")
    charcoal_fill = PatternFill(start_color="1D1D1D", end_color="1D1D1D", fill_type="solid")

    thin_gold = Side(border_style="thin", color="C4B18D")
    med_gold = Side(border_style="medium", color="C99E38")
    cell_border = Border(left=thin_gold, right=thin_gold, top=thin_gold, bottom=thin_gold)
    total_border = Border(left=med_gold, right=med_gold, top=med_gold, bottom=med_gold)

    center_align = Alignment(horizontal="center", vertical="center", wrap_text=True)

    # Header Rows (1..3)
    ws.row_dimensions[1].height = 30
    ws.row_dimensions[2].height = 18
    ws.row_dimensions[3].height = 20

    ws.merge_cells("B1:E1")
    ws.merge_cells("B2:E2")
    ws.merge_cells("B3:E3")

    for r in range(1, 4):
        for col in range(1, 6):
            ws.cell(row=r, column=col).fill = ivory_fill

    ws["B1"] = BUSINESS_NAME
    ws["B1"].font = Font(name="Georgia", size=22, bold=True, color="171717")
    ws["B1"].alignment = center_align

    ws["B2"] = TAGLINE
    ws["B2"].font = Font(name="Calibri", size=10, bold=True, color="444444")
    ws["B2"].alignment = center_align

    ws["B3"] = f"Phone: {PHONE_DISPLAY}"
    ws["B3"].font = Font(name="Calibri", size=11, bold=True, color="171717")
    ws["B3"].alignment = center_align

    if LOGO_PATH.exists():
        img = XLImage(str(LOGO_PATH))
        img.width = 68
        img.height = 64
        ws.add_image(img, "A1")

    # Row 4: Metadata Strip (Date | To | From | Invoice No)
    ws.row_dimensions[4].height = 26
    ws.merge_cells("B4:C4")
    ws["A4"] = f"Date: {format_invoice_date(invoice_data['invoice_date'])}"
    ws["B4"] = f"To: {invoice_data['receiver_name']}"
    ws["D4"] = f"From: {invoice_data['sender_name']}"
    ws["E4"] = f"No: {invoice_data['invoice_number']}"

    for col in range(1, 6):
        c = ws.cell(row=4, column=col)
        c.fill = beige_fill
        c.border = cell_border
        c.alignment = center_align
        c.font = Font(name="Calibri", size=10.5, bold=True, color="171717")

    # Row 5: Document Type Banner (e.g. INVOICE, ESTIMATION)
    ws.row_dimensions[5].height = 26
    ws.merge_cells("A5:E5")
    ws["A5"] = str(invoice_data.get("document_type") or "ESTIMATION").strip() or "ESTIMATION"
    ws["A5"].font = Font(name="Georgia", size=14, bold=True, color="FFFFFF")
    ws["A5"].alignment = center_align
    for col in range(1, 6):
        c = ws.cell(row=5, column=col)
        c.fill = charcoal_fill
        c.border = total_border

    # Row 6: Blank Spacer
    ws.row_dimensions[6].height = 8

    # Row 7: Table Header
    header_row = 7
    ws.row_dimensions[header_row].height = 24
    headers = ["S.NO", "Items", "Qnty", "Price", "Amount"]
    for idx, text in enumerate(headers, start=1):
        c = ws.cell(row=header_row, column=idx, value=text)
        c.fill = charcoal_fill
        c.font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        c.alignment = center_align
        c.border = cell_border

    # Item Rows
    first_item_row = header_row + 1
    current_row = first_item_row
    inr_format = '"₹"#,##0.##'

    for idx, item in enumerate(invoice_data["items"], start=1):
        ws.row_dimensions[current_row].height = 22
        qty_val = float(item["quantity"])
        price_val = float(item["unit_price"])

        c_sno = ws.cell(row=current_row, column=1, value=int(item.get("serial_number", idx)))
        c_name = ws.cell(row=current_row, column=2, value=str(item["item_name"]))
        c_qty = ws.cell(row=current_row, column=3, value=int(qty_val) if qty_val.is_integer() else qty_val)
        c_price = ws.cell(row=current_row, column=4, value=price_val)
        c_amt = ws.cell(row=current_row, column=5, value=f"=C{current_row}*D{current_row}")

        c_price.number_format = inr_format
        c_amt.number_format = inr_format

        for c in (c_sno, c_name, c_qty, c_price, c_amt):
            c.fill = ivory_fill
            c.border = cell_border
            c.alignment = center_align
            c.font = Font(name="Calibri", size=11, bold=True, color="171717")

        current_row += 1

    last_item_row = current_row - 1

    # Subtotal Row
    subtotal_row = current_row
    ws.row_dimensions[subtotal_row].height = 22
    for col in range(1, 4):
        c = ws.cell(row=subtotal_row, column=col, value="")
        c.fill = ivory_fill
        c.border = cell_border
    c_sub_lbl = ws.cell(row=subtotal_row, column=4, value="Subtotal:")
    c_sub_val = ws.cell(row=subtotal_row, column=5, value=f"=SUM(E{first_item_row}:E{last_item_row})")
    c_sub_val.number_format = inr_format
    for c in (c_sub_lbl, c_sub_val):
        c.fill = ivory_fill
        c.border = cell_border
        c.alignment = center_align
        c.font = Font(name="Calibri", size=11, bold=True, color="171717")

    # Freight / Extra Charge Row
    freight_row = subtotal_row + 1
    ws.row_dimensions[freight_row].height = 22
    for col in range(1, 4):
        c = ws.cell(row=freight_row, column=col, value="")
        c.fill = ivory_fill
        c.border = cell_border
    raw_freight_lbl = str(invoice_data.get("freight_label") or "Freight").strip().rstrip(":") or "Freight"
    c_fr_lbl = ws.cell(row=freight_row, column=4, value=f"{raw_freight_lbl}:")
    c_fr_val = ws.cell(row=freight_row, column=5, value=float(invoice_data["freight"]))
    c_fr_val.number_format = inr_format
    for c in (c_fr_lbl, c_fr_val):
        c.fill = freight_fill
        c.border = cell_border
        c.alignment = center_align
        c.font = Font(name="Calibri", size=11, bold=True, color="171717")

    # Grand Total Row
    total_row = freight_row + 1
    ws.row_dimensions[total_row].height = 26
    for col in range(1, 4):
        c = ws.cell(row=total_row, column=col, value="")
        c.fill = ivory_fill
        c.border = cell_border
    c_tot_lbl = ws.cell(row=total_row, column=4, value="Total:")
    c_tot_val = ws.cell(row=total_row, column=5, value=f"=E{subtotal_row}+E{freight_row}")
    c_tot_val.number_format = '"₹"#,##0.##"/-"'
    for c in (c_tot_lbl, c_tot_val):
        c.fill = charcoal_fill
        c.border = total_border
        c.alignment = center_align
        c.font = Font(name="Calibri", size=12, bold=True, color="FFFFFF")

    out = BytesIO()
    wb.save(out)
    return out.getvalue()
