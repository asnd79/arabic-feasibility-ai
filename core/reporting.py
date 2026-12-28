"""PDF and Excel export helpers for feasibility model results."""

from datetime import datetime
from io import BytesIO
import os
from pathlib import Path
from xml.sax.saxutils import escape


def _resolve_arabic_font():
    """Find an Arabic-capable TTF font, honoring an explicit deployment override."""
    candidates = []
    override = os.environ.get("ARABIC_FEASIBILITY_FONT", "").strip()
    if override:
        candidates.append(Path(override).expanduser())
    candidates.extend([
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        Path("/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf"),
        Path("/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf"),
        Path("C:/Windows/Fonts/arial.ttf"),
        Path("/System/Library/Fonts/Supplemental/Arial.ttf"),
    ])
    for candidate in candidates:
        try:
            if candidate.is_file():
                return candidate
        except OSError:
            continue
    return None


def _missing_font_glyphs(font_face, text):
    """Return non-whitespace characters absent from a ReportLab font cmap."""
    cmap = getattr(font_face, "charToGlyph", {})
    missing = []
    for character in str(text):
        if character.isspace():
            continue
        glyph = cmap.get(ord(character))
        # ReportLab's parsed cmap can contain explicit .notdef / glyph-zero
        # entries for unsupported code points; key membership alone is not
        # sufficient to establish that the font can render the character.
        if glyph is None or glyph == 0 or glyph == ".notdef":
            missing.append(character)
    return sorted(set(missing))


def _display(value, currency):
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return f"{value:,.2f} {currency}"
    return str(value)


def _excel_safe(value):
    """Prevent untrusted text from being interpreted as an Excel formula."""
    if isinstance(value, str):
        first_non_whitespace = value.lstrip()[:1]
        if first_non_whitespace in ("=", "+", "-", "@"):
            return "'" + value
    return value


def build_excel_report(project_name, currency, summary, annual_rows, loan_rows=None, additional_tables=None):
    """Create a formatted workbook and return its bytes."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    workbook = Workbook()
    overview = workbook.active
    overview.title = "الملخص المالي"
    overview.append([_excel_safe("تقرير دراسة جدوى أولي"), _excel_safe(project_name)])
    overview.append([_excel_safe("تاريخ الإنشاء"), _excel_safe(datetime.now().strftime("%Y-%m-%d %H:%M"))])
    overview.append([_excel_safe("العملة"), _excel_safe(currency)])
    overview.append([])
    overview.append(["المؤشر", "القيمة"])
    for label, value in summary.items():
        overview.append([_excel_safe(label), _excel_safe(value)])

    cash = workbook.create_sheet("التدفقات النقدية")
    if annual_rows:
        headers = list(annual_rows[0].keys())
        cash.append([_excel_safe(value) for value in headers])
        for row in annual_rows:
            cash.append([_excel_safe(row.get(key)) for key in headers])

    if loan_rows:
        loan = workbook.create_sheet("جدول القرض")
        headers = list(loan_rows[0].keys())
        loan.append([_excel_safe(value) for value in headers])
        for row in loan_rows:
            loan.append([_excel_safe(row.get(key)) for key in headers])

    for title, rows in (additional_tables or {}).items():
        if not rows:
            continue
        # Excel worksheet titles are limited to 31 characters and cannot
        # contain these reserved characters.
        safe_title = str(title)[:31]
        for character in (chr(92), "/", "*", "?", ":", "[", "]"):
            safe_title = safe_title.replace(character, "_")
        base_title = safe_title or "Additional data"
        safe_title = base_title
        suffix = 2
        while safe_title in workbook.sheetnames:
            safe_title = f"{base_title[:27]}_{suffix}"
            suffix += 1
        sheet = workbook.create_sheet(safe_title)
        headers = list(rows[0].keys())
        sheet.append([_excel_safe(value) for value in headers])
        for row in rows:
            sheet.append([_excel_safe(row.get(key)) for key in headers])

    for sheet in workbook.worksheets:
        sheet.sheet_view.rightToLeft = True
        header_row = 5 if sheet.title == "الملخص المالي" else 1
        sheet.freeze_panes = f"A{header_row + 1}"

        if sheet.title == "الملخص المالي":
            for cell in sheet[1]:
                cell.font = Font(bold=True, size=14, color="17365D")
                cell.alignment = Alignment(horizontal="right", vertical="center")
            sheet.row_dimensions[1].height = 24

        for cell in sheet[header_row]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="17365D")
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        sheet.row_dimensions[header_row].height = 24

        for row in sheet.iter_rows(min_row=header_row + 1):
            for cell in row:
                cell.alignment = Alignment(vertical="center", wrap_text=True)
        if sheet.max_row > header_row:
            sheet.auto_filter.ref = (
                f"A{header_row}:{get_column_letter(sheet.max_column)}{sheet.max_row}"
            )
        sheet.sheet_properties.pageSetUpPr.fitToPage = True
        sheet.page_setup.fitToWidth = 1
        sheet.page_setup.fitToHeight = 0
        sheet.page_setup.orientation = "landscape"

        for column_cells in sheet.columns:
            max_length = max((len(str(cell.value or "")) for cell in column_cells), default=10)
            sheet.column_dimensions[get_column_letter(column_cells[0].column)].width = min(max(max_length + 3, 14), 34)

    output = BytesIO()
    workbook.save(output)
    return output.getvalue()


def build_pdf_report(project_name, currency, summary, annual_rows, loan_rows=None, is_ar=True, additional_tables=None):
    """Create a bilingual-friendly PDF report and return its bytes.

    Arabic exports fail explicitly when shaping dependencies or an Arabic-capable
    TrueType font are unavailable. Set ARABIC_FEASIBILITY_FONT to an approved
    font file when automatic discovery is insufficient.
    """
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT, TA_RIGHT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
    )

    def shape_arabic(text):
        value = str(text)
        if not is_ar:
            return value
        try:
            import arabic_reshaper
            from bidi.algorithm import get_display
        except ImportError as exc:
            raise RuntimeError(
                "Arabic PDF export requires arabic-reshaper and python-bidi."
            ) from exc
        shaped = get_display(arabic_reshaper.reshape(value))
        font_face = pdfmetrics.getFont(font_name).face
        missing = _missing_font_glyphs(font_face, shaped)
        if missing:
            codepoints = ", ".join(f"U+{ord(character):04X}" for character in missing[:8])
            raise RuntimeError(
                "The configured PDF font does not cover characters required "
                f"for this Arabic report (missing: {codepoints}). Choose an Arabic-capable TTF."
            )
        return shaped

    font_name = "Helvetica"
    if is_ar:
        font_path = _resolve_arabic_font()
        if font_path is None:
            raise RuntimeError(
                "No Arabic-capable PDF font was found. Install DejaVu/Noto Sans "
                "or set ARABIC_FEASIBILITY_FONT to a readable TTF font path."
            )
        try:
            pdfmetrics.registerFont(TTFont("ArabicFeasibility", str(font_path)))
        except Exception as exc:
            raise RuntimeError(
                f"The configured Arabic PDF font could not be loaded: {font_path}"
            ) from exc
        font_name = "ArabicFeasibility"

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, rightMargin=16 * mm, leftMargin=16 * mm,
        topMargin=17 * mm, bottomMargin=17 * mm,
        title=f"Feasibility report - {project_name}",
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle", parent=styles["Title"], fontName=font_name,
        fontSize=18, leading=25, textColor=colors.HexColor("#17365D"),
        alignment=TA_RIGHT if is_ar else TA_LEFT, spaceAfter=8,
    )
    body_style = ParagraphStyle(
        "ReportBody", parent=styles["BodyText"], fontName=font_name,
        fontSize=9, leading=14, alignment=TA_RIGHT if is_ar else TA_LEFT,
    )
    heading_style = ParagraphStyle(
        "ReportHeading", parent=styles["Heading2"], fontName=font_name,
        fontSize=12, leading=17, textColor=colors.HexColor("#17365D"),
        alignment=TA_RIGHT if is_ar else TA_LEFT, spaceBefore=10, spaceAfter=6,
    )

    def para(value, style=body_style):
        value = shape_arabic(value) if is_ar else str(value)
        return Paragraph(escape(value), style)

    story = [
        para("تقرير التقييم المالي الأولي" if is_ar else "Preliminary Financial Feasibility Report", title_style),
        para(project_name),
        para(("تاريخ إعداد التقرير: " if is_ar else "Report date: ") + datetime.now().strftime("%Y-%m-%d %H:%M")),
        para(("العملة: " if is_ar else "Currency: ") + currency),
        Spacer(1, 8),
        para("ملخص المؤشرات المالية" if is_ar else "Financial indicators", heading_style),
    ]
    summary_data = [[
        para("المؤشر" if is_ar else "Metric"),
        para("القيمة" if is_ar else "Value"),
    ]]
    for label, value in summary.items():
        summary_data.append([para(label), para(_display(value, currency) if isinstance(value, (int, float)) and not isinstance(value, bool) else value)])
    summary_table = Table(summary_data, colWidths=[85 * mm, 85 * mm], repeatRows=1)
    summary_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17365D")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#B7C9D6")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (-1, -1), "RIGHT" if is_ar else "LEFT"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F6FA")]),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
    ]))
    story.append(summary_table)

    def add_data_table(title, rows):
        if not rows:
            return
        story.append(para(title, heading_style))
        keys = list(rows[0].keys())
        data = [[para(key) for key in keys]]
        for row in rows:
            data.append([para(f"{row.get(key, ''):,.2f}" if isinstance(row.get(key), (int, float)) and not isinstance(row.get(key), bool) else row.get(key, "")) for key in keys])
        usable_width = A4[0] - 32 * mm
        col_width = usable_width / max(1, len(keys))
        table = Table(data, colWidths=[col_width] * len(keys), repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17365D")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#B7C9D6")),
            ("FONTSIZE", (0, 0), (-1, -1), 6),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F6FA")]),
        ]))
        story.append(table)

    if annual_rows:
        story.append(PageBreak())
        add_data_table("التدفقات النقدية السنوية" if is_ar else "Annual project cash flows", annual_rows)
    if loan_rows:
        story.append(PageBreak())
        add_data_table("جدول سداد القرض" if is_ar else "Loan repayment schedule", loan_rows)

    for title, rows in (additional_tables or {}).items():
        if rows:
            story.append(PageBreak())
            add_data_table(title, rows)

    story.append(Spacer(1, 12))
    story.append(para(
        "تنبيه: هذا التقرير تقديري مبني على افتراضات المستخدم، ولا يمثل استشارة استثمارية أو محاسبية أو ضريبية. يجب مراجعة المدخلات والنتائج بواسطة مختص."
        if is_ar else
        "Disclaimer: This report is an estimate based on user inputs, not investment, accounting, or tax advice. Inputs and outputs should be reviewed by a qualified professional."
    ))
    doc.build(story)
    return buffer.getvalue()
