import unittest

from core.multi_crop_agriculture import calculate_multi_crop_economics


class TestMultiCropAgriculture(unittest.TestCase):
    def setUp(self):
        self.crops = [
            {
                "crop_name": "Wheat",
                "cultivated_area_hectares": 10,
                "yield_tonnes_per_hectare_per_cycle": 3,
                "crop_cycles_per_year": 1,
                "selling_price_per_tonne": 500,
                "variable_costs_per_hectare_per_cycle": {"seeds": 40, "fertilizer": 60},
            },
            {
                "crop_name": "Sesame",
                "cultivated_area_hectares": 5,
                "yield_tonnes_per_hectare_per_cycle": 1.2,
                "crop_cycles_per_year": 1,
                "selling_price_per_tonne": 1200,
                "variable_costs_per_hectare_per_cycle": {"seeds": 30, "labor": 50},
            },
        ]

    def test_consolidated_multi_crop_reference_case(self):
        result = calculate_multi_crop_economics(
            self.crops, annual_shared_fixed_costs=2000, available_land_hectares=20
        )
        self.assertEqual(result["crop_count"], 2)
        self.assertEqual(result["cultivated_area_hectares"], 15)
        self.assertEqual(result["remaining_land_hectares"], 5)
        self.assertEqual(result["land_utilization_rate"], 0.75)
        self.assertEqual(result["annual_production_tonnes"], 36)
        self.assertEqual(result["annual_revenue"], 33000)
        self.assertEqual(result["annual_variable_costs"], 1600)
        self.assertEqual(result["total_operating_costs"], 3600)
        self.assertEqual(result["annual_operating_profit"], 29400)
        self.assertAlmostEqual(result["contribution_margin_ratio"], 31400 / 33000)
        self.assertAlmostEqual(result["break_even_revenue"], 2000 / (31400 / 33000))

    def test_crop_cycles_change_output_and_variable_cost_not_physical_area(self):
        crops = [dict(self.crops[0], crop_cycles_per_year=2)]
        result = calculate_multi_crop_economics(crops, available_land_hectares=10)
        self.assertEqual(result["cultivated_area_hectares"], 10)
        self.assertEqual(result["annual_production_tonnes"], 60)
        self.assertEqual(result["annual_variable_costs"], 2000)

    def test_shared_fixed_costs_are_counted_once(self):
        result = calculate_multi_crop_economics(self.crops, annual_shared_fixed_costs=2000)
        self.assertEqual(result["annual_shared_fixed_costs"], 2000)
        self.assertEqual(sum(row["annual_variable_costs"] for row in result["crop_rows"]), 1600)
        self.assertEqual(result["total_operating_costs"], 3600)

    def test_zero_contribution_has_no_break_even_revenue(self):
        crop = dict(self.crops[0], selling_price_per_tonne=0)
        result = calculate_multi_crop_economics([crop], annual_shared_fixed_costs=100)
        self.assertIsNone(result["break_even_revenue"])

    def test_rejects_land_overallocation(self):
        with self.assertRaises(ValueError):
            calculate_multi_crop_economics(self.crops, available_land_hectares=14.9)

    def test_rejects_duplicate_crop_names_case_insensitively(self):
        duplicate = dict(self.crops[0], crop_name=" wheat ")
        with self.assertRaises(ValueError):
            calculate_multi_crop_economics([self.crops[0], duplicate])

    def test_rejects_missing_and_unknown_fields(self):
        with self.assertRaises(ValueError):
            calculate_multi_crop_economics([{"crop_name": "Wheat"}])
        invalid = dict(self.crops[0], surprise=1)
        with self.assertRaises(ValueError):
            calculate_multi_crop_economics([invalid])

    def test_rejects_invalid_plan_and_totals(self):
        cases = [
            ([], 0, None),
            ([dict(self.crops[0], crop_name=" ")], 0, None),
            (self.crops, -1, None),
            (self.crops, 0, 0),
            ([dict(self.crops[0], cultivated_area_hectares=float("nan"))], 0, None),
            ([dict(self.crops[0], cultivated_area_hectares=1e308, yield_tonnes_per_hectare_per_cycle=1e308)], 0, None),
        ]
        for crops, fixed, land in cases:
            with self.subTest(crops=crops, fixed=fixed, land=land):
                with self.assertRaises(ValueError):
                    calculate_multi_crop_economics(crops, fixed, land)


if __name__ == "__main__":
    unittest.main()
