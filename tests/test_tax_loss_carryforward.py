import unittest

from core.advanced_model import build_project_cash_flows
from core.sensitivity import calculate_project_npv_sensitivity
from core.financial_engine import calculate_npv


BASE = dict(
    initial_investment=1000,
    annual_revenue=500,
    annual_operating_costs=600,
    project_years=4,
    tax_rate=0.2,
    annual_revenue_growth=0.5,
)


class TestTaxLossCarryforward(unittest.TestCase):
    def test_default_behavior_is_unchanged_and_has_no_extra_columns(self):
        default = build_project_cash_flows(**BASE)
        explicit = build_project_cash_flows(**BASE, tax_loss_carryforward=False)
        self.assertEqual(default, explicit)
        self.assertNotIn("tax_loss_balance", default["annual_rows"][0])
        self.assertEqual([r["tax"] for r in default["annual_rows"]], [0.0, 30.0, 105.0, 217.5])

    def test_loss_offsets_later_profit(self):
        result = build_project_cash_flows(**BASE, tax_loss_carryforward=True)
        rows = result["annual_rows"]
        self.assertAlmostEqual(rows[0]["ebit"], -100.0)
        self.assertAlmostEqual(rows[0]["tax_loss_balance"], 100.0)
        # Year 2 EBIT 150 is reduced by the 100 loss pool: tax = 50 * 20%.
        self.assertAlmostEqual(rows[1]["tax_loss_used"], 100.0)
        self.assertAlmostEqual(rows[1]["tax"], 10.0)
        self.assertAlmostEqual(rows[1]["tax_loss_balance"], 0.0)
        self.assertAlmostEqual(rows[2]["tax"], 105.0)

    def test_carryforward_never_increases_total_tax(self):
        plain = build_project_cash_flows(**BASE)
        carried = build_project_cash_flows(**BASE, tax_loss_carryforward=True)
        self.assertLessEqual(
            sum(r["tax"] for r in carried["annual_rows"]),
            sum(r["tax"] for r in plain["annual_rows"]),
        )
        self.assertGreater(
            calculate_npv(carried["cash_flows"], 0.1),
            calculate_npv(plain["cash_flows"], 0.1),
        )

    def test_loss_pool_accumulates_across_consecutive_loss_years(self):
        result = build_project_cash_flows(
            initial_investment=100, annual_revenue=100, annual_operating_costs=150,
            project_years=3, tax_rate=0.25, annual_revenue_growth=0.0,
            tax_loss_carryforward=True,
        )
        balances = [r["tax_loss_balance"] for r in result["annual_rows"]]
        self.assertEqual(balances, [50.0, 100.0, 150.0])
        self.assertTrue(all(r["tax"] == 0.0 for r in result["annual_rows"]))

    def test_partial_use_leaves_remaining_balance(self):
        result = build_project_cash_flows(
            initial_investment=100, annual_revenue=100, annual_operating_costs=300,
            project_years=2, tax_rate=0.2, annual_revenue_growth=0.0,
            tax_loss_carryforward=True,
        )
        # Losses of 200 each year, no profit year: balance only grows.
        self.assertEqual(result["annual_rows"][1]["tax_loss_balance"], 400.0)

    def test_partial_loss_pool_offset_leaves_correct_remaining_balance(self):
        result = build_project_cash_flows(
            initial_investment=100,
            annual_revenue=100,
            annual_operating_costs=200,
            project_years=3,
            tax_rate=0.25,
            annual_revenue_growth=1.0,
            tax_loss_carryforward=True,
        )
        rows = result["annual_rows"]
        # EBIT: -100, 0, +200. The final year's profit consumes 100 of
        # the accumulated 100 loss pool only if the middle year is neutral.
        self.assertEqual(rows[0]["tax_loss_balance"], 100.0)
        self.assertEqual(rows[1]["tax_loss_balance"], 100.0)
        self.assertEqual(rows[2]["tax_loss_used"], 100.0)
        self.assertEqual(rows[2]["tax_loss_balance"], 0.0)
        self.assertEqual(rows[2]["tax"], 25.0)

    def test_zero_tax_rate_still_tracks_loss_pool_without_changing_cash_tax(self):
        result = build_project_cash_flows(
            initial_investment=100,
            annual_revenue=100,
            annual_operating_costs=150,
            project_years=2,
            tax_rate=0.0,
            annual_revenue_growth=1.0,
            tax_loss_carryforward=True,
        )
        rows = result["annual_rows"]
        self.assertEqual(rows[0]["tax"], 0.0)
        self.assertEqual(rows[0]["tax_loss_balance"], 50.0)
        self.assertEqual(rows[1]["tax"], 0.0)
        self.assertEqual(rows[1]["tax_loss_used"], 50.0)
        self.assertEqual(rows[1]["tax_loss_balance"], 0.0)

    def test_requires_boolean_flag(self):
        for value in (1, 0, "yes", None):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    build_project_cash_flows(**BASE, tax_loss_carryforward=value)

    def test_sensitivity_base_cell_matches_base_npv_with_carryforward(self):
        result = calculate_project_npv_sensitivity(
            discount_rate=0.1, tax_loss_carryforward=True, **BASE
        )
        center = result["scenarios"][2]["npvs"][2]
        self.assertAlmostEqual(center, result["base_npv"])
        plain = calculate_project_npv_sensitivity(discount_rate=0.1, **BASE)
        self.assertGreater(result["base_npv"], plain["base_npv"])


if __name__ == "__main__":
    unittest.main()
