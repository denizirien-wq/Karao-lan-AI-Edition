from __future__ import annotations
import sys
from karaoglan.config import load_settings, get_secret
from karaoglan.brain.router import build_router
from karaoglan.assistant import Assistant
from karaoglan.tools.registry import ToolRegistry
from karaoglan.tools import system, apps, network, device, power, command
from karaoglan.profiles.game import make_game_tool

def register_startup() -> None:
    """Windows açılışında başlat (HKCU Run anahtarı)."""
    import winreg
    cmd = f'"{sys.executable}" -m karaoglan.app'
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_SET_VALUE) as k:
        winreg.SetValueEx(k, "KaraoglanAI", 0, winreg.REG_SZ, cmd)

def build_assistant(confirm):
    settings = load_settings()
    registry = ToolRegistry(system.sistem_durumu, apps.uygulama_ac, apps.dosya_ac, apps.ses_ayarla, apps.ekran_goruntusu, command.cmd_komutu,
                            network.internet_teshisi, network.ping_at, device.cihazlari_listele, device.dosya_gonder,
                            *power.make_power_tools(), make_game_tool(confirm, settings.protected_apps))
    return Assistant(build_router(settings, get_secret), registry, confirm)

def main() -> int:
    if "--register-startup" in sys.argv:
        register_startup(); print("Başlangıca eklendi."); return 0
    # Windows oturum açıldığında Karaoğlan'ı otomatik başlat.
    # HKCU kullanıldığı için yönetici izni gerekmez; kayıt tekrarlandığında güncellenir.
    if sys.platform == "win32":
        try:
            register_startup()
        except OSError as exc:
            print(f"Windows başlangıç kaydı oluşturulamadı: {exc}", file=sys.stderr)
    from karaoglan.ui.window import Bridge, run
    bridge = Bridge()
    return run(build_assistant(bridge.confirm), bridge)

if __name__ == "__main__":
    raise SystemExit(main())
