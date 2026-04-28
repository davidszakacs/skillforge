"""Content-hashed response cache for SkillForge multi-model evals.

Cache key = sha256(model_id + system_prompt + user_prompt). The Copilot SDK does
not expose `temperature` or `max_tokens`, so they are not part of the key. We hash
the *full* skill content (when used as a system prompt) so any edit invalidates —
this is the safest default; switch to a stricter scheme only after deliberate review.

Note: even with caching, the underlying Copilot agent runtime is non-deterministic
between fresh runs (no temperature knob). N≥3 runs per cell quantify that variance.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from .config import SETTINGS


def _key(model_id: str, system: str, user: str) -> str:
    h = hashlib.sha256()
    payload = json.dumps(
        {"model": model_id, "system": system, "user": user},
        sort_keys=True,
        ensure_ascii=False,
    ).encode("utf-8")
    h.update(payload)
    return h.hexdigest()


def _path_for(key: str) -> Path:
    # Shard by first 2 hex chars to avoid huge flat directories.
    d = SETTINGS.cache_dir / key[:2]
    d.mkdir(parents=True, exist_ok=True)
    return d / f"{key}.json"


def get(model_id: str, system: str, user: str) -> dict[str, Any] | None:
    p = _path_for(_key(model_id, system, user))
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        # Corrupt cache entry — treat as miss.
        return None


def put(model_id: str, system: str, user: str, value: dict[str, Any]) -> None:
    p = _path_for(_key(model_id, system, user))
    p.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
