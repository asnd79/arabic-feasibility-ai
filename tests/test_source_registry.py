import json
import unittest
from pathlib import Path


class TestOfficialSourceRegistry(unittest.TestCase):
    def test_source_ids_are_unique_and_each_record_discloses_license_review(self):
        path = Path(__file__).resolve().parents[1] / "data" / "source_registry.json"
        registry = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(str(registry["schema_version"]), "1.0")
        sources = registry["sources"]
        ids = [item["source_id"] for item in sources]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertGreaterEqual(len(sources), 13)
        for source in sources:
            with self.subTest(source=source["source_id"]):
                self.assertTrue(source["official_domain"])
                self.assertTrue(source["landing_page"].startswith("https://"))
                self.assertIn("license_status", source)
                self.assertNotEqual(source["license_status"], "open_license_verified")

    def test_source_registry_does_not_claim_unverified_live_api_connectors(self):
        path = Path(__file__).resolve().parents[1] / "data" / "source_registry.json"
        registry = json.loads(path.read_text(encoding="utf-8"))
        for source in registry["sources"]:
            with self.subTest(source=source["source_id"]):
                self.assertFalse(source.get("live_api_verified", False))
                self.assertNotIn(source.get("endpoint_status"), {"api_verified", "live_feed_verified"})


if __name__ == "__main__":
    unittest.main()
