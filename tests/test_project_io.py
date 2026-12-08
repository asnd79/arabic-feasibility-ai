import json
import unittest
from pathlib import Path

from core.project_io import export_project, import_project, PROJECT_FIELDS


class TestProjectProfiles(unittest.TestCase):
    def test_round_trip_preserves_supported_values(self):
        source = {
            "currency": "EGP",
            "initial_investment": 125000.5,
            "project_years": 7,
            "adv_growth": -2.5,
            "adv_cost_growth": 3.75,
            "mfg_capacity": 25000.0,
            "mfg_utilization": 82.5,
            "mcf_months": 24,
            "mcf_wc_method": 1,
            "mcf_schedule_mode": 1,
            "mcf_revenue_series": "100, 120, 140",
            "mcf_cost_series": "60, 70, 80",
            "mcf_receivables_days": 45.0,
            "report_project_name": "مصنع تجريبي",
            "adv_replacement_capex": "0,500,0,250,0,0,100",
            "adv_stress_scenarios_json": '[{"name":"Downside","revenue_change":-0.2}]',
        }
        restored = import_project(export_project(source))
        for key, value in source.items():
            self.assertEqual(restored[key], value)
        self.assertEqual(set(restored), set(PROJECT_FIELDS))

    def test_legacy_project_defaults_replacement_schedule_to_project_horizon(self):
        restored = import_project(export_project({"project_years": 7}))
        self.assertEqual(restored["adv_replacement_capex"], "0,0,0,0,0,0,0")

    def test_replacement_capex_schedule_is_validated_on_project_export(self):
        for schedule in ("0,100", "0,-1,0,0,0", "0,nan,0,0,0", "0,1e400,0,0,0"):
            with self.subTest(schedule=schedule):
                with self.assertRaises(ValueError):
                    export_project({"adv_replacement_capex": schedule})

    def test_invalid_stress_scenario_json_is_rejected(self):
        for payload in ("{bad json", "{}", '[{"name":"x","name":"y"}]'):
            with self.subTest(payload=payload):
                with self.assertRaises(ValueError):
                    export_project({"adv_stress_scenarios_json": payload})

    def test_evidence_and_quality_inputs_round_trip(self):
        evidence = [{
            "record_id": "INPUT-PRICE-1",
            "claim": "Client-provided expected selling price",
            "value": 125, "unit": "EGP/unit", "geography": "Cairo, Egypt",
            "evidence_type": "user_input", "confidence": 0.5,
        }]
        sections = {
            "market": {"responses": {"target_customers": "Local retail customers"}, "evidence_by_field": {}},
        }
        source = {
            "quality_evidence_json": json.dumps(evidence),
            "quality_sections_json": json.dumps(sections),
            "quality_market_sizing_json": "{}",
            "quality_tax_profile_json": '{"jurisdiction":"EG"}',
            "quality_financial_reviewed": True,
        }
        restored = import_project(export_project(source))
        self.assertEqual(json.loads(restored["quality_evidence_json"]), evidence)
        self.assertEqual(json.loads(restored["quality_sections_json"]), sections)
        self.assertTrue(restored["quality_financial_reviewed"])

    def test_project_json_rejects_nonstandard_numeric_constants(self):
        for field, payload in (
            ("adv_stress_scenarios_json", '[{"name":"bad","revenue_change":NaN}]'),
            ("quality_market_sizing_json", '{"inputs":{"tam":Infinity}}'),
        ):
            with self.subTest(field=field):
                with self.assertRaises(ValueError):
                    export_project({field: payload})

    def test_market_sizing_backup_is_validated_with_evidence_lineage(self):
        valid = {
            "method": "top_down", "currency": "EGP", "period": "FY2026",
            "inputs": {
                "total_market_value": 1000000,
                "target_segment_share": 0.5,
                "serviceable_geography_share": 0.5,
                "attainable_share": 0.1,
            },
            "input_types": {
                "total_market_value": "analyst_assumption",
                "target_segment_share": "analyst_assumption",
                "serviceable_geography_share": "analyst_assumption",
                "attainable_share": "analyst_assumption",
            },
            "evidence_by_metric": {},
        }
        restored = import_project(export_project({
            "quality_market_sizing_json": json.dumps(valid)
        }))
        self.assertEqual(json.loads(restored["quality_market_sizing_json"]), valid)
        invalid = dict(valid, method="unknown")
        with self.assertRaises(ValueError):
            export_project({"quality_market_sizing_json": json.dumps(invalid)})

    def test_quality_project_fields_reject_wrong_json_shapes_and_bool_types(self):
        for field, value in (("quality_evidence_json", "{}"), ("quality_sections_json", "[]"),
                             ("quality_market_sizing_json", "[]"), ("quality_tax_profile_json", "[]"),
                             ("quality_financial_reviewed", 1)):
            with self.subTest(field=field):
                with self.assertRaises(ValueError):
                    export_project({field: value})
    def test_crop_plan_json_rejects_nonstandard_numeric_constants(self):
        with self.assertRaises(ValueError):
            export_project({"mc_crop_plans_json": '[{"crop_name":"Crop","area":NaN}]'})

    def test_multi_crop_inputs_round_trip_and_validate(self):
        import json
        plans = [
            {
                "crop_name": "Wheat",
                "cultivated_area_hectares": 10,
                "yield_tonnes_per_hectare_per_cycle": 3,
                "crop_cycles_per_year": 1,
                "selling_price_per_tonne": 500,
                "variable_costs_per_hectare_per_cycle": {"other": 100},
            },
            {
                "crop_name": "Sesame",
                "cultivated_area_hectares": 5,
                "yield_tonnes_per_hectare_per_cycle": 1.2,
                "crop_cycles_per_year": 1,
                "selling_price_per_tonne": 1200,
                "variable_costs_per_hectare_per_cycle": {"other": 80},
            },
        ]
        source = {
            "mc_crop_count": 2,
            "mc_available_land": 20,
            "mc_shared_fixed": 2500,
            "mc_crop_plans_json": json.dumps(plans),
        }
        restored = import_project(export_project(source))
        self.assertEqual(json.loads(restored["mc_crop_plans_json"]), plans)
        self.assertEqual(restored["mc_crop_count"], 2)
        self.assertEqual(restored["mc_shared_fixed"], 2500)

    def test_restore_resets_stale_multi_crop_widget_state(self):
        from core.project_io import apply_multi_crop_session_state

        state = {
            "mc_crop_count": 4,
            **{
                f"{field}_{index}": "stale"
                for index in range(12)
                for field in ("mc_name", "mc_area", "mc_yield", "mc_cycles", "mc_price", "mc_variable")
            },
        }
        restored = import_project(export_project({}))
        apply_multi_crop_session_state(state, restored, is_ar=True)

        self.assertEqual(state["mc_crop_count"], 2)
        self.assertEqual(state["mc_name_0"], "قمح")
        self.assertEqual(state["mc_name_1"], "محصول 2")
        self.assertEqual(state["mc_area_0"], 10.0)
        self.assertEqual(state["mc_variable_11"], 650.0)

    def test_restore_applies_saved_crop_plans_and_clears_unused_slots(self):
        from core.project_io import apply_multi_crop_session_state

        plans = [{
            "crop_name": "Sesame",
            "cultivated_area_hectares": 7,
            "yield_tonnes_per_hectare_per_cycle": 1.5,
            "crop_cycles_per_year": 2,
            "selling_price_per_tonne": 1300,
            "variable_costs_per_hectare_per_cycle": {"seeds": 100, "labor": 50},
        }]
        restored = import_project(export_project({
            "mc_crop_count": 1,
            "mc_crop_plans_json": json.dumps(plans),
        }))
        state = {"mc_crop_count": 8, "mc_name_7": "Old project crop"}
        apply_multi_crop_session_state(state, restored)

        self.assertEqual(state["mc_crop_count"], 1)
        self.assertEqual(state["mc_name_0"], "Sesame")
        self.assertEqual(state["mc_area_0"], 7)
        self.assertEqual(state["mc_variable_0"], 150)
        self.assertEqual(state["mc_name_7"], "Crop 8")
        self.assertEqual(state["mc_area_7"], 10.0)

    def test_version_one_project_profiles_remain_importable(self):
        data = json.loads(export_project({}))
        data["schema_version"] = 1
        for key in ("mc_crop_count", "mc_available_land", "mc_shared_fixed", "mc_crop_plans_json"):
            data["project"].pop(key, None)
        restored = import_project(json.dumps(data).encode("utf-8"))
        self.assertEqual(restored["mc_crop_plans_json"], "[]")
        self.assertEqual(restored["mc_crop_count"], 2)

    def test_duplicate_keys_in_nested_crop_plan_json_are_rejected(self):
        duplicate_crop_field = (
            '[{"crop_name":"Wheat","crop_name":"Sesame",'
            '"cultivated_area_hectares":10,'
            '"yield_tonnes_per_hectare_per_cycle":3,'
            '"crop_cycles_per_year":1,"selling_price_per_tonne":500,'
            '"variable_costs_per_hectare_per_cycle":{"other":100}}]'
        )
        duplicate_cost_field = (
            '[{"crop_name":"Wheat","cultivated_area_hectares":10,'
            '"yield_tonnes_per_hectare_per_cycle":3,'
            '"crop_cycles_per_year":1,"selling_price_per_tonne":500,'
            '"variable_costs_per_hectare_per_cycle":{"seeds":50,"seeds":100}}]'
        )
        for payload in (duplicate_crop_field, duplicate_cost_field):
            with self.subTest(payload=payload):
                with self.assertRaises(ValueError):
                    export_project({
                        "mc_crop_count": 1,
                        "mc_crop_plans_json": payload,
                    })

    def test_invalid_multi_crop_project_payload_is_rejected(self):
        for value in ("{bad json", "{}", "[{}]"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    export_project({"mc_crop_plans_json": value})

    def test_multi_crop_project_rejects_area_over_available_land(self):
        import json
        plans = [{
            "crop_name": "Wheat",
            "cultivated_area_hectares": 12,
            "yield_tonnes_per_hectare_per_cycle": 3,
            "crop_cycles_per_year": 1,
            "selling_price_per_tonne": 500,
            "variable_costs_per_hectare_per_cycle": {"other": 100},
        }]
        with self.assertRaisesRegex(ValueError, "available land"):
            export_project({
                "mc_crop_count": 1,
                "mc_available_land": 10,
                "mc_crop_plans_json": json.dumps(plans),
            })

    def test_all_published_example_project_profiles_are_valid(self):
        examples_dir = Path(__file__).resolve().parents[1] / "examples"
        sample_paths = sorted(examples_dir.glob("*_sample.json"))
        self.assertGreaterEqual(len(sample_paths), 3)
        currencies = set()
        for sample_path in sample_paths:
            with self.subTest(profile=sample_path.name):
                restored = import_project(sample_path.read_bytes())
                self.assertTrue(restored["report_project_name"])
                currencies.add(restored["currency"])
        self.assertIn("EGP", currencies)
        self.assertIn("SAR", currencies)
        factory_profile = import_project(
            (examples_dir / "egypt_small_factory_sample.json").read_bytes()
        )
        self.assertEqual(factory_profile["mfg_capacity"], 100000)
        self.assertEqual(factory_profile["mfg_utilization"], 70)

    def test_import_rejects_nonstandard_root_numeric_constants(self):
        for constant in ("NaN", "Infinity", "-Infinity"):
            with self.subTest(constant=constant):
                raw = (
                    '{"format":"arabic-feasibility-ai-project",'
                    '"schema_version":1,"project":{"initial_investment":'
                    + constant + '}}'
                )
                with self.assertRaisesRegex(ValueError, "Invalid project JSON file"):
                    import_project(raw)

    def test_invalid_json_is_rejected(self):
        with self.assertRaises(ValueError):
            import_project(b"{not-json")

    def test_unknown_fields_are_rejected(self):
        data = json.loads(export_project({}))
        data["project"]["admin"] = True
        with self.assertRaises(ValueError):
            import_project(json.dumps(data).encode())

    def test_non_string_project_field_names_are_rejected(self):
        with self.assertRaises(ValueError):
            export_project({1: "unexpected", "currency": "USD"})

    def test_surrogate_unicode_in_project_text_is_rejected(self):
        raw = '{"format":"arabic-feasibility-ai-project","schema_version":1,"project":{"report_project_name":"\\ud800"}}'
        with self.assertRaises(ValueError):
            import_project(raw)

    def test_control_characters_in_project_text_are_rejected(self):
        data = json.loads(export_project({}))
        data["project"]["report_project_name"] = "Project\nName"
        with self.assertRaises(ValueError):
            import_project(json.dumps(data).encode("utf-8"))

    def test_unsupported_schema_is_rejected(self):
        data = json.loads(export_project({}))
        data["schema_version"] = 999
        with self.assertRaises(ValueError):
            import_project(json.dumps(data).encode())

    def test_boolean_schema_version_is_rejected(self):
        data = json.loads(export_project({}))
        data["schema_version"] = True
        with self.assertRaises(ValueError):
            import_project(json.dumps(data).encode())

    def test_duplicate_top_level_json_keys_are_rejected(self):
        raw = (
            '{"format":"arabic-feasibility-ai-project",'
            '"schema_version":1,"schema_version":1,"project":{}}'
        )
        with self.assertRaises(ValueError):
            import_project(raw)

    def test_duplicate_project_json_keys_are_rejected(self):
        raw = (
            '{"format":"arabic-feasibility-ai-project","schema_version":1,'
            '"project":{"currency":"USD","currency":"EGP"}}'
        )
        with self.assertRaises(ValueError):
            import_project(raw)

    def test_non_finite_and_out_of_range_numbers_are_rejected(self):
        for value in (float("nan"), float("inf"), -1):
            data = json.loads(export_project({}))
            data["project"]["initial_investment"] = value
            with self.assertRaises(ValueError):
                import_project(json.dumps(data).encode())

    def test_boolean_is_not_accepted_as_number(self):
        data = json.loads(export_project({}))
        data["project"]["project_years"] = True
        with self.assertRaises(ValueError):
            import_project(json.dumps(data).encode())

    def test_extremely_large_integer_is_rejected_cleanly(self):
        raw = (
            '{"format":"arabic-feasibility-ai-project","schema_version":1,'
            '"project":{"initial_investment":' + ("9" * 400) + "}}"
        )
        with self.assertRaises(ValueError):
            import_project(raw)

    def test_deeply_nested_json_is_rejected_cleanly(self):
        raw = (
            '{"format":"arabic-feasibility-ai-project","schema_version":1,'
            '"project":' + ("[" * 1500) + "0" + ("]" * 1500) + "}"
        )
        with self.assertRaises(ValueError):
            import_project(raw)

    def test_oversized_file_is_rejected(self):
        with self.assertRaises(ValueError):
            import_project(b" " * 256001)

    def test_stress_scenarios_reject_invalid_records(self):
        invalid_payloads = (
            '[{}]',
            '[{"name":"x","revenue_change":-1.01}]',
            '[{"name":"x","operating_cost_change":NaN}]',
            '[{"name":"x"},{"name":"x"}]',
            '[{"name":"x","unexpected":1}]',
            '[1]',
            '[' + ','.join('{"name":"case-%s"}' % i for i in range(13)) + ']',
        )
        for payload in invalid_payloads:
            with self.subTest(payload=payload):
                with self.assertRaises(ValueError):
                    export_project({"adv_stress_scenarios_json": payload})

    def test_empty_stress_scenario_list_remains_valid_for_project_profiles(self):
        restored = import_project(export_project({"adv_stress_scenarios_json": "[]"}))
        self.assertEqual(restored["adv_stress_scenarios_json"], "[]")


if __name__ == "__main__":
    unittest.main()
