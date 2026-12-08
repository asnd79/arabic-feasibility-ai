import unittest

from core.json_utils import loads_strict_json


class TestStrictJson(unittest.TestCase):
    def test_parses_nested_json(self):
        self.assertEqual(
            loads_strict_json('{"a": 1, "nested": {"b": [true, null]}}'),
            {"a": 1, "nested": {"b": [True, None]}},
        )

    def test_rejects_duplicate_keys_at_any_depth(self):
        for raw in ('{"a":1,"a":2}', '{"outer":{"a":1,"a":2}}'):
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):
                    loads_strict_json(raw)

    def test_rejects_nonstandard_numeric_constants(self):
        for raw in ('{"x": NaN}', '{"x": Infinity}', '{"x": -Infinity}'):
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):
                    loads_strict_json(raw)

    def test_rejects_non_text_and_malformed_input(self):
        for raw in (None, 5, '{"x":'):
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):
                    loads_strict_json(raw, "quality JSON")


if __name__ == "__main__":
    unittest.main()
