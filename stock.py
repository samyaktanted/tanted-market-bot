"""Pexels stock-photo integration. Free key from https://www.pexels.com/api/
set as PEXELS_API_KEY. Photos are under the Pexels License (free commercial use,
modification allowed, no attribution required).

get_photo() returns a local file path to a downloaded photo, or None if there's
no key / no result / any error — callers must handle None (fall back to a drawn
background)."""
import hashlib
import os

import requests

import config

CACHE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "cache")


_SEARCH_MEMO: dict = {}
_MAX_BYTES = 15 * 1024 * 1024
# Off-message imagery for an Indian investing-education account.
_EXCLUDE = ("bitcoin", "crypto", "ethereum", "casino", "gambl", "poker",
            "dice", "lottery", "dollar", "euro", "1040", "irs", "birthday")


def get_photo(query: str, orientation: str = "portrait", pick: int = 0) -> "str | None":
    """`pick` selects the n-th search result (wrapping), so slides in one post
    can use different photos on the same topic."""
    if not config.PEXELS_API_KEY:
        return None
    try:
        key = (query, orientation)
        if key not in _SEARCH_MEMO:
            resp = requests.get(
                "https://api.pexels.com/v1/search",
                headers={"Authorization": config.PEXELS_API_KEY},
                params={"query": query, "orientation": orientation,
                        "per_page": 15, "size": "large"},
                timeout=20,
            )
            resp.raise_for_status()
            _SEARCH_MEMO[key] = [
                p for p in resp.json().get("photos", [])
                if not any(w in (p.get("alt") or "").lower() for w in _EXCLUDE)]
        photos = _SEARCH_MEMO[key]
        if not photos:
            print(f"[warn] pexels: no photos for '{query}'")
            return None
        src = photos[pick % len(photos)]["src"]
        url = (src.get(orientation) if orientation in ("portrait", "landscape") else None) \
            or src.get("large2x") or src.get("large")
        if not url.startswith("https://images.pexels.com/"):
            return None
        os.makedirs(CACHE_DIR, exist_ok=True)
        path = os.path.join(CACHE_DIR,
                            hashlib.md5((query + url).encode()).hexdigest() + ".jpg")
        if not os.path.exists(path):
            data = requests.get(url, timeout=30).content
            if len(data) > _MAX_BYTES:
                return None
            with open(path, "wb") as f:
                f.write(data)
        return path
    except Exception as exc:
        print(f"[warn] pexels fetch failed: {exc}")
        return None
