from __future__ import annotations

from .base import LLMProvider, Message, ToolSpec, Reply, ProviderError, AllProvidersFailed


class Router:
    """OpenAI ana sohbet motoru; Gemini yedek, Groq araç planlayıcı ve son yedektir."""

    def __init__(self, providers: list[LLMProvider]):
        self.providers = providers
        self.speaker = next((p for p in providers if p.name == "openai"), None)
        self.fallbacks = [p for p in providers if p.name in ("gemini", "groq")]
        self.worker = next((p for p in providers if p.name == "groq"), None)

    def complete(self, messages: list[Message], tools: list[ToolSpec] | None = None) -> Reply:
        # Kullanıcıya yanıt önce OpenAI'dan istenir; hata olursa Gemini, sonra Groq denenir.
        ordered = ([self.speaker] if self.speaker else []) + self.fallbacks
        errors: list[str] = []
        for provider in ordered:
            try:
                return provider.complete(messages, [])
            except ProviderError as exc:
                errors.append(f"{provider.name}: {exc}")
        detail = " | ".join(errors) if errors else "Hiçbir sohbet sağlayıcısı yapılandırılmamış."
        raise AllProvidersFailed(f"Tüm sohbet sağlayıcıları başarısız: {detail}")

    def plan_tool(self, messages: list[Message], tools: list[ToolSpec]) -> Reply | None:
        # Groq'un metin yanıtı kullanıcıya gösterilmez; yalnızca araç çağrısı kullanılır.
        if not tools:
            return None
        if self.worker is None:
            raise ProviderError("Groq işlem motoru yapılandırılmamış.")
        reply = self.worker.complete(messages, tools)
        return reply if reply.tool_call else None


def build_router(settings, secret_getter) -> Router:
    from .openai import OpenAIProvider
    from .gemini import GeminiProvider
    from .groq import GroqProvider

    models = settings.models
    providers = [
        OpenAIProvider(secret_getter("openai"), models.get("openai", "gpt-4.1-mini")),
        GeminiProvider(secret_getter("gemini"), models.get("gemini", "gemini-flash-latest")),
        GroqProvider(secret_getter("groq"), models.get("groq", "openai/gpt-oss-20b")),
    ]
    return Router(providers)
