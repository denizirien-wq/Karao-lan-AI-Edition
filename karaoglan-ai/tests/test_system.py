import unittest
from types import SimpleNamespace as NS
from karaoglan.tools import system

class FakePsutil:
    def cpu_percent(self, interval=None): return 24.0
    def virtual_memory(self): return NS(percent=58.0)
    def disk_usage(self, p): return NS(percent=71.0)
    def cpu_freq(self): return NS(current=2800.0)

class SystemTests(unittest.TestCase):
    def test_status_keys_present(self):
        d = system.system_status(FakePsutil())
        for k in ("cpu_percent", "ram_percent", "disk_percent", "freq_mhz", "temps"): self.assertIn(k, d)
        self.assertIsNone(d["temps"])  # sahte psutil'de sensör API'si yok
    def test_summary_mentions_cpu_and_ram(self):
        s = system.summarize_status(system.system_status(FakePsutil()))
        self.assertIn("%24", s); self.assertIn("%58", s)
    def test_missing_temps_says_unavailable(self):
        s = system.summarize_status({"cpu_percent": 10, "ram_percent": 20, "disk_percent": 30, "freq_mhz": None, "temps": None})
        self.assertIn("sıcaklık verisi yok", s)
    def test_temps_reported_when_present(self):
        s = system.summarize_status({"cpu_percent": 10, "ram_percent": 20, "disk_percent": 30, "freq_mhz": 3000, "temps": {"cpu": 71.0}})
        self.assertIn("71", s); self.assertNotIn("sıcaklık verisi yok", s)
