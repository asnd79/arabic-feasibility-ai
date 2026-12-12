"""PDF and Excel export helpers for feasibility model results."""

from datetime import datetime
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape


def _display(value, currency):
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return f"{value:,.2f} {currency}"
    return str(value)


def _excel_safe(value):
    """Prevent untrusted text from being interpreted as an Excel formula.

    Besides formula prefixes after optional whitespace, a leading tab or
    carriage return is treated as dangerous (OWASP CSV-injection guidance).
    """
    if isinstance(value, str):
        first_non_whitespace = value.lstrip()[:1]
        if first_non_whitespace in ("=", "+", "-", "@") or value[:1] in ("\t", "\r"):
            return "'" + value
    return value


_ARABIC_FONT_CANDIDATES = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/TTF/DejaVuSans.ttf",
    "/Library/Fonts/Arial Unicode.ttf",
    "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
    "C:/Windows/Fonts/arial.ttf",
    "C:/Windows/Fonts/tahoma.ttf",
)


def _find_arabic_font(candidates=None, environ=None):
    """Return the first existing TrueType font path configured for Arabic.

    The ``ARABIC_FEASIBILITY_FONT`` environment variable takes priority.
    Arabic PDF generation fails closed if no usable font is available.
    """
    import os

    env = os.environ if environ is None else environ
    paths = []
    override = env.get("ARABIC_FEASIBILITY_FONT")
    if override:
        paths.append(override)
    paths.extend(_ARABIC_FONT_CANDIDATES if candidates is None else candidates)
    for path in paths:
        try:
            if Path(path).is_file():
                return Path(path)
        except OSError:
            continue
    return None


def _cell_text(value):
    """Render None as an empty cell instead of the literal text 'None'."""
    return "" if value is None else value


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

    Arabic output requires an installed Arabic-capable TrueType font and
    both shaping dependencies. It fails closed rather than emitting a
    misleading, incorrectly shaped Arabic PDF. English output remains
    independent of those Arabic-only requirements.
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

    font_name = "Helvetica"
    if is_ar:
        try:
            import arabic_reshaper
            from bidi.algorithm import get_display
        except ImportError as exc:
            raise RuntimeError(
                "Arabic PDF export requires arabic-reshaper and python-bidi; "
                "install the project runtime dependencies and retry."
            ) from exc

        font_path = _find_arabic_font()
        if font_path is None:
            raise RuntimeError(
                "Arabic PDF export requires an Arabic-capable TrueType font. "
                "Install DejaVu Sans or set ARABIC_FEASIBILITY_FONT to a valid .ttf file."
            )
        try:
            pdfmetrics.registerFont(TTFont("DejaVu", str(font_path)))
        except Exception as exc:
            raise RuntimeError(
                "The configured Arabic PDF font could not be loaded. "
                "Install a valid Arabic-capable TrueType font or correct ARABIC_FEASIBILITY_FONT."
            ) from exc
        font_name = "DejaVu"

    def shape_arabic(text):
        value = str(text)
        if not is_ar:
            return value
        return get_display(arabic_reshaper.reshape(value))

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
        value = _cell_text(value)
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
