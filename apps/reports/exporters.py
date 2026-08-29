"""
Downloadable statement/report builders (module brief Sections 10-16,
plus the "Final Polish" fixes: letterhead header/footer on every page,
auto-fit for wide tables, employee photo on the individual salary
statement).

Every generated document — PDF, Excel, CSV — gets:
  - A company letterhead: name, and address/phone/email when the
    Organization record has them set (Polish Section 1/3/7 — printed
    header). Nothing is invented for a blank field; the line is simply
    omitted rather than showing a placeholder.
  - The report title and the selected date range (Section 14: "when a
    report is downloaded, the selected date range must appear on the
    document")
  - A "Made by Talha" footer on every PDF/Excel export, on EVERY page
    for multi-page PDFs (Section 16 / Polish Section 3 — not just page
    one). CSV is a plain data format with no page/footer concept, so
    the footer is added as a trailing comment-style row instead of
    being silently dropped.

Three formats only, per Section 10: PDF (reportlab), Excel (openpyxl),
CSV (stdlib csv). "Print" itself is a frontend concern (browser print of
the on-screen report, scoped with print CSS) — nothing here handles it.
"""
import csv
import io
import os
from decimal import Decimal

from django.utils import timezone
from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image,
)

FOOTER_TEXT = "Made by Talha"
BRAND_COLOR = colors.HexColor("#1f2937")
ACCENT_COLOR = colors.HexColor("#2563eb")
RULE_COLOR = colors.HexColor("#d1d5db")

# A table wider than this many columns gets a landscape page instead of
# being squeezed into portrait — Polish Section 2's "scale proportionally
# / do not shrink to unreadably tiny" requirement. Portrait A4's usable
# width (~178mm) starts feeling cramped past ~6-7 columns at a readable
# font size.
LANDSCAPE_COLUMN_THRESHOLD = 7

# Header banner reserves this much top margin; a bit more when
# address/phone/email lines are present, or when a profile photo needs
# more vertical room than the text does.
_HEADER_TOP_PAD_MM = 9      # gap from page edge down to the first line of text/top of photo
_HEADER_LINE_MM = 4.6       # vertical spacing between successive text lines
_HEADER_FIRST_LINE_MM = 5.5 # height reserved for the (larger, bold) company-name line
_HEADER_RULE_GAP_MM = 3     # gap between the last header element and the rule
_HEADER_CAP_HEIGHT_PT = 9.5 # approx. visual cap-height of the bold 13pt company-name
                            # line above its reportlab baseline. reportlab drawString()
                            # positions text by its BASELINE, not its visual top, so
                            # photo/logo need this added back to line their top edge up
                            # with where the text actually starts appearing — using the
                            # baseline directly (as this used to) put the logo's top a
                            # few points below the tallest letters, making the company
                            # name look like it was sitting on top of the logo instead
                            # of starting level with it.
_PHOTO_SIZE_MM = 15         # employee photo thumbnail — small enough to sit cleanly beside
                            # a 1-3 line letterhead without visually crossing through it
_LOGO_SIZE_MM = 12          # company logo — sits to the LEFT of the company name text
                            # (photo above is a separate, right-aligned slot; the two
                            # never compete for the same space, so both can appear at once
                            # on an employee statement)
_LOGO_TEXT_GAP_MM = 3       # gap between the logo and the start of the company-name text


def _header_block_height_mm(lines, has_photo, has_logo=False):
    """
    Single source of truth for how tall the letterhead banner is, used by
    both build_pdf() (to reserve top margin) and _pdf_header_footer() (to
    place the rule/photo/logo) — so the two can never disagree and the
    photo/logo can never end up overlapping a text line it wasn't sized
    against.
    """
    text_height_mm = _HEADER_FIRST_LINE_MM + max(len(lines) - 1, 0) * _HEADER_LINE_MM
    return max(text_height_mm, _PHOTO_SIZE_MM if has_photo else 0, _LOGO_SIZE_MM if has_logo else 0)


def _fmt(value):
    if value is None or value == "":
        return "—"
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if isinstance(value, Decimal):
        return f"{value:,.2f}"
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


def _company_lines(company):
    """company: {"name", "address", "phone", "email"} — the latter three optional/blank."""
    lines = [company.get("name") or ""]
    if company.get("address"):
        # Address may be multi-line free text; keep it compact for the letterhead.
        lines.append(" ".join(company["address"].split("\n"))[:140])
    contact_bits = [b for b in (company.get("phone"), company.get("email")) if b]
    if contact_bits:
        lines.append(" · ".join(contact_bits))
    return lines


# ---------------------------------------------------------------------------
# PDF
# ---------------------------------------------------------------------------

def _pdf_header_footer(canvas, doc, company, photo_path=None, footer_text=FOOTER_TEXT, logo_path=None):
    """
    Drawn via onFirstPage/onLaterPages, so it repeats on EVERY page of a
    multi-page PDF (Polish Section 3: "Do NOT only put the header on the
    first page if the report has multiple pages").
    """
    page_width, page_height = doc.pagesize
    canvas.saveState()

    lines = _company_lines(company)
    has_photo = bool(photo_path and os.path.isfile(photo_path))
    has_logo = bool(logo_path and os.path.isfile(logo_path))
    top_y = page_height - _HEADER_TOP_PAD_MM * mm  # BASELINE of the first (company-name) text line
    # reportlab draws text from its baseline upward, so the visual TOP of
    # the text sits _HEADER_CAP_HEIGHT_PT above top_y, and the whole text
    # block's visual center sits below that top by half the block's
    # height. The logo is centered on that same midpoint (rather than
    # top-aligned) so it's not thrown off by any internal padding baked
    # into the uploaded logo file itself (a logo with empty margin above
    # the actual mark would otherwise look like it starts lower than the
    # text even though its bounding box lines up perfectly).
    text_block_height_pt = _HEADER_CAP_HEIGHT_PT + max(len(lines) - 1, 0) * _HEADER_LINE_MM * mm
    text_center_y = top_y + _HEADER_CAP_HEIGHT_PT - text_block_height_pt / 2

    # --- Company logo (left), vertically centered against the text block
    # (see text_center_y above), never stretched/distorted
    # (preserveAspectRatio). Text simply starts further right when a logo
    # is present. ---
    left_margin = 16 * mm
    text_x = left_margin
    if has_logo:
        try:
            logo_size = _LOGO_SIZE_MM * mm
            canvas.drawImage(
                ImageReader(logo_path),
                left_margin, text_center_y - logo_size / 2,
                width=logo_size, height=logo_size,
                preserveAspectRatio=True, mask="auto", anchor="c",
            )
            text_x = left_margin + logo_size + _LOGO_TEXT_GAP_MM * mm
        except Exception:
            # Corrupt/unreadable logo file must never break the report,
            # same as the employee-photo handling below (Polish Section 4).
            has_logo = False
            text_x = left_margin

    # --- Header text ---
    canvas.setFont("Helvetica-Bold", 13)
    canvas.setFillColor(BRAND_COLOR)
    canvas.drawString(text_x, top_y, lines[0] or "")
    canvas.setFont("Helvetica", 8.5)
    canvas.setFillColor(colors.HexColor("#4b5563"))
    y = top_y
    for line in lines[1:]:
        y -= _HEADER_LINE_MM * mm
        canvas.drawString(text_x, y, line)

    # --- Employee photo (right), top-aligned with the visual top of the
    # text (image_top_y) so a short 1-2 line header can never have the
    # (taller) photo cross through a line below it — the photo simply
    # extends further down than the text when it does, never sideways
    # through it. Independent of the logo slot on the left, so both can
    # appear together. Kept top-aligned (unlike the logo) since it's a
    # headshot photo, not a logo that might carry its own internal
    # padding — top-aligning it with the name reads more naturally. ---
    image_top_y = top_y + _HEADER_CAP_HEIGHT_PT
    if has_photo:
        try:
            img_size = _PHOTO_SIZE_MM * mm
            canvas.drawImage(
                ImageReader(photo_path),
                page_width - 16 * mm - img_size, image_top_y - img_size,
                width=img_size, height=img_size,
                preserveAspectRatio=True, mask="auto",
            )
        except Exception:
            # Corrupt/unreadable image file must never break the report
            # (Polish Section 4's explicit requirement).
            pass

    block_height_mm = _header_block_height_mm(lines, has_photo, has_logo)
    rule_y = top_y - block_height_mm * mm - _HEADER_RULE_GAP_MM * mm
    canvas.setStrokeColor(RULE_COLOR)
    canvas.setLineWidth(0.6)
    canvas.line(16 * mm, rule_y, page_width - 16 * mm, rule_y)

    # --- Footer ---
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#6b7280"))
    canvas.drawString(16 * mm, 12 * mm, f"Generated {timezone.localtime().strftime('%d %b %Y, %I:%M %p')}")
    canvas.drawRightString(page_width - 16 * mm, 12 * mm, f"Page {doc.page}")
    canvas.setFont("Helvetica-Oblique", 8)
    canvas.drawCentredString(page_width / 2, 8 * mm, footer_text)
    canvas.restoreState()


def _max_columns(sections):
    widths = [len(s["table"]["columns"]) for s in sections if "table" in s]
    return max(widths) if widths else 0


def build_pdf(*, title, company_name, date_range_label, sections, meta=None,
              company_address=None, company_phone=None, company_email=None, photo_path=None,
              logo_path=None, footer_text=None):
    """
    sections: list of {"heading": str, "table": {"columns": [...], "rows": [[...], ...]}}
              or {"heading": str, "kpis": [(label, value), ...]}
              or {"heading": str, "image": <path or file-like>, "image_width_mm": float, "image_height_mm": float}
                 (not currently produced by any report — Reports has no chart images today,
                 only tables/KPI cards — but supported here so a future chart export
                 auto-scales to fit the page instead of being cut off, per Polish Section 2).
    meta: optional list of (label, value) header lines (e.g. customer name, statement period).
    photo_path: optional filesystem path to an employee's profile photo (Employee Statement only).
    logo_path: optional filesystem path to the organization's company logo (Logo fix — every
               report/statement export now shows it in the header, same as photo_path).
    """
    # Settings module: footer_text defaults to the original hardcoded
    # constant when the caller doesn't resolve an override (e.g. Settings
    # -> Printing -> "Document Footer Text", key "documents.footer_text").
    footer_text = footer_text or FOOTER_TEXT
    company = {"name": company_name, "address": company_address, "phone": company_phone, "email": company_email}
    header_lines = _company_lines(company)
    has_photo = bool(photo_path and os.path.isfile(photo_path))
    has_logo = bool(logo_path and os.path.isfile(logo_path))
    top_margin = (_HEADER_TOP_PAD_MM + _header_block_height_mm(header_lines, has_photo, has_logo) + _HEADER_RULE_GAP_MM + 6) * mm

    pagesize = landscape(A4) if _max_columns(sections) > LANDSCAPE_COLUMN_THRESHOLD else A4
    page_width, page_height = pagesize
    avail_width = page_width - 32 * mm

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=pagesize,
        topMargin=top_margin, bottomMargin=20 * mm, leftMargin=16 * mm, rightMargin=16 * mm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("ReportTitle", parent=styles["Title"], fontSize=17, textColor=BRAND_COLOR, spaceAfter=2)
    meta_style = ParagraphStyle("Meta", parent=styles["Normal"], fontSize=9, textColor=colors.HexColor("#374151"))
    cell_style = ParagraphStyle("Cell", parent=styles["Normal"], fontSize=8, leading=10)
    heading_style = ParagraphStyle("SectionHeading", parent=styles["Heading2"], fontSize=12, textColor=BRAND_COLOR, spaceBefore=14, spaceAfter=6)

    story = [
        Paragraph(title, title_style),
        Paragraph(f"Period: {date_range_label}", meta_style),
    ]
    for label, value in (meta or []):
        story.append(Paragraph(f"{label}: {_fmt(value)}", meta_style))
    story.append(Spacer(1, 8))

    for section in sections:
        story.append(Paragraph(section["heading"], heading_style))

        if "kpis" in section:
            kpi_rows = []
            pairs = section["kpis"]
            kpi_col_width = avail_width / 2
            for i in range(0, len(pairs), 2):
                row = []
                for label, value in pairs[i:i + 2]:
                    row.append(Paragraph(f"<b>{_fmt(value)}</b><br/><font size=8 color='#6b7280'>{label}</font>", cell_style))
                if len(row) == 1:
                    row.append("")
                kpi_rows.append(row)
            t = Table(kpi_rows, colWidths=[kpi_col_width, kpi_col_width])
            t.setStyle(TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e5e7eb")),
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f9fafb")),
            ]))
            story.append(t)

        if "table" in section:
            table_data = section["table"]
            columns = table_data["columns"]
            rows = table_data["rows"]
            if not rows:
                story.append(Paragraph("No records for this period.", meta_style))
            else:
                # Long text (reason/notes/description columns) must wrap and
                # never overlap a neighboring column (module brief Section 9) —
                # every cell is already a Paragraph so reportlab wraps it
                # within its column automatically; splitting is handled by
                # the wide-table -> landscape switch above plus Table's own
                # automatic pagination (repeatRows=1 keeps the header row on
                # every continued page).
                data = [columns] + [[Paragraph(_fmt(c), cell_style) for c in row] for row in rows]
                col_count = len(columns)
                t = Table(data, colWidths=[avail_width / col_count] * col_count, repeatRows=1)
                t.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), BRAND_COLOR),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTSIZE", (0, 0), (-1, 0), 8.5),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f4f6")]),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d1d5db")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ]))
                story.append(t)

        if "image" in section:
            # Defensive/forward-compatible path (see docstring) — auto-scales
            # proportionally to fit the printable width so nothing is cut off.
            try:
                max_w = avail_width
                max_h = page_height - top_margin - 30 * mm
                requested_w = (section.get("image_width_mm") or 160) * mm
                requested_h = (section.get("image_height_mm") or 90) * mm
                scale = min(max_w / requested_w, max_h / requested_h, 1.0)
                story.append(Image(section["image"], width=requested_w * scale, height=requested_h * scale))
            except Exception:
                story.append(Paragraph("(Chart could not be rendered.)", meta_style))

        story.append(Spacer(1, 4))

    doc.build(
        story,
        onFirstPage=lambda c, d: _pdf_header_footer(c, d, company, photo_path, footer_text, logo_path),
        onLaterPages=lambda c, d: _pdf_header_footer(c, d, company, photo_path, footer_text, logo_path),
    )
    buffer.seek(0)
    return buffer


# ---------------------------------------------------------------------------
# Excel
# ---------------------------------------------------------------------------

def build_xlsx(*, title, company_name, date_range_label, sections, meta=None,
                company_address=None, company_phone=None, company_email=None, photo_path=None,
                logo_path=None, footer_text=None):
    footer_text = footer_text or FOOTER_TEXT
    company = {"name": company_name, "address": company_address, "phone": company_phone, "email": company_email}

    wb = Workbook()
    ws = wb.active
    ws.title = title[:31] or "Report"

    header_fill = PatternFill(start_color="1F2937", end_color="1F2937", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=10)
    title_font = Font(bold=True, size=14, color="1F2937")
    company_font = Font(bold=True, size=12, color="2563EB")
    contact_font = Font(size=9, color="6B7280")
    meta_font = Font(size=9, italic=True, color="374151")

    row = 1
    company_lines = _company_lines(company)
    for i, line in enumerate(company_lines):
        ws.cell(row=row, column=1, value=line).font = company_font if i == 0 else contact_font
        row += 1
    row += 1
    ws.cell(row=row, column=1, value=title).font = title_font
    row += 1
    ws.cell(row=row, column=1, value=f"Period: {date_range_label}").font = meta_font
    row += 1
    for label, value in (meta or []):
        ws.cell(row=row, column=1, value=f"{label}: {_fmt(value)}").font = meta_font
        row += 1
    row += 1

    if photo_path and os.path.isfile(photo_path):
        try:
            xl_img = XLImage(photo_path)
            xl_img.width, xl_img.height = 90, 90
            xl_img.anchor = "D1"
            ws.add_image(xl_img)
        except Exception:
            pass

    # Logo fix: company logo floats in its own corner (anchor "G1"), far
    # enough right of the D1 employee-photo slot (90px wide, default
    # column width ~64px) that the two never overlap when both appear on
    # the same statement.
    if logo_path and os.path.isfile(logo_path):
        try:
            logo_img = XLImage(logo_path)
            logo_img.width, logo_img.height = 60, 60
            logo_img.anchor = "G1"
            ws.add_image(logo_img)
        except Exception:
            pass

    for section in sections:
        ws.cell(row=row, column=1, value=section["heading"]).font = Font(bold=True, size=12, color="1F2937")
        row += 1
        if "kpis" in section:
            for label, value in section["kpis"]:
                ws.cell(row=row, column=1, value=label).font = Font(bold=True, size=9)
                ws.cell(row=row, column=2, value=_fmt(value))
                row += 1
            row += 1
        if "table" in section:
            columns = section["table"]["columns"]
            rows = section["table"]["rows"]
            for col_idx, col_name in enumerate(columns, start=1):
                cell = ws.cell(row=row, column=col_idx, value=col_name)
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="left", wrap_text=True)
            row += 1
            if not rows:
                ws.cell(row=row, column=1, value="No records for this period.")
                row += 1
            else:
                for data_row in rows:
                    for col_idx, value in enumerate(data_row, start=1):
                        v = value
                        if isinstance(v, Decimal):
                            v = float(v)
                        elif hasattr(v, "isoformat"):
                            v = v.isoformat()
                        cell = ws.cell(row=row, column=col_idx, value=v)
                        cell.alignment = Alignment(wrap_text=True, vertical="top")
                    row += 1
            for col_idx in range(1, len(columns) + 1):
                ws.column_dimensions[get_column_letter(col_idx)].width = 20
            row += 1

    row += 1
    ws.cell(row=row, column=1, value=footer_text).font = Font(italic=True, size=9, color="6B7280")

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer


# ---------------------------------------------------------------------------
# CSV
# ---------------------------------------------------------------------------

def build_csv(*, title, company_name, date_range_label, columns, rows, meta=None,
              company_address=None, company_phone=None, company_email=None, footer_text=None, **_ignored):
    footer_text = footer_text or FOOTER_TEXT
    company = {"name": company_name, "address": company_address, "phone": company_phone, "email": company_email}
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    for line in _company_lines(company):
        writer.writerow([line])
    writer.writerow([title])
    writer.writerow([f"Period: {date_range_label}"])
    for label, value in (meta or []):
        writer.writerow([f"{label}: {_fmt(value)}"])
    writer.writerow([])
    writer.writerow(columns)
    for row in rows:
        writer.writerow([_fmt(c) for c in row])
    writer.writerow([])
    writer.writerow([footer_text])
    return io.BytesIO(buffer.getvalue().encode("utf-8-sig"))


CONTENT_TYPES = {
    "pdf": "application/pdf",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "csv": "text/csv",
}


def filename_for(base_name, fmt):
    safe = base_name.replace(" ", "_").replace("/", "-")
    stamp = timezone.localdate().isoformat()
    return f"{safe}_{stamp}.{fmt}"
