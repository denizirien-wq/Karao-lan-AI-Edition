import unittest
from karaoglan.assistant import Assistant
from karaoglan.brain.base import Reply, ToolCall, AllProvidersFailed
from karaoglan.tools.registry import ToolRegistry, tool, ToolResult

runs = []
@tool("sistem_durumu", "durum", {"type": "object", "properties": {}})
def durum(): runs.append("d"); return ToolResult(True, "CPU %10")
@tool("tehlikeli", "onaylı", {"type": "object", "properties": {}}, needs_confirm=True)
def tehlikeli(): runs.append("t"); return ToolResult(True, "ok")

class ScriptRouter:
    def __init__(self, script): self.script, self.calls = list(script), []
    def complete(self, messages, tools): self.calls.append((len(messages), len(tools))); return self.script.pop(0)
class AlwaysTool:
    def complete(self, messages, tools): return Reply("", ToolCall("sistem_durumu", {})) if tools else Reply("özet", None)
class Dead:
    def complete(self, messages, tools): raise AllProvidersFailed("x")

class AssistantTests(unittest.TestCase):
    def setUp(self): runs.clear()
    def test_tool_call_then_final_answer(self):
        a = Assistant(ScriptRouter([Reply("", ToolCall("sistem_durumu", {})), Reply("İşlemcin rahat.", None)]), ToolRegistry(durum), lambda p: True)
        self.assertEqual(a.handle("bilgisayarım nasıl?"), "İşlemcin rahat."); self.assertEqual(runs, ["d"])
    def test_tool_loop_capped_at_three(self):
        a = Assistant(AlwaysTool(), ToolRegistry(durum), lambda p: True)
        self.assertEqual(a.handle("x"), "özet"); self.assertEqual(len(runs), 3)
    def test_all_providers_failed_returns_turkish_message(self):
        out = Assistant(Dead(), ToolRegistry(durum), lambda p: True).handle("x")
        self.assertIn("ulaşamıyorum", out)
    def test_confirm_prompt_shown_for_dangerous_tool(self):
        prompts = []
        a = Assistant(ScriptRouter([Reply("", ToolCall("tehlikeli", {})), Reply("bitti", None)]), ToolRegistry(tehlikeli), lambda p: prompts.append(p) or False)
        a.handle("yap"); self.assertEqual(len(prompts), 1); self.assertEqual(runs, [])
    def test_history_is_capped(self):
        a = Assistant(ScriptRouter([Reply("a", None)] * 40), ToolRegistry(durum), lambda p: True)
        for _ in range(40): a.handle("x")
        self.assertLessEqual(len(a.history), 20)
    def test_empty_input_ignored(self):
        self.assertEqual(Assistant(Dead(), ToolRegistry(durum), lambda p: True).handle("   "), "")
