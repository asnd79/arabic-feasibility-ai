import unittest

from core.advanced_model import build_project_cash_flows
from core.evidence_quality import (
    assess_study_quality,
    evaluate_evidence_record,
    validate_tax_profile,
)


class TestEvidenceQuality(unittest.TestCase):
    def setUp(self):
        self.record = {
            "record_id": "EG-CAPMAS-001",
            "title": "Official industrial statistics",
            "publisher": "CAPMAS",
            "url": "https://metadata.capmas.gov.eg/",
            "geography": "Egypt",
            "metric": "Industrial output index",
            "unit": "index",
            "reference_period": "2025",
            "published_date": "2026-02-01",
            "retrieved_date": "2026-12-01",
            "license": "Dataset-specific terms reviewed",
            "source_access_checked": True,
            "methodology_reviewed": True,
            "license_reviewed": True,
        }

    def test_complete_evidence_is_eligible_only_after_three_reviews(self):
        result = evaluate_evidence_record(self.record, reference_date="2026-12-08")
        self.assertEqual(result["status"], "eligible_for_human_review")
        self.assertTrue(result["eligible"])

    def test_unreviewed_license_never_counts_as_eligible(self):
        record = dict(self.record, license_reviewed=False)
        result = evaluate_evidence_record(record, reference_date="2026-12-08")
        self.assertFalse(result["eligible"])
        self.assertIn("license_review_required", result["flags"])

    def test_missing_provenance_fields_are_flagged(self):
        record = dict(self.record)
        del record["publisher"]
        result = evaluate_evidence_record(record, reference_date="2026-12-08")
        self.assertFalse(result["eligible"])
        self.assertIn("missing_publisher", result["flags"])

    def test_bad_url_and_future_date_are_rejected(self):
        record = dict(self.record, url="javascript:alert(1)", published_date="2027-01-01")
        result = evaluate_evidence_record(record, reference_date="2026-12-08")
        self.assertFalse(result["eligible"])
        self.assertIn("invalid_url", result["flags"])
        self.assertIn("future_published_date", result["flags"])

    def test_stale_evidence_is_not_eligible(self):
        record = dict(self.record, published_date="2022-01-01")
        result = evaluate_evidence_record(record, reference_date="2026-12-08")
        self.assertFalse(result["eligible"])
        self.assertIn("stale_evidence", result["flags"])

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

    def test_tax_profile_rejects_unsupported_country_or_invalid_rate(self):
        for profile in (
            {"jurisdiction": "XX", "tax_rate": 0.2},
            {"jurisdiction": "SA", "tax_rate": 1.5},
            {"jurisdiction": "EG", "tax_rate": True},
        ):
            with self.subTest(profile=profile):
                self.assertFalse(validate_tax_profile(profile, reference_date="2026-12-08")["ready"])


class TestReplacementCapitalExpenditure(unittest.TestCase):
    def test_replacement_capex_reduces_the_correct_year_cash_flow(self):
        result = build_project_cash_flows(
            initial_investment=1000, annual_revenue=1000,
            annual_operating_costs=500, project_years=3, tax_rate=0,
            replacement_capex_by_year=[0, 200, 0],
        )
        self.assertEqual([row["replacement_capex"] for row in result["annual_rows"]], [0, 200, 0])
        self.assertEqual(result["cash_flows"], [-1000, 500, 300, 500])

    def test_replacement_capex_defaults_to_zero_for_backward_compatibility(self):
        result = build_project_cash_flows(1000, 1000, 500, 2, 0)
        self.assertEqual([row["replacement_capex"] for row in result["annual_rows"]], [0, 0])

    def test_replacement_capex_requires_one_finite_nonnegative_value_per_year(self):
        invalid = ([100], [0, -1], [0, float("nan")], "0,100", [0, True])
        for schedule in invalid:
            with self.subTest(schedule=schedule):
                with self.assertRaises(ValueError):
                    build_project_cash_flows(1000, 1000, 500, 2, 0,
                                             replacement_capex_by_year=schedule)


if __name__ == "__main__":
    unittest.main()
