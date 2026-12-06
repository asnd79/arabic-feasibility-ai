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
        }
        restored = import_project(export_project(source))
        for key, value in source.items():
            self.assertEqual(restored[key], value)
        self.assertEqual(set(restored), set(PROJECT_FIELDS))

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
