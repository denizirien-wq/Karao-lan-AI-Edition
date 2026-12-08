from __future__ import annotations
from .base import LLMProvider, Message, ToolSpec, Reply, ProviderError, AllProvidersFailed


class Router:
    """Gemini konuşma motoru; Groq yalnızca araç/işlem planlayıcısıdır."""
    def __init__(self, providers: list[LLMProvider]):
        self.providers = providers
        self.speaker = next((p for p in providers if p.name == "gemini"), None)
        self.worker = next((p for p in providers if p.name == "groq"), None)

    def complete(self, messages: list[Message], tools: list[ToolSpec] | None = None) -> Reply:
        # Kullanıcıya verilecek doğal dil yanıtlarını daima Gemini üretir.
        if self.speaker is None:
            raise AllProvidersFailed("Gemini konuşma sağlayıcısı yapılandırılmamış.")
        try:
            return self.speaker.complete(messages, [])
        except ProviderError as exc:
            raise AllProvidersFailed(f"Gemini: {exc}") from exc

    def plan_tool(self, messages: list[Message], tools: list[ToolSpec]) -> Reply | None:
        # Groq'un metin yanıtı kullanıcıya gösterilmez; yalnızca yapılandırılmış araç çağrısı kullanılır.
        if self.worker is None:
            raise ProviderError("Groq işlem motoru yapılandırılmamış.")
        if not tools:
            return None
        reply = self.worker.complete(messages, tools)
        return reply if reply.tool_call else None


def build_router(settings, secret_getter) -> Router:
    from .gemini import GeminiProvider
    from .groq import GroqProvider
    models = settings.models
    providers = [
        GeminiProvider(secret_getter("gemini"), models.get("gemini", "gemini-flash-latest")),
        GroqProvider(secret_getter("groq"), models.get("groq", "openai/gpt-oss-20b")),
    ]
    return Router(providers)
