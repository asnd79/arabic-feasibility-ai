import unittest
from unittest.mock import patch
from io import BytesIO
from pathlib import Path

from openpyxl import load_workbook

from core.reporting import _display, build_excel_report, build_pdf_report


class TestReportExports(unittest.TestCase):
    def test_boolean_values_are_not_formatted_as_currency(self):
        self.assertEqual(_display(True, "USD"), "True")
        self.assertEqual(_display(False, "EGP"), "False")
        self.assertEqual(_display(1250.5, "USD"), "1,250.50 USD")

    def setUp(self):
        self.summary = {"NPV": 1250.5, "IRR": "18.2%", "Project life": "3 years"}
        self.rows = [{"year": 1, "revenue": 10000.0, "free_cash_flow": 2500.0}]
        self.loan = [{"year": 1, "payment": 1200.0, "closing_balance": 0.0}]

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

        # Unicode and less-common ASCII whitespace must not bypass formula escaping.
        whitespace_prefixes = (chr(160), chr(8194), chr(8195), chr(12288))
        for index, prefix in enumerate(whitespace_prefixes, start=1):
            with self.subTest(prefix=repr(prefix)):
                exported = build_excel_report(
                    "Whitespace test", "USD", {f"Metric {index}": prefix + "=1+1"}, []
                )
                exported_workbook = load_workbook(BytesIO(exported))
                cell = exported_workbook["الملخص المالي"]["B6"]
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
        # schedule is rendered as a distinct page rather than searching the
        # compressed binary for visible strings.
        page_count = int(data.split(b"/Count ", 1)[1].split(b" /Kids", 1)[0])
        self.assertEqual(page_count, 3)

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


    def test_arabic_pdf_fails_closed_when_font_is_missing(self):
        from types import ModuleType

        reshaper = ModuleType("arabic_reshaper")
        reshaper.reshape = lambda value: value
        bidi = ModuleType("bidi")
        algorithm = ModuleType("bidi.algorithm")
        algorithm.get_display = lambda value: value
        bidi.algorithm = algorithm
        with patch.dict("sys.modules", {
            "arabic_reshaper": reshaper,
            "bidi": bidi,
            "bidi.algorithm": algorithm,
        }), patch("core.reporting._find_arabic_font", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "Arabic-capable TrueType font"):
                build_pdf_report("مشروع", "EGP", {}, [], is_ar=True)

    def test_arabic_pdf_fails_closed_when_shaping_dependency_is_missing(self):
        with patch.dict("sys.modules", {"arabic_reshaper": None}):
            with self.assertRaisesRegex(RuntimeError, "arabic-reshaper and python-bidi"):
                build_pdf_report("مشروع", "EGP", {}, [], is_ar=True)

    def test_english_pdf_does_not_require_arabic_font_or_shaping(self):
        with patch.dict("sys.modules", {"arabic_reshaper": None, "bidi": None}):
            with patch("core.reporting._find_arabic_font", side_effect=AssertionError("Arabic font lookup called")):
                data = build_pdf_report("English project", "USD", {}, [], is_ar=False)
        self.assertTrue(data.startswith(b"%PDF"))

    def test_placeholder_remove(self):
        pass
            data = build_pdf_report("English project", "USD", {}, [], is_ar=False)


if __name__ == "__main__":
    unittest.main()
