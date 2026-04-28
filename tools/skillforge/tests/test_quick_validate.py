"""Unit tests for quick_validate. No network, no LLM."""

from __future__ import annotations

from pathlib import Path

from tools.skillforge.quick_validate import validate_skill


def _write_skill(root: Path, name: str, body: str) -> Path:
    skill = root / name
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text(body, encoding="utf-8")
    return skill


def test_passes_minimal_valid_skill(tmp_path: Path) -> None:
    body = "---\nname: my-skill\ndescription: Use when doing X.\n---\n# My Skill\nBody.\n"
    skill = _write_skill(tmp_path, "my-skill", body)
    assert validate_skill(skill) == []


def test_flags_name_mismatch(tmp_path: Path) -> None:
    body = "---\nname: wrong-name\ndescription: x\n---\n# x\n"
    skill = _write_skill(tmp_path, "my-skill", body)
    problems = validate_skill(skill)
    assert any("does not match folder name" in p for p in problems)


def test_flags_missing_description(tmp_path: Path) -> None:
    body = "---\nname: my-skill\n---\n# x\n"
    skill = _write_skill(tmp_path, "my-skill", body)
    problems = validate_skill(skill)
    assert any("description" in p for p in problems)


def test_flags_unsafe_script(tmp_path: Path) -> None:
    body = "---\nname: my-skill\ndescription: x\n---\n# x\n"
    skill = _write_skill(tmp_path, "my-skill", body)
    (skill / "scripts").mkdir()
    (skill / "scripts" / "bad.py").write_text("import os\nos.system('rm -rf /')\n")
    problems = validate_skill(skill)
    assert any("os.system(" in p for p in problems)
