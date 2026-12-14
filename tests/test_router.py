import unittest
from karaoglan.brain.base import Message, Reply, ProviderError, AllProvidersFailed, ToolSpec, ToolCall
from karaoglan.brain.router import Router

class Fake:
    def __init__(self, name, reply=None, error=None, api_key="present"):
        self.name, self.reply, self.error, self.calls, self.api_key = name, reply, error, 0, api_key
    def complete(self, messages, tools):
        self.calls += 1
        if self.error:
            raise self.error
        return self.reply

M = [Message("user", "selam")]
SPEC = [ToolSpec("ping", "test", {"type": "object", "properties": {}})]

class RouterTests(unittest.TestCase):
    def test_uses_first_provider_when_ok(self):
        a, b = Fake("a", Reply("A", None)), Fake("b", Reply("B", None))
        self.assertEqual(Router([a, b]).complete(M, []).text, "A")
        self.assertEqual(b.calls, 0)

    def test_falls_back_on_provider_error(self):
        self.assertEqual(Router([Fake("a", error=ProviderError("x")), Fake("b", Reply("B", None))]).complete(M, []).text, "B")

    def test_rate_limit_falls_back(self):
        self.assertEqual(Router([Fake("a", error=ProviderError("HTTP 429 kota doldu")), Fake("b", Reply("B", None))]).complete(M, []).text, "B")

    def test_all_fail_raises(self):
        with self.assertRaises(AllProvidersFailed):
            Router([Fake("a", error=ProviderError("x")), Fake("b", error=ProviderError("y"))]).complete(M, [])

    def test_missing_key_skips_provider(self):
        nokey = Fake("groq", error=ProviderError("anahtar yok"), api_key=None)
        self.assertEqual(Router([nokey, Fake("b", Reply("B", None))]).complete(M, []).text, "B")
        self.assertEqual(nokey.calls, 0)

    def test_empty_key_skips_provider(self):
        nokey = Fake("a", error=ProviderError("anahtar yok"), api_key=" ")
        self.assertEqual(Router([nokey, Fake("b", Reply("B", None))]).complete(M, []).text, "B")
        self.assertEqual(nokey.calls, 0)

    def test_tool_planner_falls_back_when_groq_fails(self):
        groq = Fake("groq", error=ProviderError("HTTP 403"))
        nvidia = Fake("nvidia", Reply("", ToolCall("ping", {})))
        router = Router([nvidia, groq])
        result = router.plan_tool(M, SPEC)
        self.assertEqual(result.tool_call.name, "ping")
        self.assertEqual(router.last_tool_provider, "nvidia")

    def test_tool_planner_skips_text_only_provider(self):
        groq = Fake("groq", Reply("Sadece metin", None))
        nvidia = Fake("nvidia", Reply("", ToolCall("ping", {})))
        router = Router([nvidia, groq])
        result = router.plan_tool(M, SPEC)
        self.assertEqual(result.tool_call.name, "ping")

    def test_tool_planner_returns_none_when_no_provider_calls_tool(self):
        router = Router([Fake("groq", Reply("Merhaba", None))])
        self.assertIsNone(router.plan_tool(M, SPEC))
