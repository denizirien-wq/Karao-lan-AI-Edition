"""Small local SQLite memory for explicit user-approved facts."""
from __future__ import annotations
import os, sqlite3
from pathlib import Path


def memory_path() -> Path:
    base = Path(os.environ.get("KARAOGLAN_HOME", Path.home() / ".karaoglan"))
    return base / "memory.sqlite3"


class MemoryStore:
    def __init__(self, path: Path | None = None):
        self.path = Path(path) if path else memory_path()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute("CREATE TABLE IF NOT EXISTS facts (id INTEGER PRIMARY KEY, fact TEXT NOT NULL UNIQUE, created_at TEXT DEFAULT CURRENT_TIMESTAMP)")

    def _connect(self):
        return sqlite3.connect(self.path)

    def remember(self, fact: str) -> bool:
        fact = " ".join(fact.strip().split())
        if not fact or len(fact) > 1000:
            return False
        with self._connect() as db:
            cur = db.execute("INSERT OR IGNORE INTO facts(fact) VALUES (?)", (fact,))
            return cur.rowcount > 0

    def forget(self, fact: str) -> bool:
        fact = " ".join(fact.strip().split())
        with self._connect() as db:
            cur = db.execute("DELETE FROM facts WHERE fact = ? COLLATE NOCASE", (fact,))
            return cur.rowcount > 0

    def list_facts(self, limit: int = 30) -> list[str]:
        with self._connect() as db:
            rows = db.execute("SELECT fact FROM facts ORDER BY id DESC LIMIT ?", (max(1, min(limit, 100)),)).fetchall()
        return [r[0] for r in rows]

    def clear(self) -> None:
        with self._connect() as db:
            db.execute("DELETE FROM facts")
