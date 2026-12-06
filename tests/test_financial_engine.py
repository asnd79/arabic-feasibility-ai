
import unittest

from core.financial_engine import (
    calculate_profit,
    calculate_cash_flows,
    calculate_npv,
    calculate_irr,
    calculate_roi,
    calculate_payback,
    calculate_break_even,
)


class TestFinancialEngine(unittest.TestCase):

    def test_profit(self):
        result = calculate_profit(12000, 8000)
        self.assertEqual(result["monthly_profit"], 4000)
        self.assertEqual(result["annual_profit"], 48000)

    def test_cash_flows(self):
        result = calculate_cash_flows(50000, 48000, 5)
        self.assertEqual(len(result), 6)
        self.assertEqual(result[0], -50000)

    def test_npv(self):
        result = calculate_npv([-1000, 600, 600], 0.10)
        self.assertAlmostEqual(result, 41.3223, places=3)

    def test_irr(self):
        result = calculate_irr([-1000, 600, 600])
        self.assertIsNotNone(result)
        self.assertAlmostEqual(result, 0.13066, places=4)

    def test_roi(self):
        result = calculate_roi(48000, 50000)
        self.assertEqual(result, 96)

    def test_payback(self):
        result = calculate_payback(50000, 4000)
        self.assertEqual(result, 12.5)

    def test_break_even(self):
        result = calculate_break_even(10000, 50, 30)
        self.assertEqual(result, 500)


if __name__ == "__main__":
    unittest.main()
