from karaoglan.brain.deepseek import DeepSeekProvider
from karaoglan.brain.base import Message, ToolSpec, ToolCall


def test_deepseek_sends_openai_compatible_request():
    seen = {}
    def fake_post(url, headers, body):
        seen.update(url=url, headers=headers, body=body)
        return {"choices": [{"message": {"content": "Merhaba"}}]}

    provider = DeepSeekProvider("test-key", http_post=fake_post)
    reply = provider.complete([Message("user", "Selam")], [])
    assert reply.text == "Merhaba"
    assert seen["url"] == "https://api.deepseek.com/chat/completions"
    assert seen["headers"]["Authorization"] == "Bearer test-key"
    assert seen["body"]["model"] == "deepseek-flash"


def test_deepseek_parses_tool_calls():
    def fake_post(url, headers, body):
        return {"choices": [{"message": {"tool_calls": [{
            "function": {"name": "open_app", "arguments": "{\"app\": \"notepad\"}"}
        }]}}]}
    provider = DeepSeekProvider("test-key", http_post=fake_post)
    reply = provider.complete([Message("user", "Not defterini aç")],
                              [ToolSpec("open_app", "Open app", {"type": "object"})])
    assert isinstance(reply.tool_call, ToolCall)
    assert reply.tool_call.name == "open_app"
    assert reply.tool_call.args == {"app": "notepad"}
