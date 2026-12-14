from __future__ import annotations

from .base import LLMProvider, Message, ToolSpec, Reply, ProviderError, AllProvidersFailed
import time


class Router:
    """Yapılandırılmış sağlayıcı sırasıyla sohbet ve araç çağrısı yedeklemesi."""

    def __init__(self, providers: list[LLMProvider]):
        self.providers = providers
        self.speaker = next((p for p in providers if p.name != "groq"), providers[0] if providers else None)
        self.fallbacks = [p for p in providers if p is not self.speaker]
        self.worker = next((p for p in providers if p.name == "groq"), None)
        self.last_provider = None
        self.last_tool_provider = None
        self.provider_status = {
            p.name: {"state": "hazır", "latency_ms": None, "error": ""}
            for p in providers
        }

    @staticmethod
    def _has_key(provider) -> bool:
        key = getattr(provider, "api_key", "present")
        return key is not None and (not isinstance(key, str) or bool(key.strip()))

    def _mark_missing_keys(self) -> None:
        for provider in self.providers:
            if not self._has_key(provider):
                self.provider_status[provider.name] = {
                    "state": "anahtar yok",
                    "latency_ms": None,
                    "error": "API anahtarı kayıtlı değil",
                }

    def complete(self, messages: list[Message], tools: list[ToolSpec] | None = None) -> Reply:
        ordered = ([self.speaker] if self.speaker else []) + self.fallbacks
        errors: list[str] = []
        self._mark_missing_keys()
        for provider in ordered:
            if not self._has_key(provider):
                continue
            started = time.perf_counter()
            try:
                reply = provider.complete(messages, [])
                self.last_provider = provider.name
                self.provider_status[provider.name] = {
                    "state": "aktif",
                    "latency_ms": round((time.perf_counter() - started) * 1000),
                    "error": "",
                }
                return reply
            except ProviderError as exc:
                self.provider_status[provider.name] = {
                    "state": "hata",
                    "latency_ms": round((time.perf_counter() - started) * 1000),
                    "error": str(exc)[:240],
                }
                errors.append(f"{provider.name}: {exc}")
        detail = " | ".join(errors) if errors else "Kullanılabilir API anahtarı olan sohbet sağlayıcısı yok."
        raise AllProvidersFailed(f"Tüm sohbet sağlayıcıları başarısız: {detail}")

    def plan_tool(self, messages: list[Message], tools: list[ToolSpec]) -> Reply | None:
        """Önce Groq'u, başarısızsa diğer yapılandırılmış sağlayıcıları dener."""
        if not tools:
            return None
        ordered = ([self.worker] if self.worker else []) + [
            p for p in self.providers if p is not self.worker
        ]
        errors: list[str] = []
        self._mark_missing_keys()
        for provider in ordered:
            if provider is None or not self._has_key(provider):
                continue
            started = time.perf_counter()
            try:
                reply = provider.complete(messages, tools)
                elapsed = round((time.perf_counter() - started) * 1000)
                if reply.tool_call:
                    self.last_tool_provider = provider.name
                    self.provider_status[provider.name] = {
                        "state": "aktif (araç)",
                        "latency_ms": elapsed,
                        "error": "",
                    }
                    return reply
                self.provider_status[provider.name] = {
                    "state": "araç çağrısı üretmedi",
                    "latency_ms": elapsed,
                    "error": "",
                }
            except ProviderError as exc:
                self.provider_status[provider.name] = {
                    "state": "hata",
                    "latency_ms": round((time.perf_counter() - started) * 1000),
                    "error": str(exc)[:240],
                }
                errors.append(f"{provider.name}: {exc}")
        if errors:
            raise ProviderError("Araç planlayıcıları başarısız: " + " | ".join(errors))
        return None


def build_router(settings, secret_getter) -> Router:
    from .nvidia import NvidiaProvider
    from .deepseek import DeepSeekProvider
    from .openai import OpenAIProvider
    from .gemini import GeminiProvider
    from .groq import GroqProvider

    models = settings.models
    available = {
        "nvidia": NvidiaProvider(secret_getter("nvidia"), models.get("nvidia", "nvidia/nemotron-3.5-bolt-e4b")),
        "openai": OpenAIProvider(secret_getter("openai"), models.get("openai", "gpt-4.1-mini")),
        "gemini": GeminiProvider(secret_getter("gemini"), models.get("gemini", "gemini-flash-latest")),
        "groq": GroqProvider(secret_getter("groq"), models.get("groq", "openai/gpt-oss-20b")),
    }
    deepseek_key = secret_getter("deepseek")
    if deepseek_key:
        available["deepseek"] = DeepSeekProvider(deepseek_key, models.get("deepseek", "deepseek-flash"))

    configured = [name for name in settings.provider_order if name in available]
    ordered_names = configured + [name for name in available if name not in configured]
    return Router([available[name] for name in ordered_names])
