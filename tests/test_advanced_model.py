import unittest

from core.sensitivity import calculate_project_npv_sensitivity

from core.advanced_model import (
    build_project_cash_flows,
    calculate_loan_schedule,
    calculate_straight_line_depreciation,
    reconcile_tax_loss_carryforward,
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

    def test_loan_payment_matches_independent_annuity_reference(self):
        rows = calculate_loan_schedule(10000, 0.10, 3)
        self.assertAlmostEqual(rows[0]["payment"], 4021.1480362537727, places=8)
        self.assertAlmostEqual(rows[0]["interest"], 1000.0, places=8)
        self.assertAlmostEqual(rows[0]["principal"], 3021.1480362537727, places=8)

    def test_zero_principal_loan_has_zero_payments(self):
        rows = calculate_loan_schedule(0, 0.10, 3)
        self.assertTrue(all(row["payment"] == 0 for row in rows))
        self.assertTrue(all(row["closing_balance"] == 0 for row in rows))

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

    def test_project_cash_flows_match_independent_reference_case(self):
        result = build_project_cash_flows(
            initial_investment=100,
            annual_revenue=100,
            annual_operating_costs=50,
            project_years=2,
            tax_rate=0.20,
            annual_depreciation=10,
            working_capital_pct_revenue=0.10,
            salvage_value=5,
        )
        # Year 0 funds the initial 10 of working capital.
        self.assertEqual(result["cash_flows"][0], -110)
        # EBIT 40, tax 8, NOPAT 32, plus 10 depreciation add-back.
        self.assertAlmostEqual(result["cash_flows"][1], 42)
        # Final year releases 10 of working capital and receives 5 salvage.
        self.assertAlmostEqual(result["cash_flows"][2], 57)

    def test_tax_losses_are_not_credited_or_carried_forward(self):
        result = build_project_cash_flows(
            initial_investment=1000,
            annual_revenue=100,
            annual_operating_costs=150,
            project_years=2,
            tax_rate=0.20,
        )
        self.assertEqual([row["tax"] for row in result["annual_rows"]], [0.0, 0.0])
        self.assertEqual(result["cash_flows"], [-1000, -50.0, -50.0])

    def test_tax_loss_carryforward_rollforward_reconciles(self):
        rows = build_project_cash_flows(1000, 100, 150, 3, 0.20, annual_revenue_growth=2.0, tax_loss_carryforward=True)["annual_rows"]
        self.assertEqual([r["tax_loss_used"] for r in rows], [0.0, 50.0, 0.0])
        self.assertEqual([r["tax_loss_balance"] for r in rows], [50.0, 0.0, 0.0])
        self.assertEqual(reconcile_tax_loss_carryforward(rows), {
            "opening_balance": 0.0, "total_losses_generated": 50.0,
            "total_losses_used": 50.0, "closing_balance": 0.0,
        })

    def test_tax_loss_rollforward_rejects_tampered_and_incomplete_rows(self):
        rows = build_project_cash_flows(1000, 100, 150, 2, 0.20, tax_loss_carryforward=True)["annual_rows"]
        tampered = [dict(row) for row in rows]
        tampered[0]["tax_loss_balance"] = 999.0
        with self.assertRaisesRegex(ValueError, "does not reconcile"):
            reconcile_tax_loss_carryforward(tampered)
        with self.assertRaisesRegex(ValueError, "missing"):
            reconcile_tax_loss_carryforward([{"year": 1, "ebit": -10}])

    def test_tax_loss_rollforward_requires_complete_sequential_years(self):
        rows = build_project_cash_flows(1000, 100, 150, 2, 0.20, tax_loss_carryforward=True)["annual_rows"]
        skipped_year = [dict(row) for row in rows]
        skipped_year[1]["year"] = 3
        with self.assertRaisesRegex(ValueError, "sequential integer"):
            reconcile_tax_loss_carryforward(skipped_year)
        boolean_year = [dict(row) for row in rows]
        boolean_year[0]["year"] = True
        with self.assertRaisesRegex(ValueError, "sequential integer"):
            reconcile_tax_loss_carryforward(boolean_year)

    def test_tax_loss_rollforward_rejects_non_finite_and_negative_values(self):
        rows = build_project_cash_flows(1000, 100, 150, 2, 0.20, tax_loss_carryforward=True)["annual_rows"]
        for field, value in (("ebit", float("nan")), ("tax_loss_used", -1.0),
                             ("tax_loss_balance", float("inf"))):
            invalid = [dict(row) for row in rows]
            invalid[0][field] = value
            with self.subTest(field=field, value=value):
                with self.assertRaises(ValueError):
                    reconcile_tax_loss_carryforward(invalid)

    def test_tax_loss_rollforward_rejects_tiny_overuse_above_available_pool(self):
        rows = [
            {"year": 1, "ebit": -10.0, "tax_loss_used": 0.0, "tax_loss_balance": 10.0},
            {"year": 2, "ebit": 10.0, "tax_loss_used": 10.0 + 5e-10, "tax_loss_balance": 0.0},
        ]
        with self.assertRaisesRegex(ValueError, "more tax losses than available"):
            reconcile_tax_loss_carryforward(rows)

    def test_tax_loss_rollforward_rejects_usage_during_loss_year(self):
        rows = build_project_cash_flows(1000, 100, 150, 2, 0.20, tax_loss_carryforward=True)["annual_rows"]
        invalid = [dict(row) for row in rows]
        invalid[0]["tax_loss_used"] = 1.0
        with self.assertRaisesRegex(ValueError, "more tax losses than available"):
            reconcile_tax_loss_carryforward(invalid)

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

    def test_loan_rejects_numeric_overflow_in_payment(self):
        with self.assertRaises(ValueError):
            calculate_loan_schedule(1e308, 1e308, 3)

    def test_loan_term_has_a_resource_safe_upper_bound(self):
        with self.assertRaises(ValueError):
            calculate_loan_schedule(1000, 0.1, 101)

    def test_project_growth_rejects_numeric_overflow(self):
        with self.assertRaises(ValueError):
            build_project_cash_flows(
                initial_investment=100,
                annual_revenue=1e308,
                annual_operating_costs=0,
                project_years=3,
                tax_rate=0,
                annual_revenue_growth=3.0,
            )

    def test_project_duration_has_a_resource_safe_upper_bound(self):
        with self.assertRaises(ValueError):
            build_project_cash_flows(1000, 500, 200, 101, 0.2)

    def test_initial_working_capital_rejects_numeric_overflow(self):
        with self.assertRaises(ValueError):
            build_project_cash_flows(
                initial_investment=100,
                annual_revenue=1e308,
                annual_operating_costs=100,
                project_years=2,
                tax_rate=0,
                working_capital_pct_revenue=2.0,
            )

    def test_annual_working_capital_rejects_numeric_overflow(self):
        # Year-one working capital is representable, but growth makes the
        # year-three requirement exceed float range while revenue remains finite.
        with self.assertRaisesRegex(ValueError, "working capital"):
            build_project_cash_flows(
                initial_investment=100,
                annual_revenue=8e307,
                annual_operating_costs=0,
                project_years=3,
                tax_rate=0,
                working_capital_pct_revenue=1.5,
                annual_revenue_growth=0.25,
            )

    def test_project_model_rejects_non_numeric_and_non_finite_inputs(self):
        for value in (float("nan"), float("inf"), True, "1000"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    build_project_cash_flows(value, 500, 200, 3, 0.2)


    def test_operating_cost_growth_escalates_costs_by_year(self):
        result = build_project_cash_flows(
            initial_investment=100,
            annual_revenue=1000,
            annual_operating_costs=500,
            project_years=3,
            tax_rate=0,
            annual_operating_cost_growth=0.10,
        )
        for actual, expected in zip(
            [row["operating_costs"] for row in result["annual_rows"]],
            [500, 550, 605],
        ):
            self.assertAlmostEqual(actual, expected, places=10)
        for actual, expected in zip(result["cash_flows"], [-100, 500, 450, 395]):
            self.assertAlmostEqual(actual, expected, places=10)

    def test_operating_cost_growth_rejects_rate_at_or_below_minus_one(self):
        with self.assertRaises(ValueError):
            build_project_cash_flows(
                100, 1000, 500, 2, 0,
                annual_operating_cost_growth=-1,
            )

    def test_operating_cost_growth_rejects_numeric_overflow(self):
        with self.assertRaises(ValueError):
            build_project_cash_flows(
                initial_investment=100,
                annual_revenue=1000,
                annual_operating_costs=1e308,
                project_years=2,
                tax_rate=0,
                annual_operating_cost_growth=3,
            )


    def test_depreciation_stops_after_asset_useful_life(self):
        result = build_project_cash_flows(
            initial_investment=1000,
            annual_revenue=1000,
            annual_operating_costs=500,
            project_years=4,
            tax_rate=0.20,
            annual_depreciation=100,
            depreciation_years=2,
        )
        self.assertEqual(
            [row["depreciation"] for row in result["annual_rows"]],
            [100, 100, 0.0, 0.0],
        )
        self.assertEqual(
            [row["ebit"] for row in result["annual_rows"]],
            [400, 400, 500, 500],
        )
        self.assertEqual(result["cash_flows"], [-1000, 420, 420, 400, 400])

    def test_depreciation_years_must_be_a_positive_integer(self):
        for years in (0, -1, 1.5, True, 101):
            with self.subTest(years=years):
                with self.assertRaises(ValueError):
                    build_project_cash_flows(
                        1000, 1000, 500, 4, 0.2,
                        annual_depreciation=100,
                        depreciation_years=years,
                    )

    def test_npv_sensitivity_base_case_matches_asset_life_limited_model(self):
        result = calculate_project_npv_sensitivity(
            initial_investment=1000,
            annual_revenue=1000,
            annual_operating_costs=500,
            project_years=4,
            tax_rate=0.20,
            discount_rate=0.10,
            annual_depreciation=100,
            depreciation_years=2,
        )
        self.assertAlmostEqual(result["scenarios"][2]["npvs"][2], result["base_npv"])


    def test_maintenance_capex_reduces_project_cash_flows_and_is_reported(self):
        result = build_project_cash_flows(
            initial_investment=1000,
            annual_revenue=1000,
            annual_operating_costs=500,
            project_years=3,
            tax_rate=0.0,
            maintenance_capex_schedule=[10, 25, 40],
        )
        self.assertEqual(
            [row["maintenance_capex"] for row in result["annual_rows"]],
            [10.0, 25.0, 40.0],
        )
        self.assertEqual(result["cash_flows"], [-1000, 490.0, 475.0, 460.0])

    def test_maintenance_capex_defaults_to_zero_for_legacy_callers(self):
        legacy = build_project_cash_flows(1000, 1000, 500, 2, 0.0)
        explicit_zero = build_project_cash_flows(
            1000, 1000, 500, 2, 0.0,
            maintenance_capex_schedule=[0, 0],
        )
        self.assertEqual(legacy["cash_flows"], explicit_zero["cash_flows"])
        self.assertEqual(
            [row["maintenance_capex"] for row in legacy["annual_rows"]],
            [0.0, 0.0],
        )

    def test_maintenance_capex_schedule_rejects_invalid_inputs(self):
        invalid_schedules = (
            "10,20",
            [10],
            [-1, 2],
            [float("nan"), 2],
            [float("inf"), 2],
            [True, 2],
            ["10", 20],
        )
        for schedule in invalid_schedules:
            with self.subTest(schedule=schedule):
                with self.assertRaises(ValueError):
                    build_project_cash_flows(
                        1000, 1000, 500, 2, 0.0,
                        maintenance_capex_schedule=schedule,
                    )

    def test_npv_sensitivity_includes_maintenance_capex_in_base_and_scenarios(self):
        result = calculate_project_npv_sensitivity(
            initial_investment=1000,
            annual_revenue=1000,
            annual_operating_costs=500,
            project_years=2,
            tax_rate=0.0,
            discount_rate=0.10,
            maintenance_capex_schedule=[100, 200],
        )
        base_cell = result["scenarios"][2]["npvs"][2]
        self.assertAlmostEqual(base_cell, result["base_npv"])
        without_capex = calculate_project_npv_sensitivity(
            initial_investment=1000,
            annual_revenue=1000,
            annual_operating_costs=500,
            project_years=2,
            tax_rate=0.0,
            discount_rate=0.10,
        )
        self.assertLess(result["base_npv"], without_capex["base_npv"])


if __name__ == "__main__":
    unittest.main()
