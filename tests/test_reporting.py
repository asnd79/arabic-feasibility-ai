import unittest
from io import BytesIO

from core.reporting import build_excel_report, build_pdf_report


class TestReportExports(unittest.TestCase):
    def setUp(self):
        self.summary = {"NPV": 1250.5, "IRR": "18.2%", "Project life": "3 years"}
        self.rows = [{"year": 1, "revenue": 10000.0, "free_cash_flow": 2500.0}]
        self.loan = [{"year": 1, "payment": 1200.0, "closing_balance": 0.0}]

    def test_excel_report_is_valid_xlsx(self):
        data = build_excel_report("Demo Project", "USD", self.summary, self.rows, self.loan)
        self.assertTrue(data.startswith(b"PK"))
        self.assertGreater(len(data), 500)

    def test_pdf_report_is_valid_pdf(self):
        data = build_pdf_report("Demo Project", "USD", self.summary, self.rows, self.loan, is_ar=False)
        self.assertTrue(data.startswith(b"%PDF"))
        self.assertGreater(len(data), 500)


if __name__ == "__main__":
    unittest.main()
