from __future__ import annotations
from dataclasses import dataclass
from typing import Literal, Protocol

@dataclass
class Message:
    role: Literal["system", "user", "assistant", "tool"]
    content: str

@dataclass
class ToolSpec:
    name: str
    description: str
    params: dict

@dataclass
class ToolCall:
    name: str
    args: dict

@dataclass
class Reply:
    text: str
    tool_call: ToolCall | None = None

class ProviderError(Exception): ...
class AllProvidersFailed(Exception): ...

class LLMProvider(Protocol):
    name: str
    def complete(self, messages: list[Message], tools: list[ToolSpec]) -> Reply: ...

SYSTEM_PROMPT = ("Sen Karaoğlan'sın; profesyonel, nazik ve özgüvenli bir Türkçe dijital sekretersin. Kullanıcıya saygılı hitap et, kısa ve net yanıt ver. "
                 "Yalnızca sana verilen araçları kullan; olmayan bir araç uydurma.")

def system_prompt_for(messages: list[Message]) -> str:
    """Build provider system instructions, including temporary session-only modes."""
    extra = [m.content for m in messages if m.role == "system" and m.content.strip()]
    return SYSTEM_PROMPT + ("\n\n" + "\n\n".join(extra) if extra else "")


def conversation_messages(messages: list[Message]) -> list[Message]:
    return [m for m in messages if m.role != "system"]


def tool_text(m: Message) -> str:
    return f"[araç sonucu] {m.content}" if m.role == "tool" else m.content

def http_post_json(url: str, headers: dict, body: dict, timeout: float = 25.0) -> dict:
    """POST JSON; retry temporary 503 overloads and preserve safe diagnostics."""
    import json, time, urllib.request, urllib.error
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", **headers},
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 503 and attempt < 2:
                time.sleep(1.0 * (2 ** attempt))
                continue
            if e.code == 503:
                raise ProviderError(
                    "HTTP 503 / UNAVAILABLE: Gemini sunucusu şu anda aşırı yoğun. "
                    "Bu API anahtarının yanlış olduğu anlamına gelmez; kısa süre sonra yeniden dene. "
                    "Yapılandırılmışsa başka bir sohbet sağlayıcısına otomatik geçiş denenecek."
                ) from e
            try:
                detail = e.read().decode("utf-8", errors="replace")[:1200]
            except Exception:
                detail = ""
            if e.code == 403 and ("1010" in detail or "cloudflare" in detail.lower()):
                raise ProviderError(
                    "HTTP 403 / Cloudflare 1010: İstek Cloudflare güvenlik filtresince engellendi. "
                    "API anahtarı yanlış olmak zorunda değil. Groq Console'da anahtar/proje durumunu "
                    "kontrol et; farklı ağda dene ve sürerse Groq desteğine Ray ID ile başvur."
                ) from e
            suffix = f": {detail}" if detail else ""
            raise ProviderError(f"HTTP {e.code}{suffix}") from e
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
            if isinstance(e, TimeoutError) or "timed out" in str(e).lower():
                raise ProviderError(f"Yanıt zaman aşımına uğradı ({timeout:.0f} sn). Sunucu geç yanıt verdi veya bağlantı yavaş.") from e
            raise ProviderError(f"Bağlantı hatası: {e}") from e
    raise ProviderError("HTTP 503: Servis geçici olarak yoğun. Biraz sonra tekrar dene.")
