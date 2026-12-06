import unittest

from core.scenarios import calculate_scenario, compare_scenarios
from core.sensitivity import calculate_sensitivity


class TestScenarioAndSensitivity(unittest.TestCase):
    def test_standard_scenarios_return_expected_structure(self):
        result = compare_scenarios(100000, 20000, 15000)
        self.assertEqual(set(result), {"optimistic", "base", "pessimistic"})
        self.assertEqual(result["base"]["monthly_profit"], 5000)
        self.assertEqual(result["base"]["annual_profit"], 60000)

    def test_scenario_rejects_invalid_numeric_inputs(self):
        invalid_cases = [
            (True, 100, 50, 0, 0),
            (1000, float("nan"), 50, 0, 0),
            (1000, 100, float("inf"), 0, 0),
            (1000, 100, 50, "0.2", 0),
            (1000, 100, 50, 0, float("nan")),
            (-1, 100, 50, 0, 0),
        ]
        for args in invalid_cases:
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    calculate_scenario(*args)

    def test_scenario_rejects_changes_below_negative_one_hundred_percent(self):
        with self.assertRaises(ValueError):
            calculate_scenario(1000, 100, 50, revenue_change=-1.1, cost_change=0)
        with self.assertRaises(ValueError):
            calculate_scenario(1000, 100, 50, revenue_change=0, cost_change=-1.1)

    def test_scenario_accepts_exact_one_hundred_percent_reduction(self):
        result = calculate_scenario(1000, 100, 50, revenue_change=-1, cost_change=-1)
        self.assertEqual(result["monthly_revenue"], 0)
        self.assertEqual(result["monthly_costs"], 0)
        self.assertEqual(result["monthly_profit"], 0)

    def test_sensitivity_returns_five_by_five_matrix(self):
        result = calculate_sensitivity(1000, 100, 60)
        self.assertEqual(len(result["scenarios"]), 5)
        self.assertTrue(all(len(row["results"]) == 5 for row in result["scenarios"]))
        self.assertEqual(result["scenarios"][2]["results"][2]["monthly_profit"], 40)
        self.assertEqual(result["scenarios"][2]["results"][2]["annual_profit"], 480)

    def test_sensitivity_rejects_invalid_base_assumptions(self):
        invalid_cases = [
            (True, 100, 60),
            (-1, 100, 60),
            (1000, float("nan"), 60),
            (1000, 100, float("inf")),
            (1000, -1, 60),
            (1000, 100, "60"),
        ]
        for args in invalid_cases:
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    calculate_sensitivity(*args)


if __name__ == "__main__":
    unittest.main()
