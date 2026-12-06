import json
import unittest

from core.project_io import export_project, import_project, PROJECT_FIELDS


class TestProjectProfiles(unittest.TestCase):
    def test_round_trip_preserves_supported_values(self):
        source = {
            "currency": "EGP",
            "initial_investment": 125000.5,
            "project_years": 7,
            "adv_growth": -2.5,
            "report_project_name": "مصنع تجريبي",
        }
        restored = import_project(export_project(source))
        for key, value in source.items():
            self.assertEqual(restored[key], value)
        self.assertEqual(set(restored), set(PROJECT_FIELDS))

    def test_invalid_json_is_rejected(self):
        with self.assertRaises(ValueError):
            import_project(b"{not-json")

    def test_unknown_fields_are_rejected(self):
        data = json.loads(export_project({}))
        data["project"]["admin"] = True
        with self.assertRaises(ValueError):
            import_project(json.dumps(data).encode())

    def test_unsupported_schema_is_rejected(self):
        data = json.loads(export_project({}))
        data["schema_version"] = 999
        with self.assertRaises(ValueError):
            import_project(json.dumps(data).encode())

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

    def test_oversized_file_is_rejected(self):
        with self.assertRaises(ValueError):
            import_project(b" " * 256001)


if __name__ == "__main__":
    unittest.main()
