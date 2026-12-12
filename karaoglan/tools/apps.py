from __future__ import annotations
import json, os, time
from pathlib import Path
from .registry import tool, ToolResult

def _known() -> dict:
    return json.loads((Path(__file__).parent.parent / "data" / "apps.json").read_text(encoding="utf-8"))

def _default_launcher(target: str) -> None:
    os.startfile(target)  # yalnızca Windows

def open_app(name: str, launcher=None) -> ToolResult:
    key = name.strip().lower()
    target = _known().get(key)
    if target is None:
        return ToolResult(False, f"'{name}' izinli uygulamalar listesinde yok.")
    (launcher or _default_launcher)(target)
    return ToolResult(True, f"{key} açıldı.")

def open_user_file(path: str, opener=None) -> ToolResult:
    """Open an existing file only from the user's standard personal folders."""
    candidate = Path(path).expanduser()
    home = Path.home()
    allowed = [home / name for name in ("Desktop", "Documents", "Downloads", "Pictures", "Music", "Videos")]
    try:
        target = candidate.resolve(strict=True)
        roots = [folder.resolve() for folder in allowed if folder.exists()]
        if not target.is_file() or not any(target.is_relative_to(root) for root in roots):
            return ToolResult(False, "Yalnızca Masaüstü, Belgeler, İndirilenler, Resimler, Müzik veya Videolar içindeki mevcut dosyalar açılabilir.")
    except (OSError, RuntimeError):
        return ToolResult(False, "Dosya yolu bulunamadı veya erişilemiyor.")
    try:
        (opener or _default_launcher)(str(target))
    except (OSError, AttributeError) as exc:
        return ToolResult(False, f"Dosya açılamadı: {exc}")
    return ToolResult(True, f"Dosya açıldı: {target.name}")

def _default_volume(percent: int) -> None:
    from pycaw.pycaw import AudioUtilities
    AudioUtilities.GetSpeakers().EndpointVolume.SetMasterVolumeLevelScalar(percent / 100, None)

def set_volume(percent: int, setter=None) -> ToolResult:
    p = max(0, min(100, int(percent)))
    (setter or _default_volume)(p)
    return ToolResult(True, f"Ses %{p} yapıldı.")

def _default_grabber(path: str) -> None:
    import mss
    with mss.mss() as s:
        s.shot(mon=-1, output=path)

def take_screenshot(grabber=None, out_dir: str | None = None) -> ToolResult:
    d = Path(out_dir) if out_dir else Path.home() / "Pictures"
    d.mkdir(parents=True, exist_ok=True)
    path = str(d / time.strftime("karaoglan_%Y%m%d_%H%M%S.png"))
    (grabber or _default_grabber)(path)
    return ToolResult(True, path)

@tool("uygulama_ac", "İzinli listedeki bir uygulamayı açar (chrome, edge, steam, not defteri, hesap makinesi...).",
      {"type": "object", "properties": {"ad": {"type": "string"}}, "required": ["ad"]})
def uygulama_ac(ad: str): return open_app(ad)

@tool("dosya_ac", "Kullanıcının onayından sonra yalnızca Masaüstü, Belgeler, İndirilenler, Resimler, Müzik veya Videolar içindeki mevcut dosyayı varsayılan uygulamayla açar.",
      {"type": "object", "properties": {"yol": {"type": "string"}}, "required": ["yol"]}, needs_confirm=True)
def dosya_ac(yol: str): return open_user_file(yol)

@tool("ses_ayarla", "Windows ses seviyesini 0-100 arasında ayarlar.",
      {"type": "object", "properties": {"yuzde": {"type": "integer"}}, "required": ["yuzde"]})
def ses_ayarla(yuzde: int): return set_volume(yuzde)

@tool("ekran_goruntusu", "Ekran görüntüsü alıp Resimler klasörüne kaydeder.", {"type": "object", "properties": {}})
def ekran_goruntusu(): return take_screenshot()
