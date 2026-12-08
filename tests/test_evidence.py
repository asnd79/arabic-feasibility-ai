import unittest
from datetime import date

from core.evidence import freshness_status, validate_evidence_record


class TestEvidenceProvenance(unittest.TestCase):
    def sourced_record(self):
        return {
            "record_id": "egypt-cpi-2026-01",
            "claim": "Annual consumer price inflation",
            "value": 12.5,
            "unit": "percent",
            "geography": "Egypt",
            "evidence_type": "verified_observation",
            "confidence": 0.95,
            "source_url": "https://example.gov.eg/statistics",
            "publisher": "Example Statistics Agency",
            "publication_date": "2026-02-01",
            "retrieved_at": "2026-02-02T10:30:00Z",
            "update_frequency": "Monthly; verify dataset calendar",
            "license_status": "terms_review_required",
        }

    def test_valid_sourced_record_is_normalized(self):
        record = validate_evidence_record(self.sourced_record())
        self.assertEqual(record["confidence"], 0.95)
        self.assertEqual(record["geography"], "Egypt")

    def test_technical_and_regulatory_references_are_sourced_evidence(self):
        for evidence_type in ("technical_reference", "official_regulatory_reference"):
            with self.subTest(evidence_type=evidence_type):
                record = self.sourced_record()
                record["evidence_type"] = evidence_type
                self.assertEqual(
                    validate_evidence_record(record)["evidence_type"],
                    evidence_type,
                )

    def test_source_registry_id_is_preserved_for_sourced_records(self):
        record = self.sourced_record()
        record["source_id"] = "eg_gafi"
        normalized = validate_evidence_record(record)
        self.assertEqual(normalized["source_id"], "eg_gafi")

    def test_source_registry_id_is_rejected_for_user_inputs(self):
        record = {
            "record_id": "INPUT-1",
            "source_id": "eg_gafi",
            "claim": "Client estimate",
            "value": 10,
            "unit": "units",
            "geography": "Egypt",
            "evidence_type": "user_input",
            "confidence": 0.5,
        }
        with self.assertRaisesRegex(ValueError, "source_id"):
            validate_evidence_record(record)

    def test_sourced_record_requires_traceable_metadata(self):
        for field in ("source_url", "publisher", "publication_date", "retrieved_at", "update_frequency", "license_status"):
            with self.subTest(field=field):
                record = self.sourced_record()
                record.pop(field)
                with self.assertRaises(ValueError):
                    validate_evidence_record(record)

    def test_rejects_non_http_source_url(self):
        record = self.sourced_record()
        record["source_url"] = "javascript:alert(1)"
        with self.assertRaises(ValueError):
            validate_evidence_record(record)

    def test_rejects_embedded_credentials_in_source_and_license_urls(self):
        for field, value in (
            ("source_url", "https://analyst:secret@example.gov.eg/data"),
            ("source_url", "https://@example.gov.eg/data"),
            ("license_terms_url", "https://user:password@example.gov.eg/license"),
        ):
            with self.subTest(field=field, value=value):
                record = self.sourced_record()
                if field == "license_terms_url":
                    record["license_status"] = "permission_granted"
                record[field] = value
                with self.assertRaisesRegex(ValueError, "without embedded credentials"):
                    validate_evidence_record(record)

    def test_rejects_invalid_url_port(self):
        record = self.sourced_record()
        record["source_url"] = "https://example.gov.eg:invalid/data"
        with self.assertRaisesRegex(ValueError, "invalid port"):
            validate_evidence_record(record)

    def test_rejects_invalid_confidence_and_boolean(self):
        for confidence in (-0.1, 1.1, float("nan"), True, 10**10000):
            with self.subTest(confidence=confidence):
                record = self.sourced_record()
                record["confidence"] = confidence
                with self.assertRaises(ValueError):
                    validate_evidence_record(record)

    def test_rejects_non_finite_evidence_value(self):
        record = self.sourced_record()
        record["value"] = float("inf")
        with self.assertRaises(ValueError):
            validate_evidence_record(record)

    def test_rejects_unknown_fields(self):
        record = self.sourced_record()
        record["verified_by_ai"] = True
        with self.assertRaises(ValueError):
            validate_evidence_record(record)

    def test_rejects_timezone_naive_retrieval_timestamp(self):
        record = self.sourced_record()
        record["retrieved_at"] = "2026-02-02T10:30:00"
        with self.assertRaises(ValueError):
            validate_evidence_record(record)


    def test_permission_granted_requires_a_permission_reference(self):
        record = self.sourced_record()
        record["license_status"] = "permission_granted"
        with self.assertRaisesRegex(ValueError, "license_terms_url is required"):
            validate_evidence_record(record)

    def test_current_and_stale_records(self):
        record = self.sourced_record()
        self.assertEqual(
            freshness_status(record, as_of=date(2026, 2, 10), max_age_days=30),
            "current",
        )
        self.assertEqual(
            freshness_status(record, as_of=date(2026, 4, 1), max_age_days=30),
            "stale",
        )

    def test_recent_retrieval_does_not_make_old_publication_current(self):
        record = self.sourced_record()
        record["publication_date"] = "2024-01-01"
        record["retrieved_at"] = "2026-02-09T23:00:00Z"
        self.assertEqual(
            freshness_status(record, as_of=date(2026, 2, 10), max_age_days=30),
            "stale",
        )

    def test_future_publication_date_is_rejected(self):
        record = self.sourced_record()
        record["publication_date"] = "2026-02-11"
        with self.assertRaisesRegex(ValueError, "publication_date cannot be in the future"):
            freshness_status(record, as_of=date(2026, 2, 10))

    def test_future_retrieval_date_is_rejected(self):
        record = self.sourced_record()
        record["retrieved_at"] = "2026-03-01T00:00:00Z"
        with self.assertRaises(ValueError):
            freshness_status(record, as_of=date(2026, 2, 10))

    def test_user_input_is_not_misrepresented_as_sourced(self):
        record = {
            "record_id": "user-price-1",
            "claim": "Expected selling price",
            "value": 125,
            "unit": "EGP/unit",
            "geography": "Egypt",
            "evidence_type": "user_input",
            "confidence": 0.5,
        }
        self.assertEqual(validate_evidence_record(record)["evidence_type"], "user_input")
        self.assertEqual(freshness_status(record), "not_source_dated")


if __name__ == "__main__":
    unittest.main()
