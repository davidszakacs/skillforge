"""Unit tests for the cache key + miss/hit behavior."""

from __future__ import annotations

from pathlib import Path

from tools.skillforge import cache
from tools.skillforge.config import SETTINGS


def test_miss_then_hit(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(SETTINGS, "cache_dir", tmp_path)
    args = ("model-x", "system", "user")
    assert cache.get(*args) is None
    cache.put(*args, value={"text": "hi"})
    got = cache.get(*args)
    assert got is not None
    assert got["text"] == "hi"


def test_key_changes_with_skill_content(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(SETTINGS, "cache_dir", tmp_path)
    cache.put("m", "system v1", "u", {"text": "v1"})
    cache.put("m", "system v2", "u", {"text": "v2"})

    v1 = cache.get("m", "system v1", "u")
    v2 = cache.get("m", "system v2", "u")
    assert v1 is not None and v1["text"] == "v1"
    assert v2 is not None and v2["text"] == "v2"


def test_key_changes_with_model(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(SETTINGS, "cache_dir", tmp_path)
    cache.put("gpt-5", "s", "u", {"text": "openai"})
    cache.put("claude-sonnet-4.5", "s", "u", {"text": "anthropic"})

    a = cache.get("gpt-5", "s", "u")
    b = cache.get("claude-sonnet-4.5", "s", "u")
    assert a is not None and a["text"] == "openai"
    assert b is not None and b["text"] == "anthropic"
