from io import BytesIO
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from app.core.constants import BUSINESS_NAME, PHONE_DISPLAY, TAGLINE
from app.utils.currency import format_inr, format_invoice_date, format_quantity

ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
LOGO_PATH = ASSETS_DIR / "rfs-logo.png"
WATERMARK_PATH = ASSETS_DIR / "rfs-watermark.png"

# Color palette matching the approved RFS invoice template
COLOR_IVORY = colors.HexColor("#FDF9F0")
COLOR_BEIGE = colors.HexColor("#F9F1DF")
COLOR_FREIGHT_BG = colors.HexColor("#F8EBD2")
COLOR_CHARCOAL = colors.HexColor("#1D1D1D")
COLOR_INK = colors.HexColor("#171717")
COLOR_GOLD = colors.HexColor("#C99E38")
COLOR_GOLD_LIGHT = colors.HexColor("#DFC16E")
COLOR_GOLD_DARK = colors.HexColor("#9D7824")
COLOR_GRID = colors.HexColor("#C4B18D")
COLOR_WHITE = colors.white

_FONTS_REGISTERED = False


def _register_fonts() -> None:
    global _FONTS_REGISTERED
    if _FONTS_REGISTERED:
        return
    font_files = {
        "PlayfairBold": "PlayfairDisplay-Bold.ttf",
        "NotoSerif": "NotoSerif-Regular.ttf",
        "NotoSerifBold": "NotoSerif-Bold.ttf",
        "NotoSans": "NotoSans-Regular.ttf",
        "NotoSansSemiBold": "NotoSans-SemiBold.ttf",
        "NotoSansBold": "NotoSans-Bold.ttf",
    }
    for font_name, filename in font_files.items():
        path = FONTS_DIR / filename
        if path.exists():
            pdfmetrics.registerFont(TTFont(font_name, str(path)))
    _FONTS_REGISTERED = True


def _draw_tapered_gold_line(
    c: canvas.Canvas, x_start: float, x_end: float, y: float, thickness: float = 1.8
) -> None:
    """Draw a decorative metallic gold bar that tapers cleanly at the outer tip."""
    c.saveState()
    c.setFillColor(COLOR_GOLD)
    p = c.beginPath()
    if x_start < x_end:
        # tapers from left (point) to right (thick) or vice versa? Keep outer point, inner thick
        p.moveTo(x_start, y)
        p.lineTo(x_end, y + thickness / 2)
        p.lineTo(x_end, y - thickness / 2)
    else:
        p.moveTo(x_start, y)
        p.lineTo(x_end, y + thickness / 2)
        p.lineTo(x_end, y - thickness / 2)
    p.close()
    c.drawPath(p, stroke=0, fill=1)
    c.restoreState()


def _draw_outer_frame(c: canvas.Canvas, width: float, height: float) -> None:
    """Draw the ivory background, decorative double border, and diagonal corner accents."""
    c.saveState()
    # Full ivory background
    c.setFillColor(COLOR_IVORY)
    c.rect(0, 0, width, height, stroke=0, fill=1)

    m = 13.0
    notch = 18.0
    # Outer charcoal frame with concave/chamfered corners
    c.setStrokeColor(COLOR_CHARCOAL)
    c.setLineWidth(1.2)
    p = c.beginPath()
    p.moveTo(m + notch, m)
    p.lineTo(width - m - notch, m)
    p.lineTo(width - m, m + notch)
    p.lineTo(width - m, height - m - notch)
    p.lineTo(width - m - notch, height - m)
    p.lineTo(m + notch, height - m)
    p.lineTo(m, height - m - notch)
    p.lineTo(m, m + notch)
    p.close()
    c.drawPath(p, stroke=1, fill=0)

    # Inner gold frame
    m2 = m + 3.5
    notch2 = 16.0
    c.setStrokeColor(COLOR_GOLD)
    c.setLineWidth(1.4)
    p2 = c.beginPath()
    p2.moveTo(m2 + notch2, m2)
    p2.lineTo(width - m2 - notch2, m2)
    p2.lineTo(width - m2, m2 + notch2)
    p2.lineTo(width - m2, height - m2 - notch2)
    p2.lineTo(width - m2 - notch2, height - m2)
    p2.lineTo(m2 + notch2, height - m2)
    p2.lineTo(m2, height - m2 - notch2)
    p2.lineTo(m2, m2 + notch2)
    p2.close()
    c.drawPath(p2, stroke=1, fill=0)

    # Top-right black & gold diagonal corner ribbon
    tr_outer = 62.0
    tr_band = 10.0
    c.setFillColor(COLOR_CHARCOAL)
    tri_tr = c.beginPath()
    tri_tr.moveTo(width - m, height - m)
    tri_tr.lineTo(width - m - tr_outer + 18, height - m)
    tri_tr.lineTo(width - m, height - m - tr_outer + 18)
    tri_tr.close()
    c.drawPath(tri_tr, stroke=0, fill=1)

    c.setFillColor(COLOR_GOLD)
    band_tr = c.beginPath()
    band_tr.moveTo(width - m - tr_outer + 6, height - m)
    band_tr.lineTo(width - m - tr_outer - tr_band + 6, height - m)
    band_tr.lineTo(width - m, height - m - tr_outer - tr_band + 6)
    band_tr.lineTo(width - m, height - m - tr_outer + 6)
    band_tr.close()
    c.drawPath(band_tr, stroke=0, fill=1)

    # Bottom-left black & gold diagonal corner ribbon
    bl_outer = 62.0
    c.setFillColor(COLOR_CHARCOAL)
    tri_bl = c.beginPath()
    tri_bl.moveTo(m, m)
    tri_bl.lineTo(m + bl_outer - 18, m)
    tri_bl.lineTo(m, m + bl_outer - 18)
    tri_bl.close()
    c.drawPath(tri_bl, stroke=0, fill=1)

    c.setFillColor(COLOR_GOLD)
    band_bl = c.beginPath()
    band_bl.moveTo(m + bl_outer - 6, m)
    band_bl.lineTo(m + bl_outer + tr_band - 6, m)
    band_bl.lineTo(m, m + bl_outer + tr_band - 6)
    band_bl.lineTo(m, m + bl_outer - 6)
    band_bl.close()
    c.drawPath(band_bl, stroke=0, fill=1)

    c.restoreState()


def _draw_phone_icon(c: canvas.Canvas, cx: float, cy: float, radius: float = 7.5) -> None:
    """Draw a gold circle phone badge matching the approved header."""
    c.saveState()
    c.setFillColor(COLOR_GOLD)
    c.circle(cx, cy, radius, stroke=0, fill=1)
    # Minimal handset shape in white
    c.setStrokeColor(COLOR_WHITE)
    c.setLineWidth(1.5)
    c.setLineCap(1)
    p = c.beginPath()
    p.moveTo(cx - 2.6, cy + 2.8)
    p.curveTo(cx - 3.6, cy + 1.0, cx - 1.0, cy - 3.6, cx + 2.8, cy - 2.6)
    c.drawPath(p, stroke=1, fill=0)
    c.restoreState()


def _draw_calendar_icon(c: canvas.Canvas, x: float, y: float, size: float = 12.0) -> None:
    """Draw a crisp miniature calendar icon next to Date:."""
    c.saveState()
    c.setStrokeColor(COLOR_CHARCOAL)
    c.setLineWidth(1.0)
    c.roundRect(x, y, size, size - 1.5, 1.5, stroke=1, fill=0)
    c.line(x, y + size - 4.5, x + size, y + size - 4.5)
    c.line(x + 3.2, y + size - 1.5, x + 3.2, y + size + 0.8)
    c.line(x + size - 3.2, y + size - 1.5, x + size - 3.2, y + size + 0.8)
    for dx in (3.2, 6.0, 8.8):
        for dy in (2.5, 5.0):
            c.circle(x + dx, y + dy, 0.55, stroke=0, fill=1)
    c.restoreState()


def _draw_header_and_strip(
    c: canvas.Canvas,
    width: float,
    height: float,
    invoice_date_str: str,
    receiver_name: str,
    sender_name: str,
    document_type: str,
    page_num: int,
    total_pages: int,
) -> float:
    """Draw RFS logo, branding, Date/To/From strip, and title plaque. Returns table top Y."""
    # 1. RFS Crown Logo on Left
    if LOGO_PATH.exists():
        logo_h = 72.0
        logo_w = logo_h * (407.0 / 383.0)
        c.drawImage(
            str(LOGO_PATH),
            x=92.0,
            y=height - 102.0,
            width=logo_w,
            height=logo_h,
            mask="auto",
        )

    # Vertical divider ONLY on the left between logo and shop branding
    c.saveState()
    c.setStrokeColor(COLOR_CHARCOAL)
    c.setLineWidth(1.2)
    c.line(208.0, height - 32.0, 208.0, height - 96.0)
    c.restoreState()

    # 2. Shop Branding centered across the page (open clean right side, NO right divider)
    brand_cx = 438.0
    c.setFillColor(COLOR_INK)
    c.setFont("PlayfairBold", 31.0)
    c.drawCentredString(brand_cx, height - 60.0, BUSINESS_NAME)

    # Tagline flanked by tapered gold lines
    c.setFont("NotoSansSemiBold", 9.8)
    tagline_spaced = "  ".join(list(TAGLINE)) if False else TAGLINE
    tagline_w = pdfmetrics.stringWidth(tagline_spaced, "NotoSansSemiBold", 9.8)
    c.setFillColor(COLOR_CHARCOAL)
    c.drawCentredString(brand_cx, height - 77.0, tagline_spaced)
    _draw_tapered_gold_line(c, brand_cx - tagline_w / 2 - 48, brand_cx - tagline_w / 2 - 8, height - 73.5, 2.2)
    _draw_tapered_gold_line(c, brand_cx + tagline_w / 2 + 48, brand_cx + tagline_w / 2 + 8, height - 73.5, 2.2)

    # Phone numbers centered below tagline
    phone_y = height - 96.0
    phone_w = pdfmetrics.stringWidth(PHONE_DISPLAY, "NotoSansBold", 12.2)
    total_phone_block = 20.0 + phone_w
    phone_start_x = brand_cx - total_phone_block / 2
    _draw_phone_icon(c, phone_start_x + 7.5, phone_y + 4.0, radius=7.5)
    c.setFillColor(COLOR_INK)
    c.setFont("NotoSansBold", 12.2)
    c.drawString(phone_start_x + 21.0, phone_y, PHONE_DISPLAY)

    # 3. Date, To and From Strip
    strip_x = 34.0
    strip_w = width - 68.0
    strip_h = 27.0
    strip_y = height - 134.0

    c.saveState()
    c.setFillColor(COLOR_BEIGE)
    c.setStrokeColor(COLOR_GOLD_DARK)
    c.setLineWidth(0.95)
    c.roundRect(strip_x, strip_y, strip_w, strip_h, 6.5, stroke=1, fill=1)

    col1_w = strip_w * 0.29
    col2_w = strip_w * 0.37
    col3_w = strip_w - col1_w - col2_w

    c.setStrokeColor(COLOR_CHARCOAL)
    c.setLineWidth(0.85)
    c.line(strip_x + col1_w, strip_y + 4.5, strip_x + col1_w, strip_y + strip_h - 4.5)
    c.line(
        strip_x + col1_w + col2_w,
        strip_y + 4.5,
        strip_x + col1_w + col2_w,
        strip_y + strip_h - 4.5,
    )
    c.restoreState()

    text_y = strip_y + 9.0
    # Section 1: Date:
    c1_cx = strip_x + col1_w / 2
    date_label = "Date: "
    lbl_w = pdfmetrics.stringWidth(date_label, "NotoSerifBold", 10.5)
    val_w = pdfmetrics.stringWidth(invoice_date_str, "NotoSansSemiBold", 10.5)
    icon_gap = 16.0
    date_start = c1_cx - (icon_gap + lbl_w + val_w) / 2
    _draw_calendar_icon(c, date_start, strip_y + 7.5, size=11.5)
    c.setFillColor(COLOR_INK)
    c.setFont("NotoSerifBold", 10.5)
    c.drawString(date_start + icon_gap, text_y, date_label)
    c.setFont("NotoSansSemiBold", 10.5)
    c.drawString(date_start + icon_gap + lbl_w, text_y, invoice_date_str)

    # Section 2: To:
    c2_cx = strip_x + col1_w + col2_w / 2
    _draw_labeled_center_text(c, c2_cx, text_y, "To: ", receiver_name, max_w=col2_w - 16.0)

    # Section 3: From:
    c3_cx = strip_x + col1_w + col2_w + col3_w / 2
    _draw_labeled_center_text(c, c3_cx, text_y, "From: ", sender_name, max_w=col3_w - 16.0)

    # 4. Document Type Title Plaque (e.g., INVOICE, ESTIMATION)
    base_title = (document_type or "ESTIMATION").strip() or "ESTIMATION"
    title_text = base_title if total_pages == 1 else f"{base_title} ({page_num}/{total_pages})"

    title_font_size = 16.5
    text_w = pdfmetrics.stringWidth(title_text, "PlayfairBold", title_font_size)
    plaque_w = max(210.0, min(320.0, text_w + 46.0))
    while text_w > plaque_w - 28.0 and title_font_size > 9.5:
        title_font_size -= 0.5
        text_w = pdfmetrics.stringWidth(title_text, "PlayfairBold", title_font_size)

    plaque_h = 26.0
    plaque_x = (width - plaque_w) / 2
    plaque_y = strip_y - 34.0

    # Decorative gold lines on left and right of plaque
    _draw_tapered_gold_line(c, plaque_x - 76.0, plaque_x - 14.0, plaque_y + 15.0, 2.2)
    _draw_tapered_gold_line(c, plaque_x - 62.0, plaque_x - 14.0, plaque_y + 10.0, 1.1)
    _draw_tapered_gold_line(c, plaque_x + plaque_w + 76.0, plaque_x + plaque_w + 14.0, plaque_y + 15.0, 2.2)
    _draw_tapered_gold_line(c, plaque_x + plaque_w + 62.0, plaque_x + plaque_w + 14.0, plaque_y + 10.0, 1.1)

    c.saveState()
    c.setFillColor(COLOR_CHARCOAL)
    c.setStrokeColor(COLOR_GOLD)
    c.setLineWidth(1.6)
    c.roundRect(plaque_x, plaque_y, plaque_w, plaque_h, 9.0, stroke=1, fill=1)
    c.restoreState()

    c.setFillColor(COLOR_WHITE)
    c.setFont("PlayfairBold", title_font_size)
    c.drawCentredString(width / 2, plaque_y + (plaque_h - title_font_size * 0.72) / 2 + 1.0, title_text)

    return plaque_y - 10.0


def _draw_labeled_center_text(
    c: canvas.Canvas,
    cx: float,
    y: float,
    label: str,
    value: str,
    max_w: float,
) -> None:
    font_size = 10.5
    while font_size > 7.5:
        lw = pdfmetrics.stringWidth(label, "NotoSerifBold", font_size)
        vw = pdfmetrics.stringWidth(value, "NotoSansSemiBold", font_size)
        if lw + vw <= max_w:
            break
        font_size -= 0.5
    lw = pdfmetrics.stringWidth(label, "NotoSerifBold", font_size)
    vw = pdfmetrics.stringWidth(value, "NotoSansSemiBold", font_size)
    start_x = cx - (lw + vw) / 2
    c.setFillColor(COLOR_INK)
    c.setFont("NotoSerifBold", font_size)
    c.drawString(start_x, y, label)
    c.setFont("NotoSansSemiBold", font_size)
    c.drawString(start_x + lw, y, value)


def _draw_footer_ornament(c: canvas.Canvas, width: float) -> None:
    """Draw the centered bottom metallic gold diamond & scroll ornament."""
    cx = width / 2
    cy = 27.0
    c.saveState()
    _draw_tapered_gold_line(c, cx - 145.0, cx - 34.0, cy, 1.8)
    _draw_tapered_gold_line(c, cx + 145.0, cx + 34.0, cy, 1.8)

    c.setStrokeColor(COLOR_GOLD)
    c.setLineWidth(1.5)
    c.setFillColor(COLOR_IVORY)
    # Left & right infinity loops
    for sign in (-1, 1):
        p = c.beginPath()
        p.moveTo(cx + sign * 8.0, cy)
        p.curveTo(cx + sign * 16.0, cy + 7.0, cx + sign * 28.0, cy + 5.0, cx + sign * 33.0, cy)
        p.curveTo(cx + sign * 28.0, cy - 5.0, cx + sign * 16.0, cy - 7.0, cx + sign * 8.0, cy)
        c.drawPath(p, stroke=1, fill=0)

    # Central gold diamond
    d = c.beginPath()
    d.moveTo(cx, cy + 8.5)
    d.lineTo(cx + 8.5, cy)
    d.lineTo(cx, cy - 8.5)
    d.lineTo(cx - 8.5, cy)
    d.close()
    c.drawPath(d, stroke=1, fill=1)
    c.restoreState()


def generate_invoice_pdf(invoice_data: dict, page_compression: int = 1) -> bytes:
    """
    Generate an A4 Landscape PDF reproducing the approved Raju Fancy Stores template.

    Supports dynamic pagination for any number of line items (1 to 50+ items).
    """
    _register_fonts()
    buf = BytesIO()
    width, height = landscape(A4)
    c = canvas.Canvas(buf, pagesize=(width, height), pageCompression=page_compression)
    c.setTitle(f"{invoice_data['invoice_number']} - {BUSINESS_NAME}")

    table_x = 34.0
    table_w = width - 68.0
    col_widths = [88.0, 312.0, 118.0, 118.0, table_w - (88.0 + 312.0 + 118.0 + 118.0)]
    col_edges = [table_x]
    for cw in col_widths:
        col_edges.append(col_edges[-1] + cw)

    header_h = 25.0
    base_row_h = 21.5
    freight_h = 23.0
    total_h = 26.0
    bottom_clearance = 48.0  # Keep space above bottom border & ornament

    # Prepare wrapped lines for each item to compute exact row heights
    prepared_rows = []
    for idx, item in enumerate(invoice_data["items"], start=1):
        wrapped = simpleSplit(str(item["item_name"]), "NotoSansSemiBold", 10.2, col_widths[1] - 16.0)
        if not wrapped:
            wrapped = [str(item["item_name"])]
        row_h = max(base_row_h, len(wrapped) * 13.0 + 9.0)
        prepared_rows.append(
            {
                "serial": str(item.get("serial_number", idx)),
                "lines": wrapped,
                "qty": format_quantity(item["quantity"]),
                "price": format_inr(item["unit_price"]),
                "amount": format_inr(item["amount"]),
                "height": row_h,
            }
        )

    # Estimate table top Y (consistent across pages)
    sample_table_top_y = height - 178.0
    max_body_height_regular = sample_table_top_y - header_h - bottom_clearance
    max_body_height_final = max_body_height_regular - (freight_h + total_h)

    # Paginate items cleanly so totals never overlap footer and always stay on final page
    pages: list[list[dict]] = []
    current_page: list[dict] = []
    current_h = 0.0
    for row in prepared_rows:
        if current_page and (current_h + row["height"] > max_body_height_regular):
            pages.append(current_page)
            current_page = [row]
            current_h = row["height"]
        else:
            current_page.append(row)
            current_h += row["height"]
    if current_page:
        # Check if final page has room for Freight + Total; if not, push last rows to a new final page
        if current_h > max_body_height_final and len(current_page) > 1:
            overflow_rows: list[dict] = []
            while current_page and current_h > max_body_height_final:
                popped = current_page.pop()
                current_h -= popped["height"]
                overflow_rows.insert(0, popped)
            if current_page:
                pages.append(current_page)
                pages.append(overflow_rows)
            else:
                pages.append(overflow_rows)
        else:
            pages.append(current_page)
    if not pages:
        pages = [[]]

    invoice_date_str = format_invoice_date(invoice_data["invoice_date"])
    receiver_name = str(invoice_data["receiver_name"])
    sender_name = str(invoice_data["sender_name"])
    document_type = str(invoice_data.get("document_type") or "ESTIMATION").strip() or "ESTIMATION"
    raw_freight_lbl = str(invoice_data.get("freight_label") or "Freight").strip().rstrip(":") or "Freight"
    freight_label_text = f"{raw_freight_lbl}:"
    total_pages = len(pages)

    for page_idx, page_rows in enumerate(pages, start=1):
        is_last_page = page_idx == total_pages
        _draw_outer_frame(c, width, height)
        table_top_y = _draw_header_and_strip(
            c,
            width,
            height,
            invoice_date_str,
            receiver_name,
            sender_name,
            document_type,
            page_idx,
            total_pages,
        )

        # Pad short single-page invoices to at least 7 row heights for visual balance & watermark room
        visual_blank_rows = 0
        if is_last_page and total_pages == 1 and len(page_rows) < 7:
            visual_blank_rows = 7 - len(page_rows)

        items_body_h = sum(r["height"] for r in page_rows) + visual_blank_rows * base_row_h
        summary_h = (freight_h + total_h) if is_last_page else 0.0
        table_bottom_y = table_top_y - header_h - items_body_h - summary_h

        # Draw subtle RFS watermark behind the table text in the center of the items area
        if WATERMARK_PATH.exists():
            wm_size = min(145.0, max(95.0, items_body_h * 0.72))
            wm_w = wm_size * (407.0 / 383.0)
            wm_cx = table_x + table_w * 0.48
            wm_cy = (table_top_y - header_h) - (items_body_h / 2)
            c.drawImage(
                str(WATERMARK_PATH),
                x=wm_cx - wm_w / 2,
                y=wm_cy - wm_size / 2,
                width=wm_w,
                height=wm_size,
                mask="auto",
            )

        # Table Header (charcoal black with rounded top corners)
        c.saveState()
        c.setFillColor(COLOR_CHARCOAL)
        hdr_y = table_top_y - header_h
        r = 5.0
        hp = c.beginPath()
        hp.moveTo(table_x, hdr_y)
        hp.lineTo(table_x, table_top_y - r)
        hp.curveTo(table_x, table_top_y, table_x, table_top_y, table_x + r, table_top_y)
        hp.lineTo(table_x + table_w - r, table_top_y)
        hp.curveTo(table_x + table_w, table_top_y, table_x + table_w, table_top_y, table_x + table_w, table_top_y - r)
        hp.lineTo(table_x + table_w, hdr_y)
        hp.close()
        c.drawPath(hp, stroke=0, fill=1)

        headers = ["S.NO", "Items", "Qnty", "Price", "Amount"]
        c.setFillColor(COLOR_WHITE)
        c.setFont("NotoSansBold", 11.2)
        for idx, title in enumerate(headers):
            col_cx = (col_edges[idx] + col_edges[idx + 1]) / 2
            c.drawCentredString(col_cx, hdr_y + 8.5, title)
            if idx > 0:
                c.setStrokeColor(colors.HexColor("#4B4B4B"))
                c.setLineWidth(0.75)
                c.line(col_edges[idx], hdr_y + 2.0, col_edges[idx], table_top_y - 2.0)
        c.restoreState()

        # Draw table rows
        cur_y = hdr_y
        c.saveState()
        for row in page_rows:
            next_y = cur_y - row["height"]
            c.setStrokeColor(COLOR_GRID)
            c.setLineWidth(0.65)
            c.line(table_x, next_y, table_x + table_w, next_y)

            c.setFillColor(COLOR_INK)
            c.setFont("NotoSansBold", 10.5)
            mid_y = next_y + row["height"] / 2 - 3.5

            c.drawCentredString((col_edges[0] + col_edges[1]) / 2, mid_y, row["serial"])

            # Centered multi-line support for product name
            line_count = len(row["lines"])
            start_text_y = next_y + row["height"] / 2 + (line_count - 1) * 6.5 - 3.5
            c.setFont("NotoSansSemiBold", 10.2)
            for line_i, line_txt in enumerate(row["lines"]):
                c.drawCentredString(
                    (col_edges[1] + col_edges[2]) / 2,
                    start_text_y - line_i * 13.0,
                    line_txt,
                )

            c.setFont("NotoSansBold", 10.5)
            c.drawCentredString((col_edges[2] + col_edges[3]) / 2, mid_y, row["qty"])
            c.drawCentredString((col_edges[3] + col_edges[4]) / 2, mid_y, row["price"])
            c.drawCentredString((col_edges[4] + col_edges[5]) / 2, mid_y, row["amount"])

            cur_y = next_y

        # Blank visual rows when short single-page invoice
        for _ in range(visual_blank_rows):
            next_y = cur_y - base_row_h
            c.setStrokeColor(COLOR_GRID)
            c.setLineWidth(0.65)
            c.line(table_x, next_y, table_x + table_w, next_y)
            cur_y = next_y

        # Vertical grid lines across the item rows
        c.setStrokeColor(COLOR_GRID)
        c.setLineWidth(0.65)
        for edge_x in col_edges[1:-1]:
            c.line(edge_x, hdr_y, edge_x, cur_y)

        # Left/Right outer borders for items section
        c.line(table_x, hdr_y, table_x, table_bottom_y)
        c.line(table_x + table_w, hdr_y, table_x + table_w, cur_y)

        if is_last_page:
            freight_top_y = cur_y
            freight_bot_y = freight_top_y - freight_h
            total_bot_y = freight_bot_y - total_h

            # Left area next to Freight & Total remains clean ivory with light horizontal rule
            c.setStrokeColor(COLOR_GRID)
            c.setLineWidth(0.65)
            c.line(table_x, freight_bot_y, col_edges[3], freight_bot_y)
            c.line(table_x, total_bot_y, col_edges[3], total_bot_y)

            # Freight box strictly aligned with Price and Amount columns
            c.setFillColor(COLOR_FREIGHT_BG)
            c.rect(col_edges[3], freight_bot_y, col_widths[3] + col_widths[4], freight_h, stroke=0, fill=1)
            c.setStrokeColor(COLOR_GRID)
            c.setLineWidth(0.75)
            c.rect(col_edges[3], freight_bot_y, col_widths[3], freight_h, stroke=1, fill=0)
            c.rect(col_edges[4], freight_bot_y, col_widths[4], freight_h, stroke=1, fill=0)

            c.setFillColor(COLOR_INK)
            lbl_font = 11.0
            while lbl_font > 7.5 and pdfmetrics.stringWidth(freight_label_text, "NotoSansBold", lbl_font) > (col_widths[3] - 10.0):
                lbl_font -= 0.5
            c.setFont("NotoSansBold", lbl_font)
            c.drawCentredString((col_edges[3] + col_edges[4]) / 2, freight_bot_y + 7.5, freight_label_text)
            c.setFont("NotoSansBold", 11.0)
            c.drawCentredString(
                (col_edges[4] + col_edges[5]) / 2,
                freight_bot_y + 7.5,
                format_inr(invoice_data["freight"]),
            )

            # Total box strictly aligned with Price and Amount columns (charcoal + gold border)
            c.setFillColor(COLOR_CHARCOAL)
            c.setStrokeColor(COLOR_GOLD)
            c.setLineWidth(1.2)
            c.rect(col_edges[3], total_bot_y, col_widths[3] + col_widths[4], total_h, stroke=1, fill=1)
            c.setStrokeColor(colors.HexColor("#555046"))
            c.setLineWidth(0.7)
            c.line(col_edges[4], total_bot_y + 1.5, col_edges[4], freight_bot_y - 1.5)

            c.setFillColor(COLOR_WHITE)
            c.setFont("NotoSansBold", 11.8)
            c.drawCentredString((col_edges[3] + col_edges[4]) / 2, total_bot_y + 8.5, "Total:")
            c.setFont("NotoSansBold", 12.2)
            c.drawCentredString(
                (col_edges[4] + col_edges[5]) / 2,
                total_bot_y + 8.5,
                format_inr(invoice_data["grand_total"], with_suffix=True),
            )
        else:
            # Close bottom of table cleanly on intermediate pages
            c.setStrokeColor(COLOR_GRID)
            c.setLineWidth(0.75)
            c.line(table_x, cur_y, table_x + table_w, cur_y)

        c.restoreState()
        _draw_footer_ornament(c, width)
        c.showPage()

    c.save()
    return buf.getvalue()
