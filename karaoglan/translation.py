from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request


DEEPL_FREE_URL = "https://api-free.deepl.com/v2/translate"


class DeepLError(RuntimeError):
    pass


def translate_text(text: str, target_lang: str, api_key: str, source_lang: str | None = None) -> str:
    """Translate text through DeepL API Free. The key is never logged or included in errors."""
    if not api_key or not api_key.strip():
        raise DeepLError("DeepL API Free anahtarı kayıtlı değil.")
    if not text.strip():
        raise DeepLError("Çevrilecek metin boş.")
    target = target_lang.strip().upper()
    if not target or len(target) > 8 or not target.isalpha():
        raise DeepLError("Hedef dil kodu geçersiz. Örnek: TR, EN, DE, RU.")
    form = {"text": text, "target_lang": target}
    if source_lang and source_lang.strip():
        form["source_lang"] = source_lang.strip().upper()
    data = urllib.parse.urlencode(form).encode("utf-8")
    request = urllib.request.Request(
        DEEPL_FREE_URL,
        data=data,
        headers={
            "Authorization": f"DeepL-Auth-Key {api_key.strip()}",
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": "HUNHAX-Karaoglan/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        # Never expose request headers or the API key.
        if exc.code == 403:
            raise DeepLError("DeepL anahtarı veya hesap erişimi reddedildi. Free API anahtarını kontrol et.") from None
        if exc.code == 456:
            raise DeepLError("DeepL API Free aylık karakter kotası dolmuş.") from None
        if exc.code == 429:
            raise DeepLError("DeepL geçici istek sınırına ulaşıldı. Biraz sonra tekrar dene.") from None
        raise DeepLError(f"DeepL HTTP hatası: {exc.code}") from None
    except urllib.error.URLError as exc:
        raise DeepLError(f"DeepL bağlantı hatası: {exc.reason}") from None
    except (TimeoutError, json.JSONDecodeError):
        raise DeepLError("DeepL yanıtı alınamadı veya zaman aşımına uğradı.") from None
    translations = payload.get("translations") or []
    if not translations or not translations[0].get("text"):
        raise DeepLError("DeepL boş veya beklenmeyen yanıt verdi.")
    return translations[0]["text"]
