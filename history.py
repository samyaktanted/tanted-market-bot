"""Posted-content history, so the bot never repeats a topic.

Stored as JSON under state/ and committed by the workflows alongside output/.
The daily and extra slots write to separate files so their commits never
conflict; lookups read both."""
import json
import os
import re
from datetime import date
from typing import Dict, List, Optional

_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "state")
_FILES = {"daily": "history_daily.json", "extra": "history_extra.json"}
EXTRA_TYPES = {"quiz", "term", "thisorthat"}


def _path(slot: str) -> str:
    return os.path.join(_DIR, _FILES[slot])


def _load(slot: str) -> List[Dict]:
    try:
        with open(_path(slot), encoding="utf-8") as f:
            return json.load(f).get("entries", [])
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def norm(text: str) -> str:
    """Normalised key: lowercase alphanumerics only, so trivial rewordings of
    punctuation/spacing still count as the same topic."""
    return re.sub(r"[^a-z0-9]+", "", (text or "").lower())


def entries() -> List[Dict]:
    return _load("daily") + _load("extra")


def used_keys() -> set:
    return {e["key"] for e in entries()}


def is_used(key: str) -> bool:
    return norm(key) in used_keys()


def titles(post_type: Optional[str] = None, limit: int = 400) -> List[str]:
    es = [e for e in entries() if post_type is None or e["type"] == post_type]
    return [e["title"] for e in es][-limit:]


def record(post_type: str, key: str, title: str, source: str) -> None:
    slot = "extra" if post_type in EXTRA_TYPES else "daily"
    es = _load(slot)
    es.append({"date": date.today().isoformat(), "type": post_type,
               "key": norm(key), "title": title, "source": source})
    os.makedirs(_DIR, exist_ok=True)
    with open(_path(slot), "w", encoding="utf-8") as f:
        json.dump({"entries": es}, f, indent=1, ensure_ascii=False)
