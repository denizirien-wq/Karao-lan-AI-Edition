import unittest
from karaoglan.profiles import game

PROTECTED = ["spotify.exe", "code.exe"]
class GameTests(unittest.TestCase):
    def test_protected_never_suggested(self):
        s = game.suggest_background_apps(["Spotify.exe", "OneDrive.exe", "code.exe"], PROTECTED)
        self.assertEqual(s, ["onedrive.exe"])
    def test_system_processes_never_suggested(self):
        self.assertEqual(game.suggest_background_apps(["svchost.exe", "explorer.exe", "MsMpEng.exe", "csrss.exe"], []), [])
    def test_nothing_closed_without_confirm(self):
        closed, cmds = [], []
        r = game.apply_game_profile("game.exe", lambda p: False, protected=[], running=lambda: ["onedrive.exe"],
                                    closer=closed.append, run=cmds.append)
        self.assertEqual(closed, []); self.assertTrue(r.ok)
    def test_closes_only_after_confirm(self):
        closed = []
        game.apply_game_profile("game.exe", lambda p: True, protected=[], running=lambda: ["onedrive.exe"],
                                closer=closed.append, run=lambda c: None)
        self.assertEqual(closed, ["onedrive.exe"])
    def test_power_plan_command_built(self):
        cmds = []
        game.apply_game_profile("game.exe", lambda p: False, protected=[], running=lambda: [], closer=lambda n: None, run=cmds.append)
        self.assertEqual(cmds[0], ["powercfg", "/setactive", "SCHEME_MIN"])
    def test_bad_game_name_rejected(self):
        for g in ("..\\x.exe", "a b.exe", "game", "x;calc.exe"):
            self.assertFalse(game.apply_game_profile(g, lambda p: True, protected=[], running=lambda: [], closer=lambda n: None, run=lambda c: None).ok)
