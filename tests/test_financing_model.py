import unittest

from core.financing_model import calculate_financing_metrics, derive_operating_cfads


class TestFinancingModel(unittest.TestCase):
    def test_separates_project_and_equity_cash_flows(self):
        result = calculate_financing_metrics(
            project_cash_flows=[-1000, 500, 500, 500],
            loan_principal=400,
            annual_interest_rate=0.10,
            loan_term_years=2,
            discount_rate=0.10,
        )
        self.assertEqual(result["equity_cash_flows"][0], -600)
        self.assertAlmostEqual(result["annual_rows"][0]["debt_service"], 230.47619047619048)
        self.assertAlmostEqual(
            result["annual_rows"][0]["equity_cash_flow"],
            269.5238095238095,
        )
        self.assertAlmostEqual(result["annual_rows"][2]["debt_service"], 0)
        self.assertIsNotNone(result["project_irr"])
        self.assertIsNotNone(result["equity_irr"])

    def test_dscr_is_cfads_over_principal_plus_interest(self):
        result = calculate_financing_metrics(
            [-1000, 500, 500],
            400,
            0.0,
            2,
        )
        self.assertAlmostEqual(result["annual_rows"][0]["debt_service"], 200)
        self.assertAlmostEqual(result["annual_rows"][0]["dscr"], 2.5)
        self.assertAlmostEqual(result["minimum_dscr"], 2.5)
        self.assertAlmostEqual(result["average_dscr"], 2.5)
        self.assertAlmostEqual(result["aggregate_dscr"], 2.5)
        self.assertEqual(result["average_dscr_method"], "arithmetic_mean_of_annual_ratios")

    def test_aggregate_dscr_weights_periods_by_debt_service(self):
        result = calculate_financing_metrics(
            project_cash_flows=[-1000, 100, 900],
            loan_principal=600,
            annual_interest_rate=0.0,
            loan_term_years=2,
            cfads_cash_flows=[100, 900],
        )
        # Equal annual debt service of 300: average and aggregate coincide.
        self.assertAlmostEqual(result["average_dscr"], 1000 / 600 / 1)
        self.assertAlmostEqual(result["aggregate_dscr"], 1000 / 600)

        # The current model uses level-payment amortization, so aggregate
        # DSCR and the arithmetic mean coincide. Keep both explicit in the
        # output so future variable debt schedules can distinguish them.
        level_payment = calculate_financing_metrics(
            project_cash_flows=[-1000, 100, 900],
            loan_principal=600,
            annual_interest_rate=0.10,
            loan_term_years=2,
            cfads_cash_flows=[100, 900],
        )
        annual = level_payment["annual_rows"]
        expected_average = sum(row["dscr"] for row in annual) / len(annual)
        expected_aggregate = sum(row["cfads"] for row in annual) / sum(
            row["debt_service"] for row in annual
        )
        self.assertAlmostEqual(level_payment["average_dscr"], expected_average)
        self.assertAlmostEqual(level_payment["aggregate_dscr"], expected_aggregate)
        self.assertAlmostEqual(level_payment["average_dscr"], level_payment["aggregate_dscr"])

    def test_no_debt_has_no_dscr_and_equity_equals_project(self):
        result = calculate_financing_metrics(
            [-1000, 400, 400],
            0,
            0.10,
            2,
        )
        self.assertIsNone(result["minimum_dscr"])
        self.assertIsNone(result["average_dscr"])
        self.assertEqual(result["equity_cash_flows"], [-1000, 400, 400])
        self.assertEqual(result["total_debt_service"], 0)

    def test_shorter_loan_term_leaves_later_years_unlevered(self):
        result = calculate_financing_metrics(
            [-1000, 400, 400, 400],
            500,
            0.0,
            1,
        )
        self.assertEqual(result["annual_rows"][0]["debt_service"], 500)
        self.assertEqual(result["annual_rows"][1]["debt_service"], 0)
        self.assertEqual(result["annual_rows"][2]["debt_service"], 0)
        self.assertEqual(result["annual_rows"][2]["equity_cash_flow"], 400)

    def test_debt_service_after_project_end_is_not_omitted(self):
        result = calculate_financing_metrics(
            [-1000, 300],
            800,
            0.0,
            2,
        )
        self.assertEqual(len(result["annual_rows"]), 2)
        self.assertEqual(result["annual_rows"][1]["project_cash_flow"], 0)
        self.assertEqual(result["annual_rows"][1]["debt_service"], 400)
        self.assertEqual(result["annual_rows"][1]["dscr"], 0)
        self.assertEqual(result["annual_rows"][1]["equity_cash_flow"], -400)
        self.assertEqual(result["total_debt_service"], 800)

    def test_dscr_uses_explicit_operating_cfads_not_terminal_project_proceeds(self):
        # Project FCF includes terminal salvage and working-capital release,
        # while lender DSCR should use recurring operating CFADS only.
        result = calculate_financing_metrics(
            project_cash_flows=[-1000, 300, 900],
            loan_principal=400,
            annual_interest_rate=0.0,
            loan_term_years=2,
            cfads_cash_flows=[300, 300],
        )
        self.assertEqual(result["annual_rows"][1]["project_cash_flow"], 900)
        self.assertEqual(result["annual_rows"][1]["cfads"], 300)
        self.assertAlmostEqual(result["annual_rows"][1]["dscr"], 1.5)
        self.assertEqual(result["dscr_basis"], "explicit_operating_cfads")

    def test_cfads_requires_one_finite_value_per_operating_year(self):
        invalid_values = (
            [100],
            [100, float("nan")],
            [100, True],
            "100,200",
        )
        for values in invalid_values:
            with self.subTest(values=values):
                with self.assertRaises(ValueError):
                    calculate_financing_metrics(
                        [-1000, 400, 500],
                        300,
                        0.0,
                        2,
                        cfads_cash_flows=values,
                    )

    def test_rejects_loan_above_initial_investment(self):
        with self.assertRaises(ValueError):
            calculate_financing_metrics([-100, 50], 101, 0.1, 1)

    def test_rejects_invalid_inputs(self):
        cases = [
            ([-100, 50], -1, 0.1, 1, 0),
            ([-100, 50], 10, -0.1, 1, 0),
            ([-100, 50], 10, 0.1, 0, 0),
            ([-100, 50], 10, 0.1, 1, -1),
            ([-100, float("nan")], 10, 0.1, 1, 0),
            ([-100, 50], 101, 0.1, 1, 0),
        ]
        for args in cases:
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    calculate_financing_metrics(*args)

    def test_rejects_overflowed_aggregate_debt_service(self):
        # Each annual payment and interest amount is finite, but the 100-year
        # aggregate exceeds float range. Never expose an infinite report total.
        project_cash_flows = [-5e307] + [0.0] * 100
        with self.assertRaisesRegex(ValueError, "total debt service"):
            calculate_financing_metrics(
                project_cash_flows,
                loan_principal=5e307,
                annual_interest_rate=1.0,
                loan_term_years=100,
            )

    def test_negative_cfads_produces_negative_dscr(self):
        result = calculate_financing_metrics(
            [-1000, -50, 500],
            400,
            0.0,
            2,
        )
        self.assertLess(result["annual_rows"][0]["dscr"], 0)
        self.assertLess(result["minimum_dscr"], 0)


    def test_rejects_unrepresentable_lifetime_debt_service_total(self):
        # Annual payments remain finite, but their lifetime sum exceeds float range.
        with self.assertRaisesRegex(ValueError, "total debt service"):
            calculate_financing_metrics(
                project_cash_flows=[-1e308, 1e308, 1e308],
                loan_principal=1e308,
                annual_interest_rate=1.0,
                loan_term_years=2,
            )

    def test_average_dscr_does_not_overflow_when_the_mean_is_finite(self):
        result = calculate_financing_metrics(
            project_cash_flows=[-1.0, 0.4, 0.4],
            loan_principal=8e-309,
            annual_interest_rate=0.0,
            loan_term_years=2,
        )
        self.assertTrue(result["average_dscr"] < float("inf"))
        self.assertAlmostEqual(result["average_dscr"] / 1e308, 1.0, places=12)



    def test_parse_maintenance_capex_schedule_uses_legacy_fixed_amount_when_blank(self):
        from core.financing_model import parse_maintenance_capex_schedule
        self.assertEqual(parse_maintenance_capex_schedule("", 3, 25), [25.0, 25.0, 25.0])
        self.assertEqual(parse_maintenance_capex_schedule("  ", 2, 0), [0.0, 0.0])

    def test_parse_maintenance_capex_schedule_accepts_year_specific_values(self):
        from core.financing_model import parse_maintenance_capex_schedule
        self.assertEqual(parse_maintenance_capex_schedule("10, 25,0", 3, 99), [10.0, 25.0, 0.0])

    def test_parse_maintenance_capex_schedule_rejects_invalid_values_and_lengths(self):
        from core.financing_model import parse_maintenance_capex_schedule
        for raw, years in (("10,20", 3), ("10,,30", 3), ("-1,2", 2),
                           ("nan,2", 2), ("inf,2", 2), ("abc,2", 2)):
            with self.subTest(raw=raw, years=years):
                with self.assertRaises(ValueError):
                    parse_maintenance_capex_schedule(raw, years, 0)
        with self.assertRaises(ValueError):
            parse_maintenance_capex_schedule("", 2, -1)

    def test_derive_operating_cfads_excludes_terminal_proceeds(self):
        rows = [
            {
                "nopat": 100,
                "depreciation": 20,
                "change_in_working_capital": 10,
                "salvage_proceeds": 500,
                "working_capital_release": 200,
            },
            {
                "nopat": 120,
                "depreciation": 20,
                "change_in_working_capital": -5,
                "salvage_proceeds": 900,
                "working_capital_release": 300,
            },
        ]
        self.assertEqual(derive_operating_cfads(rows), [110, 145])

    def test_derive_operating_cfads_deducts_maintenance_capex(self):
        rows = [
            {
                "nopat": 100,
                "depreciation": 20,
                "change_in_working_capital": 10,
                "maintenance_capex": 25,
            },
            {
                "nopat": 120,
                "depreciation": 20,
                "change_in_working_capital": -5,
                "maintenance_capex": 40,
            },
        ]
        self.assertEqual(derive_operating_cfads(rows), [85, 105])

    def test_derive_operating_cfads_rejects_invalid_maintenance_capex(self):
        for value in (-1, True, float("nan"), float("inf"), "25"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    derive_operating_cfads([{
                        "nopat": 100,
                        "depreciation": 20,
                        "change_in_working_capital": 10,
                        "maintenance_capex": value,
                    }])

    def test_derive_operating_cfads_rejects_missing_or_invalid_operating_data(self):
        invalid_rows = (
            [],
            [{"nopat": 10, "depreciation": 2}],
            [{"nopat": 10, "depreciation": True, "change_in_working_capital": 0}],
            [{"nopat": float("inf"), "depreciation": 2, "change_in_working_capital": 0}],
            "not rows",
        )
        for rows in invalid_rows:
            with self.subTest(rows=rows):
                with self.assertRaises(ValueError):
                    derive_operating_cfads(rows)

    def test_annual_maintenance_schedule_flows_through_cfads_into_dscr(self):
        from core.financing_model import parse_maintenance_capex_schedule

        maintenance = parse_maintenance_capex_schedule("0,50,150", 3, 0)
        operating_rows = [
            {"nopat": 300, "depreciation": 50, "change_in_working_capital": 0},
            {"nopat": 300, "depreciation": 50, "change_in_working_capital": 0},
            {"nopat": 300, "depreciation": 50, "change_in_working_capital": 0},
        ]
        cfads = derive_operating_cfads([
            {**row, "maintenance_capex": maintenance[index]}
            for index, row in enumerate(operating_rows)
        ])
        self.assertEqual(cfads, [350, 300, 200])

        result = calculate_financing_metrics(
            project_cash_flows=[-1000, 350, 300, 200],
            loan_principal=600,
            annual_interest_rate=0.0,
            loan_term_years=3,
            cfads_cash_flows=cfads,
        )
        self.assertEqual([row["cfads"] for row in result["annual_rows"]], [350, 300, 200])
        self.assertAlmostEqual(
            [row["dscr"] for row in result["annual_rows"]][0], 350 / 200
        )
        self.assertAlmostEqual(
            [row["dscr"] for row in result["annual_rows"]][1], 300 / 200
        )
        self.assertAlmostEqual(
            [row["dscr"] for row in result["annual_rows"]][2], 200 / 200
        )


    def test_operating_cfads_deducts_same_maintenance_capex_without_double_counting(self):
        from core.advanced_model import build_project_cash_flows
        from core.financing_model import derive_operating_cfads

        project = build_project_cash_flows(
            initial_investment=1000,
            annual_revenue=1000,
            annual_operating_costs=500,
            project_years=2,
            tax_rate=0.0,
            maintenance_capex_schedule=[100, 200],
        )
        self.assertEqual(project["cash_flows"], [-1000, 400.0, 300.0])
        self.assertEqual(derive_operating_cfads(project["annual_rows"]), [400.0, 300.0])
        # CFADS is derived from operating components, not project FCF again;
        # maintenance CAPEX is subtracted exactly once in each metric.



    def test_parse_maintenance_schedule_accepts_comma_semicolon_and_newline(self):
        from core.financing_model import parse_maintenance_capex_schedule
        self.assertEqual(
            parse_maintenance_capex_schedule("10; 20\n30\n", 3, 99),
            [10.0, 20.0, 30.0],
        )
        with self.assertRaises(ValueError):
            parse_maintenance_capex_schedule("10,,30", 3, 0)
        with self.assertRaises(ValueError):
            parse_maintenance_capex_schedule("10;20;", 2, 0)


if __name__ == "__main__":
    unittest.main()
