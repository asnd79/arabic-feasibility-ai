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


if __name__ == "__main__":
    unittest.main()
