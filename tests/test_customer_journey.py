import unittest
from datetime import date
from io import BytesIO

from openpyxl import load_workbook

from core.decision_readiness import REQUIRED_REVIEW_CHECKS, evaluate_decision_readiness
from core.financial_engine import (
    calculate_cash_flows,
    calculate_irr,
    calculate_npv,
    calculate_payback,
    calculate_profit,
)
from core.reporting import build_excel_report, build_pdf_report
from core.risk_analysis import analyze_probability_weighted_scenarios
from core.scenarios import compare_scenarios


class TestIllustrativeCustomerJourney(unittest.TestCase):
    """Exercise a fictional small-business customer case end to end."""

    def setUp(self):
        # Entirely illustrative inputs; not market research or a real offer.
        self.project_name = "مصنع تعبئة غذائية تجريبي"
        self.currency = "EGP"
        self.initial_investment = 500_000
        self.monthly_revenue = 180_000
        self.monthly_costs = 135_000
        self.project_years = 5
        self.discount_rate = 0.15

    def test_customer_can_calculate_compare_risk_check_evidence_and_export(self):
        profit = calculate_profit(self.monthly_revenue, self.monthly_costs)
        cash_flows = calculate_cash_flows(
            self.initial_investment, profit["annual_profit"], self.project_years
        )
        npv = calculate_npv(cash_flows, self.discount_rate)
        irr = calculate_irr(cash_flows)
        payback = calculate_payback(
            self.initial_investment, profit["monthly_profit"]
        )

        self.assertEqual(profit["monthly_profit"], 45_000)
        self.assertEqual(profit["annual_profit"], 540_000)
        self.assertAlmostEqual(npv, 1_310_163.752926, places=4)
        self.assertAlmostEqual(irr, 1.05018324656, places=8)
        self.assertAlmostEqual(payback, 11.1111111111, places=8)

        scenarios = compare_scenarios(
            self.initial_investment, self.monthly_revenue, self.monthly_costs
        )
        risk_inputs = []
        for name, probability in (
            ("optimistic", 0.25), ("base", 0.50), ("pessimistic", 0.25)
        ):
            scenario = scenarios[name]
            scenario_flows = calculate_cash_flows(
                self.initial_investment,
                scenario["annual_profit"],
                self.project_years,
            )
            risk_inputs.append({
                "name": name,
                "probability": probability,
                "cash_flows": scenario_flows,
            })
        risk = analyze_probability_weighted_scenarios(
            risk_inputs, self.discount_rate
        )
        self.assertAlmostEqual(risk["expected_npv"], 1_242_282.612191, places=4)
        self.assertEqual(risk["probability_of_negative_npv"], 0.25)
        self.assertAlmostEqual(risk["npv_standard_deviation"], 1_505_506.511555, places=4)
        self.assertLess(risk["worst_case_npv"], 0)
        self.assertGreater(risk["best_case_npv"], risk["expected_npv"])

        # A customer with no source records must not receive a misleading
        # readiness status, even after checking every review box.
        all_checks = {key: True for key in REQUIRED_REVIEW_CHECKS}
        empty_readiness = evaluate_decision_readiness(
            all_checks, [], as_of=date(2026, 12, 7)
        )
        self.assertEqual(empty_readiness["status"], "insufficient_evidence")

        evidence = [{
            "record_id": "verified-price-001",
            "claim": "Illustrative customer-provided quotation benchmark",
            "value": 125.0,
            "unit": "EGP/package",
            "geography": "Egypt",
            "evidence_type": "verified_observation",
            "confidence": 0.8,
            "source_url": "https://example.gov.eg/market-data",
            "publisher": "Example public data publisher",
            "publication_date": "2026-10-01",
            "retrieved_at": "2026-12-01T10:00:00Z",
            "update_frequency": "unknown",
            "license_status": "not_reviewed",
        }]
        readiness = evaluate_decision_readiness(
            all_checks, evidence, as_of=date(2026, 12, 7)
        )
        self.assertEqual(readiness["status"], "ready_for_human_review")
        self.assertEqual(readiness["evidence_coverage"]["current_sourced"], 1)

        summary = {
            "حالة التقرير": "تجريبي — مدخلات افتراضية",
            "الربح التشغيلي الشهري": profit["monthly_profit"],
            "الربح التشغيلي السنوي": profit["annual_profit"],
            "NPV": round(npv, 2),
            "IRR": f"{irr:.2%}",
            "فترة الاسترداد (شهر)": round(payback, 2),
            "NPV المتوقع": round(risk["expected_npv"], 2),
            "احتمال NPV سالب": f'{risk["probability_of_negative_npv"]:.0%}',
            "جاهزية الملف": "جاهز للمراجعة البشرية فقط",
        }
        annual_rows = [
            {"السنة": year, "التدفق النقدي": flow}
            for year, flow in enumerate(cash_flows)
        ]
        additional_tables = {
            "تحليل المخاطر": [
                {
                    "السيناريو": row["name"],
                    "الاحتمال": f'{row["probability"]:.0%}',
                    "NPV": round(row["npv"], 2),
                }
                for row in risk["scenarios"]
            ],
            "مراجعة الجاهزية": [
                {"بند المراجعة": key, "الحالة": "تمت المراجعة"}
                for key in REQUIRED_REVIEW_CHECKS
            ],
        }
        excel_bytes = build_excel_report(
            self.project_name, self.currency, summary, annual_rows,
            additional_tables=additional_tables,
        )
        self.assertTrue(excel_bytes.startswith(b"PK"))
        workbook = load_workbook(BytesIO(excel_bytes), data_only=True)
        self.assertIn("تحليل المخاطر", workbook.sheetnames)
        self.assertIn("مراجعة الجاهزية", workbook.sheetnames)
        self.assertEqual(
            workbook["الملخص المالي"].cell(row=6, column=2).value,
            "تجريبي — مدخلات افتراضية",
        )
        self.assertEqual(workbook["تحليل المخاطر"].max_row, 4)
        self.assertEqual(workbook["مراجعة الجاهزية"].max_row, 6)

        pdf_bytes = build_pdf_report(
            self.project_name, self.currency, summary, annual_rows,
            is_ar=True, additional_tables=additional_tables,
        )
        self.assertTrue(pdf_bytes.startswith(b"%PDF"))
        self.assertGreater(len(pdf_bytes), 1_000)

    def test_downside_customer_case_is_not_misrepresented_as_profitable(self):
        downside = compare_scenarios(
            self.initial_investment, self.monthly_revenue, self.monthly_costs
        )["pessimistic"]
        self.assertEqual(downside["monthly_profit"], -11_250)
        self.assertEqual(downside["annual_profit"], -135_000)
        downside_flows = calculate_cash_flows(
            self.initial_investment, downside["annual_profit"], self.project_years
        )
        self.assertLess(calculate_npv(downside_flows, self.discount_rate), 0)
        self.assertIsNone(downside["payback_months"])


if __name__ == "__main__":
    unittest.main()
