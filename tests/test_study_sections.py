import unittest
from datetime import date

from core.study_sections import (
    SECTION_DEFINITIONS,
    build_study_section_detail_rows,
    build_study_section_summary_rows,
    evaluate_study_sections,
)


class TestEvidenceLinkedStudySections(unittest.TestCase):
    def setUp(self):
        self.evidence = [{
            "record_id": "SRC-1",
            "source_id": "eg_gafi",
            "claim": "Published market indicator",
            "value": 123.4,
            "unit": "index",
            "geography": "Egypt",
            "evidence_type": "verified_observation",
            "confidence": 0.8,
            "source_url": "https://example.gov.eg/data",
            "publisher": "Example official statistics agency",
            "publication_date": "2026-06-01",
            "retrieved_at": "2026-06-02T10:00:00Z",
            "update_frequency": "Annual",
            "license_status": "terms_review_required",
        }]
        self.sections = {}
        for section_id, definition in SECTION_DEFINITIONS.items():
            self.sections[section_id] = {
                "responses": {field_id: f"Project-specific analysis for {field_id}" for field_id, _, _ in definition["fields"]},
                "evidence_by_field": {field_id: ["SRC-1"] for field_id, _, _ in definition["fields"]},
            }

    def test_all_sections_are_evidence_linked_but_still_require_human_review(self):
        result = evaluate_study_sections(
            self.sections, self.evidence, as_of=date(2026, 6, 10), max_age_days=365
        )
        self.assertEqual(result["overall_status"], "evidence_linked_review_required")
        self.assertTrue(result["human_review_required"])
        for section in result["sections"].values():
            self.assertEqual(section["status"], "evidence_linked_review_required")
            self.assertEqual(section["sourced_fields"], section["required_fields"])
            self.assertTrue(section["human_review_required"])

    def test_technical_and_regulatory_references_satisfy_sourced_link_rules(self):
        for evidence_type in ("technical_reference", "official_regulatory_reference"):
            with self.subTest(evidence_type=evidence_type):
                evidence = [dict(self.evidence[0], evidence_type=evidence_type)]
                result = evaluate_study_sections(
                    self.sections, evidence, as_of=date(2026, 6, 10)
                )
                self.assertEqual(
                    result["overall_status"], "evidence_linked_review_required"
                )

    def test_narrative_without_sources_is_not_misrepresented_as_evidence_based(self):
        sections = {
            key: {"responses": value["responses"], "evidence_by_field": {}}
            for key, value in self.sections.items()
        }
        result = evaluate_study_sections(sections, self.evidence, as_of=date(2026, 6, 10))
        self.assertEqual(result["overall_status"], "review_incomplete")
        self.assertTrue(all(
            item["status"] == "draft_unsubstantiated"
            for item in result["sections"].values()
        ))

    def test_missing_narrative_fields_are_reported(self):
        sections = {
            key: {"responses": {}, "evidence_by_field": {}}
            for key in self.sections
        }
        result = evaluate_study_sections(sections, self.evidence, as_of=date(2026, 6, 10))
        self.assertTrue(all(item["status"] == "not_started" for item in result["sections"].values()))

    def test_non_sourced_record_cannot_support_a_market_claim(self):
        user_input = dict(self.evidence[0], evidence_type="user_input")
        user_input.pop("source_id")
        user_input.pop("source_url")
        for key in ("publisher", "publication_date", "retrieved_at", "update_frequency", "license_status"):
            user_input.pop(key)
        sections = {
            key: {"responses": value["responses"], "evidence_by_field": {
                field_id: ["SRC-USER"] for field_id, _, _ in SECTION_DEFINITIONS[key]["fields"]
            }}
            for key, value in self.sections.items()
        }
        result = evaluate_study_sections(sections, [user_input], as_of=date(2026, 6, 10))
        self.assertTrue(all(item["sourced_fields"] == 0 for item in result["sections"].values()))
        self.assertTrue(all(item["unsupported_evidence_ids"] == ["SRC-USER"] for item in result["sections"].values()))

    def test_stale_sources_are_flagged(self):
        old = dict(self.evidence[0], publication_date="2024-01-01", retrieved_at="2026-06-02T10:00:00Z")
        result = evaluate_study_sections(self.sections, [old], as_of=date(2026, 6, 10), max_age_days=365)
        self.assertTrue(all(item["stale_evidence_ids"] == ["SRC-1"] for item in result["sections"].values()))
        self.assertTrue(all(item["sourced_fields"] == 0 for item in result["sections"].values()))
        self.assertTrue(all(
            len(item["missing_evidence_fields"]) == item["required_fields"]
            for item in result["sections"].values()
        ))

    def test_duplicate_record_ids_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "Duplicate evidence record_id"):
            evaluate_study_sections(self.sections, [self.evidence[0], self.evidence[0]])

    def test_unknown_section_fields_are_rejected(self):
        invalid = dict(self.sections)
        invalid["market"] = dict(invalid["market"], invented_field="unsupported")
        with self.assertRaisesRegex(ValueError, "invalid structure"):
            evaluate_study_sections(invalid, self.evidence)

    def test_report_rows_keep_narrative_and_source_traceability(self):
        result = evaluate_study_sections(self.sections, self.evidence, as_of=date(2026, 6, 10))
        summary = build_study_section_summary_rows(result, is_ar=False)
        details = build_study_section_detail_rows(result, is_ar=False)
        self.assertEqual(len(summary), 4)
        self.assertEqual(len(details), sum(len(item["fields"]) for item in result["sections"].values()))
        self.assertIn("https://example.gov.eg/data", details[0]["Linked evidence"])
        self.assertIn("eg_gafi", details[0]["Linked evidence"])
        self.assertIn("Project-specific analysis", details[0]["Study narrative"])


if __name__ == "__main__":
    unittest.main()
