import unittest

from core.market_sizing import calculate_market_sizing


class TestMarketSizing(unittest.TestCase):
    def setUp(self):
        self.evidence = [{
            "record_id": "SRC-1", "claim": "Official population statistic",
            "value": 100000, "unit": "persons", "geography": "Egypt",
            "evidence_type": "verified_observation", "confidence": 0.9,
            "source_url": "https://example.gov.eg/data", "publisher": "Official statistics agency",
            "publication_date": "2026-01-01", "retrieved_at": "2026-01-02T10:00:00Z",
            "update_frequency": "Annual", "license_status": "terms_review_required",
        }]

    def test_top_down_market_size_and_lineage(self):
        result = calculate_market_sizing(
            "top_down",
            {"total_market_value": 1000000, "target_segment_share": 0.4,
             "serviceable_geography_share": 0.5, "attainable_share": 0.1},
            "EGP", "2026",
            {"total_market_value": "sourced", "target_segment_share": "analyst_assumption",
             "serviceable_geography_share": "analyst_assumption", "attainable_share": "analyst_assumption"},
            {"total_market_value": ["SRC-1"]}, self.evidence,
        )
        self.assertEqual(result["TAM"], 1000000)
        self.assertEqual(result["SAM"], 200000)
        self.assertEqual(result["SOM"], 20000)
        self.assertEqual(result["sourced_input_coverage"], 0.25)
        self.assertEqual(result["eligible_sourced_input_coverage"], 0.0)
        self.assertIn("reuse_permission_unverified", result["evidence_review"]["total_market_value"][0]["flags"])

    def test_result_lineage_does_not_share_mutable_input_lists(self):
        linked_ids = ["SRC-1"]
        evidence_links = {"total_market_value": linked_ids}
        result = calculate_market_sizing(
            "top_down",
            {"total_market_value": 100, "target_segment_share": 0.5,
             "serviceable_geography_share": 0.5, "attainable_share": 0.1},
            "EGP", "2026",
            {"total_market_value": "sourced", "target_segment_share": "analyst_assumption",
             "serviceable_geography_share": "analyst_assumption", "attainable_share": "analyst_assumption"},
            evidence_links, self.evidence,
        )
        linked_ids.append("LATE-CHANGE")
        self.assertEqual(result["input_lineage"]["total_market_value"]["evidence_ids"], ["SRC-1"])

    def test_bottom_up_market_size(self):
        result = calculate_market_sizing(
            "bottom_up",
            {"potential_customers": 1000, "annual_spend_per_customer": 100,
             "serviceable_customers": 200, "obtainable_customers": 50},
            "SAR", "2026",
            {key: "client_input" for key in (
                "potential_customers", "annual_spend_per_customer",
                "serviceable_customers", "obtainable_customers")},
            {}, [],
        )
        self.assertEqual((result["TAM"], result["SAM"], result["SOM"]), (100000, 20000, 5000))
        self.assertEqual(result["sourced_input_coverage"], 0)

    def test_sourced_input_requires_a_real_sourced_record(self):
        with self.assertRaises(ValueError):
            calculate_market_sizing(
                "top_down",
                {"total_market_value": 1, "target_segment_share": 0.5,
                 "serviceable_geography_share": 0.5, "attainable_share": 0.1},
                "EGP", "2026",
                {"total_market_value": "sourced", "target_segment_share": "analyst_assumption",
                 "serviceable_geography_share": "analyst_assumption", "attainable_share": "analyst_assumption"},
                {}, self.evidence,
            )

    def test_user_assumption_cannot_be_mislabeled_as_sourced(self):
        with self.assertRaises(ValueError):
            calculate_market_sizing(
                "top_down",
                {"total_market_value": 1, "target_segment_share": 0.5,
                 "serviceable_geography_share": 0.5, "attainable_share": 0.1},
                "EGP", "2026",
                {"total_market_value": "sourced", "target_segment_share": "analyst_assumption",
                 "serviceable_geography_share": "analyst_assumption", "attainable_share": "analyst_assumption"},
                {"total_market_value": ["USER-1"]}, [],
            )

    def test_invalid_shares_and_customer_counts_are_rejected(self):
        base = {"total_market_value": 1, "target_segment_share": 0.5,
                "serviceable_geography_share": 0.5, "attainable_share": 0.1}
        types = {key: "analyst_assumption" for key in base}
        with self.assertRaises(ValueError):
            calculate_market_sizing("top_down", dict(base, attainable_share=1.1),
                                    "EGP", "2026", types, {}, [])
        with self.assertRaises(ValueError):
            calculate_market_sizing(
                "bottom_up",
                {"potential_customers": 10, "annual_spend_per_customer": 10,
                 "serviceable_customers": 11, "obtainable_customers": 5},
                "EGP", "2026",
                {key: "client_input" for key in ("potential_customers", "annual_spend_per_customer",
                 "serviceable_customers", "obtainable_customers")}, {}, [],
            )

    def test_duplicate_evidence_ids_and_nonfinite_market_values_are_rejected(self):
        duplicate = [self.evidence[0], self.evidence[0]]
        with self.assertRaises(ValueError):
            calculate_market_sizing(
                "top_down",
                {"total_market_value": 1, "target_segment_share": 0.5,
                 "serviceable_geography_share": 0.5, "attainable_share": 0.1},
                "EGP", "2026",
                {"total_market_value": "sourced", "target_segment_share": "analyst_assumption",
                 "serviceable_geography_share": "analyst_assumption", "attainable_share": "analyst_assumption"},
                {"total_market_value": ["SRC-1"]}, duplicate,
            )
        with self.assertRaises(ValueError):
            calculate_market_sizing(
                "top_down",
                {"total_market_value": float("inf"), "target_segment_share": 0.5,
                 "serviceable_geography_share": 0.5, "attainable_share": 0.1},
                "EGP", "2026",
                {"total_market_value": "analyst_assumption", "target_segment_share": "analyst_assumption",
                 "serviceable_geography_share": "analyst_assumption", "attainable_share": "analyst_assumption"},
                {}, [],
            )

    def test_invalid_method_and_input_shape_are_rejected(self):
        with self.assertRaises(ValueError):
            calculate_market_sizing("wrong", {}, "EGP", "2026", {}, {}, [])
        with self.assertRaises(ValueError):
            calculate_market_sizing([], {}, "EGP", "2026", {}, {}, [])
        with self.assertRaises(ValueError):
            calculate_market_sizing("top_down", {}, "EGP", "2026", {}, {}, [])

    def test_rejects_non_string_classification_and_control_characters(self):
        inputs = {"total_market_value": 100, "target_segment_share": 0.5,
                  "serviceable_geography_share": 0.5, "attainable_share": 0.1}
        types = {key: "analyst_assumption" for key in inputs}
        types["total_market_value"] = []
        with self.assertRaisesRegex(ValueError, "input_types"):
            calculate_market_sizing("top_down", inputs, "EGP", "2026", types, {}, [])
        types["total_market_value"] = "analyst_assumption"
        with self.assertRaisesRegex(ValueError, "currency"):
            calculate_market_sizing("top_down", inputs, "EGP\n", "2026", types, {}, [])
        with self.assertRaisesRegex(ValueError, "period"):
            calculate_market_sizing("top_down", inputs, "EGP", "2026\tQ1", types, {}, [])


if __name__ == "__main__":
    unittest.main()
