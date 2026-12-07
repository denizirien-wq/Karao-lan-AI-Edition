import unittest
from karaoglan.brain.base import Message, ToolSpec, ProviderError
from karaoglan.brain.gemini import GeminiProvider
from karaoglan.brain.groq import GroqProvider

SPEC = ToolSpec("sistem_durumu", "PC durumu", {"type": "object", "properties": {}})
class ProviderTests(unittest.TestCase):
    def test_gemini_text_and_tool_call(self):
        p = GeminiProvider("k", "m", http_post=lambda u, h, b: {"candidates": [{"content": {"parts": [{"text": "merhaba"}]}}]})
        self.assertEqual(p.complete([Message("user", "x")], [SPEC]).text, "merhaba")
        p = GeminiProvider("k", "m", http_post=lambda u, h, b: {"candidates": [{"content": {"parts": [{"functionCall": {"name": "sistem_durumu", "args": {}}}]}}]})
        self.assertEqual(p.complete([Message("user", "x")], [SPEC]).tool_call.name, "sistem_durumu")
    def test_groq_tool_call_arguments_parsed(self):
        resp = {"choices": [{"message": {"content": None, "tool_calls": [{"function": {"name": "ping", "arguments": "{\"host\": \"1.1.1.1\"}"}}]}}]}
        p = GroqProvider("k", "m", http_post=lambda u, h, b: resp)
        self.assertEqual(p.complete([Message("user", "x")], []).tool_call.args, {"host": "1.1.1.1"})
    def test_http_failure_becomes_provider_error(self):
        def boom(u, h, b): raise ProviderError("HTTP 429")
        with self.assertRaises(ProviderError): GroqProvider("k", "m", http_post=boom).complete([Message("user", "x")], [])
    def test_malformed_response_is_provider_error(self):
        with self.assertRaises(ProviderError): GeminiProvider("k", "m", http_post=lambda u, h, b: {}).complete([Message("user", "x")], [])
