import unittest

from core.evidence_quality import (
    assess_study_quality,
    evaluate_evidence_record,
    validate_tax_profile,
)


class TestEvidenceQuality(unittest.TestCase):
    def setUp(self):
        self.record = {
            "record_id": "EG-CAPMAS-001",
            "source_id": "eg_capmas",
            "claim": "Industrial output index",
            "value": 123.4,
            "unit": "index",
            "geography": "Egypt",
            "evidence_type": "verified_observation",
            "confidence": 0.9,
            "source_url": "https://metadata.capmas.gov.eg/",
            "publisher": "CAPMAS",
            "publication_date": "2026-02-01",
            "retrieved_at": "2026-12-01T10:00:00Z",
            "update_frequency": "Annual",
            "license_status": "open_license_verified",
            "license_terms_url": "https://metadata.capmas.gov.eg/",
            "source_access_checked": True,
            "methodology_reviewed": True,
            "license_reviewed": True,
        }

    def test_complete_evidence_is_eligible_for_human_review(self):
        result = evaluate_evidence_record(self.record, reference_date="2026-12-08")
        self.assertEqual(result["status"], "eligible_for_human_review")
        self.assertTrue(result["eligible"])

    def test_unreviewed_license_and_permission_are_not_eligible(self):
        for change in ({"license_reviewed": False}, {"license_status": "terms_review_required"}):
            result = evaluate_evidence_record(dict(self.record, **change), reference_date="2026-12-08")
            self.assertFalse(result["eligible"])

    def test_user_input_does_not_count_as_sourced_evidence(self):
        record = {
            "record_id": "USER-1", "claim": "Customer estimate", "value": 20,
            "unit": "units", "geography": "Egypt", "evidence_type": "user_input",
            "confidence": 0.5,
        }
        result = evaluate_evidence_record(record, reference_date="2026-12-08")
        self.assertFalse(result["eligible"])
        self.assertIn("not_sourced_evidence", result["flags"])

    def test_stale_evidence_is_not_eligible(self):
        record = dict(self.record, publication_date="2022-01-01")
        result = evaluate_evidence_record(record, reference_date="2026-12-08")
        self.assertIn("stale_evidence", result["flags"])

    def test_bad_source_metadata_is_rejected(self):
        with self.assertRaises(ValueError):
            evaluate_evidence_record(dict(self.record, source_url="javascript:bad"), reference_date="2026-12-08")

    def test_study_quality_blocks_when_legal_or_tax_review_is_missing(self):
        assessment = assess_study_quality(
            [self.record], tax_profile=None,
            section_statuses={"market": "evidence_linked", "technical": "draft",
                              "operational": "draft", "legal": "not_started",
                              "financial": "draft"},
            reference_date="2026-12-08",
        )
        self.assertFalse(assessment["investment_decision_ready"])
        self.assertIn("tax_profile_not_configured", assessment["blocking_issues"])
        self.assertIn("legal_section_not_reviewed", assessment["blocking_issues"])

    def test_tax_profile_requires_effective_date_source_and_reviewer(self):
        profile = {
            "jurisdiction": "EG", "tax_rate": 0.225, "tax_basis": "corporate income tax",
            "effective_from": "2026-01-01", "source_title": "Official tax law",
            "source_publisher": "Egyptian Tax Authority",
            "source_url": "https://eta.gov.eg/", "reviewed_by": "Qualified reviewer",
            "reviewed_on": "2026-12-01",
        }
        result = validate_tax_profile(profile, reference_date="2026-12-08")
        self.assertTrue(result["ready"])

    def test_access_and_methodology_attestations_are_required(self):
        for field in ("source_access_checked", "methodology_reviewed"):
            record = dict(self.record, **{field: False})
            result = evaluate_evidence_record(record, reference_date="2026-12-08")
            self.assertFalse(result["eligible"])

    def test_complete_gate_never_auto_approves_investment(self):
        tax = {
            "jurisdiction": "EG", "tax_rate": 0.225, "tax_basis": "corporate income tax",
            "effective_from": "2026-01-01", "source_title": "Tax law",
            "source_publisher": "Egyptian Tax Authority", "source_url": "https://eta.gov.eg/",
            "reviewed_by": "Qualified reviewer", "reviewed_on": "2026-12-01",
        }
        statuses = {section: "evidence_linked_review_required" for section in
                    ("market", "technical", "operational", "legal", "financial")}
        result = assess_study_quality([self.record], tax, statuses, reference_date="2026-12-08")
        self.assertTrue(result["review_gate_passed"])
        self.assertFalse(result["investment_decision_ready"])
        self.assertEqual(result["decision"], "human_review_required")

    def test_stale_tax_review_blocks_gate(self):
        tax = {
            "jurisdiction": "SA", "tax_rate": 0.2, "tax_basis": "income tax",
            "effective_from": "2020-01-01", "source_title": "Tax regulation",
            "source_publisher": "Authority", "source_url": "https://zatca.gov.sa/",
            "reviewed_by": "Reviewer", "reviewed_on": "2024-01-01",
        }
        result = validate_tax_profile(tax, reference_date="2026-12-08")
        self.assertFalse(result["ready"])
        self.assertIn("tax_review_stale", result["flags"])

    def test_tax_profile_rejects_embedded_credentials_and_invalid_ports(self):
        base = {
            "jurisdiction": "EG", "tax_rate": 0.225, "tax_basis": "corporate income tax",
            "effective_from": "2026-01-01", "source_title": "Tax law",
            "source_publisher": "Egyptian Tax Authority", "source_url": "https://eta.gov.eg/",
            "reviewed_by": "Qualified reviewer", "reviewed_on": "2026-12-01",
        }
        for url in ("https://user:secret@eta.gov.eg/", "https://eta.gov.eg:bad/", "https://[broken/"):
            with self.subTest(url=url):
                result = validate_tax_profile(dict(base, source_url=url), reference_date="2026-12-08")
                self.assertFalse(result["ready"])
                self.assertIn("invalid_tax_source_url", result["flags"])

    def test_invalid_reference_date_and_unhashable_section_status_are_handled(self):
        with self.assertRaisesRegex(ValueError, "reference_date"):
            validate_tax_profile({}, reference_date=[])
        with self.assertRaisesRegex(ValueError, "YYYY-MM-DD"):
            validate_tax_profile({}, reference_date="20261208")
        assessment = assess_study_quality(
            [self.record], tax_profile=None,
            section_statuses={"market": [], "technical": "draft"},
            reference_date="2026-12-08",
        )
        self.assertIn("market_section_not_reviewed", assessment["blocking_issues"])

    def test_tax_rate_must_be_numeric_and_source_url_https(self):
        base = {
            "jurisdiction": "EG", "tax_rate": 0.225, "tax_basis": "corporate income tax",
            "effective_from": "2026-01-01", "source_title": "Tax law",
            "source_publisher": "Egyptian Tax Authority", "source_url": "https://eta.gov.eg/",
            "reviewed_by": "Qualified reviewer", "reviewed_on": "2026-12-01",
        }
        self.assertTrue(validate_tax_profile(base, reference_date="2026-12-08")["ready"])
        for changes in ({"tax_rate": "0.225"}, {"source_url": "http://eta.gov.eg/"}):
            with self.subTest(changes=changes):
                result = validate_tax_profile(dict(base, **changes), reference_date="2026-12-08")
                self.assertFalse(result["ready"])

    def test_duplicate_evidence_ids_are_rejected_in_quality_assessment(self):
        with self.assertRaises(ValueError):
            assess_study_quality(
                [self.record, dict(self.record)],
                tax_profile=None,
                section_statuses={},
                reference_date="2026-12-08",
            )

    def test_falsey_non_mapping_section_statuses_are_rejected(self):
        for statuses in ([], "", ()):
            with self.subTest(statuses=statuses):
                with self.assertRaises(ValueError):
                    assess_study_quality([], tax_profile=None, section_statuses=statuses)

    def test_tax_profile_rejects_unsupported_country_or_invalid_rate(self):
        for profile in (
            {"jurisdiction": "XX", "tax_rate": 0.2},
            {"jurisdiction": "SA", "tax_rate": 1.5},
            {"jurisdiction": "EG", "tax_rate": True},
            {"jurisdiction": "EG", "tax_rate": 10**10000},
        ):
            with self.subTest(profile_keys=profile.keys()):
                self.assertFalse(validate_tax_profile(profile, reference_date="2026-12-08")["ready"])


if __name__ == "__main__":
    unittest.main()
