"""Golden/reference cases calculated from standard finance equations."""

import unittest

from core.financial_engine import (
    calculate_break_even,
    calculate_irr,
    calculate_npv,
    calculate_payback_from_cash_flows,
)


class TestFinancialReferenceCases(unittest.TestCase):
    def test_npv_reference_two_period_annuity(self):
        # -1000 + 600/1.10 + 600/(1.10**2) = 41.322314...
        self.assertAlmostEqual(
            calculate_npv([-1000, 600, 600], 0.10),
            41.3223140495868,
            places=8,
        )

    def test_irr_reference_two_period_annuity(self):
        # The rate solving -1000 + 600/(1+r) + 600/(1+r)^2 = 0.
        self.assertAlmostEqual(
            calculate_irr([-1000, 600, 600]),
            0.1306623862918075,
            places=8,
        )

    def test_payback_reference_fractional_year(self):
        self.assertAlmostEqual(
            calculate_payback_from_cash_flows([-1000, 600, 600]),
            1 + (400 / 600),
            places=10,
        )

    def test_break_even_reference(self):
        self.assertAlmostEqual(calculate_break_even(1000, 50, 30), 50.0)

    def test_irr_returns_none_for_two_distinct_roots(self):
        # -100 + 230/(1+r) - 132/(1+r)^2 has roots at 10% and 20%.
        self.assertIsNone(calculate_irr([-100, 230, -132]))


if __name__ == "__main__":
    unittest.main()
