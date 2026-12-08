from __future__ import annotations
import json
from .base import Message, ToolSpec, ToolCall, Reply, ProviderError, SYSTEM_PROMPT, system_prompt_for, conversation_messages, tool_text, http_post_json

class GroqProvider:
    name = "groq"
    def __init__(self, api_key: str | None, model: str, http_post=None):
        self.api_key, self.model, self._post = api_key, model, http_post or http_post_json
    def complete(self, messages: list[Message], tools: list[ToolSpec]) -> Reply:
        if not self.api_key:
            raise ProviderError("Groq API anahtarı yok")
        body = {"model": self.model, "messages": [{"role": "system", "content": system_prompt_for(messages)}] +
                [{"role": "assistant" if m.role == "assistant" else "user", "content": tool_text(m)} for m in conversation_messages(messages)]}
        if tools:
            body["tools"] = [{"type": "function", "function": {"name": t.name, "description": t.description,
                                                                "parameters": t.params}} for t in tools]
        data = self._post("https://api.groq.com/openai/v1/chat/completions", {"Authorization": f"Bearer {self.api_key}"}, body)
        try:
            msg = data["choices"][0]["message"]
            calls = msg.get("tool_calls")
            if calls:
                fn = calls[0]["function"]
                return Reply("", ToolCall(fn["name"], json.loads(fn.get("arguments") or "{}")))
            return Reply(msg.get("content") or "", None)
        except (KeyError, IndexError, TypeError, ValueError) as e:
            raise ProviderError("Groq beklenmeyen yanıt verdi") from e
