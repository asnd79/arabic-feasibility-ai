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



    def test_rejects_invalid_record_shapes_and_field_names(self):
        for invalid in (None, [], "record", {1: "bad"}):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    validate_evidence_record(invalid)
        record = self.sourced_record()
        record["claim"] = "claim\x00with-control"
        with self.assertRaisesRegex(ValueError, "control characters"):
            validate_evidence_record(record)

    def test_rejects_unsupported_evidence_type_and_invalid_value_types(self):
        record = self.sourced_record()
        record["evidence_type"] = "unverified_guess"
        with self.assertRaisesRegex(ValueError, "evidence_type"):
            validate_evidence_record(record)
        for value in (None, True, [], {"amount": 2}):
            with self.subTest(value=value):
                record = self.sourced_record()
                record["value"] = value
                with self.assertRaises(ValueError):
                    validate_evidence_record(record)

    def test_rejects_invalid_source_dates_and_malformed_timestamp(self):
        for field, value in (
            ("publication_date", "2026-2-1"),
            ("publication_date", "not-a-date"),
            ("retrieved_at", "2026-02-02T10:30:00ZZ"),
            ("retrieved_at", "2026-02-02T10:30:00+99:99"),
        ):
            with self.subTest(field=field, value=value):
                record = self.sourced_record()
                record[field] = value
                with self.assertRaises(ValueError):
                    validate_evidence_record(record)

    def test_rejects_invalid_license_status_and_non_https_terms_url(self):
        record = self.sourced_record()
        record["license_status"] = "approved"
        with self.assertRaisesRegex(ValueError, "license_status"):
            validate_evidence_record(record)
        record = self.sourced_record()
        record["license_status"] = "open_license_verified"
        record["license_terms_url"] = "http://example.gov.eg/license"
        with self.assertRaisesRegex(ValueError, "absolute HTTPS"):
            validate_evidence_record(record)

    def test_rejects_invalid_optional_metadata_and_review_flags(self):
        for field, value in (
            ("source_access_checked", "yes"),
            ("methodology_reviewed", 1),
            ("license_reviewed", None),
            ("methodology", 42),
            ("notes", []),
        ):
            with self.subTest(field=field):
                record = self.sourced_record()
                record[field] = value
                with self.assertRaises(ValueError):
                    validate_evidence_record(record)

    def test_non_sourced_metadata_is_validated_without_becoming_a_source(self):
        record = {
            "record_id": "INPUT-2",
            "claim": "Client-provided price",
            "value": "about 100",
            "unit": "EGP/unit",
            "geography": "Egypt",
            "evidence_type": "user_input",
            "confidence": 0.4,
            "publisher": "Client",
            "publication_date": "2026-02-01",
            "retrieved_at": "2026-02-02T10:30:00+02:00",
        }
        normalized = validate_evidence_record(record)
        self.assertEqual(normalized["evidence_type"], "user_input")
        self.assertEqual(freshness_status(record), "not_source_dated")
        record["publication_date"] = "2026-2-1"
        with self.assertRaises(ValueError):
            validate_evidence_record(record)

    def test_freshness_rejects_invalid_age_and_reference_date(self):
        record = self.sourced_record()
        for max_age in (-1, True, 1.5, "30"):
            with self.subTest(max_age=max_age):
                with self.assertRaisesRegex(ValueError, "max_age_days"):
                    freshness_status(record, as_of=date(2026, 2, 10), max_age_days=max_age)
        for as_of in ("2026-02-10", 20260210):
            with self.subTest(as_of=as_of):
                with self.assertRaisesRegex(ValueError, "as_of"):
                    freshness_status(record, as_of=as_of)

    def test_freshness_validates_options_for_non_sourced_records(self):
        record = {
            "record_id": "user-price-validation",
            "claim": "Expected selling price",
            "value": 125,
            "unit": "EGP/unit",
            "geography": "Egypt",
            "evidence_type": "user_input",
            "confidence": 0.5,
        }
        for max_age in (-1, True, 1.5, "30"):
            with self.subTest(max_age=max_age):
                with self.assertRaisesRegex(ValueError, "max_age_days"):
                    freshness_status(record, max_age_days=max_age)
        for as_of in ("2026-02-10", 20260210):
            with self.subTest(as_of=as_of):
                with self.assertRaisesRegex(ValueError, "as_of"):
                    freshness_status(record, as_of=as_of)

    def test_freshness_accepts_datetime_reference_date(self):
        record = self.sourced_record()
        from datetime import datetime, timezone
        self.assertEqual(
            freshness_status(record, as_of=datetime(2026, 2, 10, 23, 0, tzinfo=timezone.utc)),
            "current",
        )

if __name__ == "__main__":
    unittest.main()
