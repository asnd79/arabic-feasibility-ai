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
            "adv_maintenance_capex": 8750.0,
            "mfg_capacity": 25000.0,
            "mfg_utilization": 82.5,
            "mcf_months": 24,
            "mcf_wc_method": 1,
            "mcf_schedule_mode": 1,
            "mcf_revenue_series": "100, 120, 140",
            "mcf_cost_series": "60, 70, 80",
            "mcf_receivables_days": 45.0,
            "report_project_name": "مصنع تجريبي",
        }
        restored = import_project(export_project(source))
        for key, value in source.items():
            self.assertEqual(restored[key], value)
        self.assertEqual(set(restored), set(PROJECT_FIELDS))

    def test_year_specific_maintenance_capex_schedule_round_trip(self):
        restored = import_project(export_project({
            "adv_maintenance_capex": 500.0,
            "adv_maintenance_schedule": "0, 2500, 7000",
        }))
        self.assertEqual(restored["adv_maintenance_schedule"], "0, 2500, 7000")
        # Older saved profiles receive the empty optional schedule default.
        payload = json.loads(export_project({}))
        payload["project"].pop("adv_maintenance_schedule")
        self.assertEqual(
            import_project(json.dumps(payload).encode("utf-8"))["adv_maintenance_schedule"],
            "",
        )

    def test_maintenance_capex_round_trip_and_validation(self):
        restored = import_project(export_project({"adv_maintenance_capex": 8750.0}))
        self.assertEqual(restored["adv_maintenance_capex"], 8750.0)
        # Existing v2 profiles omit the newly optional field and retain its zero default.
        payload = json.loads(export_project({}))
        payload["project"].pop("adv_maintenance_capex")
        legacy_v2 = import_project(json.dumps(payload).encode("utf-8"))
        self.assertEqual(legacy_v2["adv_maintenance_capex"], 0.0)
        for invalid in (-1, float("inf"), True, "100"):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    export_project({"adv_maintenance_capex": invalid})

    def test_study_sections_and_evidence_round_trip(self):
        evidence = {
                "record_id": "SRC-1",
                "claim": "Published market indicator",
                "value": 12.5,
                "unit": "percent",
                "geography": "Egypt",
                "evidence_type": "verified_observation",
                "confidence": 0.9,
                "source_url": "https://example.gov.eg/data",
                "publisher": "Official Statistics Agency",
                "publication_date": "2026-05-01",
                "retrieved_at": "2026-05-02T10:00:00Z",
                "update_frequency": "Annual",
                "license_status": "terms_review_required"
        }
        sections = {
                "market": {
                        "responses": {
                                "target_customers": "SME segment",
                                "demand_size": "Bottom-up market estimate",
                                "competitors": "Three local competitors",
                                "pricing": "Surveyed price range",
                                "channels": "Direct and distributors",
                                "market_trends": "Seasonal demand"
                        },
                        "evidence_by_field": {
                                "target_customers": [
                                        "SRC-1"
                                ]
                        }
                },
                "technical": {
                        "responses": {},
                        "evidence_by_field": {}
                },
                "operational": {
                        "responses": {},
                        "evidence_by_field": {}
                },
                "legal": {
                        "responses": {},
                        "evidence_by_field": {}
                }
        }
        source = {
            "study_country_code": "EG",
            "decision_evidence_json": json.dumps([evidence], ensure_ascii=False),
            "study_sections_json": json.dumps(sections, ensure_ascii=False),
        }
        restored = import_project(export_project(source))
        self.assertEqual(restored["study_country_code"], "EG")
        self.assertEqual(json.loads(restored["decision_evidence_json"])[0]["record_id"], "SRC-1")
        self.assertEqual(json.loads(restored["study_sections_json"])["market"]["responses"]["target_customers"], "SME segment")

    def test_invalid_saved_study_evidence_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "decision_evidence_json"):
            export_project({"decision_evidence_json": "{invalid"})

    def test_project_profile_rejects_unsupported_country_code(self):
        sections = {
            "market": {
                "responses": {"target_customers": "Test"},
                "evidence_by_field": {"target_customers": ["MISSING"]},
            }
        }
        with self.assertRaisesRegex(ValueError, "study_country_code"):
            export_project({"study_country_code": "US", "study_sections_json": json.dumps(sections)})

    def test_missing_evidence_links_are_preserved_as_review_warnings(self):
        sections = {
            "market": {
                "responses": {"target_customers": "Test market segment"},
                "evidence_by_field": {"target_customers": ["MISSING"]},
            }
        }
        restored = import_project(export_project({
            "study_sections_json": json.dumps(sections),
        }))
        self.assertEqual(
            json.loads(restored["study_sections_json"])["market"]["evidence_by_field"]["target_customers"],
            ["MISSING"],
        )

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


if __name__ == "__main__":
    unittest.main()
