import unittest

from core.risk_analysis import calculate_project_stress_scenarios, validate_stress_scenarios


class TestProjectStressScenarios(unittest.TestCase):
    def setUp(self):
        self.base = {
            "initial_investment": 1000,
            "annual_revenue": 1000,
            "annual_operating_costs": 500,
            "project_years": 3,
            "tax_rate": 0.0,
            "replacement_capex_by_year": [0, 100, 0],
        }

    def test_stress_cases_recalculate_npv_and_keep_probabilities_unassigned(self):
        result = calculate_project_stress_scenarios(
            self.base,
            [
                {"name": "Downside", "revenue_change": -0.2,
                 "operating_cost_change": 0.1, "replacement_capex_change": 0.5},
                {"name": "Upside", "revenue_change": 0.1,
                 "operating_cost_change": -0.05},
            ],
            0.1,
        )
        self.assertFalse(result["probabilities_assigned"])
        self.assertEqual(len(result["scenarios"]), 2)
        self.assertLess(result["scenarios"][0]["npv"], result["base_npv"])
        self.assertGreater(result["scenarios"][1]["npv"], result["base_npv"])

    def test_duplicate_or_invalid_scenario_names_are_rejected(self):
        for cases in (
            [{"name": "same"}, {"name": "same"}],
            [{"name": ""}],
            [{"name": "x" * 81}],
        ):
            with self.subTest(cases=cases):
                with self.assertRaises(ValueError):
                    calculate_project_stress_scenarios(self.base, cases, 0.1)

    def test_total_loss_scenario_is_supported(self):
        result = calculate_project_stress_scenarios(
            self.base, [{"name": "Revenue stops", "revenue_change": -1.0}], 0.1
        )
        self.assertEqual(result["scenarios"][0]["cash_flows"][1:], [-500.0, -600.0, -500.0])
        self.assertTrue(result["scenarios"][0]["negative_npv"])

    def test_shocks_below_total_loss_and_nonfinite_values_are_rejected(self):
        for field, value in (
            ("revenue_change", -1.01),
            ("operating_cost_change", float("nan")),
            ("replacement_capex_change", True),
        ):
            with self.subTest(field=field):
                with self.assertRaises(ValueError):
                    calculate_project_stress_scenarios(
                        self.base, [{"name": "bad", field: value}], 0.1
                    )

    def test_invalid_base_assumptions_and_discount_rate_are_rejected(self):
        with self.assertRaises(ValueError):
            calculate_project_stress_scenarios([], [{"name": "x"}], 0.1)
        with self.assertRaises(ValueError):
            calculate_project_stress_scenarios(self.base, [{"name": "x"}], -1)
        with self.assertRaises(ValueError):
            calculate_project_stress_scenarios(self.base, [{"name": "x"}], 10**10000)

    def test_unknown_scenario_fields_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "unsupported fields"):
            calculate_project_stress_scenarios(
                self.base, [{"name": "case", "revenue_change": -0.1, "probability": 0.9}], 0.1
            )

    def test_scenario_names_are_normalized_before_duplicate_check(self):
        with self.assertRaisesRegex(ValueError, "unique"):
            calculate_project_stress_scenarios(
                self.base, [{"name": "case"}, {"name": " case "}], 0.1
            )

    def test_scenario_names_are_unique_case_insensitively(self):
        with self.assertRaisesRegex(ValueError, "case-insensitive"):
            validate_stress_scenarios([{"name": "Downside"}, {"name": "downside"}])

    def test_scenario_names_collapse_repeated_whitespace(self):
        normalized = validate_stress_scenarios([{"name": "  Revenue   shock  "}])
        self.assertEqual(normalized[0]["name"], "Revenue shock")

    def test_non_string_scenario_field_names_raise_value_error(self):
        with self.assertRaisesRegex(ValueError, "field names must be strings"):
            validate_stress_scenarios([{"name": "case", 7: "unexpected"}])

    def test_scenario_names_reject_embedded_control_characters(self):
        with self.assertRaisesRegex(ValueError, "control characters"):
            validate_stress_scenarios([{"name": "case\nforged"}])


if __name__ == "__main__":
    unittest.main()
