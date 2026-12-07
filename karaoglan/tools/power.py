from __future__ import annotations
import hashlib, hmac, os, re, subprocess, time
from typing import Callable
from .registry import tool, ToolResult

_COMMANDS = {"shutdown": "/s", "restart": "/r"}
_SLEEP = ["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"]
_PASS_KEY = "passphrase"

def _run(cmd: list[str]) -> None:
    subprocess.run(cmd, capture_output=True, timeout=30)

def _is_windows(force) -> bool:
    return os.name == "nt" if force is None else force

def power_action(action: str, delay_s: int = 30, run: Callable | None = None, force_windows: bool | None = None) -> ToolResult:
    if not _is_windows(force_windows):
        return ToolResult(False, "Güç komutları yalnızca Windows'ta çalışır.")
    if action not in (*_COMMANDS, "sleep"):
        return ToolResult(False, f"Bilinmeyen güç işlemi: {action}")
    delay = max(5, min(600, int(delay_s)))
    if action == "sleep":
        (run or _run)(list(_SLEEP))
        return ToolResult(True, "Bilgisayar uykuya alınıyor.")
    (run or _run)(["shutdown", _COMMANDS[action], "/t", str(delay)])
    return ToolResult(True, f"{delay} saniye sonra {'kapatılacak' if action == 'shutdown' else 'yeniden başlatılacak'}. İptal için 'iptal' de.")

def cancel_power_action(run: Callable | None = None, force_windows: bool | None = None) -> ToolResult:
    if not _is_windows(force_windows):
        return ToolResult(False, "Güç komutları yalnızca Windows'ta çalışır.")
    (run or _run)(["shutdown", "/a"])
    return ToolResult(True, "Zamanlanmış kapatma iptal edildi.")

def make_power_tools(run: Callable | None = None, force_windows: bool | None = None):
    @tool("guc_islemi", "Bilgisayarı kapatır, yeniden başlatır veya uykuya alır (shutdown, restart, sleep). Onay gerekir.",
          {"type": "object", "properties": {"islem": {"type": "string"}, "saniye": {"type": "integer"}}, "required": ["islem"]},
          needs_confirm=True)
    def guc_islemi(islem: str, saniye: int = 30):
        return power_action(islem, saniye, run=run, force_windows=force_windows)
    @tool("guc_iptal", "Zamanlanmış kapatma veya yeniden başlatmayı iptal eder.", {"type": "object", "properties": {}})
    def guc_iptal():
        return cancel_power_action(run=run, force_windows=force_windows)
    return guc_islemi, guc_iptal

# ---- sesli şifre (ses kimliği doğrulaması DEĞİL; yanlış tetiklemeye karşı onay) ----
def normalize(text: str) -> str:
    t = text.replace("İ", "i").replace("I", "ı").lower()
    return re.sub(r"[\W_]+", "", t)

def _hash(phrase: str, salt: bytes) -> bytes:
    return hashlib.scrypt(normalize(phrase).encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=32)

def _kr(backend):
    if backend is not None:
        return backend
    import keyring
    return keyring

def set_passphrase(phrase: str, backend=None) -> None:
    if not normalize(phrase):
        raise ValueError("Şifre boş olamaz")
    salt = os.urandom(16)
    _kr(backend).set_password("karaoglan", _PASS_KEY, salt.hex() + "$" + _hash(phrase, salt).hex())

class PassphraseGuard:
    MAX_FAILS, LOCK_SECONDS = 3, 300
    def __init__(self, backend=None, now: Callable[[], float] = time.time):
        self.backend, self.now, self.fails, self.locked_until = backend, now, 0, 0.0
    def verify(self, spoken: str) -> bool:
        if self.now() < self.locked_until:
            return False
        try:
            stored = _kr(self.backend).get_password("karaoglan", _PASS_KEY)
        except ImportError:
            stored = None
        if not stored or not normalize(spoken):
            return False
        salt_hex, h_hex = stored.split("$")
        if hmac.compare_digest(_hash(spoken, bytes.fromhex(salt_hex)), bytes.fromhex(h_hex)):
            self.fails = 0
            return True
        self.fails += 1
        if self.fails >= self.MAX_FAILS:
            self.locked_until, self.fails = self.now() + self.LOCK_SECONDS, 0
        return False

def verify_passphrase(spoken: str, guard: PassphraseGuard | None = None) -> bool:
    return (guard or _DEFAULT_GUARD).verify(spoken)

_DEFAULT_GUARD = PassphraseGuard()
