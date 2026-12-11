from __future__ import annotations
import json
from .base import Message, ToolSpec, ToolCall, Reply, ProviderError, system_prompt_for, conversation_messages, tool_text, http_post_json


class NvidiaProvider:
    """NVIDIA-hosted NIM API Catalog provider (OpenAI-compatible Chat Completions)."""
    name = "nvidia"
    endpoint = "https://integrate.api.nvidia.com/v1/chat/completions"

    def __init__(self, api_key: str | None, model: str = "deepseek-ai/deepseek-v4-flash", http_post=None):
        self.api_key, self.model, self._post = api_key, model, http_post or http_post_json

    def complete(self, messages: list[Message], tools: list[ToolSpec]) -> Reply:
        if not self.api_key:
            raise ProviderError("NVIDIA NIM API anahtarı kayıtlı değil.")
        body = {
            "model": self.model,
            "messages": [{"role": "system", "content": system_prompt_for(messages)}] +
                        [{"role": "assistant" if m.role == "assistant" else "user", "content": tool_text(m)}
                         for m in conversation_messages(messages)],
            "temperature": 0.6,
            "max_tokens": 2048,
        }
        if tools:
            body["tools"] = [{
                "type": "function",
                "function": {"name": t.name, "description": t.description, "parameters": t.params},
            } for t in tools]
            body["tool_choice"] = "auto"
        data = self._post(
            self.endpoint,
            {"Authorization": f"Bearer {self.api_key}"},
            body,
            timeout=90.0,
        )
        try:
            msg = data["choices"][0]["message"]
            calls = msg.get("tool_calls") or []
            if calls:
                fn = calls[0]["function"]
                return Reply("", ToolCall(fn["name"], json.loads(fn.get("arguments") or "{}")))
            return Reply(msg.get("content") or "", None)
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise ProviderError("NVIDIA NIM beklenmeyen yanıt verdi.") from exc
