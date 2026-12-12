from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

from .registry import ToolResult, tool

_MAX_OUTPUT = 6000
_USER_DIRS = ("Desktop", "Documents", "Downloads", "Pictures", "Music", "Videos")
_SIMPLE_COMMANDS = {"whoami", "hostname", "tasklist", "systeminfo", "ipconfig"}


def _system_exe(name: str) -> str | None:
    root = os.environ.get("SystemRoot")
    if not root:
        return None
    path = Path(root) / "System32" / f"{name}.exe"
    return str(path) if path.is_file() else None


def _allowed_directory(raw_path: str | None) -> Path | None:
    home = Path.home()
    if raw_path is None:
        return home
    candidate_text = raw_path.strip()
    if candidate_text.startswith('"') and candidate_text.endswith('"') and len(candidate_text) >= 2:
        candidate_text = candidate_text[1:-1]
    if not candidate_text or any(ch in candidate_text for ch in '"&|<>^%!()\r\n\0'):
        return None
    candidate = Path(candidate_text).expanduser()
    if not candidate.is_absolute():
        candidate = Path.home() / candidate
    try:
        target = candidate.resolve(strict=True)
        roots = [(home / name).resolve() for name in _USER_DIRS if (home / name).exists()]
        if target.is_dir() and any(target.is_relative_to(root) for root in roots):
            return target
    except (OSError, RuntimeError):
        return None
    return None


def run_cmd(command: str, runner=None) -> ToolResult:
    if os.name != "nt":
        return ToolResult(False, "Bu CMD aracı yalnızca Windows'ta çalışır.")
    if not isinstance(command, str) or not command.strip() or len(command) > 300:
        return ToolResult(False, "Komut boş veya çok uzun.")

    raw = command.strip()
    exe = None
    args: list[str] = []
    timeout = 15

    dir_match = re.fullmatch(r"dir(?:\s+(.+))?", raw, flags=re.IGNORECASE)
    if dir_match:
        target = _allowed_directory(dir_match.group(1))
        if target is None:
            return ToolResult(False, "dir yalnızca kullanıcı klasörlerinin kök dizininde veya izin verilen kişisel klasörlerde çalışabilir.")
        exe = _system_exe("cmd")
        if exe is None:
            return ToolResult(False, "Windows CMD bulunamadı.")
        args = [exe, "/d", "/c", f'dir "{target}"']
    else:
        simple = re.fullmatch(r"(whoami|hostname|tasklist|systeminfo|ipconfig)(?:\s+(/all))?", raw, flags=re.IGNORECASE)
        if simple:
            name = simple.group(1).lower()
            option = simple.group(2)
            if option and name != "ipconfig":
                return ToolResult(False, "Bu komut için bu seçeneğe izin verilmiyor.")
            exe = _system_exe(name)
            if exe is None:
                return ToolResult(False, f"Windows komutu bulunamadı: {name}")
            args = [exe] + ([option] if option else [])
            timeout = 25 if name == "systeminfo" else 15
        else:
            ping = re.fullmatch(r"ping\s+([A-Za-z0-9](?:[A-Za-z0-9.-]{0,251}[A-Za-z0-9])?)", raw, flags=re.IGNORECASE)
            if not ping:
                return ToolResult(
                    False,
                    "İzin verilen komutlar: whoami, hostname, ipconfig [/all], tasklist, systeminfo, dir [kişisel klasör] ve ping <adres>. "
                    "Komut zinciri, yönetici komutu ve dosya değiştiren komutlar çalıştırılamaz.",
                )
            exe = _system_exe("ping")
            if exe is None:
                return ToolResult(False, "Windows ping komutu bulunamadı.")
            args = [exe, "-n", "4", ping.group(1)]
            timeout = 12

    try:
        completed = (runner or subprocess.run)(
            args,
            capture_output=True,
            timeout=timeout,
            cwd=str(Path.home()),
        )
    except subprocess.TimeoutExpired:
        return ToolResult(False, "Komut zaman aşımına uğradı.")
    except (OSError, subprocess.SubprocessError) as exc:
        return ToolResult(False, f"Komut çalıştırılamadı: {exc}")

    output = (completed.stdout or b"").decode("mbcs", errors="replace")
    error = (completed.stderr or b"").decode("mbcs", errors="replace")
    result = (output + ("\n" + error if error else "")).strip()
    if not result:
        result = f"Komut tamamlandı (çıkış kodu {completed.returncode})."
    if completed.returncode:
        result = f"Komut hata kodu {completed.returncode}:\n{result}"
    if len(result) > _MAX_OUTPUT:
        result = result[:_MAX_OUTPUT] + "\n… çıktı kısaltıldı."
    return ToolResult(completed.returncode == 0, result)


@tool(
    "cmd_komutu",
    "Windows CMD'de izin verilen salt okunur bir komutu çalıştırır. Her çalıştırmadan önce kullanıcı onayı gerekir. "
    "İzin verilenler: whoami, hostname, ipconfig [/all], tasklist, systeminfo, dir [kişisel klasör], ping <adres>.",
    {"type": "object", "properties": {"komut": {"type": "string"}}, "required": ["komut"]},
    needs_confirm=True,
)
def cmd_komutu(komut: str) -> ToolResult:
    return run_cmd(komut)
