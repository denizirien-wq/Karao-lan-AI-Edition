from __future__ import annotations
import shutil, subprocess
from dataclasses import dataclass
from pathlib import Path
from .registry import tool, ToolResult

NO_ADB = ("ADB bulunamadı. Android platform-tools'u indirip ADB'nin yolunu ayarlara (adb_path) yaz "
          "ya da PATH'e ekle: https://developer.android.com/tools/releases/platform-tools")

@dataclass
class Device:
    serial: str
    state: str

def _run(cmd: list[str]) -> str:
    p = subprocess.run(cmd, capture_output=True, timeout=120)
    return (p.stdout + p.stderr).decode("utf-8", errors="ignore")

def find_adb(configured: str | None = None) -> str | None:
    return configured or shutil.which("adb")

def parse_devices(out: str) -> list[Device]:
    devs = []
    for line in out.splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 2:
            devs.append(Device(parts[0], parts[1]))
    return devs

def list_devices(adb: str, run=None) -> list[Device]:
    return parse_devices((run or _run)([adb, "devices"]))

def list_devices_tool(adb: str | None = None, run=None) -> ToolResult:
    adb = find_adb(adb)
    if not adb:
        return ToolResult(False, NO_ADB)
    devs = list_devices(adb, run)
    if not devs:
        return ToolResult(True, "Bağlı cihaz yok. USB hata ayıklamayı aç ve kabloyu/Wi-Fi eşleşmesini kontrol et.")
    return ToolResult(True, "; ".join(f"{d.serial} ({d.state})" for d in devs))

def push_file(serial: str, local: Path, remote: str, adb: str | None = None, run=None) -> ToolResult:
    adb = find_adb(adb)
    if not adb:
        return ToolResult(False, NO_ADB)
    local = Path(local).expanduser()
    try:
        inside_home = Path.home().resolve() in local.resolve().parents or local.resolve() == Path.home().resolve()
    except OSError:
        inside_home = False
    if not inside_home:
        return ToolResult(False, "Yalnızca kullanıcı klasörü içindeki dosyalar gönderilebilir.")
    if not local.exists():
        return ToolResult(False, f"Dosya bulunamadı: {local}")
    if not remote.startswith("/sdcard/") or ".." in remote.split("/"):
        return ToolResult(False, "Hedef yol /sdcard/ ile başlamalı ve '..' içermemeli.")
    state = {d.serial: d.state for d in list_devices(adb, run)}.get(serial)
    if state is None:
        return ToolResult(False, f"Cihaz bulunamadı: {serial}")
    if state == "unauthorized":
        return ToolResult(False, "Cihaz yetkisiz: telefondaki 'USB hata ayıklamaya izin ver' onayını ver, sonra tekrar dene.")
    out = (run or _run)([adb, "-s", serial, "push", str(local), remote])
    return ToolResult("pushed" in out or "bytes" in out, out.strip()[-300:] or "Boş yanıt")

@tool("cihazlari_listele", "ADB ile bağlı Android cihazları listeler.", {"type": "object", "properties": {}})
def cihazlari_listele(): return list_devices_tool()

@tool("dosya_gonder", "Kullanıcı klasöründeki bir dosyayı Android cihazın /sdcard/ altına gönderir.",
      {"type": "object", "properties": {"cihaz": {"type": "string"}, "dosya": {"type": "string"}, "hedef": {"type": "string"}},
       "required": ["cihaz", "dosya", "hedef"]}, needs_confirm=True)
def dosya_gonder(cihaz: str, dosya: str, hedef: str): return push_file(cihaz, Path(dosya), hedef)
