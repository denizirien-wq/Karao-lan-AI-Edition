import json, tempfile, unittest
from pathlib import Path
from karaoglan import config

class FakeKeyring:
    def __init__(self): self.store = {}
    def set_password(self, service, name, value): self.store[(service, name)] = value
    def get_password(self, service, name): return self.store.get((service, name))

class ConfigTests(unittest.TestCase):
    def test_default_provider_order(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(config.load_settings(Path(d)).provider_order, ["nvidia", "openai", "gemini", "groq"])
    def test_default_groq_model_is_gpt_oss_20b(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(config.load_settings(Path(d)).models["groq"], "openai/gpt-oss-20b")

    def test_legacy_default_groq_model_is_upgraded(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "settings.json"
            path.write_text(json.dumps({"models": {"groq": "llama-3.3-70b-versatile"}}), encoding="utf-8")
            self.assertEqual(config.load_settings(Path(d)).models["groq"], "openai/gpt-oss-20b")

    def test_custom_groq_model_is_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "settings.json"
            path.write_text(json.dumps({"models": {"groq": "my-custom-model"}}), encoding="utf-8")
            self.assertEqual(config.load_settings(Path(d)).models["groq"], "my-custom-model")

    def test_secret_roundtrip(self):
        kr = FakeKeyring()
        config.set_secret("x", "1", backend=kr)
        self.assertEqual(config.get_secret("x", backend=kr), "1")
    def test_missing_secret_is_none(self):
        self.assertIsNone(config.get_secret("yok", backend=FakeKeyring()))
    def test_no_secret_in_settings_file(self):
        kr = FakeKeyring()
        config.set_secret("gemini", "SUPER-GIZLI-ANAHTAR", backend=kr)
        with tempfile.TemporaryDirectory() as d:
            s = config.load_settings(Path(d)); config.save_settings(s)
            self.assertNotIn("SUPER-GIZLI-ANAHTAR", (Path(d) / "settings.json").read_text())
