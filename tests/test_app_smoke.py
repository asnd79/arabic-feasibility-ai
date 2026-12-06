from pathlib import Path
import unittest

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


if __name__ == "__main__":
    unittest.main()
