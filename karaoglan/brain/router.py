from __future__ import annotations

import re

from .base import LLMProvider, Message, ToolSpec, Reply, ProviderError, AllProvidersFailed


class Router:
    """NVIDIA NIM ana sohbet motoru; OpenAI ve Gemini yedek, Groq işlem planlayıcısıdır."""

    def __init__(self, providers: list[LLMProvider]):
        self.providers = providers
        self.speaker = next((p for p in providers if p.name == "nvidia"), None)
        self.fallbacks = [
            p for p in providers
            if p is not self.speaker and p.name != "groq"
        ]
        self.worker = next((p for p in providers if p.name == "groq"), None)

    def should_plan_tool(self, messages: list[Message]) -> bool:
        """Skip the extra planner round-trip for ordinary conversation."""
        latest_user = next((m.content for m in reversed(messages) if m.role == "user"), "")
        text = " ".join(latest_user.casefold().split())
        cues = (
            "cmd", "komut istemi", "terminal", "uygulama", "not defteri", "hesap makinesi",
            "ekran görüntüsü", "screenshot", "dosya", "klasör", "cpu", "ram", "disk",
            "sistem durumu", "bilgisayar", "pc ", "ses seviyesi", "ses düzeyi",
            "sesi kıs", "sesi aç", "ipconfig", "ip adresi", "ping ", "internet bağlantısı",
            "wi-fi", "wifi", "android cihaz", "uykuya al", "uyut", "kapat", "uyan",
            "yeniden başlat",
        )
        action_words = {
            "aç", "açar", "açsana", "açabilir", "başlat", "başlatır",
            "çalıştır", "çalıştırır", "kapat", "kapatır", "uyut", "uyandır",
            "listele", "ping",
        }
        words = set(re.findall(r"[a-zçğıöşü0-9]+", text))
        return any(cue in text for cue in cues) or bool(words & action_words)

    def complete(self, messages: list[Message], tools: list[ToolSpec] | None = None) -> Reply:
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
        if not tools:
            return None
        if self.worker is None:
            raise ProviderError("Groq işlem motoru yapılandırılmamış.")
        reply = self.worker.complete(messages, tools)
        return reply if reply.tool_call else None


def build_router(settings, secret_getter) -> Router:
    from .nvidia import NvidiaProvider
    from .openai import OpenAIProvider
    from .gemini import GeminiProvider
    from .groq import GroqProvider

    models = settings.models
    providers = [
        NvidiaProvider(secret_getter("nvidia"), models.get("nvidia", "meta/llama-3.3-70b-instruct")),
        OpenAIProvider(secret_getter("openai"), models.get("openai", "gpt-4.1-mini")),
        GeminiProvider(secret_getter("gemini"), models.get("gemini", "gemini-flash-latest")),
        GroqProvider(secret_getter("groq"), models.get("groq", "openai/gpt-oss-20b")),
    ]
    return Router(providers)
