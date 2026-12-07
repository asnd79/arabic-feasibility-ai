import unittest

from core.agriculture_model import calculate_agriculture_economics


class TestAgricultureModel(unittest.TestCase):
    def setUp(self):
        self.inputs = {
            "cultivated_area_hectares": 10,
            "yield_tonnes_per_hectare_per_cycle": 4,
            "crop_cycles_per_year": 1,
            "selling_price_per_tonne": 1000,
            "variable_costs_per_hectare_per_cycle": {
                "seeds": 100,
                "fertilizer": 200,
                "crop_protection": 50,
                "irrigation_energy": 80,
                "labor": 120,
                "harvest_postharvest": 70,
            },
            "annual_fixed_costs": 5000,
        }

    def test_reference_case(self):
        result = calculate_agriculture_economics(**self.inputs)
        self.assertEqual(result["annual_production_tonnes"], 40)
        self.assertEqual(result["annual_revenue"], 40000)
        self.assertEqual(result["annual_variable_costs"], 6200)
        self.assertEqual(result["total_operating_costs"], 11200)
        self.assertEqual(result["annual_operating_profit"], 28800)
        self.assertAlmostEqual(
            result["break_even_production_tonnes"], 5000 / 845, places=10
        )
        self.assertAlmostEqual(
            result["break_even_yield_tonnes_per_hectare_per_cycle"],
            (5000 / 845) / 10,
            places=10,
        )
        self.assertEqual(result["break_even_selling_price_per_tonne"], 280)

    def test_break_even_uses_contribution_margin_after_variable_costs(self):
        result = calculate_agriculture_economics(**self.inputs)
        variable_cost_per_tonne = 6200 / 40
        contribution_per_tonne = 1000 - variable_cost_per_tonne
        self.assertAlmostEqual(
            result["break_even_production_tonnes"],
            5000 / contribution_per_tonne,
            places=10,
        )

    def test_break_even_is_undefined_when_contribution_is_non_positive(self):
        inputs = dict(self.inputs, selling_price_per_tonne=100)
        result = calculate_agriculture_economics(**inputs)
        self.assertIsNone(result["break_even_production_tonnes"])
        self.assertIsNone(result["break_even_yield_tonnes_per_hectare_per_cycle"])

    def test_break_even_is_undefined_when_yield_is_zero(self):
        inputs = dict(self.inputs, yield_tonnes_per_hectare_per_cycle=0)
        result = calculate_agriculture_economics(**inputs)
        self.assertIsNone(result["break_even_production_tonnes"])
        self.assertIsNone(result["break_even_yield_tonnes_per_hectare_per_cycle"])

    def test_multiple_crop_cycles_scale_output_and_costs(self):
        inputs = dict(self.inputs, crop_cycles_per_year=2)
        result = calculate_agriculture_economics(**inputs)
        self.assertEqual(result["annual_production_tonnes"], 80)
        self.assertEqual(result["annual_revenue"], 80000)
        self.assertEqual(result["annual_variable_costs"], 12400)
        self.assertEqual(result["annual_operating_profit"], 62600)

    def test_missing_cost_components_default_to_zero(self):
        inputs = dict(self.inputs, variable_costs_per_hectare_per_cycle={"seeds": 10})
        result = calculate_agriculture_economics(**inputs)
        self.assertEqual(result["variable_cost_per_hectare_per_cycle"], 10)

    def test_zero_price_and_zero_yield_have_undefined_break_even(self):
        inputs = dict(self.inputs, selling_price_per_tonne=0,
                      yield_tonnes_per_hectare_per_cycle=0)
        result = calculate_agriculture_economics(**inputs)
        self.assertIsNone(result["break_even_production_tonnes"])
        self.assertIsNone(result["break_even_selling_price_per_tonne"])

    def test_rejects_non_numeric_and_unrepresentable_numbers(self):
        for area in (True, "10", 10 ** 400):
            with self.subTest(area=type(area).__name__):
                inputs = dict(self.inputs, cultivated_area_hectares=area)
                with self.assertRaises(ValueError):
                    calculate_agriculture_economics(**inputs)

    def test_rejects_non_dictionary_costs(self):
        inputs = dict(self.inputs, variable_costs_per_hectare_per_cycle=[])
        with self.assertRaises(ValueError):
            calculate_agriculture_economics(**inputs)

    def test_rejects_variable_cost_sum_overflow(self):
        inputs = dict(
            self.inputs,
            variable_costs_per_hectare_per_cycle={"seeds": 1e308, "fertilizer": 1e308},
        )
        with self.assertRaises(ValueError):
            calculate_agriculture_economics(**inputs)

    def test_rejects_derived_production_overflow(self):
        inputs = dict(
            self.inputs,
            cultivated_area_hectares=1e308,
            yield_tonnes_per_hectare_per_cycle=1e308,
        )
        with self.assertRaises(ValueError):
            calculate_agriculture_economics(**inputs)

    def test_rejects_break_even_overflow(self):
        inputs = dict(
            self.inputs,
            cultivated_area_hectares=1,
            yield_tonnes_per_hectare_per_cycle=1,
            selling_price_per_tonne=1e-308,
            variable_costs_per_hectare_per_cycle={},
            annual_fixed_costs=1e308,
        )
        with self.assertRaises(ValueError):
            calculate_agriculture_economics(**inputs)

    def test_rejects_unknown_cost_component(self):
        inputs = dict(self.inputs, variable_costs_per_hectare_per_cycle={"fertiliser": 5})
        with self.assertRaises(ValueError):
            calculate_agriculture_economics(**inputs)

    def test_rejects_invalid_area_cycles_and_negative_cost(self):
        cases = [
            dict(self.inputs, cultivated_area_hectares=0),
            dict(self.inputs, crop_cycles_per_year=0),
            dict(self.inputs, crop_cycles_per_year=True),
            dict(self.inputs, annual_fixed_costs=-1),
            dict(self.inputs, variable_costs_per_hectare_per_cycle={"seeds": -1}),
            dict(self.inputs, selling_price_per_tonne=float("nan")),
        ]
        for inputs in cases:
            with self.subTest(inputs=inputs):
                with self.assertRaises(ValueError):
                    calculate_agriculture_economics(**inputs)


if __name__ == "__main__":
    unittest.main()
