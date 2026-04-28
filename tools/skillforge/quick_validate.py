"""Lightweight pre-flight validation for a skill folder.

Catches the silent-failure modes documented in the agent-customization skill
references (bad YAML, name/folder mismatch, broken file refs, oversized SKILL.md).
This is what CI runs on every PR touching skills/.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml
from rich.console import Console

MAX_SKILL_LINES = 500  # Soft ceiling per skill-creator guidance
FRONTMATTER_RE = re.compile(r"^---\n(.*?)\n---\n", re.DOTALL)


class ValidationError(Exception):
    pass


def validate_skill(skill_dir: Path) -> list[str]:
    """Return a list of human-readable problems. Empty list = passes."""
    problems: list[str] = []
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.exists():
        return [f"Missing SKILL.md at {skill_md}"]

    raw = skill_md.read_text(encoding="utf-8")

    # Frontmatter
    m = FRONTMATTER_RE.match(raw)
    if not m:
        problems.append("SKILL.md has no YAML frontmatter (`---` ... `---`)")
        return problems
    try:
        fm = yaml.safe_load(m.group(1)) or {}
    except yaml.YAMLError as exc:
        problems.append(f"YAML frontmatter parse error: {exc}")
        return problems

    if not fm.get("name"):
        problems.append("Frontmatter missing required `name` field")
    elif fm["name"] != skill_dir.name:
        problems.append(
            f"Frontmatter name `{fm['name']}` does not match folder name `{skill_dir.name}`"
        )
    if not fm.get("description"):
        problems.append("Frontmatter missing required `description` field")

    # Size
    line_count = raw.count("\n") + 1
    if line_count > MAX_SKILL_LINES:
        problems.append(
            f"SKILL.md is {line_count} lines (>{MAX_SKILL_LINES}). "
            "Consider splitting into references/."
        )

    # Bundled file references — flag obvious broken paths inside the skill folder
    for ref in re.findall(r"\(([^)\s]+\.(?:md|py|json|html|txt))\)", raw):
        # Skip URLs and absolute / external paths
        if ref.startswith(("http", "/", "..")) or ":" in ref:
            continue
        target = skill_dir / ref
        if not target.exists():
            problems.append(f"Broken bundled file reference: `{ref}` (not found in {skill_dir})")

    # Security smell-test on bundled scripts
    scripts = skill_dir / "scripts"
    if scripts.exists():
        for py in scripts.rglob("*.py"):
            text = py.read_text(encoding="utf-8", errors="replace")
            for needle in ("os.system(", "subprocess.Popen(shell=True", "eval(", "exec("):
                if needle in text:
                    problems.append(
                        f"Potentially unsafe call `{needle}` in {py.relative_to(skill_dir)}"
                    )

    return problems


def _main() -> int:
    import argparse

    p = argparse.ArgumentParser(description="Validate one or more SkillForge skills.")
    p.add_argument("skills", nargs="+", type=Path, help="Skill directories to validate")
    args = p.parse_args()

    console = Console()
    any_failed = False
    for skill_dir in args.skills:
        problems = validate_skill(skill_dir)
        if problems:
            any_failed = True
            console.print(f"[red]✗[/red] {skill_dir}")
            for prob in problems:
                console.print(f"   - {prob}")
        else:
            console.print(f"[green]✓[/green] {skill_dir}")
    return 1 if any_failed else 0


if __name__ == "__main__":
    sys.exit(_main())
