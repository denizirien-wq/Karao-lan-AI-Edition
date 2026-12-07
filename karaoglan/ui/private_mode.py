"""PIN-protected local privacy mode for Karaoğlan's desktop UI."""
from __future__ import annotations

import hashlib
import json
import os
import secrets
from pathlib import Path


def _config_path() -> Path:
    base = Path(os.environ.get("APPDATA") or (Path.home() / ".config"))
    return base / "HUNHAX" / "KaraoglanAI" / "private_mode.json"


def _derive(pin: str, salt: bytes) -> str:
    return hashlib.pbkdf2_hmac("sha256", pin.encode("utf-8"), salt, 310_000).hex()


def has_pin() -> bool:
    try:
        data = json.loads(_config_path().read_text(encoding="utf-8"))
        return bool(data.get("salt") and data.get("hash"))
    except (OSError, ValueError, TypeError):
        return False


def set_pin(pin: str) -> None:
    if len(pin) < 4 or len(pin) > 64:
        raise ValueError("PIN en az 4, en fazla 64 karakter olmalı.")
    salt = secrets.token_bytes(16)
    path = _config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"salt": salt.hex(), "hash": _derive(pin, salt)}
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(payload), encoding="utf-8")
    try:
        os.chmod(temp, 0o600)
    except OSError:
        pass
    temp.replace(path)


def verify_pin(pin: str) -> bool:
    try:
        data = json.loads(_config_path().read_text(encoding="utf-8"))
        salt = bytes.fromhex(data["salt"])
        expected = data["hash"]
    except (OSError, ValueError, KeyError, TypeError):
        return False
    actual = _derive(pin, salt)
    return secrets.compare_digest(actual, expected)
