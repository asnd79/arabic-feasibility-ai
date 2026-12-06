import unittest

from core.advanced_model import (
    build_project_cash_flows,
    calculate_loan_schedule,
    calculate_straight_line_depreciation,
)


class TestAdvancedFinancialModel(unittest.TestCase):
    def test_straight_line_depreciation(self):
        self.assertEqual(calculate_straight_line_depreciation(100000, 10000, 5), 18000)

    def test_depreciation_rejects_invalid_values(self):
        with self.assertRaises(ValueError):
            calculate_straight_line_depreciation(100, 120, 5)

    def test_depreciation_requires_positive_integer_life(self):
        for years in (0, -1, 1.5, True):
            with self.subTest(years=years):
                with self.assertRaises(ValueError):
                    calculate_straight_line_depreciation(100, 10, years)

    def test_depreciation_rejects_non_numeric_and_non_finite_inputs(self):
        for value in (float("nan"), float("inf"), True, "100"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    calculate_straight_line_depreciation(value, 10, 5)

    def test_zero_interest_loan(self):
        rows = calculate_loan_schedule(1000, 0, 4)
        self.assertEqual(len(rows), 4)
        self.assertAlmostEqual(rows[0]["payment"], 250)
        self.assertAlmostEqual(rows[-1]["closing_balance"], 0)

    def test_interest_bearing_loan_amortizes(self):
        rows = calculate_loan_schedule(10000, 0.10, 3)
        self.assertGreater(rows[0]["interest"], 0)
        self.assertAlmostEqual(rows[-1]["closing_balance"], 0)
        self.assertAlmostEqual(sum(row["principal"] for row in rows), 10000)

    def test_loan_requires_positive_integer_term(self):
        for years in (0, -1, 2.5, True):
            with self.subTest(years=years):
                with self.assertRaises(ValueError):
                    calculate_loan_schedule(1000, 0.1, years)

    def test_loan_rejects_non_numeric_and_non_finite_inputs(self):
        for value in (float("nan"), float("inf"), True, "1000"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    calculate_loan_schedule(value, 0.1, 3)

    def test_project_cash_flows_include_tax_depreciation_and_working_capital(self):
        result = build_project_cash_flows(
            initial_investment=100000,
            annual_revenue=80000,
            annual_operating_costs=40000,
            project_years=2,
            tax_rate=0.20,
            annual_depreciation=10000,
            working_capital_pct_revenue=0.10,
            salvage_value=5000,
        )
        self.assertEqual(result["cash_flows"][0], -108000)
        # EBIT = 30,000; tax = 6,000; add back depreciation = 10,000.
        self.assertAlmostEqual(result["cash_flows"][1], 34000)
        # Final year also releases 8,000 working capital and receives salvage.
        self.assertAlmostEqual(result["cash_flows"][2], 47000)

    def test_growth_changes_working_capital_requirement(self):
        result = build_project_cash_flows(
            10000, 10000, 5000, 2, 0.0,
            working_capital_pct_revenue=0.10,
            annual_revenue_growth=0.20,
        )
        self.assertAlmostEqual(result["annual_rows"][1]["change_in_working_capital"], 200)
        self.assertAlmostEqual(result["cash_flows"][-1], 8000)

    def test_project_model_rejects_invalid_tax_rate(self):
        with self.assertRaises(ValueError):
            build_project_cash_flows(1000, 500, 200, 3, 1.2)

    def test_project_model_requires_positive_integer_duration(self):
        for years in (0, -1, 2.5, True):
            with self.subTest(years=years):
                with self.assertRaises(ValueError):
                    build_project_cash_flows(1000, 500, 200, years, 0.2)

    def test_project_model_rejects_non_numeric_and_non_finite_inputs(self):
        for value in (float("nan"), float("inf"), True, "1000"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    build_project_cash_flows(value, 500, 200, 3, 0.2)


if __name__ == "__main__":
    unittest.main()
