import unittest
from karaoglan.brain.base import ToolCall
from karaoglan.tools.registry import ToolRegistry, tool, ToolResult

hits = []
@tool("selam", "selam verir", {"type": "object", "properties": {"ad": {"type": "string"}}, "required": ["ad"]})
def selam(ad): hits.append(ad); return ToolResult(True, "Merhaba " + ad)
@tool("tehlikeli", "onay ister", {"type": "object", "properties": {}}, needs_confirm=True)
def tehlikeli(): hits.append("T"); return ToolResult(True, "yapıldı")

class RegistryTests(unittest.TestCase):
    def setUp(self): hits.clear(); self.r = ToolRegistry(selam, tehlikeli)
    def test_unknown_tool_rejected(self):
        res = self.r.run(ToolCall("rm_rf", {}), lambda p: True); self.assertFalse(res.ok); self.assertEqual(hits, [])
    def test_confirm_required_blocks_when_denied(self):
        self.assertFalse(self.r.run(ToolCall("tehlikeli", {}), lambda p: False).ok); self.assertEqual(hits, [])
    def test_confirm_required_runs_when_allowed(self):
        self.assertTrue(self.r.run(ToolCall("tehlikeli", {}), lambda p: True).ok); self.assertEqual(hits, ["T"])
    def test_bad_args_rejected(self):
        for args in ({}, {"ad": "a", "fazla": 1}, {"ad": 5}):
            self.assertFalse(self.r.run(ToolCall("selam", args), lambda p: True).ok)
        self.assertEqual(hits, [])
    def test_specs_listed(self): self.assertEqual({s.name for s in self.r.specs()}, {"selam", "tehlikeli"})
    def test_tool_exception_does_not_crash(self):
        @tool("patlar", "hata", {"type": "object", "properties": {}})
        def patlar(): raise RuntimeError("x")
        self.assertFalse(ToolRegistry(patlar).run(ToolCall("patlar", {}), lambda p: True).ok)
