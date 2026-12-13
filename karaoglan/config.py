from __future__ import annotations
import json, os
from dataclasses import dataclass, field, asdict
from pathlib import Path

SERVICE = "karaoglan"
DEFAULT_PROTECTED = ["explorer.exe", "taskmgr.exe", "msedgewebview2.exe", "python.exe", "pythonw.exe",
                     "code.exe", "devenv.exe", "pycharm64.exe", "steam.exe", "discord.exe"]

@dataclass
class Settings:
    provider_order: list[str]
    data_dir: Path
    protected_apps: list[str]
    adb_path: str | None = None
    models: dict[str, str] = field(default_factory=lambda: {
        "nvidia": "nvidia/nemotron-3.5-bolt-e4b",
        "openai": "gpt-4.1-mini",
        "deepseek": "deepseek-flash",
        "gemini": "gemini-flash-latest",
        "gemini_live": "gemini-3.1-flash-live-preview",
        "groq": "openai/gpt-oss-20b",
    })

def default_dir() -> Path:
    return Path(os.environ.get("KARAOGLAN_HOME", Path.home() / ".karaoglan"))

def load_settings(data_dir: Path | None = None) -> Settings:
    data_dir = Path(data_dir) if data_dir else default_dir()
    s = Settings(["nvidia", "openai", "gemini", "groq"], data_dir, list(DEFAULT_PROTECTED))
    f = data_dir / "settings.json"
    if f.exists():
        raw = json.loads(f.read_text(encoding="utf-8"))
        s.provider_order = raw.get("provider_order", s.provider_order)
        s.protected_apps = raw.get("protected_apps", s.protected_apps)
        s.adb_path = raw.get("adb_path", s.adb_path)
        saved_models = raw.get("models", {})
        if saved_models.get("groq") == "llama-3.3-70b-versatile":
            saved_models["groq"] = "openai/gpt-oss-20b"
        # Automatically migrate the retired NVIDIA model in existing user settings.
        if saved_models.get("nvidia") in ("meta/llama-3.3-70b-instruct", "deepseek-ai/deepseek-v4-flash"):
            saved_models["nvidia"] = "nvidia/nemotron-3.5-bolt-e4b"
        s.models.update(saved_models)
    return s

def save_settings(s: Settings) -> None:
    s.data_dir.mkdir(parents=True, exist_ok=True)
    d = asdict(s); d["data_dir"] = str(s.data_dir); d.pop("data_dir")
    (s.data_dir / "settings.json").write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")

def _kr(backend):
    if backend is not None:
        return backend
    import keyring
    return keyring

def get_secret(name: str, backend=None) -> str | None:
    try:
        return _kr(backend).get_password(SERVICE, name)
    except ImportError:
        return None

def set_secret(name: str, value: str, backend=None) -> None:
    _kr(backend).set_password(SERVICE, name, value)
