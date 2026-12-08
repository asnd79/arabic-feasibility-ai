import json
import unittest
from pathlib import Path

from core.source_registry import validate_source_registry


class TestSourceRegistry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).parents[1] / "data" / "source_registry.json"
        with path.open(encoding="utf-8") as registry_file:
            cls.registry = json.load(registry_file)

    def test_curated_registry_is_valid(self):
        result = validate_source_registry(self.registry)
        self.assertEqual(len(result["sources"]), 12)

    def test_validation_returns_a_defensive_copy(self):
        result = validate_source_registry(self.registry)
        result["sources"][0]["institution"] = "Changed"
        self.assertNotEqual(result["sources"][0]["institution"], self.registry["sources"][0]["institution"])

    def test_rejects_duplicate_source_ids(self):
        registry = json.loads(json.dumps(self.registry))
        registry["sources"].append(dict(registry["sources"][0]))
        with self.assertRaisesRegex(ValueError, "Duplicate source_id"):
            validate_source_registry(registry)

    def test_rejects_http_instead_of_https(self):
        registry = json.loads(json.dumps(self.registry))
        registry["sources"][0]["landing_page"] = "http://example.gov"
        with self.assertRaisesRegex(ValueError, "absolute HTTPS"):
            validate_source_registry(registry)

    def test_rejects_malformed_port_in_official_source_url(self):
        registry = json.loads(json.dumps(self.registry))
        registry["sources"][0]["landing_page"] = "https://capmas.gov.eg:invalid/"
        with self.assertRaisesRegex(ValueError, "valid port"):
            validate_source_registry(registry)

    def test_rejects_embedded_url_credentials(self):
        registry = json.loads(json.dumps(self.registry))
        registry["sources"][0]["landing_page"] = "https://user:secret@capmas.gov.eg/"
        with self.assertRaisesRegex(ValueError, "without embedded credentials"):
            validate_source_registry(registry)

    def test_rejects_url_outside_official_domain(self):
        registry = json.loads(json.dumps(self.registry))
        registry["sources"][0]["landing_page"] = "https://lookalike-capmas.example/"
        with self.assertRaisesRegex(ValueError, "official_domain"):
            validate_source_registry(registry)

    def test_rejects_unknown_endpoint_status(self):
        registry = json.loads(json.dumps(self.registry))
        registry["sources"][0]["endpoint_status"] = "fully_verified"
        with self.assertRaisesRegex(ValueError, "endpoint_status"):
            validate_source_registry(registry)

    def test_rejects_non_text_endpoint_status(self):
        registry = json.loads(json.dumps(self.registry))
        registry["sources"][0]["endpoint_status"] = []
        with self.assertRaisesRegex(ValueError, "endpoint_status must be non-empty text"):
            validate_source_registry(registry)

    def test_rejects_missing_required_field(self):
        registry = json.loads(json.dumps(self.registry))
        del registry["sources"][0]["license_status"]
        with self.assertRaisesRegex(ValueError, "missing fields"):
            validate_source_registry(registry)

    def test_rejects_invalid_country_code(self):
        registry = json.loads(json.dumps(self.registry))
        registry["sources"][0]["country"] = "Egypt"
        with self.assertRaisesRegex(ValueError, "country"):
            validate_source_registry(registry)

    def test_rejects_empty_source_list(self):
        registry = json.loads(json.dumps(self.registry))
        registry["sources"] = []
        with self.assertRaisesRegex(ValueError, "non-empty list"):
            validate_source_registry(registry)

    def test_rejects_non_object_registry(self):
        with self.assertRaisesRegex(ValueError, "object"):
            validate_source_registry([])

    def test_rejects_unknown_registry_key(self):
        registry = json.loads(json.dumps(self.registry))
        registry["unreviewed"] = True
        with self.assertRaisesRegex(ValueError, "only schema_version"):
            validate_source_registry(registry)

    def test_rejects_source_verification_after_registry_update(self):
        registry = json.loads(json.dumps(self.registry))
        registry["sources"][0]["last_verified_on"] = "2026-12-09"
        with self.assertRaisesRegex(ValueError, "cannot be after registry_updated_on"):
            validate_source_registry(registry)

    def test_open_license_requires_a_terms_url(self):
        registry = json.loads(json.dumps(self.registry))
        registry["sources"][0]["license_status"] = "open_license_verified"
        with self.assertRaisesRegex(ValueError, "license_terms_url is required"):
            validate_source_registry(registry)

    def test_open_license_accepts_https_terms_url(self):
        registry = json.loads(json.dumps(self.registry))
        registry["sources"][0]["license_status"] = "open_license_verified"
        registry["sources"][0]["license_terms_url"] = "https://www.capmas.gov.eg/license"
        validate_source_registry(registry)

    def test_rejects_unsafe_license_terms_url(self):
        registry = json.loads(json.dumps(self.registry))
        registry["sources"][0]["license_terms_url"] = "https://user:secret@licenses.example/terms"
        with self.assertRaisesRegex(ValueError, "without embedded credentials"):
            validate_source_registry(registry)
