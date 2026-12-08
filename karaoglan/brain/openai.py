from __future__ import annotations
import json
from .base import Message, ToolSpec, ToolCall, Reply, ProviderError, system_prompt_for, conversation_messages, tool_text, http_post_json


class OpenAIProvider:
    """OpenAI Chat Completions provider; uses the official API over HTTPS."""
    name = "openai"

    def __init__(self, api_key: str | None, model: str = "gpt-4.1-mini", http_post=None):
        self.api_key, self.model, self._post = api_key, model, http_post or http_post_json

    def complete(self, messages: list[Message], tools: list[ToolSpec]) -> Reply:
        if not self.api_key:
            raise ProviderError("OpenAI API anahtarı kayıtlı değil.")
        body = {
            "model": self.model,
            "messages": [{"role": "system", "content": system_prompt_for(messages)}] +
                        [{"role": "assistant" if m.role == "assistant" else "user", "content": tool_text(m)}
                         for m in conversation_messages(messages)],
        }
        if tools:
            body["tools"] = [{
                "type": "function",
                "function": {"name": t.name, "description": t.description, "parameters": t.params},
            } for t in tools]
            body["tool_choice"] = "auto"
        data = self._post(
            "https://api.openai.com/v1/chat/completions",
            {"Authorization": f"Bearer {self.api_key}"},
            body,
        )
        try:
            msg = data["choices"][0]["message"]
            calls = msg.get("tool_calls") or []
            if calls:
                fn = calls[0]["function"]
                return Reply("", ToolCall(fn["name"], json.loads(fn.get("arguments") or "{}")))
            return Reply(msg.get("content") or "", None)
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise ProviderError("OpenAI beklenmeyen yanıt verdi.") from exc
