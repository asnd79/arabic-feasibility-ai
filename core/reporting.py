"""PDF and Excel export helpers for feasibility model results."""

from datetime import datetime
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr
from urllib.parse import urlsplit


def _is_safe_http_url(value):
    """Accept only absolute HTTP(S) URLs suitable for clickable report links."""
    if not isinstance(value, str) or any(character.isspace() for character in value):
        return False
    try:
        parsed = urlsplit(value)
        if (
            parsed.scheme.lower() not in {"http", "https"}
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
        ):
            return False
        try:
            parsed.port
        except ValueError:
            return False
        return True
    except ValueError:
        return False


def _display(value, currency):
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return f"{value:,.2f} {currency}"
    return str(value)


def _pdf_table_row(cells, is_ar):
    """Place the first logical field at the right edge of Arabic PDF tables."""
    values = list(cells)
    return list(reversed(values)) if is_ar else values


def _excel_safe(value):
    """Prevent untrusted text from being interpreted as an Excel formula."""
    if isinstance(value, str):
        first_non_whitespace = value.lstrip()[:1]
        if first_non_whitespace in ("=", "+", "-", "@"):
            return "'" + value
    return value




def build_evidence_register_rows(records, is_ar=True, max_records=25):
    """Build a bounded, auditable evidence ledger for customer reports.

    Every included record is revalidated before export. The ledger keeps
    source identity, claim, value, geography, publication/retrieval dates,
    update frequency, and reuse-license status distinct. It does not certify
    the source or its license.
    """
    from core.evidence import validate_evidence_record

    if not isinstance(records, (list, tuple)):
        raise ValueError("Evidence records must be a list or tuple.")
    if isinstance(max_records, bool) or not isinstance(max_records, int) or not 1 <= max_records <= 500:
        raise ValueError("max_records must be an integer between 1 and 500.")

    field_labels = {
        "record_id": ("معرّف السجل", "Record ID"),
        "source_id": ("معرّف الجهة في دليل المصادر", "Source registry ID"),
        "evidence_type": ("نوع الدليل", "Evidence type"),
        "claim": ("الادعاء أو المعلومة", "Claim"),
        "value": ("القيمة", "Value"),
        "unit": ("الوحدة", "Unit"),
        "geography": ("النطاق الجغرافي", "Geography"),
        "confidence": ("درجة الثقة المدخلة (مقياس 0–1)", "User-entered confidence (0–1)"),
        "publisher": ("الجهة الناشرة", "Publisher"),
        "source_url": ("رابط المصدر", "Source URL"),
        "publication_date": ("تاريخ النشر", "Publication date"),
        "retrieved_at": ("وقت الاسترجاع", "Retrieved at"),
        "update_frequency": ("دورية التحديث", "Update frequency"),
        "license_status": ("حالة الترخيص", "License status"),
        "license_terms_url": ("رابط شروط الاستخدام", "License / terms URL"),
        "methodology": ("المنهجية", "Methodology"),
        "notes": ("ملاحظات", "Notes"),
    }
    rows = []
    included = records[:max_records]
    for raw_record in included:
        record = validate_evidence_record(raw_record)
        record_id = record["record_id"]
        for field, (arabic_label, english_label) in field_labels.items():
            if field not in record or record[field] in (None, ""):
                continue
            value = record[field]
            if field == "confidence":
                value = f"{value:.2f} / 1.00"
            rows.append({
                ("معرّف السجل" if is_ar else "Record ID"): record_id,
                ("الحقل" if is_ar else "Field"): arabic_label if is_ar else english_label,
                ("التفاصيل" if is_ar else "Details"): str(value),
            })

    omitted = len(records) - len(included)
    if omitted:
        rows.append({
            ("معرّف السجل" if is_ar else "Record ID"): "—",
            ("الحقل" if is_ar else "Field"): (
                "تنبيه حدود التصدير" if is_ar else "Export limit notice"
            ),
            ("التفاصيل" if is_ar else "Details"): (
                f"تم إدراج أول {max_records} سجلاً فقط؛ لم تُدرج {omitted} سجلات إضافية."
                if is_ar else
                f"Only the first {max_records} records are included; {omitted} additional records were omitted."
            ),
        })
    return rows


def build_financial_interpretation_rows(
    npv, discount_rate, irr=None, payback_years=None, minimum_dscr=None, is_ar=True
):
    """Translate calculated indicators into bounded, assumption-aware notes."""
    from math import isfinite

    def require_finite(name, value, allow_none=False):
        if value is None and allow_none:
            return None
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
            raise ValueError(f"{name} must be a finite number")
        return float(value)

    npv = require_finite("npv", npv)
    discount_rate = require_finite("discount_rate", discount_rate)
    if discount_rate <= -1:
        raise ValueError("discount_rate must be greater than -1")
    irr = require_finite("irr", irr, allow_none=True)
    payback_years = require_finite("payback_years", payback_years, allow_none=True)
    minimum_dscr = require_finite("minimum_dscr", minimum_dscr, allow_none=True)
    if payback_years is not None and payback_years < 0:
        raise ValueError("payback_years cannot be negative")

    if is_ar:
        npv_reading = (
            "القيمة الحالية للتدفقات المتوقعة تتجاوز الاستثمار المبدئي عند معدل الخصم المدخل."
            if npv > 0 else
            "القيمة الحالية للتدفقات المتوقعة لا تغطي الاستثمار المبدئي عند معدل الخصم المدخل."
            if npv < 0 else
            "القيمة الحالية للتدفقات المتوقعة تعادل الاستثمار المبدئي عند معدل الخصم المدخل."
        )
        npv_limit = "نتيجة حسابية مشروطة بصحة التدفقات ومعدل الخصم والافتراضات؛ وليست ضماناً للربحية."
        irr_reading = (
            "معدل العائد الداخلي أعلى من معدل الخصم المدخل."
            if irr is not None and irr > discount_rate else
            "معدل العائد الداخلي أقل من معدل الخصم المدخل."
            if irr is not None and irr < discount_rate else
            "معدل العائد الداخلي يساوي معدل الخصم المدخل."
            if irr is not None else
            "تعذر تحديد معدل عائد داخلي صالح لهذه التدفقات."
        )
        payback_reading = (
            f"فترة الاسترداد البسيطة المحسوبة: {payback_years:.2f} سنة."
            if payback_years is not None else
            "لا تتحقق استعادة الاستثمار ضمن التدفقات المدخلة أو لا يمكن حسابها."
        )
        dscr_reading = (
            f"أدنى DSCR يساوي {minimum_dscr:.2f}x؛ القيم الأقل من 1.00x تعني أن التدفق المستخدم لا يغطي خدمة الدين في فترة واحدة على الأقل."
            if minimum_dscr is not None else
            "لا توجد نتيجة DSCR متاحة؛ قد لا يكون تمويل الدين مدخلاً في النموذج."
        )
        rows = [
            {"المؤشر": "قراءة صافي القيمة الحالية", "التفسير": npv_reading, "حدود التفسير": npv_limit},
            {"المؤشر": "قراءة معدل العائد الداخلي", "التفسير": irr_reading, "حدود التفسير": "يقارن بالمعدل المدخل؛ وقد تكون IRR غير فريدة في التدفقات غير التقليدية."},
            {"المؤشر": "فترة الاسترداد", "التفسير": payback_reading, "حدود التفسير": "فترة استرداد بسيطة غير مخصومة ولا تقيس القيمة بعد الاسترداد."},
            {"المؤشر": "تغطية خدمة الدين", "التفسير": dscr_reading, "حدود التفسير": "مؤشر إرشادي لا يمثل شهادة تمويل أو موافقة مقرض. يعتمد على تعريف CFADS وخدمة الدين والضرائب والإنفاق الرأسمالي للصيانة؛ وقد تختلف التعريفات والعهود ومتطلبات الاحتياطي لدى الممول."},
        ]
    else:
        npv_reading = (
            "Present value of projected cash flows exceeds initial investment at the entered discount rate."
            if npv > 0 else
            "Present value of projected cash flows does not cover initial investment at the entered discount rate."
            if npv < 0 else
            "Present value of projected cash flows equals initial investment at the entered discount rate."
        )
        npv_limit = "A calculated result conditional on cash flows, discount rate, and assumptions; not a profitability guarantee."
        irr_reading = (
            "IRR is above the entered discount rate."
            if irr is not None and irr > discount_rate else
            "IRR is below the entered discount rate."
            if irr is not None and irr < discount_rate else
            "IRR equals the entered discount rate."
            if irr is not None else
            "No valid IRR could be determined for the supplied cash flows."
        )
        payback_reading = (
            f"Calculated simple payback: {payback_years:.2f} years."
            if payback_years is not None else
            "Investment is not recovered within the entered cash flows, or payback is unavailable."
        )
        dscr_reading = (
            f"Minimum DSCR is {minimum_dscr:.2f}x; a value below 1.00x means the modeled cash flow does not cover debt service in at least one period."
            if minimum_dscr is not None else
            "No DSCR result is available; debt financing may not have been modeled."
        )
        rows = [
            {"Indicator": "NPV interpretation", "Interpretation": npv_reading, "Interpretation boundary": npv_limit},
            {"Indicator": "IRR interpretation", "Interpretation": irr_reading, "Interpretation boundary": "Compared with the entered hurdle rate; IRR may be non-unique for non-conventional cash flows."},
            {"Indicator": "Payback", "Interpretation": payback_reading, "Interpretation boundary": "Simple, undiscounted payback; it does not measure value created after recovery."},
            {"Indicator": "Debt service coverage", "Interpretation": dscr_reading, "Interpretation boundary": "Indicative only; not a lending certification or lender approval. It depends on CFADS, debt-service, tax, and maintenance-capex definitions, which may differ from lender covenants and reserve requirements."},
        ]
    return rows


def build_assumption_register_rows(assumptions, is_ar=True):
    """Build an explicit register of user-entered model assumptions.

    These entries are not independently verified facts or sourced market data.
    """
    if not isinstance(assumptions, dict):
        raise ValueError("assumptions must be a dictionary")
    labels = (
        ("الافتراض", "Assumption"),
        ("القيمة المدخلة", "Entered value"),
        ("التصنيف", "Classification"),
    )
    first, second, third = labels
    classification = (
        "مدخل مستخدم / افتراض نموذج — غير متحقق منه مستقلاً"
        if is_ar else
        "User input / model assumption — not independently verified"
    )
    rows = []
    for name, value in assumptions.items():
        if not isinstance(name, str) or not name.strip():
            raise ValueError("assumption names must be non-empty text")
        rows.append({
            first[0] if is_ar else first[1]: name.strip(),
            second[0] if is_ar else second[1]: str(value),
            third[0] if is_ar else third[1]: classification,
        })
    return rows


def build_excel_report(project_name, currency, summary, annual_rows, loan_rows=None, additional_tables=None, report_metadata=None, is_ar=True):
    """Create a formatted workbook and return its bytes."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    workbook = Workbook()
    overview = workbook.active
    overview.title = "الملخص المالي" if is_ar else "Financial summary"
    overview.append([_excel_safe("تقرير التقييم المالي الأولي" if is_ar else "Preliminary financial feasibility report"), _excel_safe(project_name)])
    overview.append([_excel_safe("تاريخ الإنشاء" if is_ar else "Generated at"), _excel_safe(datetime.now().strftime("%Y-%m-%d %H:%M"))])
    overview.append([_excel_safe("العملة" if is_ar else "Currency"), _excel_safe(currency)])
    overview.append([])
    overview.append(["المؤشر" if is_ar else "Metric", "القيمة" if is_ar else "Value"])
    for label, value in summary.items():
        overview.append([_excel_safe(label), _excel_safe(value)])

    cash = workbook.create_sheet("التدفقات النقدية" if is_ar else "Cash flows")
    if annual_rows:
        headers = list(annual_rows[0].keys())
        cash.append([_excel_safe(value) for value in headers])
        for row in annual_rows:
            cash.append([_excel_safe(row.get(key)) for key in headers])

    if loan_rows:
        loan = workbook.create_sheet("جدول القرض" if is_ar else "Loan schedule")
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
        for row_index, row in enumerate(rows, start=2):
            for column_index, key in enumerate(headers, start=1):
                value = row.get(key)
                if _is_safe_http_url(value):
                    cell = sheet.cell(row=row_index, column=column_index)
                    cell.hyperlink = value
                    cell.style = "Hyperlink"

    if report_metadata is not None and not isinstance(report_metadata, dict):
        raise ValueError("report_metadata must be a dictionary")
    if report_metadata:
        metadata_sheet = workbook.create_sheet("بيانات التقرير" if is_ar else "Report metadata")
        metadata_sheet.sheet_view.rightToLeft = is_ar
        metadata_sheet.append(["بيانات الوثيقة" if is_ar else "Document metadata", "القيمة" if is_ar else "Value"])
        metadata_sheet.append(["اسم المشروع" if is_ar else "Project", _excel_safe(project_name)])
        metadata_sheet.append(["العملة" if is_ar else "Currency", _excel_safe(currency)])
        metadata_sheet.append(["تاريخ الإنشاء" if is_ar else "Generated at", datetime.now().strftime("%Y-%m-%d %H:%M")])
        for key, value in report_metadata.items():
            metadata_sheet.append([_excel_safe(key), _excel_safe(value)])
        metadata_sheet.freeze_panes = "A2"
        metadata_sheet.auto_filter.ref = f"A1:B{metadata_sheet.max_row}"
        metadata_sheet.column_dimensions["A"].width = 30
        metadata_sheet.column_dimensions["B"].width = 55
        for cell in metadata_sheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="17365D")
            cell.alignment = Alignment(horizontal="center", vertical="center")
        for row in metadata_sheet.iter_rows(min_row=2):
            for cell in row:
                cell.alignment = Alignment(vertical="center", wrap_text=True)

    for sheet in workbook.worksheets:
        sheet.sheet_view.rightToLeft = is_ar
        header_row = 5 if sheet.title in {"الملخص المالي", "Financial summary"} else 1
        sheet.freeze_panes = f"A{header_row + 1}"

        if sheet.title in {"الملخص المالي", "Financial summary"}:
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


def _find_arabic_font():
    """Return a usable Unicode font path for Arabic PDF output, if installed."""
    candidates = (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/dejavu/DejaVuSans.ttf",
        "/usr/local/share/fonts/DejaVuSans.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/Arial.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/Library/Fonts/Arial.ttf",
    )
    for candidate in candidates:
        path = Path(candidate)
        if path.is_file():
            return path
    return None


def _shape_arabic_text(value):
    """Shape Arabic and apply the Unicode bidirectional algorithm."""
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
    except Exception as exc:
        raise RuntimeError(
            "Arabic PDF export requires arabic-reshaper and python-bidi. "
            "Install the runtime dependencies and retry."
        ) from exc
    try:
        return get_display(arabic_reshaper.reshape(str(value)))
    except Exception as exc:
        raise RuntimeError(
            "Arabic text shaping failed; the PDF was not generated to avoid "
            "a misleading or incorrectly rendered Arabic report."
        ) from exc


def _iter_text_values(value):
    """Yield scalar text values from nested report data structures."""
    if isinstance(value, dict):
        for key, item in value.items():
            yield from _iter_text_values(key)
            yield from _iter_text_values(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _iter_text_values(item)
    elif isinstance(value, str):
        yield value


def build_pdf_report(project_name, currency, summary, annual_rows, loan_rows=None, is_ar=True, additional_tables=None, report_metadata=None):
    """Create a bilingual-friendly PDF report and return its bytes.

    Any Arabic text, including customer evidence embedded in an English
    report, requires a Unicode Arabic-capable font and both shaping
    dependencies. English-only reports can use ReportLab's built-in Helvetica.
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

    # Arabic can enter through customer-provided evidence even when the
    # report interface is English. Detect it across all rendered content.
    renderable_content = (
        project_name, currency, summary, annual_rows, loan_rows,
        additional_tables or {}, report_metadata or {},
    )
    contains_arabic = any(
        any(0x0600 <= ord(character) <= 0x06FF for character in str(value))
        for value in _iter_text_values(renderable_content)
    )
    needs_arabic = is_ar or contains_arabic
    font_name = "Helvetica"
    font_path = _find_arabic_font() if needs_arabic else None
    if needs_arabic and font_path is None:
        raise RuntimeError(
            "No Arabic-capable Unicode font is available for Arabic text in this PDF. "
            "Install DejaVu Sans or configure an available Arabic font."
        )
    if font_path is not None:
        try:
            pdfmetrics.registerFont(TTFont("DejaVu", str(font_path)))
            font_name = "DejaVu"
        except Exception as exc:
            if needs_arabic:
                raise RuntimeError(
                    f"Could not register the Arabic PDF font: {font_path}"
                ) from exc

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, rightMargin=16 * mm, leftMargin=16 * mm,
        topMargin=20 * mm, bottomMargin=20 * mm,
        title=f"Preliminary financial feasibility report - {project_name}",
        author="Arabic Feasibility AI",
        subject="Preliminary feasibility and financial analysis",
        pageCompression=1,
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
        keepWithNext=True,
    )

    def para(value, style=body_style):
        value = _shape_arabic_text(value) if needs_arabic and any(0x0600 <= ord(character) <= 0x06FF for character in str(value)) else str(value)
        return Paragraph(escape(value), style)

    def para_link(value, style=body_style):
        url = str(value)
        display_url = (
            _shape_arabic_text(url)
            if needs_arabic and any(0x0600 <= ord(character) <= 0x06FF for character in url)
            else url
        )
        return Paragraph(
            f"<link href={quoteattr(url)} color='#1F6FEB'>{escape(display_url)}</link>",
            style,
        )

    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M")
    if report_metadata is not None and not isinstance(report_metadata, dict):
        raise ValueError("report_metadata must be a dictionary")
    metadata = report_metadata or {}
    cover_title = "التقييم المالي الأولي للمشروع" if is_ar else "Preliminary Financial Feasibility Assessment"
    cover_subtitle = "وثيقة تحليلية مبنية على المدخلات والأدلة المتاحة" if is_ar else "An analytical document based on available inputs and evidence"
    cover_style = ParagraphStyle(
        "ReportCoverTitle", parent=title_style, fontSize=23, leading=31,
        alignment=TA_RIGHT if is_ar else TA_LEFT, spaceAfter=14,
    )
    cover_subtitle_style = ParagraphStyle(
        "ReportCoverSubtitle", parent=body_style, fontSize=11, leading=18,
        textColor=colors.HexColor("#526579"), spaceAfter=18,
    )
    cover_rows = [
        _pdf_table_row([para("اسم المشروع" if is_ar else "Project", body_style), para(project_name, body_style)], is_ar),
        _pdf_table_row([para("العملة" if is_ar else "Currency", body_style), para(currency, body_style)], is_ar),
        _pdf_table_row([para("تاريخ الإصدار" if is_ar else "Issue date", body_style), para(generated_at, body_style)], is_ar),
        _pdf_table_row([para("حالة الوثيقة" if is_ar else "Document status", body_style), para(metadata.get("document_status", "مسودة أولية" if is_ar else "Preliminary draft"), body_style)], is_ar),
        _pdf_table_row([para("إصدار التقرير" if is_ar else "Report version", body_style), para(metadata.get("report_version", "1.0"), body_style)], is_ar),
    ]
    for key, value in metadata.items():
        if key not in {"document_status", "report_version"}:
            cover_rows.append(_pdf_table_row([para(key, body_style), para(value, body_style)], is_ar))
    cover_widths = [122 * mm, 48 * mm] if is_ar else [48 * mm, 122 * mm]
    cover_table = Table(cover_rows, colWidths=cover_widths, hAlign="RIGHT" if is_ar else "LEFT")
    label_column = 1 if is_ar else 0
    cover_table.setStyle(TableStyle([
        ("BACKGROUND", (label_column, 0), (label_column, -1), colors.HexColor("#EAF0F6")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C7D3DF")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
    ]))
    story = [
        Spacer(1, 35 * mm),
        para("ARABIC FEASIBILITY AI", cover_subtitle_style),
        para(cover_title, cover_style),
        para(cover_subtitle, cover_subtitle_style),
        Spacer(1, 8 * mm),
        cover_table,
        Spacer(1, 18 * mm),
        para("سري — للاستخدام من قبل العميل والمراجعين المعنيين" if is_ar else "Confidential — for the client and designated reviewers", cover_subtitle_style),
        PageBreak(),
        para("تقرير التقييم المالي الأولي" if is_ar else "Preliminary Financial Feasibility Report", title_style),
        para(project_name),
        para(("تاريخ إعداد التقرير: " if is_ar else "Report date: ") + generated_at),
        para(("العملة: " if is_ar else "Currency: ") + currency),
        Spacer(1, 8),
        para("ملخص المؤشرات المالية" if is_ar else "Financial indicators", heading_style),
    ]
    summary_data = [_pdf_table_row([
        para("المؤشر" if is_ar else "Metric"),
        para("القيمة" if is_ar else "Value"),
    ], is_ar)]
    for label, value in summary.items():
        summary_data.append(_pdf_table_row([
            para(label),
            para(_display(value, currency) if isinstance(value, (int, float)) and not isinstance(value, bool) else value),
        ], is_ar))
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
        if is_ar:
            keys.reverse()
        data = [[para(key) for key in keys]]
        for row in rows:
            data.append([
                (
                    para_link(value)
                    if _is_safe_http_url(value)
                    else para(
                        f"{value:,.2f}"
                        if isinstance(value, (int, float)) and not isinstance(value, bool)
                        else value
                    )
                )
                for key in keys
                for value in [row.get(key, "")]
            ])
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
        story.append(Spacer(1, 8))
        add_data_table("التدفقات النقدية السنوية" if is_ar else "Annual project cash flows", annual_rows)
    if loan_rows:
        story.append(Spacer(1, 8))
        add_data_table("جدول سداد القرض" if is_ar else "Loan repayment schedule", loan_rows)

    for title, rows in (additional_tables or {}).items():
        if rows:
            story.append(Spacer(1, 8))
            add_data_table(title, rows)

    story.append(Spacer(1, 12))
    story.append(para(
        "تنبيه: هذا التقرير تقديري مبني على افتراضات المستخدم، ولا يمثل استشارة استثمارية أو محاسبية أو ضريبية. يجب مراجعة المدخلات والنتائج بواسطة مختص."
        if is_ar else
        "Disclaimer: This report is an estimate based on user inputs, not investment, accounting, or tax advice. Inputs and outputs should be reviewed by a qualified professional."
    ))
    def draw_page_chrome(canvas, document):
        canvas.saveState()
        width, height = A4
        canvas.setStrokeColor(colors.HexColor("#D6E0E8"))
        canvas.setLineWidth(0.5)
        canvas.line(16 * mm, height - 13 * mm, width - 16 * mm, height - 13 * mm)
        canvas.setFont(font_name, 7)
        header = "Arabic Feasibility AI | Preliminary assessment"
        footer = (
            "سري — تقرير أولي يخضع للمراجعة" if is_ar else
            "Confidential | Preliminary report subject to review"
        )
        if needs_arabic:
            header = _shape_arabic_text(header) if any(0x0600 <= ord(ch) <= 0x06FF for ch in header) else header
            footer = _shape_arabic_text(footer) if any(0x0600 <= ord(ch) <= 0x06FF for ch in footer) else footer
        canvas.drawString(16 * mm, height - 10 * mm, header)
        canvas.line(16 * mm, 14 * mm, width - 16 * mm, 14 * mm)
        canvas.drawString(16 * mm, 9 * mm, footer)
        canvas.drawRightString(width - 16 * mm, 9 * mm, f"{document.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=draw_page_chrome, onLaterPages=draw_page_chrome)
    return buffer.getvalue()
