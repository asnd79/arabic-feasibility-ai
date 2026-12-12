"""Seeded randomized invariant tests for the financial engine.

Each test checks a mathematical property that must hold for any valid input
(for example, IRR is a root of NPV and loans amortize to zero) instead of a
single hand-picked example. A fixed seed keeps failures reproducible.
"""
import random
import unittest

from core.advanced_model import build_project_cash_flows, calculate_loan_schedule
from core.financial_engine import (
    calculate_irr,
    calculate_npv,
    calculate_payback_from_cash_flows,
)
from core.financing_model import calculate_financing_metrics, derive_operating_cfads
from core.monthly_cash_flow import build_monthly_project_cash_flows
from core.sensitivity import calculate_project_npv_sensitivity


class TestModelInvariants(unittest.TestCase):
    def setUp(self):
        self.rng = random.Random(20261211)

    def _project_kwargs(self):
        r = self.rng
        return dict(
            initial_investment=r.uniform(0, 5e5),
            annual_revenue=r.uniform(0, 5e5),
            annual_operating_costs=r.uniform(0, 5e5),
            project_years=r.randint(1, 20),
            tax_rate=r.uniform(0, 0.5),
            annual_depreciation=r.uniform(0, 5e4),
            working_capital_pct_revenue=r.uniform(0, 0.3),
            annual_revenue_growth=r.uniform(-0.3, 0.3),
            salvage_value=r.uniform(0, 5e4),
            annual_operating_cost_growth=r.uniform(-0.3, 0.3),
            depreciation_years=r.choice([None, r.randint(1, 25)]),
        )

    def test_irr_is_a_root_of_npv_and_matches_direct_discounting(self):
        for _ in range(300):
            n = self.rng.randint(1, 30)
            flows = [-self.rng.uniform(1, 1e6)] + [
                self.rng.uniform(0, 3e5) for _ in range(n)
            ]
            scale = max(1.0, sum(abs(x) for x in flows))
            irr = calculate_irr(flows)
            if irr is not None:
                self.assertLessEqual(abs(calculate_npv(flows, irr)), 1e-6 * scale)
            rate = self.rng.uniform(0, 0.5)
            reference = sum(cf / (1 + rate) ** t for t, cf in enumerate(flows))
            self.assertAlmostEqual(
                calculate_npv(flows, rate), reference,
                delta=1e-7 * max(1.0, abs(reference)),
            )
            payback = calculate_payback_from_cash_flows(flows)
            if payback is not None:
                self.assertTrue(0 <= payback <= n)

    def test_loans_amortize_to_zero_with_consistent_components(self):
        for _ in range(300):
            principal = self.rng.uniform(0, 1e6)
            rate = self.rng.choice([0.0, self.rng.uniform(0, 0.4)])
            term = self.rng.randint(1, 40)
            rows = calculate_loan_schedule(principal, rate, term)
            tolerance = 1e-6 * max(1.0, principal)
            self.assertAlmostEqual(rows[-1]["closing_balance"], 0.0, delta=tolerance)
            self.assertAlmostEqual(
                sum(r["principal"] for r in rows), principal, delta=tolerance
            )
            for row in rows:
                self.assertGreaterEqual(row["principal"], -1e-9)
                self.assertGreaterEqual(row["interest"], -1e-9)
            for earlier, later in zip(rows, rows[1:]):
                self.assertAlmostEqual(
                    earlier["closing_balance"], later["opening_balance"], delta=tolerance
                )

    def test_tax_loss_carryforward_never_increases_tax(self):
        for _ in range(300):
            kwargs = self._project_kwargs()
            plain = build_project_cash_flows(**kwargs)
            carried = build_project_cash_flows(**kwargs, tax_loss_carryforward=True)
            plain_tax = sum(r["tax"] for r in plain["annual_rows"])
            carried_tax = sum(r["tax"] for r in carried["annual_rows"])
            self.assertLessEqual(carried_tax, plain_tax + 1e-6)
            for row in carried["annual_rows"]:
                self.assertGreaterEqual(row["tax_loss_balance"], -1e-9)
                self.assertGreaterEqual(row["tax_loss_used"], -1e-9)
            if kwargs["tax_rate"] > 0:
                positive_ebit = sum(max(r["ebit"], 0) for r in carried["annual_rows"])
                self.assertLessEqual(carried_tax / kwargs["tax_rate"], positive_ebit + 1e-6)

    def test_financing_equity_flow_starts_with_investment_less_loan(self):
        for _ in range(150):
            project = build_project_cash_flows(**self._project_kwargs())
            principal = self.rng.uniform(0, 1) * -project["cash_flows"][0]
            result = calculate_financing_metrics(
                project["cash_flows"], principal, self.rng.uniform(0, 0.2),
                self.rng.randint(1, 25), 0.1,
                derive_operating_cfads(project["annual_rows"]),
            )
            self.assertAlmostEqual(
                result["equity_cash_flows"][0],
                project["cash_flows"][0] + principal,
                delta=1e-6,
            )

    def test_monthly_model_totals_reconcile(self):
        for _ in range(150):
            months = self.rng.randint(1, 36)
            revenue = [self.rng.uniform(0, 1e4) for _ in range(months)]
            cost = [self.rng.uniform(0, 1e4) for _ in range(months)]
            investment = self.rng.uniform(0, 1e5)
            expected = sum(revenue) - sum(cost) - investment
            tolerance = 1e-6 * max(1.0, sum(revenue))
            for pct in (0.0, 0.2):
                flows = build_monthly_project_cash_flows(
                    investment, revenue, cost, working_capital_pct_revenue=pct
                )["cash_flows"]
                # Working capital is funded then fully released, so it nets to zero.
                self.assertAlmostEqual(sum(flows), expected, delta=tolerance)

    def test_npv_sensitivity_center_cell_equals_base_npv(self):
        for _ in range(60):
            result = calculate_project_npv_sensitivity(
                initial_investment=1e5,
                annual_revenue=self.rng.uniform(1e5, 5e5),
                annual_operating_costs=self.rng.uniform(0, 3e5),
                project_years=self.rng.randint(1, 15),
                tax_rate=0.2,
                discount_rate=0.1,
                annual_depreciation=1e4,
            )
            self.assertAlmostEqual(
                result["scenarios"][2]["npvs"][2], result["base_npv"], delta=1e-6
            )


if __name__ == "__main__":
    unittest.main()
