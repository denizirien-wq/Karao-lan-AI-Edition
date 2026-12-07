import unittest
from karaoglan.tools import apps

class AppsTests(unittest.TestCase):
    def test_open_known_app_calls_launcher(self):
        calls = []; r = apps.open_app("chrome", launcher=calls.append)
        self.assertTrue(r.ok); self.assertEqual(len(calls), 1)
    def test_open_unknown_app_rejected(self):
        calls = []; self.assertFalse(apps.open_app("virus", launcher=calls.append).ok); self.assertEqual(calls, [])
    def test_open_app_rejects_path_in_name(self):
        calls = []; self.assertFalse(apps.open_app("..\\..\\cmd.exe", launcher=calls.append).ok); self.assertEqual(calls, [])
    def test_open_app_case_insensitive(self):
        calls = []; self.assertTrue(apps.open_app(" Chrome ", launcher=calls.append).ok)
    def test_volume_clamped(self):
        seen = []; apps.set_volume(150, setter=seen.append); apps.set_volume(-5, setter=seen.append)
        self.assertEqual(seen, [100, 0])
    def test_screenshot_saves_png_path(self):
        r = apps.take_screenshot(grabber=lambda p: None, out_dir="/tmp")
        self.assertTrue(r.ok); self.assertTrue(r.text.endswith(".png"))
