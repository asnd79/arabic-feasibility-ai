import math
import unittest

from core.risk_analysis import analyze_probability_weighted_scenarios


class TestProbabilityWeightedRiskAnalysis(unittest.TestCase):
    def setUp(self):
        self.scenarios = [
            {"name": "downside", "probability": 0.25, "cash_flows": [-1000, 300, 300]},
            {"name": "base", "probability": 0.50, "cash_flows": [-1000, 700, 700]},
            {"name": "upside", "probability": 0.25, "cash_flows": [-1000, 1000, 1000]},
        ]

    def test_calculates_probability_weighted_metrics(self):
        result = analyze_probability_weighted_scenarios(self.scenarios, 0.10)
        npvs = [item["npv"] for item in result["scenarios"]]
        expected = sum(
            item["probability"] * item["npv"] for item in result["scenarios"]
        )
        self.assertAlmostEqual(result["expected_npv"], expected)
        self.assertAlmostEqual(result["probability_total"], 1.0)
        self.assertEqual(result["probability_of_negative_npv"], 0.25)
        self.assertEqual(result["best_case_npv"], max(npvs))
        self.assertEqual(result["worst_case_npv"], min(npvs))
        self.assertGreater(result["npv_standard_deviation"], 0)
        self.assertIn("not forecasts", result["interpretation_note"])

    def test_zero_probability_scenario_does_not_change_expected_npv(self):
        baseline = analyze_probability_weighted_scenarios(self.scenarios, 0.10)
        expanded = self.scenarios + [
            {"name": "excluded", "probability": 0.0, "cash_flows": [-1000, -5000, -5000]}
        ]
        result = analyze_probability_weighted_scenarios(expanded, 0.10)
        self.assertAlmostEqual(result["expected_npv"], baseline["expected_npv"])
        self.assertEqual(result["probability_of_negative_npv"], baseline["probability_of_negative_npv"])

    def test_large_finite_npvs_do_not_overflow_dispersion_calculation(self):
        scenarios = [
            {"name": "positive", "probability": 0.5, "cash_flows": [-1e307, 1e308]},
            {"name": "negative", "probability": 0.5, "cash_flows": [-1e308, 0]},
        ]
        result = analyze_probability_weighted_scenarios(scenarios, 0.0)
        self.assertTrue(math.isclose(result["expected_npv"], -5e306, rel_tol=1e-12))
        self.assertTrue(math.isclose(result["npv_standard_deviation"], 9.5e307, rel_tol=1e-12))

    def test_extreme_opposite_sign_npvs_keep_finite_weighted_dispersion(self):
        scenarios = [
            {"name": "positive", "probability": 0.1, "cash_flows": [-1e307, 1e308]},
            {"name": "negative", "probability": 0.9, "cash_flows": [-1e308, 0]},
        ]
        result = analyze_probability_weighted_scenarios(scenarios, 0.0)
        self.assertTrue(math.isfinite(result["npv_standard_deviation"]))
        self.assertTrue(math.isclose(result["expected_npv"], -8.1e307, rel_tol=1e-12))
        self.assertTrue(math.isclose(result["npv_standard_deviation"], 5.7e307, rel_tol=1e-12))

    def test_rejects_probabilities_that_do_not_sum_to_one(self):
        invalid = [
            {"name": "a", "probability": 0.4, "cash_flows": [-100, 80]},
            {"name": "b", "probability": 0.4, "cash_flows": [-100, 150]},
        ]
        with self.assertRaises(ValueError):
            analyze_probability_weighted_scenarios(invalid, 0.1)

    def test_rejects_invalid_probabilities_and_discount_rates(self):
        for probability in (-0.1, 1.1, True, float("nan")):
            cases = [
                {"name": "a", "probability": probability, "cash_flows": [-100, 80]},
                {"name": "b", "probability": 1.0, "cash_flows": [-100, 150]},
            ]
            with self.subTest(probability=probability), self.assertRaises(ValueError):
                analyze_probability_weighted_scenarios(cases, 0.1)
        with self.assertRaises(ValueError):
            analyze_probability_weighted_scenarios(self.scenarios, -1)

    def test_rejects_duplicate_names_and_inconsistent_horizons(self):
        duplicate = [
            {"name": "same", "probability": 0.5, "cash_flows": [-100, 80]},
            {"name": "same", "probability": 0.5, "cash_flows": [-100, 150]},
        ]
        inconsistent = [
            {"name": "a", "probability": 0.5, "cash_flows": [-100, 80]},
            {"name": "b", "probability": 0.5, "cash_flows": [-100, 150, 20]},
        ]
        for cases in (duplicate, inconsistent):
            with self.subTest(cases=cases), self.assertRaises(ValueError):
                analyze_probability_weighted_scenarios(cases, 0.1)

    def test_rejects_malformed_and_non_finite_cash_flows(self):
        cases = [
            [{"name": "a", "probability": 0.5, "cash_flows": [-100, float("inf")]},
             {"name": "b", "probability": 0.5, "cash_flows": [-100, 150]}],
            [{"name": "a", "probability": 0.5, "cash_flows": [-100]},
             {"name": "b", "probability": 0.5, "cash_flows": [-100, 150]}],
            [{"name": "a", "probability": 0.5, "cash_flows": [-100, 80], "extra": 1},
             {"name": "b", "probability": 0.5, "cash_flows": [-100, 150]}],
        ]
        for scenarios in cases:
            with self.subTest(scenarios=scenarios), self.assertRaises(ValueError):
                analyze_probability_weighted_scenarios(scenarios, 0.1)


    def test_tolerance_normalizes_probabilities_without_losing_entered_values(self):
        scenarios = [
            {"name": "base", "probability": 0.5, "cash_flows": [-100, 200]},
            {"name": "upside", "probability": 0.5000000005, "cash_flows": [-100, 200]},
        ]
        result = analyze_probability_weighted_scenarios(scenarios, 0.0)

        self.assertAlmostEqual(result["probability_total"], 1.0000000005)
        self.assertAlmostEqual(sum(item["probability"] for item in result["scenarios"]), 1.0)
        self.assertEqual(
            [item["entered_probability"] for item in result["scenarios"]],
            [0.5, 0.5000000005],
        )
        self.assertAlmostEqual(result["expected_npv"], 100.0)

    def test_scenarios_require_a_negative_initial_investment(self):
        invalid_flows = ([0, 100], [100, 200])
        for flows in invalid_flows:
            scenarios = [
                {"name": "invalid", "probability": 0.5, "cash_flows": list(flows)},
                {"name": "valid", "probability": 0.5, "cash_flows": [-100, 200]},
            ]
            with self.subTest(initial_cash_flow=flows[0]), self.assertRaisesRegex(
                ValueError, "negative initial investment"
            ):
                analyze_probability_weighted_scenarios(scenarios, 0.0)

    def test_scenario_horizon_is_bounded_to_one_hundred_operating_years(self):
        too_long = [-100] + [1] * 101
        scenarios = [
            {"name": "long", "probability": 0.5, "cash_flows": too_long},
            {"name": "base", "probability": 0.5, "cash_flows": too_long},
        ]
        with self.assertRaisesRegex(ValueError, "1 to 100 future periods"):
            analyze_probability_weighted_scenarios(scenarios, 0.0)

    def test_rejects_invalid_scenario_collections_and_tolerance(self):
        for scenarios in ([], [self.scenarios[0]], "not a list", [*self.scenarios] * 17):
            with self.subTest(scenarios_type=type(scenarios).__name__), self.assertRaises(ValueError):
                analyze_probability_weighted_scenarios(scenarios, 0.1)
        with self.assertRaises(ValueError):
            analyze_probability_weighted_scenarios(self.scenarios, 0.1, tolerance=-1)


if __name__ == "__main__":
    unittest.main()
