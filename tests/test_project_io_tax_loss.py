import json
import unittest

from core.project_io import PROJECT_FIELDS, export_project, import_project


def _document(project):
    return json.dumps({
        "format": "arabic-feasibility-ai-project",
        "schema_version": 2,
        "project": project,
    }).encode("utf-8")


class TestTaxLossProjectField(unittest.TestCase):
    def test_older_files_without_the_field_default_to_off(self):
        self.assertEqual(import_project(_document({}))["adv_tax_loss_cf"], 0)

    def test_enabled_value_round_trips_through_export_and_import(self):
        values = import_project(_document({"adv_tax_loss_cf": 1}))
        self.assertEqual(values["adv_tax_loss_cf"], 1)
        again = import_project(export_project(values))
        self.assertEqual(again["adv_tax_loss_cf"], 1)

    def test_invalid_values_are_rejected(self):
        for bad in (2, -1, True, 0.5, "1", None):
            with self.subTest(value=bad):
                with self.assertRaises(ValueError):
                    import_project(_document({"adv_tax_loss_cf": bad}))

    def test_field_is_declared_as_a_bounded_integer_switch(self):
        self.assertEqual(PROJECT_FIELDS["adv_tax_loss_cf"], ("int", 0, 0, 1))

    def test_older_files_default_maintenance_assumptions(self):
        restored = import_project(_document({}))
        self.assertEqual(restored["adv_maintenance_capex"], 0.0)
        self.assertEqual(restored["adv_maintenance_schedule"], "")

    def test_maintenance_assumptions_round_trip(self):
        values = import_project(_document({
            "adv_maintenance_capex": 1250.0,
            "adv_maintenance_schedule": "0,500,1250",
            "adv_tax_loss_cf": 1,
        }))
        again = import_project(export_project(values))
        self.assertEqual(again["adv_maintenance_capex"], 1250.0)
        self.assertEqual(again["adv_maintenance_schedule"], "0,500,1250")
        self.assertEqual(again["adv_tax_loss_cf"], 1)

    def test_maintenance_fields_have_bounded_types(self):
        self.assertEqual(PROJECT_FIELDS["adv_maintenance_capex"], ("float", 0.0, 0, 1e15))
        self.assertEqual(PROJECT_FIELDS["adv_maintenance_schedule"], ("str", "", 0, 6000))



if __name__ == "__main__":
    unittest.main()
