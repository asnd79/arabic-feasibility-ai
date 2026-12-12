import unittest
from datetime import date

from core.decision_readiness import REQUIRED_REVIEW_CHECKS, evaluate_decision_readiness


class TestDecisionReadiness(unittest.TestCase):
    def setUp(self):
        self.checks = {key: True for key in REQUIRED_REVIEW_CHECKS}
        self.current_record = {
            "record_id": "market-price-1",
            "claim": "Observed market selling price",
            "value": 120,
            "unit": "EGP/unit",
            "geography": "Egypt",
            "evidence_type": "verified_observation",
            "confidence": 0.8,
            "source_url": "https://example.gov.eg/data",
            "publisher": "Example Statistics Agency",
            "publication_date": "2026-01-01",
            "retrieved_at": "2026-02-01T10:00:00Z",
            "update_frequency": "unknown",
            "license_status": "not_reviewed",
        }

    def test_all_checks_and_current_source_are_ready_for_human_review(self):
        result = evaluate_decision_readiness(
            self.checks, [self.current_record], as_of=date(2026, 2, 10)
        )
        self.assertEqual(result["status"], "ready_for_human_review")
        self.assertEqual(result["evidence_coverage"]["current_sourced"], 1)
        self.assertEqual(result["blockers"], [])

    def test_missing_review_attestation_is_conditional(self):
        checks = dict(self.checks)
        checks["regulatory_assumptions_reviewed"] = False
        result = evaluate_decision_readiness(
            checks, [self.current_record], as_of=date(2026, 2, 10)
        )
        self.assertEqual(result["status"], "conditional")
        self.assertIn("regulatory_assumptions_reviewed", result["blockers"])

    def test_no_current_sourced_evidence_is_insufficient(self):
        result = evaluate_decision_readiness(
            self.checks, [], as_of=date(2026, 2, 10)
        )
        self.assertEqual(result["status"], "insufficient_evidence")
        self.assertIn("no_current_sourced_evidence", result["blockers"])

    def test_stale_source_does_not_count_as_current(self):
        old = dict(self.current_record)
        old["publication_date"] = "2024-01-01"
        old["retrieved_at"] = "2026-02-01T00:00:00Z"
        result = evaluate_decision_readiness(
            self.checks, [old], as_of=date(2026, 2, 10), max_age_days=365
        )
        self.assertEqual(result["status"], "insufficient_evidence")
        self.assertEqual(result["evidence_coverage"]["stale_sourced"], 1)
        self.assertEqual(result["stale_record_ids"], ["market-price-1"])

    def test_non_sourced_assumptions_are_counted_separately(self):
        assumption = {
            "record_id": "growth-assumption",
            "claim": "Expected annual revenue growth",
            "value": 0.05,
            "unit": "fraction",
            "geography": "Egypt",
            "evidence_type": "model_assumption",
            "confidence": 0.4,
        }
        result = evaluate_decision_readiness(
            self.checks, [assumption], as_of=date(2026, 2, 10)
        )
        self.assertEqual(result["evidence_coverage"]["model_assumption"], 1)
        self.assertEqual(result["evidence_coverage"]["current_sourced"], 0)
        self.assertEqual(result["status"], "insufficient_evidence")

    def test_rejects_missing_or_non_boolean_checks(self):
        with self.assertRaises(ValueError):
            evaluate_decision_readiness({}, [], as_of=date(2026, 2, 10))
        checks = dict(self.checks)
        checks["market_evidence_reviewed"] = "yes"
        with self.assertRaises(ValueError):
            evaluate_decision_readiness(checks, [], as_of=date(2026, 2, 10))

    def test_rejects_invalid_evidence_instead_of_silently_ignoring_it(self):
        with self.assertRaisesRegex(ValueError, "evidence_records\\[0\\]"):
            evaluate_decision_readiness(self.checks, [{"bad": "record"}])

    def test_rejects_duplicate_evidence_record_ids(self):
        duplicate = dict(self.current_record)
        with self.assertRaisesRegex(ValueError, "Duplicate evidence record_id"):
            evaluate_decision_readiness(
                self.checks,
                [self.current_record, duplicate],
                as_of=date(2026, 2, 10),
            )

    def test_interpretation_avoids_claiming_investment_approval(self):
        result = evaluate_decision_readiness(
            self.checks, [self.current_record], as_of=date(2026, 2, 10)
        )
        self.assertIn("not independently verified", result["interpretation_note"])
        self.assertEqual(result["status"], "ready_for_human_review")


if __name__ == "__main__":
    unittest.main()
