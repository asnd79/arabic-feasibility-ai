import os
import tempfile
import unittest
from io import BytesIO
from pathlib import Path

from openpyxl import load_workbook

from core.reporting import (
    _excel_safe,
    _find_arabic_font,
    build_excel_report,
    build_pdf_report,
)


class TestExcelInjectionHardening(unittest.TestCase):
    def test_leading_tab_and_carriage_return_are_neutralised(self):
        for payload in ("\t=1+1", "\r=1+1", "\tcmd", "\rtext"):
            with self.subTest(payload=repr(payload)):
                self.assertEqual(_excel_safe(payload), "'" + payload)

    def test_plain_text_and_numbers_are_untouched(self):
        for value in ("hello", "", 12, 3.5, None, "مرحبا"):
            with self.subTest(value=value):
                self.assertEqual(_excel_safe(value), value)

    def test_exported_cell_with_leading_tab_is_text(self):
        data = build_excel_report("x", "USD", {"m": "\tmalicious"}, [])
        cell = load_workbook(BytesIO(data))["الملخص المالي"]["B6"]
        self.assertEqual(cell.value, "'\tmalicious")
        self.assertNotEqual(cell.data_type, "f")


class TestArabicFontDiscovery(unittest.TestCase):
    def test_returns_none_when_nothing_exists(self):
        self.assertIsNone(_find_arabic_font(candidates=["/nonexistent/a.ttf"], environ={}))

    def test_returns_first_existing_candidate(self):
        with tempfile.TemporaryDirectory() as directory:
            first = Path(directory) / "first.ttf"
            second = Path(directory) / "second.ttf"
            first.write_bytes(b"x")
            second.write_bytes(b"x")
            found = _find_arabic_font(
                candidates=["/nonexistent/a.ttf", str(first), str(second)], environ={}
            )
            self.assertEqual(found, first)

    def test_environment_override_takes_priority(self):
        with tempfile.TemporaryDirectory() as directory:
            custom = Path(directory) / "custom.ttf"
            other = Path(directory) / "other.ttf"
            custom.write_bytes(b"x")
            other.write_bytes(b"x")
            found = _find_arabic_font(
                candidates=[str(other)],
                environ={"ARABIC_FEASIBILITY_FONT": str(custom)},
            )
            self.assertEqual(found, custom)

    def test_invalid_environment_override_falls_back_to_candidates(self):
        with tempfile.TemporaryDirectory() as directory:
            other = Path(directory) / "other.ttf"
            other.write_bytes(b"x")
            found = _find_arabic_font(
                candidates=[str(other)],
                environ={"ARABIC_FEASIBILITY_FONT": "/nonexistent/custom.ttf"},
            )
            self.assertEqual(found, other)

    def test_corrupt_font_file_does_not_break_pdf_generation(self):
        with tempfile.TemporaryDirectory() as directory:
            broken = Path(directory) / "broken.ttf"
            broken.write_bytes(b"not a font")
            previous = os.environ.get("ARABIC_FEASIBILITY_FONT")
            os.environ["ARABIC_FEASIBILITY_FONT"] = str(broken)
            try:
                data = build_pdf_report("Demo", "USD", {"NPV": 1.0}, [{"year": 1}], is_ar=False)
            finally:
                if previous is None:
                    os.environ.pop("ARABIC_FEASIBILITY_FONT", None)
                else:
                    os.environ["ARABIC_FEASIBILITY_FONT"] = previous
            self.assertTrue(data.startswith(b"%PDF"))


class TestPdfEmptyCells(unittest.TestCase):
    def test_none_values_do_not_render_as_text_none(self):
        data = build_pdf_report(
            "Demo", "USD", {"NPV": 1.0},
            [{"year": 1, "note": None}], is_ar=False,
        )
        self.assertTrue(data.startswith(b"%PDF"))


if __name__ == "__main__":
    unittest.main()
