from __future__ import annotations
import re, subprocess, socket, time
from dataclasses import dataclass
from .registry import tool, ToolResult

@dataclass
class PingResult:
    avg_ms: float | None
    loss_percent: float

_HOST = re.compile(r"^[A-Za-z0-9][A-Za-z0-9.\-]{0,252}$")

def _run(cmd: list[str]) -> str:
    # Türkçe Windows çıktısı cp857/cp1254 olabilir; hatalı baytları yok say
    p = subprocess.run(cmd, capture_output=True, timeout=30)
    return p.stdout.decode("cp857", errors="ignore")

def ping(host: str, count: int = 4, run=None) -> PingResult:
    if not _HOST.match(host or ""):
        raise ValueError("geçersiz host")
    out = (run or _run)(["ping", "-n", str(int(count)), host])
    m = re.search(r"%\s*(\d+)|(\d+)\s*%", out)
    loss = float(m.group(1) or m.group(2)) if m else 100.0
    times = re.findall(r"=\s*(\d+)\s*ms", out)
    avg = float(times[-1]) if len(times) >= 3 and loss < 100 else None
    return PingResult(avg, loss)

def dns_time(host: str, resolver=None) -> float | None:
    t = time.perf_counter()
    try:
        (resolver or socket.getaddrinfo)(host, 80)
    except OSError:
        return None
    return (time.perf_counter() - t) * 1000

def diagnose(ping_fn=None, dns_fn=None) -> str:
    p = (ping_fn or ping)("1.1.1.1")
    d = (dns_fn or dns_time)("example.com")
    if p.avg_ms is None and p.loss_percent >= 100:
        return "İnternet bağlantı yok gibi görünüyor: 1.1.1.1 adresine hiç yanıt alınamadı. Wi-Fi ve modemi kontrol et."
    notes = []
    if p.loss_percent > 0:
        notes.append(f"Paket kaybı %{p.loss_percent:.0f} (bağlantı kopuyor olabilir)")
    if p.avg_ms is not None and p.avg_ms > 100:
        notes.append(f"Gecikme yüksek ({p.avg_ms:.0f} ms)")
    if d is None:
        notes.append("DNS çözümlemesi başarısız oldu")
    elif d > 200:
        notes.append(f"DNS yanıt süresi yüksek ({d:.0f} ms); alternatif DNS test edilebilir")
    if not notes:
        return f"Bağlantı sağlıklı görünüyor: gecikme {p.avg_ms:.0f} ms, DNS {d:.0f} ms, paket kaybı yok."
    return "Tespitler: " + "; ".join(notes) + "."

@tool("internet_teshisi", "Ping, DNS süresi ve paket kaybını ölçüp internet sorunlarını teşhis eder.", {"type": "object", "properties": {}})
def internet_teshisi() -> str: return diagnose()

@tool("ping_at", "Verilen host'a ping atar.", {"type": "object", "properties": {"host": {"type": "string"}}, "required": ["host"]})
def ping_at(host: str):
    try:
        r = ping(host)
    except ValueError as e:
        return ToolResult(False, str(e))
    return ToolResult(True, f"{host}: ortalama {r.avg_ms if r.avg_ms is not None else 'yanıt yok'} ms, kayıp %{r.loss_percent:.0f}")
