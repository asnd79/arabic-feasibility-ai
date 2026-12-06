import unittest

from core.manufacturing_model import calculate_manufacturing_economics


class TestManufacturingEconomics(unittest.TestCase):
    def test_reference_case_and_capacity_break_even(self):
        result = calculate_manufacturing_economics(
            installed_annual_capacity_units=10000,
            utilization_rate=0.75,
            selling_price_per_unit=100,
            variable_cost_per_unit=60,
            annual_fixed_costs=200000,
        )
        self.assertEqual(result["annual_production_units"], 7500)
        self.assertEqual(result["unused_capacity_units"], 2500)
        self.assertEqual(result["annual_revenue"], 750000)
        self.assertEqual(result["annual_variable_costs"], 450000)
        self.assertEqual(result["total_operating_costs"], 650000)
        self.assertEqual(result["annual_operating_profit"], 100000)
        self.assertEqual(result["break_even_units"], 5000)
        self.assertEqual(result["break_even_utilization_rate"], 0.5)
        self.assertAlmostEqual(result["margin_of_safety_pct"], 33.3333333333, places=8)
        self.assertTrue(result["break_even_within_installed_capacity"])

    def test_break_even_above_installed_capacity_is_flagged(self):
        result = calculate_manufacturing_economics(10000, 0.5, 100, 60, 500000)
        self.assertEqual(result["break_even_units"], 12500)
        self.assertEqual(result["break_even_utilization_rate"], 1.25)
        self.assertFalse(result["break_even_within_installed_capacity"])

    def test_break_even_is_undefined_without_positive_unit_contribution(self):
        for price, variable_cost in ((60, 60), (50, 60)):
            result = calculate_manufacturing_economics(1000, 0.8, price, variable_cost, 10000)
            self.assertIsNone(result["break_even_units"])
            self.assertIsNone(result["break_even_utilization_rate"])
            self.assertIsNone(result["margin_of_safety_pct"])

    def test_zero_utilization_has_no_margin_of_safety(self):
        result = calculate_manufacturing_economics(1000, 0, 100, 50, 10000)
        self.assertEqual(result["annual_production_units"], 0)
        self.assertIsNone(result["margin_of_safety_pct"])

    def test_rejects_invalid_capacity_utilization_and_cost_inputs(self):
        invalid_cases = [
            (0, 0.5, 100, 50, 1000),
            (True, 0.5, 100, 50, 1000),
            (1000, 1.01, 100, 50, 1000),
            (1000, -0.1, 100, 50, 1000),
            (1000, 0.5, float("nan"), 50, 1000),
            (1000, 0.5, 100, float("inf"), 1000),
            (1000, 0.5, 100, 50, -1),
        ]
        for args in invalid_cases:
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    calculate_manufacturing_economics(*args)

    def test_rejects_derived_numeric_overflow(self):
        with self.assertRaises(ValueError):
            calculate_manufacturing_economics(1e308, 1.0, 10, 1, 0)


if __name__ == "__main__":
    unittest.main()
