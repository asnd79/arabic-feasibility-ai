import unittest

from core.monthly_cash_flow import build_monthly_project_cash_flows


class TestMonthlyCashFlow(unittest.TestCase):
    def test_working_capital_timing_and_terminal_release(self):
        result = build_monthly_project_cash_flows(
            initial_investment=1000,
            monthly_revenues=[500, 600, 700],
            monthly_operating_costs=[300, 350, 400],
            working_capital_pct_revenue=0.10,
        )
        self.assertEqual(result["initial_working_capital"], 50)
        self.assertEqual(result["cash_flows"], [-1050, 200, 240, 360])
        self.assertEqual(
            [row["working_capital_release"] for row in result["monthly_rows"]],
            [0, 0, 70],
        )
        self.assertEqual(sum(result["cash_flows"]), -250)

    def test_no_working_capital_matches_operating_cash_flow(self):
        result = build_monthly_project_cash_flows(
            500, [100, 120], [60, 70]
        )
        self.assertEqual(result["cash_flows"], [-500, 40, 50])

    def test_revenue_decline_releases_working_capital(self):
        result = build_monthly_project_cash_flows(
            100, [100, 50], [20, 20], 0.20
        )
        self.assertEqual(result["cash_flows"], [-120, 80, 50])

    def test_rejects_mismatched_series(self):
        with self.assertRaises(ValueError):
            build_monthly_project_cash_flows(100, [10, 20], [5])

    def test_rejects_empty_or_oversized_series(self):
        for values in ([], [1] * 601):
            with self.subTest(length=len(values)):
                with self.assertRaises(ValueError):
                    build_monthly_project_cash_flows(100, values, values)

    def test_rejects_invalid_numeric_inputs(self):
        invalid_cases = [
            (True, [10], [5], 0),
            (100, [float("nan")], [5], 0),
            (100, [10], [float("inf")], 0),
            (100, [-1], [5], 0),
            (100, [10], [5], -0.1),
            (100, ["10"], [5], 0),
        ]
        for args in invalid_cases:
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    build_monthly_project_cash_flows(*args)


if __name__ == "__main__":
    unittest.main()
