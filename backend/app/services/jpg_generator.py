from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from app.core.constants import BUSINESS_NAME, PHONE_DISPLAY, TAGLINE
from app.utils.currency import format_inr, format_invoice_date, format_quantity

ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
LOGO_PATH = ASSETS_DIR / "rfs-logo.png"
WATERMARK_PATH = ASSETS_DIR / "rfs-watermark.png"

# Scale factor from ReportLab A4 Landscape points (841.89 x 595.28) to crisp 2020 x 1428 px
SCALE = 2.4
PAGE_W = int(round(841.89 * SCALE))
PAGE_H = int(round(595.28 * SCALE))

COLOR_IVORY = (253, 249, 240)
COLOR_BEIGE = (249, 241, 223)
COLOR_FREIGHT_BG = (248, 235, 210)
COLOR_CHARCOAL = (29, 29, 29)
COLOR_INK = (23, 23, 23)
COLOR_GOLD = (201, 158, 56)
COLOR_GOLD_DARK = (157, 120, 36)
COLOR_GRID = (196, 177, 141)
COLOR_HDR_DIV = (75, 75, 75)
COLOR_TOT_DIV = (85, 80, 70)
COLOR_WHITE = (255, 255, 255)


def _s(pt: float) -> int:
    return int(round(pt * SCALE))


def _font(filename: str, pt: float) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS_DIR / filename), max(10, _s(pt)))


def _text_w(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont) -> int:
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0]


def _draw_centered(
    draw: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int],
) -> None:
    draw.text((cx, cy), text, font=font, fill=fill, anchor="mm")


def _wrap_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont,
    max_width: int,
) -> list[str]:
    words = text.split()
    if not words:
        return [text]
    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        candidate = f"{current} {word}"
        if _text_w(draw, candidate, font) <= max_width:
            current = candidate
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def _draw_tapered_gold_line(
    draw: ImageDraw.ImageDraw, x_tip: int, x_thick: int, cy: int, thickness_pt: float = 2.0
) -> None:
    half = max(1, _s(thickness_pt) // 2)
    draw.polygon([(x_tip, cy), (x_thick, cy - half), (x_thick, cy + half)], fill=COLOR_GOLD)


def _draw_outer_frame(draw: ImageDraw.ImageDraw) -> None:
    m = _s(13.0)
    notch = _s(18.0)
    pts1 = [
        (m + notch, m),
        (PAGE_W - m - notch, m),
        (PAGE_W - m, m + notch),
        (PAGE_W - m, PAGE_H - m - notch),
        (PAGE_W - m - notch, PAGE_H - m),
        (m + notch, PAGE_H - m),
        (m, PAGE_H - m - notch),
        (m, m + notch),
    ]
    draw.polygon(pts1, outline=COLOR_CHARCOAL, width=max(2, _s(1.2)))

    m2 = _s(16.5)
    notch2 = _s(16.0)
    pts2 = [
        (m2 + notch2, m2),
        (PAGE_W - m2 - notch2, m2),
        (PAGE_W - m2, m2 + notch2),
        (PAGE_W - m2, PAGE_H - m2 - notch2),
        (PAGE_W - m2 - notch2, PAGE_H - m2),
        (m2 + notch2, PAGE_H - m2),
        (m2, PAGE_H - m2 - notch2),
        (m2, m2 + notch2),
    ]
    draw.polygon(pts2, outline=COLOR_GOLD, width=max(2, _s(1.4)))

    # Top-right diagonal black & gold ribbon
    tr_outer = _s(62.0)
    tr_band = _s(10.0)
    tr_off18 = _s(18.0)
    tr_off6 = _s(6.0)
    draw.polygon(
        [(PAGE_W - m, m), (PAGE_W - m - tr_outer + tr_off18, m), (PAGE_W - m, m + tr_outer - tr_off18)],
        fill=COLOR_CHARCOAL,
    )
    draw.polygon(
        [
            (PAGE_W - m - tr_outer + tr_off6, m),
            (PAGE_W - m - tr_outer - tr_band + tr_off6, m),
            (PAGE_W - m, m + tr_outer + tr_band - tr_off6),
            (PAGE_W - m, m + tr_outer - tr_off6),
        ],
        fill=COLOR_GOLD,
    )

    # Bottom-left diagonal black & gold ribbon
    bl_outer = _s(62.0)
    draw.polygon(
        [(m, PAGE_H - m), (m + bl_outer - tr_off18, PAGE_H - m), (m, PAGE_H - m - bl_outer + tr_off18)],
        fill=COLOR_CHARCOAL,
    )
    draw.polygon(
        [
            (m + bl_outer - tr_off6, PAGE_H - m),
            (m + bl_outer + tr_band - tr_off6, PAGE_H - m),
            (m, PAGE_H - m - bl_outer - tr_band + tr_off6),
            (m, PAGE_H - m - bl_outer + tr_off6),
        ],
        fill=COLOR_GOLD,
    )


def _draw_phone_icon(draw: ImageDraw.ImageDraw, cx: int, cy: int) -> None:
    r = _s(7.5)
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=COLOR_GOLD)
    draw.arc((cx - _s(3.2), cy - _s(3.2), cx + _s(3.2), cy + _s(3.2)), start=20, end=230, fill=COLOR_WHITE, width=_s(1.6))


def _draw_calendar_icon(draw: ImageDraw.ImageDraw, x: int, y: int) -> None:
    sz = _s(11.5)
    w = max(1, _s(1.0))
    draw.rounded_rectangle((x, y, x + sz, y + sz - _s(1.0)), radius=_s(1.5), outline=COLOR_CHARCOAL, width=w)
    draw.line((x, y + _s(3.8), x + sz, y + _s(3.8)), fill=COLOR_CHARCOAL, width=w)
    draw.line((x + _s(3.0), y - _s(1.2), x + _s(3.0), y + _s(1.5)), fill=COLOR_CHARCOAL, width=w)
    draw.line((x + sz - _s(3.0), y - _s(1.2), x + sz - _s(3.0), y + _s(1.5)), fill=COLOR_CHARCOAL, width=w)


def _draw_footer_ornament(draw: ImageDraw.ImageDraw) -> None:
    cx = PAGE_W // 2
    cy = PAGE_H - _s(27.0)
    _draw_tapered_gold_line(draw, cx - _s(145.0), cx - _s(34.0), cy, 1.8)
    _draw_tapered_gold_line(draw, cx + _s(145.0), cx + _s(34.0), cy, 1.8)
    lw = max(2, _s(1.5))
    draw.ellipse((cx - _s(30), cy - _s(5), cx - _s(8), cy + _s(5)), outline=COLOR_GOLD, width=lw)
    draw.ellipse((cx + _s(8), cy - _s(5), cx + _s(30), cy + _s(5)), outline=COLOR_GOLD, width=lw)
    d = _s(8.5)
    draw.polygon([(cx, cy - d), (cx + d, cy), (cx, cy + d), (cx - d, cy)], fill=COLOR_IVORY, outline=COLOR_GOLD, width=lw)


def generate_invoice_jpg(invoice_data: dict) -> bytes:
    """
    Generate a high-resolution A4 Landscape JPEG matching the approved RFS template.

    Multi-page invoices are cleanly stacked vertically into one JPEG image.
    """
    dummy = Image.new("RGB", (10, 10))
    dummy_draw = ImageDraw.Draw(dummy)

    f_brand = _font("PlayfairDisplay-Bold.ttf", 31.0)
    f_tagline = _font("NotoSans-SemiBold.ttf", 9.8)
    f_phone = _font("NotoSans-Bold.ttf", 12.2)
    f_strip_lbl = _font("NotoSerif-Bold.ttf", 10.5)
    f_strip_val = _font("NotoSans-SemiBold.ttf", 10.5)
    f_tbl_hdr = _font("NotoSans-Bold.ttf", 11.2)
    f_tbl_num = _font("NotoSans-Bold.ttf", 10.5)
    f_tbl_item = _font("NotoSans-SemiBold.ttf", 10.2)

    table_x = _s(34.0)
    table_w = PAGE_W - _s(68.0)
    col_widths = [_s(88.0), _s(312.0), _s(118.0), _s(118.0)]
    col_widths.append(table_w - sum(col_widths))
    col_edges = [table_x]
    for cw in col_widths:
        col_edges.append(col_edges[-1] + cw)

    header_h = _s(25.0)
    base_row_h = _s(21.5)
    freight_h = _s(23.0)
    total_h = _s(26.0)
    table_top_y = _s(178.0)
    bottom_clearance = _s(48.0)

    max_body_regular = PAGE_H - table_top_y - header_h - bottom_clearance
    max_body_final = max_body_regular - (freight_h + total_h)

    prepared_rows = []
    for idx, item in enumerate(invoice_data["items"], start=1):
        lines = _wrap_text(dummy_draw, str(item["item_name"]), f_tbl_item, col_widths[1] - _s(16.0))
        row_h = max(base_row_h, len(lines) * _s(13.0) + _s(9.0))
        prepared_rows.append(
            {
                "serial": str(item.get("serial_number", idx)),
                "lines": lines,
                "qty": format_quantity(item["quantity"]),
                "price": format_inr(item["unit_price"]),
                "amount": format_inr(item["amount"]),
                "height": row_h,
            }
        )

    pages: list[list[dict]] = []
    cur_page: list[dict] = []
    cur_h = 0
    for row in prepared_rows:
        if cur_page and (cur_h + row["height"] > max_body_regular):
            pages.append(cur_page)
            cur_page = [row]
            cur_h = row["height"]
        else:
            cur_page.append(row)
            cur_h += row["height"]
    if cur_page:
        if cur_h > max_body_final and len(cur_page) > 1:
            overflow: list[dict] = []
            while cur_page and cur_h > max_body_final:
                popped = cur_page.pop()
                cur_h -= popped["height"]
                overflow.insert(0, popped)
            if cur_page:
                pages.append(cur_page)
                pages.append(overflow)
            else:
                pages.append(overflow)
        else:
            pages.append(cur_page)
    if not pages:
        pages = [[]]

    invoice_date_str = format_invoice_date(invoice_data["invoice_date"])
    receiver_name = str(invoice_data["receiver_name"])
    sender_name = str(invoice_data["sender_name"])
    document_type = str(invoice_data.get("document_type") or "INVOICE").strip() or "INVOICE"
    raw_freight_lbl = str(invoice_data.get("freight_label") or "Freight").strip().rstrip(":") or "Freight"
    freight_label_text = f"{raw_freight_lbl}:"
    total_pages = len(pages)

    logo_img = Image.open(LOGO_PATH).convert("RGBA") if LOGO_PATH.exists() else None
    wm_img = Image.open(WATERMARK_PATH).convert("RGBA") if WATERMARK_PATH.exists() else None

    rendered_pages: list[Image.Image] = []

    for page_idx, page_rows in enumerate(pages, start=1):
        is_last_page = page_idx == total_pages
        page = Image.new("RGBA", (PAGE_W, PAGE_H), COLOR_IVORY + (255,))
        draw = ImageDraw.Draw(page)
        _draw_outer_frame(draw)

        # Logo on Left
        if logo_img is not None:
            lh = _s(72.0)
            lw = int(round(lh * (logo_img.width / logo_img.height)))
            resized_logo = logo_img.resize((lw, lh), Image.Resampling.LANCZOS)
            page.paste(resized_logo, (_s(92.0), _s(30.0)), resized_logo)

        # Left vertical divider ONLY (no right divider)
        draw.line((_s(208.0), _s(32.0), _s(208.0), _s(96.0)), fill=COLOR_CHARCOAL, width=max(2, _s(1.2)))

        # Center Shop Branding
        brand_cx = _s(438.0)
        _draw_centered(draw, brand_cx, _s(48.0), BUSINESS_NAME, f_brand, COLOR_INK)

        tagline_w = _text_w(draw, TAGLINE, f_tagline)
        tag_y = _s(73.5)
        _draw_centered(draw, brand_cx, tag_y, TAGLINE, f_tagline, COLOR_CHARCOAL)
        _draw_tapered_gold_line(draw, brand_cx - tagline_w // 2 - _s(48), brand_cx - tagline_w // 2 - _s(8), tag_y, 2.2)
        _draw_tapered_gold_line(draw, brand_cx + tagline_w // 2 + _s(48), brand_cx + tagline_w // 2 + _s(8), tag_y, 2.2)

        phone_y = _s(92.0)
        phone_w = _text_w(draw, PHONE_DISPLAY, f_phone)
        phone_start = brand_cx - (_s(20) + phone_w) // 2
        _draw_phone_icon(draw, phone_start + _s(7.5), phone_y)
        draw.text((phone_start + _s(21.0), phone_y), PHONE_DISPLAY, font=f_phone, fill=COLOR_INK, anchor="lm")

        # Date | To | From strip
        strip_x = _s(34.0)
        strip_w = PAGE_W - _s(68.0)
        strip_h = _s(27.0)
        strip_y = _s(107.0)
        draw.rounded_rectangle(
            (strip_x, strip_y, strip_x + strip_w, strip_y + strip_h),
            radius=_s(6.5),
            fill=COLOR_BEIGE,
            outline=COLOR_GOLD_DARK,
            width=max(2, _s(0.95)),
        )
        col1_w = int(strip_w * 0.29)
        col2_w = int(strip_w * 0.37)
        col3_w = strip_w - col1_w - col2_w

        draw.line((strip_x + col1_w, strip_y + _s(4.5), strip_x + col1_w, strip_y + strip_h - _s(4.5)), fill=COLOR_CHARCOAL, width=max(1, _s(0.85)))
        draw.line((strip_x + col1_w + col2_w, strip_y + _s(4.5), strip_x + col1_w + col2_w, strip_y + strip_h - _s(4.5)), fill=COLOR_CHARCOAL, width=max(1, _s(0.85)))

        strip_cy = strip_y + strip_h // 2
        # Date:
        c1_cx = strip_x + col1_w // 2
        lbl_date = "Date: "
        lw_d = _text_w(draw, lbl_date, f_strip_lbl)
        vw_d = _text_w(draw, invoice_date_str, f_strip_val)
        d_start = c1_cx - (_s(16) + lw_d + vw_d) // 2
        _draw_calendar_icon(draw, d_start, strip_y + _s(8.0))
        draw.text((d_start + _s(16), strip_cy), lbl_date, font=f_strip_lbl, fill=COLOR_INK, anchor="lm")
        draw.text((d_start + _s(16) + lw_d, strip_cy), invoice_date_str, font=f_strip_val, fill=COLOR_INK, anchor="lm")

        # To: and From:
        for sec_cx, sec_lbl, sec_val, sec_w in (
            (strip_x + col1_w + col2_w // 2, "To: ", receiver_name, col2_w - _s(16)),
            (strip_x + col1_w + col2_w + col3_w // 2, "From: ", sender_name, col3_w - _s(16)),
        ):
            pt = 10.5
            while pt > 7.5:
                fl = _font("NotoSerif-Bold.ttf", pt)
                fv = _font("NotoSans-SemiBold.ttf", pt)
                if _text_w(draw, sec_lbl, fl) + _text_w(draw, sec_val, fv) <= sec_w:
                    break
                pt -= 0.5
            fl = _font("NotoSerif-Bold.ttf", pt)
            fv = _font("NotoSans-SemiBold.ttf", pt)
            lw_s = _text_w(draw, sec_lbl, fl)
            vw_s = _text_w(draw, sec_val, fv)
            sx = sec_cx - (lw_s + vw_s) // 2
            draw.text((sx, strip_cy), sec_lbl, font=fl, fill=COLOR_INK, anchor="lm")
            draw.text((sx + lw_s, strip_cy), sec_val, font=fv, fill=COLOR_INK, anchor="lm")

        # Plaque
        title_text = document_type if total_pages == 1 else f"{document_type} ({page_idx}/{total_pages})"
        title_pt = 16.5
        f_title = _font("PlayfairDisplay-Bold.ttf", title_pt)
        tw = _text_w(draw, title_text, f_title)
        plaque_w = max(_s(210.0), min(_s(320.0), tw + _s(46.0)))
        while tw > plaque_w - _s(28.0) and title_pt > 9.5:
            title_pt -= 0.5
            f_title = _font("PlayfairDisplay-Bold.ttf", title_pt)
            tw = _text_w(draw, title_text, f_title)
        plaque_h = _s(26.0)
        plaque_x = (PAGE_W - plaque_w) // 2
        plaque_y = strip_y + strip_h + _s(8.0)

        _draw_tapered_gold_line(draw, plaque_x - _s(76), plaque_x - _s(14), plaque_y + _s(11), 2.2)
        _draw_tapered_gold_line(draw, plaque_x - _s(62), plaque_x - _s(14), plaque_y + _s(16), 1.1)
        _draw_tapered_gold_line(draw, plaque_x + plaque_w + _s(76), plaque_x + plaque_w + _s(14), plaque_y + _s(11), 2.2)
        _draw_tapered_gold_line(draw, plaque_x + plaque_w + _s(62), plaque_x + plaque_w + _s(14), plaque_y + _s(16), 1.1)

        draw.rounded_rectangle(
            (plaque_x, plaque_y, plaque_x + plaque_w, plaque_y + plaque_h),
            radius=_s(9.0),
            fill=COLOR_CHARCOAL,
            outline=COLOR_GOLD,
            width=max(2, _s(1.6)),
        )
        _draw_centered(draw, PAGE_W // 2, plaque_y + plaque_h // 2, title_text, f_title, COLOR_WHITE)

        # Product Table
        visual_blank_rows = (7 - len(page_rows)) if (is_last_page and total_pages == 1 and len(page_rows) < 7) else 0
        items_body_h = sum(r["height"] for r in page_rows) + visual_blank_rows * base_row_h
        summary_h = (freight_h + total_h) if is_last_page else 0
        table_bottom_y = table_top_y + header_h + items_body_h + summary_h

        # Centered watermark behind table text
        if wm_img is not None:
            wm_h = min(_s(145.0), max(_s(95.0), int(items_body_h * 0.72)))
            wm_w = int(round(wm_h * (wm_img.width / wm_img.height)))
            resized_wm = wm_img.resize((wm_w, wm_h), Image.Resampling.LANCZOS)
            wm_cx = table_x + int(table_w * 0.48)
            wm_cy = table_top_y + header_h + items_body_h // 2
            page.paste(resized_wm, (wm_cx - wm_w // 2, wm_cy - wm_h // 2), resized_wm)

        # Table Header
        hdr_bot_y = table_top_y + header_h
        draw.rounded_rectangle(
            (table_x, table_top_y, table_x + table_w, hdr_bot_y + _s(5.0)),
            radius=_s(5.0),
            fill=COLOR_CHARCOAL,
        )
        draw.rectangle((table_x, hdr_bot_y, table_x + table_w, hdr_bot_y + _s(5.0)), fill=COLOR_IVORY)

        headers = ["S.NO", "Items", "Qnty", "Price", "Amount"]
        for idx, title in enumerate(headers):
            col_cx = (col_edges[idx] + col_edges[idx + 1]) // 2
            _draw_centered(draw, col_cx, table_top_y + header_h // 2, title, f_tbl_hdr, COLOR_WHITE)
            if idx > 0:
                draw.line((col_edges[idx], table_top_y + _s(2), col_edges[idx], hdr_bot_y - _s(2)), fill=COLOR_HDR_DIV, width=max(1, _s(0.75)))

        # Table Rows
        cur_y = hdr_bot_y
        grid_w = max(1, _s(0.65))
        for row in page_rows:
            next_y = cur_y + row["height"]
            draw.line((table_x, next_y, table_x + table_w, next_y), fill=COLOR_GRID, width=grid_w)
            mid_y = cur_y + row["height"] // 2

            _draw_centered(draw, (col_edges[0] + col_edges[1]) // 2, mid_y, row["serial"], f_tbl_num, COLOR_INK)

            line_count = len(row["lines"])
            line_step = _s(13.0)
            start_cy = mid_y - ((line_count - 1) * line_step) // 2
            for li, line_txt in enumerate(row["lines"]):
                _draw_centered(draw, (col_edges[1] + col_edges[2]) // 2, start_cy + li * line_step, line_txt, f_tbl_item, COLOR_INK)

            _draw_centered(draw, (col_edges[2] + col_edges[3]) // 2, mid_y, row["qty"], f_tbl_num, COLOR_INK)
            _draw_centered(draw, (col_edges[3] + col_edges[4]) // 2, mid_y, row["price"], f_tbl_num, COLOR_INK)
            _draw_centered(draw, (col_edges[4] + col_edges[5]) // 2, mid_y, row["amount"], f_tbl_num, COLOR_INK)
            cur_y = next_y

        for _ in range(visual_blank_rows):
            next_y = cur_y + base_row_h
            draw.line((table_x, next_y, table_x + table_w, next_y), fill=COLOR_GRID, width=grid_w)
            cur_y = next_y

        for edge_x in col_edges[1:-1]:
            draw.line((edge_x, hdr_bot_y, edge_x, cur_y), fill=COLOR_GRID, width=grid_w)

        draw.line((table_x, hdr_bot_y, table_x, table_bottom_y), fill=COLOR_GRID, width=grid_w)
        draw.line((table_x + table_w, hdr_bot_y, table_x + table_w, cur_y), fill=COLOR_GRID, width=grid_w)

        if is_last_page:
            freight_top_y = cur_y
            freight_bot_y = freight_top_y + freight_h
            total_bot_y = freight_bot_y + total_h

            draw.line((table_x, freight_bot_y, col_edges[3], freight_bot_y), fill=COLOR_GRID, width=grid_w)
            draw.line((table_x, total_bot_y, col_edges[3], total_bot_y), fill=COLOR_GRID, width=grid_w)

            # Freight box
            draw.rectangle((col_edges[3], freight_top_y, col_edges[5], freight_bot_y), fill=COLOR_FREIGHT_BG, outline=COLOR_GRID, width=max(1, _s(0.75)))
            draw.line((col_edges[4], freight_top_y, col_edges[4], freight_bot_y), fill=COLOR_GRID, width=max(1, _s(0.75)))

            lbl_pt = 11.0
            f_fr_lbl = _font("NotoSans-Bold.ttf", lbl_pt)
            while lbl_pt > 7.5 and _text_w(draw, freight_label_text, f_fr_lbl) > (col_widths[3] - _s(10.0)):
                lbl_pt -= 0.5
                f_fr_lbl = _font("NotoSans-Bold.ttf", lbl_pt)
            f_fr_val = _font("NotoSans-Bold.ttf", 11.0)
            _draw_centered(draw, (col_edges[3] + col_edges[4]) // 2, freight_top_y + freight_h // 2, freight_label_text, f_fr_lbl, COLOR_INK)
            _draw_centered(draw, (col_edges[4] + col_edges[5]) // 2, freight_top_y + freight_h // 2, format_inr(invoice_data["freight"]), f_fr_val, COLOR_INK)

            # Total box
            draw.rectangle((col_edges[3], freight_bot_y, col_edges[5], total_bot_y), fill=COLOR_CHARCOAL, outline=COLOR_GOLD, width=max(2, _s(1.2)))
            draw.line((col_edges[4], freight_bot_y + _s(2), col_edges[4], total_bot_y - _s(2)), fill=COLOR_TOT_DIV, width=max(1, _s(0.7)))
            f_tot_lbl = _font("NotoSans-Bold.ttf", 11.8)
            f_tot_val = _font("NotoSans-Bold.ttf", 12.2)
            _draw_centered(draw, (col_edges[3] + col_edges[4]) // 2, freight_bot_y + total_h // 2, "Total:", f_tot_lbl, COLOR_WHITE)
            _draw_centered(draw, (col_edges[4] + col_edges[5]) // 2, freight_bot_y + total_h // 2, format_inr(invoice_data["grand_total"], with_suffix=True), f_tot_val, COLOR_WHITE)
        else:
            draw.line((table_x, cur_y, table_x + table_w, cur_y), fill=COLOR_GRID, width=max(1, _s(0.75)))

        _draw_footer_ornament(draw)
        rendered_pages.append(page.convert("RGB"))

    if len(rendered_pages) == 1:
        final_img = rendered_pages[0]
    else:
        gap = 28
        total_h_px = sum(p.height for p in rendered_pages) + gap * (len(rendered_pages) - 1)
        final_img = Image.new("RGB", (PAGE_W, total_h_px), (225, 217, 200))
        y_off = 0
        for p in rendered_pages:
            final_img.paste(p, (0, y_off))
            y_off += p.height + gap

    out = BytesIO()
    final_img.save(out, format="JPEG", quality=94, optimize=True)
    return out.getvalue()
