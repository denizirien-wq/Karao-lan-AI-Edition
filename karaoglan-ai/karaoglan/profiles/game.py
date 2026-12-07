from __future__ import annotations
import re, subprocess
from karaoglan.tools.registry import ToolResult, tool

CANDIDATES = {"onedrive.exe", "spotify.exe", "teams.exe", "ms-teams.exe", "skype.exe", "dropbox.exe",
              "googledrivefs.exe", "epicgameslauncher.exe", "ubisoftconnect.exe", "upc.exe", "origin.exe", "adobeacrobat.exe"}
SYSTEM = {"explorer.exe", "svchost.exe", "csrss.exe", "winlogon.exe", "lsass.exe", "services.exe", "smss.exe",
          "wininit.exe", "dwm.exe", "msmpeng.exe", "securityhealthservice.exe", "system", "registry"}
_EXE = re.compile(r"^[A-Za-z0-9_\-.]{1,64}\.exe$")

def suggest_background_apps(running: list[str], protected: list[str]) -> list[str]:
    prot = {p.lower() for p in protected}
    out = []
    for n in running:
        n = n.lower()
        if n in CANDIDATES and n not in prot and n not in SYSTEM and n not in out:
            out.append(n)
    return out

def _run(cmd: list[str]) -> None:
    subprocess.run(cmd, capture_output=True, timeout=30)

def _running() -> list[str]:
    import psutil
    return [p.info["name"] or "" for p in psutil.process_iter(["name"])]

def apply_game_profile(game_exe: str, confirm, protected: list[str], running=None, closer=None, run=None) -> ToolResult:
    if not _EXE.match(game_exe or ""):
        return ToolResult(False, "Geçersiz oyun adı; 'oyun.exe' biçiminde ver.")
    run = run or _run
    closer = closer or (lambda name: _run(["taskkill", "/IM", name]))
    run(["powercfg", "/setactive", "SCHEME_MIN"])
    msg = [f"Yüksek performans güç planı etkinleştirildi ({game_exe})."]
    cand = suggest_background_apps((running or _running)(), protected)
    if cand:
        if confirm("Oyun için şu arka plan uygulamaları kapatılsın mı? " + ", ".join(cand)):
            for n in cand:
                closer(n)
            msg.append("Kapatılanlar: " + ", ".join(cand) + ".")
        else:
            msg.append("Arka plan uygulamaları kapatılmadı.")
    return ToolResult(True, " ".join(msg))

def make_game_tool(confirm, protected: list[str]):
    @tool("oyun_profili", "Oyun profili: güç planını yükseltir, onayla gereksiz arka plan uygulamalarını kapatır.",
          {"type": "object", "properties": {"oyun": {"type": "string"}}, "required": ["oyun"]}, needs_confirm=True)
    def oyun_profili(oyun: str):
        return apply_game_profile(oyun, confirm, protected)
    return oyun_profili
