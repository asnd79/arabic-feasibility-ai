from pathlib import Path
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


class TestStreamlitAppSmoke(unittest.TestCase):
    def test_arabic_and_english_views_render_without_exceptions(self):
        app_path = Path(__file__).resolve().parents[1] / "app.py"
        app = AppTest.from_file(str(app_path)).run(timeout=10)
        self.assertFalse(app.exception, msg=str(app.exception))

        language_selector = app.sidebar.selectbox[0]
        language_selector.set_value("English")
        app.run()
        self.assertFalse(app.exception, msg=str(app.exception))

    def test_probability_weighted_risk_controls_render_in_english(self):
        app_path = Path(__file__).resolve().parents[1] / "app.py"
        app = AppTest.from_file(str(app_path)).run(timeout=15)
        self.assertFalse(app.exception, msg=str(app.exception))

        app.sidebar.selectbox[0].set_value("English")
        app.run(timeout=15)
        self.assertFalse(app.exception, msg=str(app.exception))
        self.assertTrue(any(
            "Probability-weighted risk analysis" in element.value
            for element in app.subheader
        ))
        self.assertEqual(app.number_input(key="risk_probability_optimistic").value, 25)
        self.assertEqual(app.number_input(key="risk_probability_base").value, 50)
        self.assertEqual(app.number_input(key="risk_probability_pessimistic").value, 25)

        app.number_input(key="risk_probability_base").set_value(40)
        app.run(timeout=15)
        self.assertFalse(app.exception, msg=str(app.exception))
        self.assertTrue(any("must equal 100%" in element.value for element in app.warning))

    def test_decision_readiness_panel_renders_in_both_languages(self):
        app_path = Path(__file__).resolve().parents[1] / "app.py"
        app = AppTest.from_file(str(app_path)).run(timeout=15)
        self.assertFalse(app.exception, msg=str(app.exception))
        self.assertTrue(any(
            "جاهزية ملف القرار الاستثماري" in element.value
            for element in app.subheader
        ))

        app.sidebar.selectbox[0].set_value("English")
        app.run(timeout=15)
        self.assertFalse(app.exception, msg=str(app.exception))
        self.assertTrue(any(
            "Investment decision-file readiness" in element.value
            for element in app.subheader
        ))
        self.assertTrue(any(
            "Insufficient evidence" in element.value
            for element in app.error
        ))

    def test_decision_readiness_panel_rejects_malformed_evidence_json(self):
        app_path = Path(__file__).resolve().parents[1] / "app.py"
        app = AppTest.from_file(str(app_path)).run(timeout=15)
        self.assertFalse(app.exception, msg=str(app.exception))
        app.text_area(key="decision_evidence_json").set_value("{invalid")
        app.run(timeout=15)
        self.assertFalse(app.exception, msg=str(app.exception))
        self.assertTrue(any(
            "تعذر تقييم الجاهزية" in element.value
            for element in app.error
        ))

    def test_guided_evidence_entry_is_available_in_arabic_and_english(self):
        app_path = Path(__file__).resolve().parents[1] / "app.py"
        app = AppTest.from_file(str(app_path)).run(timeout=20)
        self.assertFalse(app.exception, msg=str(app.exception))
        arabic_labels = [element.label for element in app.get("text_input")]
        self.assertIn("ما المعلومة التي يدعمها الدليل؟", arabic_labels)
        self.assertIn("القيمة", arabic_labels)

        app.sidebar.selectbox[0].set_value("English")
        app.run(timeout=20)
        self.assertFalse(app.exception, msg=str(app.exception))
        english_labels = [element.label for element in app.get("text_input")]
        self.assertIn("What claim does this evidence support?", english_labels)
        self.assertIn("Value", english_labels)

    def test_full_study_sections_tab_renders_in_arabic_and_english(self):
        app_path = Path(__file__).resolve().parents[1] / "app.py"
        app = AppTest.from_file(str(app_path)).run(timeout=25)
        self.assertFalse(app.exception, msg=str(app.exception))
        self.assertTrue(any(
            "أقسام دراسة الجدوى وربط الادعاءات بالأدلة" in element.value
            for element in app.subheader
        ))
        self.assertTrue(any(
            "مصادر رسمية مقترحة للاستكشاف" in element.value
            for element in app.markdown
        ))

        app.text_area(key="study_market_target_customers_response").set_value(
            "تحليل تجريبي لشريحة العملاء المستهدفة"
        )
        app.run(timeout=25)
        self.assertFalse(app.exception, msg=str(app.exception))

        app.sidebar.selectbox[0].set_value("English")
        app.run(timeout=25)
        self.assertFalse(app.exception, msg=str(app.exception))
        self.assertTrue(any(
            "Feasibility study sections and claim-level evidence" in element.value
            for element in app.subheader
        ))
        self.assertTrue(any(
            "Suggested official sources to explore" in element.value
            for element in app.markdown
        ))

    def test_official_source_picker_prefills_evidence_provenance(self):
        app_path = Path(__file__).resolve().parents[1] / "app.py"
        app = AppTest.from_file(str(app_path)).run(timeout=25)
        self.assertFalse(app.exception, msg=str(app.exception))

        app.selectbox(key="evidence_source_choice").set_value("eg_gafi")
        app.run(timeout=25)
        self.assertFalse(app.exception, msg=str(app.exception))
        self.assertIn("General Authority for Investment", app.text_input(key="evidence_publisher").value)
        self.assertTrue(
            app.text_input(key="evidence_source_url").value.startswith("https://gafi.gov.eg/")
        )
        self.assertEqual(
            app.selectbox(key="evidence_license_status").value,
            "terms_review_required",
        )

        app.selectbox(key="study_country_code").set_value("SA")
        app.run(timeout=25)
        self.assertFalse(app.exception, msg=str(app.exception))
        sa_source_options = app.selectbox(key="evidence_source_choice").options
        self.assertTrue(any("MISA" in option for option in sa_source_options))
        self.assertNotIn("eg_gafi", sa_source_options)
        self.assertEqual(app.selectbox(key="evidence_source_choice").value, "manual")
        self.assertEqual(app.text_input(key="evidence_publisher").value, "")
        self.assertEqual(app.text_input(key="evidence_source_url").value, "")
        self.assertEqual(app.selectbox(key="evidence_license_status").value, "not_reviewed")

    def test_advanced_client_pdf_and_excel_exports_are_available(self):
        app_path = Path(__file__).resolve().parents[1] / "app.py"
        app = AppTest.from_file(str(app_path)).run(timeout=20)
        self.assertFalse(app.exception, msg=str(app.exception))
        labels = [button.label for button in app.get("download_button")]
        self.assertIn("تنزيل تقرير PDF", labels)
        self.assertIn("تنزيل ملف Excel", labels)

    def test_excel_download_remains_available_when_pdf_generation_fails(self):
        app_path = Path(__file__).resolve().parents[1] / "app.py"
        with patch(
            "core.reporting.build_pdf_report",
            side_effect=RuntimeError("simulated PDF shaping failure"),
        ):
            app = AppTest.from_file(str(app_path)).run(timeout=25)

        self.assertFalse(app.exception, msg=str(app.exception))
        labels = [button.label for button in app.get("download_button")]
        self.assertIn("تنزيل ملف Excel", labels)
        self.assertIn("تنزيل تقرير Excel", labels)
        self.assertFalse(any(
            button.label == "تنزيل تقرير PDF"
            for button in app.get("download_button")
        ))
        self.assertTrue(any(
            "simulated PDF shaping failure" in element.value
            for element in app.error
        ))

    def test_multi_crop_tab_renders_and_calculates(self):
        app_path = Path(__file__).resolve().parents[1] / "app.py"
        app = AppTest.from_file(str(app_path)).run(timeout=15)
        self.assertFalse(app.exception, msg=str(app.exception))

        app.number_input(key="mc_crop_count").set_value(2)
        app.number_input(key="mc_area_0").set_value(12.0)
        app.number_input(key="mc_area_1").set_value(8.0)
        app.number_input(key="mc_available_land").set_value(25.0)
        app.run(timeout=15)
        self.assertFalse(app.exception, msg=str(app.exception))

        app.number_input(key="mc_available_land").set_value(15.0)
        app.run(timeout=15)
        self.assertFalse(app.exception, msg=str(app.exception))
        self.assertTrue(
            any("Total crop area cannot exceed available land" in element.value
                for element in app.error),
            msg="Expected a clear validation error when crop area exceeds available land",
        )

    def test_multi_crop_reports_are_available(self):
        app_path = Path(__file__).resolve().parents[1] / "app.py"
        app = AppTest.from_file(str(app_path)).run(timeout=20)
        self.assertFalse(app.exception, msg=str(app.exception))
        self.assertTrue(any(button.key == "mc_pdf_report" for button in app.get("download_button")))
        self.assertTrue(any(button.key == "mc_excel_report" for button in app.get("download_button")))

    def test_financing_view_explains_both_dscr_aggregations_in_arabic_and_english(self):
        app_path = Path(__file__).resolve().parents[1] / "app.py"
        app = AppTest.from_file(str(app_path)).run(timeout=15)
        self.assertFalse(app.exception, msg=str(app.exception))

        app.number_input(key="adv_loan").set_value(10000.0)
        app.run(timeout=15)
        self.assertFalse(app.exception, msg=str(app.exception))
        arabic_metric_labels = [metric.label for metric in app.get("metric")]
        self.assertIn("متوسط DSCR السنوي (متوسط حسابي)", arabic_metric_labels)
        self.assertIn("DSCR الإجمالي للفترة", arabic_metric_labels)
        self.assertTrue(any(
            "مجموع CFADS مقسوماً على مجموع خدمة الدين" in element.value
            for element in app.caption
        ))

        app.sidebar.selectbox[0].set_value("English")
        app.run(timeout=15)
        self.assertFalse(app.exception, msg=str(app.exception))
        english_metric_labels = [metric.label for metric in app.get("metric")]
        self.assertIn("Average annual DSCR (arithmetic mean)", english_metric_labels)
        self.assertIn("Period aggregate DSCR", english_metric_labels)
        self.assertTrue(any(
            "total CFADS divided by total debt service" in element.value
            for element in app.caption
        ))

    def test_financing_view_renders_when_a_loan_is_entered(self):
        app_path = Path(__file__).resolve().parents[1] / "app.py"
        app = AppTest.from_file(str(app_path)).run(timeout=10)
        self.assertFalse(app.exception, msg=str(app.exception))

        app.number_input(key="adv_loan").set_value(10000.0)
        app.run(timeout=10)
        self.assertFalse(app.exception, msg=str(app.exception))


if __name__ == "__main__":
    unittest.main()
