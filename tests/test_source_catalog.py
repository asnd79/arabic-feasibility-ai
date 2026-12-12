import json
import tempfile
import unittest
from pathlib import Path

from core.source_catalog import (
    find_sources,
    get_source,
    ingestion_eligibility,
    ingestion_readiness_report,
    load_source_registry,
)


class TestSourceCatalog(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(__file__).parents[1]
        cls.registry = load_source_registry()

    def test_loads_default_registry(self):
        self.assertEqual(len(self.registry["sources"]), 12)

    def test_loads_registry_from_explicit_path(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "registry.json"
            path.write_text(json.dumps(self.registry), encoding="utf-8")
            self.assertEqual(load_source_registry(path), self.registry)

    def test_invalid_json_has_clear_error(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "broken.json"
            path.write_text("{not-json", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Unable to load source registry"):
                load_source_registry(path)

    def test_missing_file_has_clear_error(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "missing.json"
            with self.assertRaisesRegex(ValueError, "Unable to load source registry"):
                load_source_registry(path)

    def test_filters_sources_by_country(self):
        sources = find_sources(self.registry, country="sa")
        self.assertEqual({source["source_id"] for source in sources}, {"sa_gastat", "sa_sama", "sa_misa", "sa_hrsd", "sa_zatca", "sa_ncec"})

    def test_filters_sources_by_exact_topic(self):
        sources = find_sources(self.registry, topic="PRICES")
        self.assertEqual([source["source_id"] for source in sources], ["eg_capmas", "sa_gastat"])

    def test_combines_country_and_topic_filters(self):
        sources = find_sources(self.registry, country="EG", topic="industry")
        self.assertEqual([source["source_id"] for source in sources], ["eg_capmas"])

    def test_empty_filters_are_ignored(self):
        self.assertEqual(find_sources(self.registry, country=" ", topic=""), self.registry["sources"])

    def test_rejects_malformed_country_filter(self):
        with self.assertRaisesRegex(ValueError, "two-letter"):
            find_sources(self.registry, country="Egypt")

    def test_gets_source_by_id(self):
        self.assertEqual(get_source(self.registry, "sa_sama")["country"], "SA")

    def test_unknown_source_id_raises_key_error(self):
        with self.assertRaises(KeyError):
            get_source(self.registry, "unknown")

    def test_ingestion_requires_tested_endpoint_and_verified_license(self):
        source = dict(
            self.registry["sources"][0],
            endpoint_status="access_tested",
            license_status="open_license_verified",
            license_terms_url="https://www.capmas.gov.eg/license",
        )
        self.assertEqual(ingestion_eligibility(source), {"eligible": True, "reasons": []})

    def test_rejects_incomplete_source_before_ingestion_eligibility(self):
        source = {
            "endpoint_status": "access_tested",
            "license_status": "open_license_verified",
        }
        with self.assertRaisesRegex(ValueError, "last_verified_on"):
            ingestion_eligibility(source)

    def test_catalogued_source_is_not_ingestion_ready(self):
        source = dict(self.registry["sources"][0])
        result = ingestion_eligibility(source)
        self.assertFalse(result["eligible"])
        self.assertEqual(
            set(result["reasons"]),
            {"dataset_endpoint_not_access_tested", "commercial_reuse_license_not_verified"},
        )

    def test_ingestion_readiness_report_is_conservative_for_seed_sources(self):
        report = ingestion_readiness_report(self.registry)
        self.assertEqual(len(report), 12)
        self.assertFalse(any(item["eligible"] for item in report))
