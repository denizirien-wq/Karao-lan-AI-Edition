import tempfile, unittest
from pathlib import Path
from karaoglan.tools import device

OUT = "List of devices attached\nABC123\tdevice\nXYZ999\tunauthorized\n\n"
class DeviceTests(unittest.TestCase):
    def test_parse_devices_output(self):
        d = device.parse_devices(OUT); self.assertEqual([(x.serial, x.state) for x in d], [("ABC123", "device"), ("XYZ999", "unauthorized")])
    def test_adb_missing_message(self):
        r = device.list_devices_tool(adb=None); self.assertFalse(r.ok); self.assertIn("ADB", r.text); self.assertIn("platform-tools", r.text)
    def test_unauthorized_device_message(self):
        r = device.push_file("XYZ999", Path.home(), "/sdcard/x", adb="adb", run=lambda c: OUT)
        self.assertFalse(r.ok); self.assertIn("onay", r.text.lower())
    def test_push_missing_local_file(self):
        r = device.push_file("ABC123", Path.home() / "yok_dosya.bin", "/sdcard/x", adb="adb", run=lambda c: OUT); self.assertFalse(r.ok)
    def test_push_outside_home_rejected(self):
        r = device.push_file("ABC123", Path("/etc/passwd"), "/sdcard/x", adb="adb", run=lambda c: OUT); self.assertFalse(r.ok)
    def test_remote_must_be_sdcard(self):
        with tempfile.NamedTemporaryFile(dir=Path.home()) as f:
            for rp in ("/system/x", "/sdcard/../data/x", "sdcard/x"):
                self.assertFalse(device.push_file("ABC123", Path(f.name), rp, adb="adb", run=lambda c: OUT).ok)
    def test_push_runs_adb(self):
        cmds = []
        with tempfile.NamedTemporaryFile(dir=Path.home()) as f:
            r = device.push_file("ABC123", Path(f.name), "/sdcard/Download/a.bin", adb="adb", run=lambda c: (cmds.append(c), OUT if c[1] == "devices" else "1 file pushed")[1])
        self.assertTrue(r.ok); self.assertEqual(cmds[-1][:4], ["adb", "-s", "ABC123", "push"])
