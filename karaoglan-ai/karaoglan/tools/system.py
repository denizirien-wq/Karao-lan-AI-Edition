from __future__ import annotations
from .registry import tool

def system_status(psutil_mod=None) -> dict:
    ps = psutil_mod
    if ps is None:
        import psutil as ps
    freq = ps.cpu_freq() if hasattr(ps, "cpu_freq") else None
    temps = None
    fn = getattr(ps, "sensors_temperatures", None)  # Windows'ta bu API yoktur
    if fn:
        raw = fn() or {}
        flat = {k: max(t.current for t in v) for k, v in raw.items() if v}
        temps = flat or None
    return {"cpu_percent": ps.cpu_percent(interval=0.5), "ram_percent": ps.virtual_memory().percent,
            "disk_percent": ps.disk_usage("C:\\" if __import__("os").name == "nt" else "/").percent,
            "freq_mhz": getattr(freq, "current", None), "temps": temps}

def summarize_status(d: dict) -> str:
    parts = [f"İşlemci %{d['cpu_percent']:.0f}", f"RAM %{d['ram_percent']:.0f}", f"disk %{d['disk_percent']:.0f}"]
    if d.get("freq_mhz"):
        parts.append(f"frekans {d['freq_mhz']:.0f} MHz")
    text = ", ".join(parts) + " kullanımda."
    t = d.get("temps")
    text += (" Sıcaklık: " + ", ".join(f"{k} {v:.0f}°C" for k, v in t.items()) + ".") if t else " Bu cihazda sıcaklık verisi yok."
    return text

@tool("sistem_durumu", "CPU, RAM, disk ve (varsa) sıcaklık durumunu özetler.", {"type": "object", "properties": {}})
def sistem_durumu() -> str:
    return summarize_status(system_status())
