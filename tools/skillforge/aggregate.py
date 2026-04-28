"""Aggregate raw runs into benchmark.json + benchmark.md.

Adds `model` and `provider` dimensions on top of the upstream skill-creator schema
so the same table can show per-provider performance side-by-side. Grading
(assertion pass/fail) is delegated to a separate grader subagent and merged here
when grading.json exists.

Cost is reported as Copilot premium requests, not USD — the Copilot SDK does not
expose per-token pricing.
"""

from __future__ import annotations

import json
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any

from .config import RunResult


def _stat(values: list[float]) -> dict[str, float]:
    if not values:
        return {"mean": 0.0, "stddev": 0.0, "min": 0.0, "max": 0.0}
    return {
        "mean": round(statistics.fmean(values), 4),
        "stddev": round(statistics.pstdev(values) if len(values) > 1 else 0.0, 4),
        "min": round(min(values), 4),
        "max": round(max(values), 4),
    }


def _load_grading(
    run_dir: Path, eval_name: str, configuration: str, model_label: str, run_number: int
) -> dict | None:
    """Optional per-cell grading.json produced by a grader subagent."""
    p = run_dir / "grading" / f"{eval_name}__{configuration}__{model_label}__{run_number}.json"
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


def aggregate(run_dir: Path, skill_name: str) -> dict[str, Any]:
    runs_file = run_dir / "runs.json"
    raw = json.loads(runs_file.read_text(encoding="utf-8"))
    runs = [RunResult.model_validate(r) for r in raw]

    # Group by (configuration, model_label)
    by_cell: dict[tuple[str, str], list[RunResult]] = defaultdict(list)
    for r in runs:
        by_cell[(r.configuration, r.model_label)].append(r)

    summary: dict[str, dict[str, Any]] = {}
    for (config, model_label), cell_runs in sorted(by_cell.items()):
        provider = cell_runs[0].provider if cell_runs else "unknown"
        pass_rates: list[float] = []
        for r in cell_runs:
            grading = _load_grading(
                run_dir, r.eval_name, r.configuration, r.model_label, r.run_number
            )
            if grading and "summary" in grading:
                pass_rates.append(grading["summary"].get("pass_rate", 0.0))
        summary[f"{config}__{model_label}"] = {
            "configuration": config,
            "model": model_label,
            "provider": provider,
            "n_runs": len(cell_runs),
            "n_errors": sum(1 for r in cell_runs if r.error),
            "duration_seconds": _stat([r.duration_seconds for r in cell_runs]),
            "premium_requests_total": round(sum(r.premium_requests for r in cell_runs), 3),
            "pass_rate": _stat(pass_rates) if pass_rates else None,
        }

    benchmark = {
        "metadata": {
            "skill_name": skill_name,
            "iteration_dir": str(run_dir),
            "n_runs_total": len(runs),
            "premium_requests_total": round(sum(r.premium_requests for r in runs), 3),
            "transport": "github-copilot-sdk",
        },
        "summary": summary,
        "runs": [r.model_dump(exclude={"output_text"}) for r in runs],
    }
    (run_dir / "benchmark.json").write_text(
        json.dumps(benchmark, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (run_dir / "benchmark.md").write_text(_render_markdown(benchmark), encoding="utf-8")
    return benchmark


def _render_markdown(b: dict[str, Any]) -> str:
    md = [f"# Benchmark · {b['metadata']['skill_name']}", ""]
    md.append(
        f"- Total runs: **{b['metadata']['n_runs_total']}** · "
        f"Total premium requests: **{b['metadata']['premium_requests_total']:.1f}** · "
        f"Transport: `{b['metadata']['transport']}`"
    )
    md.append("")
    md.append(
        "| Configuration | Provider | Model | N | Errors | "
        "Pass rate | Duration (s) | Premium requests |"
    )
    md.append("|---|---|---|---:|---:|---|---|---:|")
    for cell in b["summary"].values():
        pr = cell["pass_rate"]
        pr_str = f"{pr['mean']:.2f} ± {pr['stddev']:.2f}" if pr else "—"
        d = cell["duration_seconds"]
        md.append(
            f"| {cell['configuration']} | {cell['provider']} | {cell['model']} | "
            f"{cell['n_runs']} | {cell['n_errors']} | {pr_str} | "
            f"{d['mean']:.1f} ± {d['stddev']:.1f} | "
            f"{cell['premium_requests_total']:.1f} |"
        )
    md.append("")
    return "\n".join(md)


def _main() -> None:
    import argparse

    p = argparse.ArgumentParser(description="Aggregate SkillForge runs into a benchmark.")
    p.add_argument("run_dir", type=Path, help="Iteration directory containing runs.json")
    p.add_argument("--skill-name", required=True)
    args = p.parse_args()
    aggregate(args.run_dir, args.skill_name)


if __name__ == "__main__":
    _main()
