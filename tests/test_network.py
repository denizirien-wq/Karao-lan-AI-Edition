import unittest
from karaoglan.tools import network

TR = """Ping 1.1.1.1 32 bayt veri ile:
Paketler: Gönderilen = 4, Alınan = 4, Kaybedilen = 0 (%0 kayıp),
Yaklaşık yuvarlak gidiş dönüş süreleri (milisaniye):
    En Az = 11ms, En Çok = 14ms, Ortalama = 12ms"""
EN = """Packets: Sent = 4, Received = 2, Lost = 2 (50% loss),
    Minimum = 20ms, Maximum = 30ms, Average = 25ms"""
LOST = "Packets: Sent = 4, Received = 0, Lost = 4 (100% loss),"

class NetworkTests(unittest.TestCase):
    def test_ping_parses_windows_output(self):
        r = network.ping("1.1.1.1", run=lambda c: TR); self.assertEqual((r.avg_ms, r.loss_percent), (12.0, 0.0))
        r = network.ping("1.1.1.1", run=lambda c: EN); self.assertEqual((r.avg_ms, r.loss_percent), (25.0, 50.0))
    def test_full_loss_gives_none_avg(self):
        r = network.ping("1.1.1.1", run=lambda c: LOST); self.assertIsNone(r.avg_ms); self.assertEqual(r.loss_percent, 100.0)
    def test_ping_rejects_bad_host(self):
        for h in ("-n 1000 x", "a b", "x;calc", ""): 
            with self.assertRaises(ValueError): network.ping(h, run=lambda c: TR)
    def test_diagnose_reports_high_dns(self):
        s = network.diagnose(ping_fn=lambda h: network.PingResult(12.0, 0.0), dns_fn=lambda h: 400.0)
        self.assertIn("DNS", s); self.assertIn("400", s)
    def test_diagnose_reports_loss_and_offline(self):
        s = network.diagnose(ping_fn=lambda h: network.PingResult(None, 100.0), dns_fn=lambda h: None)
        self.assertIn("bağlantı yok", s.lower())
    def test_diagnose_never_claims_speedup(self):
        for p, d in ((12.0, 20.0), (300.0, 500.0)):
            s = network.diagnose(ping_fn=lambda h: network.PingResult(p, 0.0), dns_fn=lambda h: d)
            self.assertNotIn("hızlandırdım", s.lower()); self.assertNotIn("hızlandır", s.lower())
