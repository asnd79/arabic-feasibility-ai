import unittest

from core.monthly_cash_flow import build_monthly_project_cash_flows, parse_monthly_series


class TestMonthlyCashFlow(unittest.TestCase):
    def test_parse_monthly_series_accepts_comma_semicolon_and_newline_separators(self):
        self.assertEqual(
            parse_monthly_series("revenue", "100, 200;300" + chr(10) + "400", 4),
            [100.0, 200.0, 300.0, 400.0],
        )

    def test_parse_monthly_series_rejects_wrong_length_and_invalid_values(self):
        invalid_cases = [
            ("100,200", 3),
            ("100,,200", 2),
            ("100,200,", 2),
            ("100,abc,300", 3),
            ("100,-2,300", 3),
            ("100,nan,300", 3),
            ("100,inf,300", 3),
        ]
        for raw, expected in invalid_cases:
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):
                    parse_monthly_series("revenue", raw, expected)

    def test_parse_monthly_series_rejects_invalid_horizon(self):
        for months in (0, 601, True, 1.5):
            with self.subTest(months=months):
                with self.assertRaises(ValueError):
                    parse_monthly_series("revenue", "100", months)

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

    def test_percentage_working_capital_uses_each_month_revenue_as_its_base(self):
        result = build_monthly_project_cash_flows(
            initial_investment=1000,
            monthly_revenues=[1000, 2000, 3000],
            monthly_operating_costs=[500, 1000, 1500],
            working_capital_pct_revenue=0.10,
        )
        self.assertEqual(
            [row["working_capital"] for row in result["monthly_rows"]],
            [100, 200, 300],
        )
        self.assertEqual(result["initial_working_capital"], 100)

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


    def test_operating_cycle_working_capital_includes_receivables_inventory_and_payables(self):
        result = build_monthly_project_cash_flows(
            initial_investment=1000,
            monthly_revenues=[300, 600],
            monthly_operating_costs=[150, 300],
            receivables_days=30,
            inventory_days=30,
            payable_days=15,
        )
        self.assertEqual(result["working_capital_method"], "operating_cycle")
        self.assertEqual(result["initial_working_capital"], 375)
        first, final = result["monthly_rows"]
        self.assertEqual(first["accounts_receivable"], 300)
        self.assertEqual(first["inventory"], 150)
        self.assertEqual(first["accounts_payable"], 75)
        self.assertEqual(first["working_capital"], 375)
        self.assertEqual(final["working_capital"], 750)
        self.assertEqual(final["working_capital_release"], 750)
        self.assertEqual(result["cash_flows"], [-1375, 150, 675])

    def test_operating_cycle_can_release_working_capital_when_sales_fall(self):
        result = build_monthly_project_cash_flows(
            initial_investment=1000,
            monthly_revenues=[600, 300],
            monthly_operating_costs=[300, 150],
            receivables_days=30,
        )
        self.assertEqual(
            [row["working_capital"] for row in result["monthly_rows"]],
            [600, 300],
        )
        self.assertEqual(result["cash_flows"], [-1600, 300, 750])

    def test_operating_cycle_rejects_combining_with_revenue_percentage(self):
        with self.assertRaises(ValueError):
            build_monthly_project_cash_flows(
                1000, [100], [50],
                working_capital_pct_revenue=0.1,
                receivables_days=30,
            )

    def test_operating_cycle_rejects_invalid_day_inputs(self):
        for value in (-1, 366, float("nan"), True):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    build_monthly_project_cash_flows(
                        1000, [100], [50], receivables_days=value
                    )

    def test_operating_cycle_rejects_derived_balance_overflow(self):
        with self.assertRaises(ValueError):
            build_monthly_project_cash_flows(
                1000, [1e308], [1e308],
                receivables_days=365,
                inventory_days=365,
            )

if __name__ == "__main__":
    unittest.main()
