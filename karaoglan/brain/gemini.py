from __future__ import annotations
from .base import Message, ToolSpec, ToolCall, Reply, ProviderError, SYSTEM_PROMPT, system_prompt_for, conversation_messages, tool_text, http_post_json

class GeminiProvider:
    name = "gemini"
    def __init__(self, api_key: str | None, model: str, http_post=None):
        self.api_key, self.model, self._post = api_key, model, http_post or http_post_json
    def complete(self, messages: list[Message], tools: list[ToolSpec]) -> Reply:
        if not self.api_key:
            raise ProviderError("Gemini API anahtarı yok")
        body = {"systemInstruction": {"parts": [{"text": system_prompt_for(messages)}]},
                "contents": [{"role": "model" if m.role == "assistant" else "user", "parts": [{"text": tool_text(m)}]} for m in conversation_messages(messages)]}
        if tools:
            decl = []
            for t in tools:
                d = {"name": t.name, "description": t.description}
                if t.params.get("properties"):
                    d["parameters"] = t.params
                decl.append(d)
            body["tools"] = [{"functionDeclarations": decl}]
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        data = self._post(url, {"x-goog-api-key": self.api_key}, body)
        try:
            parts = data["candidates"][0]["content"]["parts"]
        except (KeyError, IndexError, TypeError) as e:
            raise ProviderError("Gemini beklenmeyen yanıt verdi") from e
        for p in parts:
            if "functionCall" in p:
                fc = p["functionCall"]
                return Reply("", ToolCall(fc["name"], dict(fc.get("args") or {})))
        return Reply("".join(p.get("text", "") for p in parts), None)
