import json
from pathlib import Path

_FILE = Path("session.json")


def save(state: dict) -> None:
    _FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2, default=str))


def load() -> dict | None:
    if not _FILE.exists():
        return None
    try:
        return json.loads(_FILE.read_text())
    except Exception:
        return None
