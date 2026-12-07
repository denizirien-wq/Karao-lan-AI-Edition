import unittest
from karaoglan.config import load_settings

class LiveModelConfigTests(unittest.TestCase):
    def test_default_live_model(self):
        self.assertEqual(load_settings().models["gemini_live"], "gemini-3.1-flash-live-preview")


class LiveApiVersionTests(unittest.TestCase):
    def test_live_client_pins_beta_api_surface(self):
        from pathlib import Path
        source = Path(__file__).parents[1] / "karaoglan" / "voice" / "gemini_live.py"
        code = source.read_text(encoding="utf-8")
        self.assertIn('http_options=types.HttpOptions(api_version="v1beta")', code)
