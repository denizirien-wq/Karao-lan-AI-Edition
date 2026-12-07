import unittest
from karaoglan.brain.base import ToolCall
from karaoglan.tools import power
from karaoglan.tools.registry import ToolRegistry

class FakeKeyring:
    def __init__(self): self.store = {}
    def set_password(self, s, n, v): self.store[(s, n)] = v
    def get_password(self, s, n): return self.store.get((s, n))

class PowerTests(unittest.TestCase):
    def cmd(self, action, delay=30):
        c = []; r = power.power_action(action, delay, run=c.append, force_windows=True); self.assertTrue(r.ok); return c[0]
    def test_shutdown_builds_command(self): self.assertEqual(self.cmd("shutdown"), ["shutdown", "/s", "/t", "30"])
    def test_restart_builds_command(self): self.assertEqual(self.cmd("restart"), ["shutdown", "/r", "/t", "30"])
    def test_sleep_builds_command(self): self.assertEqual(self.cmd("sleep"), ["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"])
    def test_delay_clamped(self):
        self.assertEqual(self.cmd("shutdown", 0)[-1], "5"); self.assertEqual(self.cmd("shutdown", 5000)[-1], "600")
    def test_unknown_action_rejected(self):
        c = []; self.assertFalse(power.power_action("format", 30, run=c.append, force_windows=True).ok); self.assertEqual(c, [])
    def test_not_run_without_confirm(self):
        hit = []
        r = ToolRegistry(power.make_power_tools(run=hit.append)[0]).run(ToolCall("guc_islemi", {"islem": "shutdown"}), lambda p: False)
        self.assertFalse(r.ok); self.assertEqual(hit, [])
    def test_cancel_runs_shutdown_abort(self):
        c = []; power.cancel_power_action(run=c.append, force_windows=True); self.assertEqual(c[0], ["shutdown", "/a"])
    def test_does_not_shut_down_non_windows(self):
        c = []; r = power.power_action("shutdown", 30, run=c.append, force_windows=False); self.assertFalse(r.ok); self.assertEqual(c, [])
    # --- sesli şifre ---
    def test_passphrase_not_stored_plaintext(self):
        kr = FakeKeyring(); power.set_passphrase("Kaplan Gece 42", backend=kr)
        self.assertTrue(kr.store); self.assertNotIn("kaplan", " ".join(map(str, kr.store.values())).lower())
    def test_verify_normalizes_case_and_turkish_chars(self):
        kr = FakeKeyring(); power.set_passphrase("Işık Çiçek", backend=kr)
        self.assertTrue(power.PassphraseGuard(kr).verify("ışık çiçek")); self.assertTrue(power.PassphraseGuard(kr).verify("IŞIK, ÇİÇEK!"))
    def test_wrong_passphrase_rejected(self):
        kr = FakeKeyring(); power.set_passphrase("kaplan", backend=kr); self.assertFalse(power.PassphraseGuard(kr).verify("aslan"))
    def test_lockout_after_three_failures(self):
        kr = FakeKeyring(); power.set_passphrase("kaplan", backend=kr); t = [1000.0]
        g = power.PassphraseGuard(kr, now=lambda: t[0])
        for _ in range(3): self.assertFalse(g.verify("yanlış"))
        self.assertFalse(g.verify("kaplan"))      # kilitli
        t[0] += 301; self.assertTrue(g.verify("kaplan"))
    def test_no_passphrase_set_never_verifies(self):
        self.assertFalse(power.PassphraseGuard(FakeKeyring()).verify(""))
