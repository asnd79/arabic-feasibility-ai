import unittest
from io import BytesIO
from pathlib import Path
import builtins
from unittest.mock import patch

from openpyxl import load_workbook

from core.reporting import _display, _pdf_table_row, build_evidence_register_rows, build_excel_report, build_pdf_report, _shape_arabic_text, _is_safe_http_url


class TestReportExports(unittest.TestCase):
    def test_pdf_table_columns_follow_reading_direction(self):
        logical_columns = ["Metric", "Value", "Unit"]
        self.assertEqual(_pdf_table_row(logical_columns, is_ar=True), ["Unit", "Value", "Metric"])
        self.assertEqual(_pdf_table_row(logical_columns, is_ar=False), logical_columns)

    def test_boolean_values_are_not_formatted_as_currency(self):
        self.assertEqual(_display(True, "USD"), "True")
        self.assertEqual(_display(False, "EGP"), "False")
        self.assertEqual(_display(1250.5, "USD"), "1,250.50 USD")

    def setUp(self):
        self.summary = {"NPV": 1250.5, "IRR": "18.2%", "Project life": "3 years"}
        self.rows = [{"year": 1, "revenue": 10000.0, "free_cash_flow": 2500.0}]
        self.loan = [{"year": 1, "payment": 1200.0, "closing_balance": 0.0}]

    def test_financial_interpretation_is_bounded_and_validated(self):
        from core.reporting import build_financial_interpretation_rows

        positive = build_financial_interpretation_rows(
            1500, 0.12, irr=0.18, payback_years=2.5, minimum_dscr=0.85, is_ar=False
        )
        self.assertEqual(len(positive), 4)
        self.assertIn("exceeds initial investment", positive[0]["Interpretation"])
        self.assertIn("below 1.00x", positive[3]["Interpretation"])
        self.assertIn("not a lending certification", positive[3]["Interpretation boundary"])
        negative = build_financial_interpretation_rows(-500, 0.15, is_ar=True)
        self.assertIn("لا تغطي", negative[0]["التفسير"])
        arabic_dscr = build_financial_interpretation_rows(100, 0.1, minimum_dscr=0.9, is_ar=True)
        self.assertIn("شهادة تمويل", arabic_dscr[3]["حدود التفسير"])
        with self.assertRaises(ValueError):
            build_financial_interpretation_rows(float("nan"), 0.1)
        with self.assertRaises(ValueError):
            build_financial_interpretation_rows(100, -1.0)

    def test_assumption_register_explicitly_separates_user_inputs_from_verified_facts(self):
        from core.reporting import build_assumption_register_rows

        rows = build_assumption_register_rows(
            {"Initial investment": "EGP 500,000", "Discount rate": "15%"},
            is_ar=False,
        )
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["Assumption"], "Initial investment")
        self.assertEqual(rows[0]["Entered value"], "EGP 500,000")
        self.assertIn("User input / model assumption", rows[0]["Classification"])
        self.assertIn("not independently verified", rows[1]["Classification"])
        arabic = build_assumption_register_rows({"الاستثمار المبدئي": "500000"}, is_ar=True)
        self.assertIn("غير متحقق منه مستقلاً", arabic[0]["التصنيف"])
        with self.assertRaises(ValueError):
            build_assumption_register_rows(["not", "a", "mapping"])

    def test_evidence_register_exports_source_provenance_and_license_status(self):
        from core.reporting import build_evidence_register_rows

        records = [{
            "record_id": "source-001",
            "claim": "Published wholesale benchmark",
            "value": 125.5,
            "unit": "EGP/kg",
            "geography": "Egypt",
            "evidence_type": "source_estimate",
            "confidence": 0.75,
            "source_url": "https://example.gov.eg/data",
            "publisher": "Example Statistics Agency",
            "publication_date": "2026-10-01",
            "retrieved_at": "2026-12-01T10:00:00Z",
            "update_frequency": "Monthly",
            "license_status": "terms_review_required",
        }]
        arabic_rows = build_evidence_register_rows(records, is_ar=True)
        english_rows = build_evidence_register_rows(records, is_ar=False)
        self.assertTrue(any(row["الحقل"] == "رابط المصدر" for row in arabic_rows))
        self.assertTrue(any(row["الحقل"] == "حالة الترخيص" and row["التفاصيل"] == "terms_review_required" for row in arabic_rows))
        self.assertTrue(any(row["Field"] == "Publication date" for row in english_rows))
        self.assertTrue(any(row["Field"] == "User-entered confidence (0–1)" and row["Details"] == "0.75 / 1.00" for row in english_rows))

    def test_evidence_register_caps_report_size_and_revalidates_records(self):
        from core.reporting import build_evidence_register_rows

        record = {
            "record_id": "user-001",
            "claim": "Customer-provided expected selling price",
            "value": 100,
            "unit": "EGP/unit",
            "geography": "Egypt",
            "evidence_type": "user_input",
            "confidence": 0.5,
        }
        rows = build_evidence_register_rows([record, {**record, "record_id": "user-002"}], is_ar=False, max_records=1)
        self.assertTrue(any(row["Field"] == "Export limit notice" for row in rows))
        with self.assertRaises(ValueError):
            build_evidence_register_rows([{"invalid": True}], is_ar=False)

    def test_english_excel_export_uses_ltr_and_english_sheet_names(self):
        data = build_excel_report(
            "Factory project", "USD", {"NPV": 1000}, self.rows,
            report_metadata={"document_status": "Preliminary draft"},
            is_ar=False,
        )
        workbook = load_workbook(BytesIO(data), data_only=True)
        self.assertEqual(workbook.sheetnames, ["Financial summary", "Cash flows", "Report metadata"])
        self.assertFalse(workbook["Financial summary"].sheet_view.rightToLeft)
        self.assertEqual(workbook["Financial summary"]["A5"].value, "Metric")

    def test_evidence_register_includes_official_source_registry_id(self):
        record = {
            "record_id": "E-1",
            "source_id": "eg_gafi",
            "claim": "Investment licensing guidance",
            "value": "Official entry page",
            "unit": "reference",
            "geography": "Egypt",
            "evidence_type": "verified_observation",
            "confidence": 0.8,
            "source_url": "https://www.gafi.gov.eg/",
            "publisher": "GAFI",
            "publication_date": "2026-06-01",
            "retrieved_at": "2026-06-02T10:00:00Z",
            "update_frequency": "As amended",
            "license_status": "terms_review_required",
        }
        rows = build_evidence_register_rows([record], is_ar=False)
        self.assertTrue(any(
            row["Field"] == "Source registry ID" and row["Details"] == "eg_gafi"
            for row in rows
        ))

    def test_evidence_source_urls_are_clickable_in_pdf_and_excel(self):
        source_url = "https://example.com/research/market-data"
        tables = {
            "Evidence register": [
                {"Record ID": "E-1", "Field": "Source URL", "Details": source_url}
            ]
        }
        pdf_data = build_pdf_report(
            "Factory project", "EGP", {"NPV": 1000}, [],
            is_ar=False, additional_tables=tables,
        )
        # A URL can appear in the evidence register's generic Details column,
        # not only in a column literally named Source URL. Verify the PDF
        # contains a real URI link annotation (outside compressed page streams).
        self.assertIn(b"/Annots", pdf_data)
        self.assertIn(b"/URI", pdf_data)
        self.assertIn(source_url.encode("ascii"), pdf_data)

        workbook_data = build_excel_report(
            "Factory project", "EGP", {"NPV": 1000}, [],
            additional_tables=tables, is_ar=False,
        )
        workbook = load_workbook(BytesIO(workbook_data))
        evidence_sheet = workbook["Evidence register"]
        self.assertEqual(evidence_sheet["C2"].hyperlink.target, source_url)

    def test_non_http_source_values_are_not_exported_as_clickable_links(self):
        unsafe_pdf = build_pdf_report(
            "Factory project", "EGP", {"NPV": 1000}, [],
            is_ar=False,
            additional_tables={"Evidence register": [
                {"Record ID": "E-2", "Field": "Source URL", "Details": "javascript:alert(1)"}
            ]},
        )
        self.assertNotIn(b"/URI", unsafe_pdf)
        self.assertFalse(_is_safe_http_url("javascript:alert(1)"))
        self.assertFalse(_is_safe_http_url("file:///etc/passwd"))
        self.assertFalse(_is_safe_http_url("https://user:pass@example.com/data"))
        self.assertFalse(_is_safe_http_url("https://example.com/path with spaces"))
        self.assertFalse(_is_safe_http_url("https://example.com:invalid/data"))
        self.assertTrue(_is_safe_http_url("https://example.com:8443/data"))

    def test_excel_report_includes_document_metadata_sheet(self):
        workbook_bytes = build_excel_report(
            "Factory project", "EGP", {"NPV": 1250}, self.rows,
            report_metadata={"document_status": "Preliminary draft", "report_version": "1.1"},
        )
        workbook = load_workbook(BytesIO(workbook_bytes), data_only=True)
        self.assertIn("بيانات التقرير", workbook.sheetnames)
        sheet = workbook["بيانات التقرير"]
        self.assertEqual(sheet["A1"].value, "بيانات الوثيقة")
        self.assertIn("Preliminary draft", [cell.value for row in sheet.iter_rows() for cell in row])

    def test_pdf_report_includes_professional_cover_and_page_chrome(self):
        data = build_pdf_report(
            "Factory project", "EGP", self.summary, self.rows,
            is_ar=False,
            report_metadata={"document_status": "Preliminary draft", "report_version": "1.1"},
        )
        self.assertTrue(data.startswith(b"%PDF"))
        page_count = int(data.split(b"/Count ", 1)[1].split(b" /Kids", 1)[0])
        self.assertGreaterEqual(page_count, 2)

    def test_excel_report_is_valid_xlsx(self):
        data = build_excel_report("Demo Project", "USD", self.summary, self.rows, self.loan)
        self.assertTrue(data.startswith(b"PK"))
        self.assertGreater(len(data), 500)

        workbook = load_workbook(BytesIO(data))
        self.assertEqual(workbook.sheetnames, ["الملخص المالي", "التدفقات النقدية", "جدول القرض"])
        overview = workbook["الملخص المالي"]
        self.assertTrue(overview.sheet_view.rightToLeft)
        self.assertEqual(overview.freeze_panes, "A6")
        self.assertEqual(overview.auto_filter.ref, "A5:B8")
        self.assertTrue(overview["A5"].font.bold)
        self.assertEqual(workbook["التدفقات النقدية"].freeze_panes, "A2")

    def test_excel_export_escapes_formula_like_untrusted_text(self):
        data = build_excel_report(
            "=HYPERLINK(\"https://example.com\")",
            "=2+2",
            {"=1+1": "=3+4", "  =9+9": "\t=SUM(1,1)"},
            [{"year": 1, "notes": "=HYPERLINK(\"https://example.com\")"}],
        )
        workbook = load_workbook(BytesIO(data))
        overview = workbook["الملخص المالي"]
        self.assertEqual(overview["B1"].value, "'=HYPERLINK(\"https://example.com\")")
        self.assertEqual(overview["B3"].value, "'=2+2")
        self.assertEqual(overview["A6"].value, "'=1+1")
        self.assertEqual(overview["B6"].value, "'=3+4")
        self.assertEqual(workbook["التدفقات النقدية"]["B2"].value, "'=HYPERLINK(\"https://example.com\")")
        self.assertEqual(overview["A7"].value, "'  =9+9")
        self.assertEqual(overview["B7"].value, "'\t=SUM(1,1)")
        self.assertNotEqual(overview["B1"].data_type, "f")

    def test_excel_formula_guard_handles_unicode_whitespace_prefixes(self):
        whitespace_prefixes = (chr(160), chr(8194), chr(8195), chr(12288))
        for index, prefix in enumerate(whitespace_prefixes, start=1):
            with self.subTest(prefix=repr(prefix)):
                exported = build_excel_report(
                    "Whitespace test", "USD",
                    {f"Metric {index}": prefix + "=1+1"}, [],
                )
                workbook = load_workbook(BytesIO(exported))
                cell = workbook["الملخص المالي"]["B6"]
                self.assertEqual(cell.value, "'" + prefix + "=1+1")
                self.assertNotEqual(cell.data_type, "f")

    def test_excel_report_includes_model_assumptions_in_summary(self):
        data = build_excel_report(
            "Assumption Demo",
            "USD",
            {
                "Cash-flow basis": "Unlevered project cash flows",
                "Annual revenue growth": "5.0%",
                "Annual operating cost growth": "3.0%",
            },
            [],
        )
        workbook = load_workbook(BytesIO(data))
        overview = workbook["الملخص المالي"]
        self.assertEqual(overview["A6"].value, "Cash-flow basis")
        self.assertEqual(overview["B6"].value, "Unlevered project cash flows")
        self.assertEqual(overview["A8"].value, "Annual operating cost growth")
        self.assertEqual(overview["B8"].value, "3.0%")

    def test_excel_report_includes_additional_sector_tables(self):
        data = build_excel_report(
            "Manufacturing demo", "USD", self.summary, self.rows,
            additional_tables={
                "Manufacturing economics": [
                    {"Metric": "Annual production", "Value": 7500},
                    {"Metric": "Operating profit", "Value": 100000},
                ]
            },
        )
        workbook = load_workbook(BytesIO(data))
        self.assertIn("Manufacturing economics", workbook.sheetnames)
        sheet = workbook["Manufacturing economics"]
        self.assertEqual(sheet["A1"].value, "Metric")
        self.assertEqual(sheet["B2"].value, 7500)
        self.assertEqual(sheet["B3"].value, 100000)
        self.assertTrue(sheet.sheet_view.rightToLeft)

    def test_excel_additional_table_titles_are_sanitized_and_unique(self):
        data = build_excel_report(
            "Manufacturing demo", "USD", self.summary, self.rows,
            additional_tables={
                "bad/name": [{"Metric": "A", "Value": 1}],
                "bad:name": [{"Metric": "B", "Value": 2}],
                ("bad" + chr(92) + "name"): [{"Metric": "C", "Value": 3}],
            },
        )
        workbook = load_workbook(BytesIO(data))
        self.assertIn("bad_name", workbook.sheetnames)
        self.assertIn("bad_name_2", workbook.sheetnames)
        self.assertIn("bad_name_3", workbook.sheetnames)

    def test_multi_crop_tables_are_exported_to_pdf_and_excel(self):
        crop_rows = [
            {"Crop": "Wheat", "Area (ha)": 10, "Production (t)": 30, "Revenue": 15000},
            {"Crop": "Sesame", "Area (ha)": 5, "Production (t)": 6, "Revenue": 7200},
        ]
        excel = build_excel_report(
            "Farm study", "USD", {"Annual production": 36},
            [], additional_tables={"Crop economics": crop_rows},
        )
        workbook = load_workbook(BytesIO(excel))
        self.assertIn("Crop economics", workbook.sheetnames)
        self.assertEqual(workbook["Crop economics"]["A2"].value, "Wheat")
        self.assertEqual(workbook["Crop economics"]["D3"].value, 7200)

        pdf = build_pdf_report(
            "Farm study", "USD", {"Annual production": 36},
            [], is_ar=False, additional_tables={"Crop economics": crop_rows},
        )
        self.assertTrue(pdf.startswith(b"%PDF"))
        page_count = int(pdf.split(b"/Count ", 1)[1].split(b" /Kids", 1)[0])
        self.assertEqual(page_count, 2)

    def test_pdf_report_includes_additional_sector_table(self):
        data = build_pdf_report(
            "Manufacturing demo", "USD", self.summary, self.rows,
            is_ar=False,
            additional_tables={
                "Manufacturing economics": [
                    {"Metric": "Annual production", "Value": 7500},
                    {"Metric": "Operating profit", "Value": 100000},
                ]
            },
        )
        self.assertTrue(data.startswith(b"%PDF"))
        # ReportLab compresses page text streams; assert the additional
        # schedule is included in the compact report; page layout is tested
        # separately for both short and long schedules.
        page_count = int(data.split(b"/Count ", 1)[1].split(b" /Kids", 1)[0])
        self.assertEqual(page_count, 2)

    def test_pdf_report_keeps_small_sections_together_without_forced_blank_pages(self):
        data = build_pdf_report(
            "Compact report", "USD", {"NPV": 1000},
            [{"Year": 1, "Cash flow": 500}],
            [{"Year": 1, "Payment": 200}],
            is_ar=False,
            additional_tables={"Sector details": [{"Metric": "Output", "Value": 10}]},
        )
        self.assertTrue(data.startswith(b"%PDF"))
        page_count = int(data.split(b"/Count ", 1)[1].split(b" /Kids", 1)[0])
        self.assertEqual(page_count, 2)

    def test_pdf_report_long_schedule_flows_across_pages(self):
        long_rows = [
            {"Year": year, "Revenue": 100000 + year, "Cash flow": 25000 + year}
            for year in range(1, 81)
        ]
        data = build_pdf_report(
            "Long schedule", "USD", {"NPV": 250000},
            long_rows, is_ar=False,
        )
        self.assertTrue(data.startswith(b"%PDF"))
        page_count = int(data.split(b"/Count ", 1)[1].split(b" /Kids", 1)[0])
        self.assertGreater(page_count, 2)

    def test_arabic_pdf_fails_clearly_when_no_unicode_font_is_available(self):
        with patch("core.reporting._find_arabic_font", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "No Arabic-capable Unicode font"):
                build_pdf_report(
                    "مشروع تجريبي", "جنيه مصري", {"صافي القيمة الحالية": 1000},
                    [], is_ar=True,
                )

    def test_arabic_text_shaping_fails_clearly_when_dependency_is_missing(self):
        original_import = builtins.__import__

        def import_without_reshaper(name, *args, **kwargs):
            if name == "arabic_reshaper":
                raise ImportError("simulated missing Arabic reshaper")
            return original_import(name, *args, **kwargs)

        with patch("builtins.__import__", side_effect=import_without_reshaper):
            with self.assertRaisesRegex(RuntimeError, "requires arabic-reshaper"):
                _shape_arabic_text("تقرير دراسة جدوى")

    def test_english_pdf_shapes_arabic_customer_evidence(self):
        arabic_cell = "مصدر البيانات: الجهاز المركزي للتعبئة العامة والإحصاء"
        with patch("core.reporting._find_arabic_font", return_value=Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")), patch(
            "core.reporting._shape_arabic_text", side_effect=lambda value: str(value)
        ) as shape_text:
            data = build_pdf_report(
                "Market study", "EGP", {"NPV": 1000}, [],
                is_ar=False,
                additional_tables={"Evidence register": [{"Field": "Publisher", "Details": arabic_cell}]},
            )
        self.assertTrue(data.startswith(b"%PDF"))
        self.assertTrue(any(arabic_cell in str(call.args[0]) for call in shape_text.call_args_list))

    def test_english_pdf_detects_arabic_document_metadata(self):
        with patch("core.reporting._find_arabic_font", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "Arabic-capable Unicode font"):
                build_pdf_report(
                    "Factory project", "EGP", {"NPV": 1000}, [],
                    is_ar=False,
                    report_metadata={"اسم العميل": "شركة تجريبية"},
                )

    def test_english_pdf_without_arabic_uses_helvetica_path(self):
        with patch("core.reporting._find_arabic_font", side_effect=AssertionError("font lookup not needed")):
            data = build_pdf_report("English study", "USD", {"NPV": 1000}, [], is_ar=False)
        self.assertTrue(data.startswith(b"%PDF"))

    def test_pdf_report_is_valid_pdf(self):
        data = build_pdf_report("Demo Project", "USD", self.summary, self.rows, self.loan, is_ar=False)
        self.assertTrue(data.startswith(b"%PDF"))
        self.assertGreater(len(data), 500)

    def test_arabic_pdf_embeds_dejavu_font_when_available(self):
        font_path = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
        if not font_path.exists():
            self.skipTest("DejaVu Sans is not installed in this environment")
        data = build_pdf_report(
            "مشروع تجريبي",
            "جنيه مصري",
            {"صافي القيمة الحالية": 1250.5},
            [{"السنة": 1, "الإيرادات": 10000.0}],
            is_ar=True,
        )
        self.assertIn(b"DejaVuSans", data)
        self.assertIn(b"FontFile2", data)

    def test_arabic_pdf_report_is_generated(self):
        data = build_pdf_report(
            "مشروع تجريبي",
            "جنيه مصري",
            {"صافي القيمة الحالية": 1250.5, "معدل العائد الداخلي": "18.2%"},
            [{"السنة": 1, "الإيرادات": 10000.0, "التدفق النقدي": 2500.0}],
            is_ar=True,
        )
        self.assertTrue(data.startswith(b"%PDF"))
        self.assertGreater(len(data), 500)


if __name__ == "__main__":
    unittest.main()
