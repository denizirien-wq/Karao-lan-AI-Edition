from __future__ import annotations
from .base import LLMProvider, Message, ToolSpec, Reply, ProviderError, AllProvidersFailed

class Router:
    def __init__(self, providers: list[LLMProvider]):
        self.providers = providers
    def complete(self, messages: list[Message], tools: list[ToolSpec]) -> Reply:
        errors = []
        for p in self.providers:
            try:
                return p.complete(messages, tools)
            except ProviderError as e:
                errors.append(f"{p.name}: {e}")
        raise AllProvidersFailed("; ".join(errors) or "sağlayıcı yok")

def build_router(settings, secret_getter) -> Router:
    from .gemini import GeminiProvider
    from .groq import GroqProvider
    classes = {"gemini": GeminiProvider, "groq": GroqProvider}
    return Router([classes[n](secret_getter(n), settings.models.get(n, "")) for n in settings.provider_order if n in classes])
