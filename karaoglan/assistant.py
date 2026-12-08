from __future__ import annotations
from typing import Callable
import re
from karaoglan.brain.base import Message, AllProvidersFailed, ToolCall
from karaoglan.tools.registry import ToolRegistry
from karaoglan.memory import MemoryStore

MAX_TOOL_HOPS = 3
MAX_HISTORY = 20
OFFLINE = "Şu an hiçbir yapay zekâ servisine ulaşamıyorum. İnternetini ve API anahtarlarını kontrol eder misin?"

class Assistant:
    def __init__(self, router, registry: ToolRegistry, confirm: Callable[[str], bool]):
        self.router, self.registry, self.confirm = router, registry, confirm
        self.history: list[Message] = []
        self.memory = MemoryStore()
        self.memory_enabled = True
        self.private_mode_enabled = False
        self.active_character = "hancock"
    def handle(self, text: str) -> str:
        if not text.strip():
            return ""
        normalized = " ".join(text.casefold().replace(",", " ").replace(".", " ").split())
        if normalized in {"uyu", "karaoğlan uyu", "karaoglan uyu", "bilgisayarı uyu", "bilgisayarı uykuya al", "pc uykuya al"}:
            result = self.registry.run(ToolCall("guc_islemi", {"islem": "sleep"}), self.confirm)
            return result.text
        if normalized in {"uyan", "karaoğlan uyan", "karaoglan uyan", "bilgisayarı uyandır", "pc yi uyandır"}:
            return "Buradayım. Bilgisayar uyku modundaysa önce güç düğmesi veya desteklenen klavye/fare ile uyandırmalısın; uyku sırasında mikrofonum çalışamaz."
        command = text.strip()
        lower = command.casefold()
        # Temel uygulama açma komutları yapay zekâ servisine bağlı kalmasın.
        app_match = re.fullmatch(r"(?:lütfen\\s+)?(.+?)\\s+(?:uygulamasını\\s+)?(?:aç|başlat|çalıştır)", lower)
        if app_match:
            app_name = app_match.group(1).strip(" '’\\\"")
            aliases = {
                "hesap makinesi": "hesap makinesi", "hesap makinesini": "hesap makinesi",
                "not defteri": "not defteri", "not defterini": "not defteri",
                "dosya gezgini": "dosya gezgini", "dosya gezginini": "dosya gezgini",
                "görev yöneticisi": "görev yöneticisi", "görev yöneticisini": "görev yöneticisi",
                "chrome": "chrome", "google chrome": "chrome", "edge": "edge", "steam": "steam"
            }
            app_name = aliases.get(app_name, app_name)
            allowed = {"hesap makinesi", "not defteri", "dosya gezgini", "görev yöneticisi", "chrome", "edge", "steam"}
            if app_name in allowed:
                result = self.registry.run(ToolCall("uygulama_ac", {"ad": app_name}), self.confirm)
                return result.text
        if lower.startswith("bunu hatırla:") or lower.startswith("bunu hatirla:"):
            fact = command.split(":", 1)[1].strip()
            if not self.memory_enabled:
                return "Gizli Modda kalıcı hafızaya kayıt yapmıyorum."
            return "Bunu hafızama kaydettim." if self.memory.remember(fact) else "Bu bilgi boş, çok uzun veya zaten kayıtlı."
        if lower.startswith("bunu unut:"):
            fact = command.split(":", 1)[1].strip()
            if not self.memory_enabled:
                return "Gizli Modda kalıcı hafızaya erişmiyorum."
            return "Bu bilgiyi hafızamdan sildim." if self.memory.forget(fact) else "Bu bilgi hafızamda bulunamadı."
        if lower in {"hafızamı göster", "hafizami goster", "hafızanda ne var?", "hafizanda ne var?"}:
            if not self.memory_enabled:
                return "Gizli Modda hafızaya erişim kapalı."
            facts = self.memory.list_facts()
            return "Kayıtlı bilgiler:\n" + "\n".join(f"• {f}" for f in facts) if facts else "Henüz kayıtlı bir bilgi yok."
        if self.memory_enabled:
            facts = self.memory.list_facts()
            if facts:
                text = "[Kullanıcının açıkça kaydettiği hafıza bilgileri — yalnızca ilgili olduğunda kullan]:\n" + "\n".join(f"- {f}" for f in facts) + "\n\nKullanıcı mesajı: " + text
        self.history.append(Message("user", text))
        try:
            answer = self._loop()
        except AllProvidersFailed as e:
            # Keep the friendly offline message, but include provider-level diagnostics.
            # Provider errors are sanitized in the HTTP layer; API keys are never printed.
            detail = str(e).strip()
            if detail:
                answer = (OFFLINE + "\n\nTanılama: " + detail[:1800])
            else:
                answer = OFFLINE
        self.history.append(Message("assistant", answer))
        del self.history[:-MAX_HISTORY]
        return answer
    def _loop(self) -> str:
        specs = self.registry.specs()
        for _ in range(MAX_TOOL_HOPS):
            mode_instructions = []
            if self.active_character == "hancock":
                mode_instructions.append("Karakterin Hancock: kendinden emin, zarif, zeki ve sıcak bir Türkçe üslup kullan. Kullanıcı karakter adını söylediğinde bu karakter kimliğini koru.")
            elif self.active_character == "benyamin":
                mode_instructions.append("Karakterin Benyamin: sakin, ağırbaşlı, esprili ve güvenilir bir Türkçe üslup kullan.")
            if self.private_mode_enabled:
                mode_instructions.append(
                    "GİZLİ MOD AÇIK: Bu oturum özel ve geçicidir. Kullanıcıyla yetişkinler arasındaki "
                    "romantik ilişkiler, flört, cinsellik, cinsel sağlık, rıza, sınırlar, korunma ve yakınlık "
                    "konularını yargılamadan, açık ama grafik olmayan ve bilgilendirici bir dille konuşabilirsin. "
                    "Erotik rol yapma veya açık cinsel eylem betimleme yapma. Her durumda yetişkinlik, karşılıklı "
                    "rıza, güvenlik ve saygıyı esas al. Bu oturuma ait hiçbir bilgiyi kalıcı hafızaya kaydetme."
                )
                if self.active_character == "hancock":
                    mode_instructions.append(
                        "Gizli Modda Hancock daha samimi, romantik ve flörtöz olabilir; ancak kullanıcının "
                        "sınırlarına saygı göster, baskı kurma ve açık cinsel betimlemeye geçme."
                    )
            request_messages = ([Message("system", "\n".join(mode_instructions))] if mode_instructions else []) + self.history
            reply = self.router.complete(request_messages, specs)
            if not reply.tool_call:
                return reply.text
            res = self.registry.run(reply.tool_call, self.confirm)
            self.history.append(Message("assistant", f"[araç çağrısı] {reply.tool_call.name} {reply.tool_call.args}"))
            self.history.append(Message("tool", res.text))
        return self.router.complete(self.history, []).text or "İşlem tamamlandı."
