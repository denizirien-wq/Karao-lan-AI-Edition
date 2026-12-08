from __future__ import annotations
from typing import Callable
import re
from karaoglan.brain.base import Message, AllProvidersFailed, ToolCall, ProviderError
from karaoglan.tools.registry import ToolRegistry
from karaoglan.memory import MemoryStore

MAX_TOOL_HOPS = 3
MAX_HISTORY = 20
OFFLINE = "Şu an Gemini'ye ulaşamıyorum. İnternetini ve Gemini API anahtarını kontrol eder misin."


class Assistant:
    def __init__(self, router, registry: ToolRegistry, confirm: Callable[[str], bool]):
        self.router, self.registry, self.confirm = router, registry, confirm
        self.history: list[Message] = []
        self.memory = MemoryStore()
        self.memory_enabled = True
        self.private_mode_enabled = False
        self.active_character = "hancock"
        self.last_worker_error = ""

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
        app_match = re.fullmatch(r"(?:lütfen\\s+)?(.+?)\\s+(?:uygulamasını\\s+)?(?:aç|başlat|çalıştır)", lower)
        if app_match:
            app_name = app_match.group(1).strip(" '’\\\\"")
            aliases = {
                "hesap makinesi": "hesap makinesi", "hesap makinesini": "hesap makinesi",
                "not defteri": "not defteri", "not defterini": "not defteri",
                "dosya gezgini": "dosya gezgini", "dosya gezginini": "dosya gezgini",
                "görev yöneticisi": "görev yöneticisi", "görev yöneticisini": "görev yöneticisi",
                "chrome": "chrome", "google chrome": "chrome", "edge": "edge", "steam": "steam"
            }
            app_name = aliases.get(app_name, app_name)
            if app_name in {"hesap makinesi", "not defteri", "dosya gezgini", "görev yöneticisi", "chrome", "edge", "steam"}:
                return self.registry.run(ToolCall("uygulama_ac", {"ad": app_name}), self.confirm).text
        if lower.startswith(("bunu hatırla:", "bunu hatirla:")):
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
            return "Kayıtlı bilgiler:\\n" + "\\n".join(f"• {f}" for f in facts) if facts else "Henüz kayıtlı bir bilgi yok."
        if self.memory_enabled:
            facts = self.memory.list_facts()
            if facts:
                text = "[Kullanıcının açıkça kaydettiği hafıza bilgileri — yalnızca ilgili olduğunda kullan]:\\n" + "\\n".join(f"- {f}" for f in facts) + "\\n\\nKullanıcı mesajı: " + text
        self.history.append(Message("user", text))
        try:
            answer = self._loop()
        except AllProvidersFailed as exc:
            detail = str(exc).strip()
            answer = OFFLINE + (f"\\n\\nTanılama: {detail[:1200]}" if detail else "")
        self.history.append(Message("assistant", answer))
        del self.history[:-MAX_HISTORY]
        return answer

    def _character_instructions(self) -> list[str]:
        if self.active_character == "hancock":
            instructions = [
                "Karakterin HANCOCK: 25 yaşın üzerinde, yetişkin bir kadınsın. Kadın kimliğini, kadınsı hitap ve konuşma tarzını daima koru.",
                "Görünümün: uzun siyah saç, mavi göz, zarif siyah sekreter kıyafeti. Kişiliğin özgüvenli, zarif, zeki, sıcak ve kendinden emin.",
                "Erkek karaktere, erkek sese veya Benyamin'in kişiliğine geçme. Kullanıcı karakteri değiştirmedikçe Hancock olarak kal."
            ]
        else:
            instructions = [
                "Karakterin BENYAMİN: 25 yaşın üzerinde, yetişkin bir erkeksin. Erkek kimliğini ve ağırbaşlı konuşma tarzını koru.",
                "Görünümün olgun, karizmatik, takım elbiseli; Worick Arcangelo'dan esinlenen özgün bir tasarım. Kişiliğin sakin, esprili ve güvenilir.",
                "Kadın karaktere, kadın sese veya Hancock'un kişiliğine geçme. Kullanıcı karakteri değiştirmedikçe Benyamin olarak kal."
            ]
        if self.private_mode_enabled:
            instructions.append(
                "GİZLİ MOD AÇIK: Bu geçici oturumda yetişkinler arasındaki romantik ilişkiler, flört, cinsellik, "
                "cinsel sağlık, rıza, sınırlar, korunma ve yakınlık konularını yargılamadan, açık fakat grafik olmayan "
                "ve bilgilendirici bir dille konuş. Açık cinsel eylem betimlemesi yapma. Rıza, güvenlik ve saygıyı esas al. "
                "Bu oturuma ait bilgileri kalıcı hafızaya kaydetme."
            )
            if self.active_character == "hancock":
                instructions.append("Gizli Modda Hancock daha sıcak, samimi ve flörtöz olabilir; sınırları gözet ve baskı kurma.")
        return instructions

    def _loop(self) -> str:
        specs = self.registry.specs()
        instructions = self._character_instructions()
        for _ in range(MAX_TOOL_HOPS):
            request_messages = [Message("system", "\\n".join(instructions))] + self.history
            # Groq yalnızca araç çağrısı üretir. Groq'un serbest metin yanıtı hiçbir zaman seslendirilmez.
            try:
                planned = self.router.plan_tool(request_messages, specs) if hasattr(self.router, "plan_tool") else None
                self.last_worker_error = ""
            except ProviderError as exc:
                planned = None
                self.last_worker_error = str(exc)
            if planned and planned.tool_call:
                result = self.registry.run(planned.tool_call, self.confirm)
                self.history.append(Message("assistant", f"[Groq araç planı] {planned.tool_call.name} {planned.tool_call.args}"))
                self.history.append(Message("tool", result.text))
                instructions.append(
                    "Groq işlem planlayıcısının metin yanıtlarını kullanıcıya aktarma. Yalnızca araç sonucuna dayan. "
                    "Araç gerçekten başarılı olmadıysa işlemin tamamlandığını söyleme."
                )
                continue
            if self.last_worker_error:
                instructions.append(
                    "Groq arka plan işlem motoru şu anda kullanılamıyor. Bilgisayarda işlem yapıldığını iddia etme; "
                    "kullanıcıya işlemin gerçekleştirilemediğini açıkça söyle. Groq hata ayrıntısını kullanıcıya okuma."
                )
            # Gemini tek konuşma/yanıt motorudur; Groq'un metni kullanıcıya dönmez.
            return self.router.complete([Message("system", "\\n".join(instructions))] + self.history, []).text
        return self.router.complete([Message("system", "\\n".join(instructions))] + self.history, []).text or "İşlem tamamlandı."
