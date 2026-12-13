from __future__ import annotations

from .base import LLMProvider, Message, ToolSpec, Reply, ProviderError, AllProvidersFailed
import time


class Router:
    """NVIDIA NIM ana sohbet motoru; OpenAI ve Gemini yedek, Groq işlem planlayıcısıdır."""

    def __init__(self, providers: list[LLMProvider]):
        self.providers = providers
        self.speaker = next((p for p in providers if p.name == "nvidia"), providers[0] if providers else None)
        self.fallbacks = [p for p in providers if p is not self.speaker]
        self.worker = next((p for p in providers if p.name == "groq"), None)
        self.last_provider = None
        self.provider_status = {p.name: {"state": "hazır", "latency_ms": None, "error": ""} for p in providers}

    def complete(self, messages: list[Message], tools: list[ToolSpec] | None = None) -> Reply:
        ordered = ([self.speaker] if self.speaker else []) + self.fallbacks
        errors: list[str] = []
        for provider in ordered:
            if getattr(provider, "api_key", "present") is None:
                self.provider_status[provider.name] = {"state": "anahtar yok", "latency_ms": None, "error": "API anahtarı kayıtlı değil"}
                continue
            started = time.perf_counter()
            try:
                reply = provider.complete(messages, [])
                self.last_provider = provider.name
                self.provider_status[provider.name] = {"state": "aktif", "latency_ms": round((time.perf_counter()-started)*1000), "error": ""}
                return reply
            except ProviderError as exc:
                self.provider_status[provider.name] = {"state": "hata", "latency_ms": round((time.perf_counter()-started)*1000), "error": str(exc)[:180]}
                errors.append(f"{provider.name}: {exc}")
        detail = " | ".join(errors) if errors else "Hiçbir sohbet sağlayıcısı yapılandırılmamış."
        raise AllProvidersFailed(f"Tüm sohbet sağlayıcıları başarısız: {detail}")

    def plan_tool(self, messages: list[Message], tools: list[ToolSpec]) -> Reply | None:
        if not tools:
            return None
        if self.worker is None:
            raise ProviderError("Groq işlem motoru yapılandırılmamış.")
        reply = self.worker.complete(messages, tools)
        return reply if reply.tool_call else None


def build_router(settings, secret_getter) -> Router:
    from .nvidia import NvidiaProvider
    from .deepseek import DeepSeekProvider
    from .openai import OpenAIProvider
    from .gemini import GeminiProvider
    from .groq import GroqProvider

    models = settings.models
    providers = [NvidiaProvider(secret_getter("nvidia"), models.get("nvidia", "meta/llama-3.3-70b-instruct"))]
    deepseek_key = secret_getter("deepseek")
    if deepseek_key:
        providers.append(DeepSeekProvider(deepseek_key, models.get("deepseek", "deepseek-flash")))
    providers.extend([
        OpenAIProvider(secret_getter("openai"), models.get("openai", "gpt-4.1-mini")),
        GeminiProvider(secret_getter("gemini"), models.get("gemini", "gemini-flash-latest")),
        GroqProvider(secret_getter("groq"), models.get("groq", "openai/gpt-oss-20b")),
    ])
    return Router(providers)
