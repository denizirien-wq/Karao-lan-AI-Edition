import unittest
from karaoglan.brain.base import Message, Reply, ProviderError, AllProvidersFailed
from karaoglan.brain.router import Router

class Fake:
    def __init__(self, name, reply=None, error=None): self.name, self.reply, self.error, self.calls = name, reply, error, 0
    def complete(self, messages, tools):
        self.calls += 1
        if self.error: raise self.error
        return self.reply

M = [Message("user", "selam")]
class RouterTests(unittest.TestCase):
    def test_uses_first_provider_when_ok(self):
        a, b = Fake("a", Reply("A", None)), Fake("b", Reply("B", None))
        self.assertEqual(Router([a, b]).complete(M, []).text, "A"); self.assertEqual(b.calls, 0)
    def test_falls_back_on_provider_error(self):
        self.assertEqual(Router([Fake("a", error=ProviderError("x")), Fake("b", Reply("B", None))]).complete(M, []).text, "B")
    def test_rate_limit_falls_back(self):
        self.assertEqual(Router([Fake("a", error=ProviderError("HTTP 429 kota doldu")), Fake("b", Reply("B", None))]).complete(M, []).text, "B")
    def test_all_fail_raises(self):
        with self.assertRaises(AllProvidersFailed):
            Router([Fake("a", error=ProviderError("x")), Fake("b", error=ProviderError("y"))]).complete(M, [])
    def test_missing_key_skips_provider(self):
        from karaoglan.brain.groq import GroqProvider
        nokey = GroqProvider(api_key=None, model="m")
        self.assertEqual(Router([nokey, Fake("b", Reply("B", None))]).complete(M, []).text, "B")

    def test_groq_is_not_used_for_chat_fallback(self):
        groq = Fake("groq", Reply("Groq sohbet yanıtı", None))
        with self.assertRaises(AllProvidersFailed):
            Router([groq]).complete(M, [])
        self.assertEqual(groq.calls, 0)

    def test_groq_remains_available_for_tool_planning(self):
        groq = Fake("groq", Reply("plan", None))
        router = Router([groq])
        self.assertIsNone(router.plan_tool(M, [object()]))
        self.assertEqual(groq.calls, 1)
