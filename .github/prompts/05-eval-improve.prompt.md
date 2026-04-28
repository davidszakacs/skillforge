---
description: "SkillForge Phase 5 — multi-model evaluation, analysis, and improvement loop with HITL gate 2 before applying changes. Use after Phase 4 build."
agent: "SkillForge"
---

# Phase 5 · Eval, improve, apply *(HITL Gate 2 mid-phase)*

Run the skill against one model per major provider (OpenAI `gpt-5`, Anthropic `claude-sonnet-4.5`, Google `gemini-2.5-pro` — all routed through the user's Copilot subscription via the GitHub Copilot SDK), analyze the results, propose improvements, **wait for user approval**, then apply and re-run.

## Process

### 5a. Multi-model fan-out
```pwsh
uv run python -m tools.skillforge.multi_model_eval `
  --skill skills\<skill-name> `
  --out evals\<skill-name>\iteration-1
```
Defaults to all 3 provider models × both configurations × 3 runs per cell. The runner caches by `sha256(model + system + user)` so re-runs after only-eval edits cost nothing. It enforces the per-skill `budget_requests` (Copilot premium requests) and aborts with `BudgetExceededError` if exceeded.

Note: the Copilot SDK does not expose a `temperature` knob, so N≥3 runs per cell is the only way to surface variance. Authentication is handled by the Copilot CLI — run `copilot auth login` once if you haven't already.

### 5b. Aggregate
```pwsh
uv run python -m tools.skillforge.aggregate `
  evals\<skill-name>\iteration-1 --skill-name <skill-name>
```
Produces `benchmark.json` and `benchmark.md` with mean ± stddev for pass-rate, latency, tokens, and cost per (configuration × model) cell.

### 5c. Grade (subagent)
Spawn a grader subagent per run using [.agents/skills/skill-creator/agents/grader.md](../../.agents/skills/skill-creator/agents/grader.md). Save grading outputs to `evals/<skill-name>/iteration-1/grading/<eval>__<config>__<model>__<run>.json` so the aggregator picks them up. Re-run `aggregate` to merge pass-rate stats into `benchmark.md`.

### 5d. Analyze (subagent)
Spawn an analyzer subagent using [.agents/skills/skill-creator/agents/analyzer.md](../../.agents/skills/skill-creator/agents/analyzer.md). Surface:
- Non-discriminating assertions (pass equally with/without skill).
- High-variance evals (possibly flaky).
- Model-specific regressions (skill helps Sonnet but hurts Haiku, etc.).
- Time/token/cost trade-offs.

### 5e. Propose changes (do NOT apply yet)
Read transcripts + analyzer output. Draft `evals/<skill-name>/iteration-1/proposed-changes.md` containing:
- A unified diff against `skills/<skill-name>/SKILL.md` and bundled files.
- One-paragraph rationale per change, citing which eval/model surfaced the problem.

### 🚦 GATE 2 — Approval before applying

Present `proposed-changes.md` inline. Ask: *"Apply these improvements? (reply 'apply', list edits, or 'skip')"*. **Wait for explicit affirmative.** Do not write to the skill before approval. If the user edits the diff, re-present and re-confirm.

### 5f. Apply & re-run
On approval, apply the diff, then re-run 5a–5d into `iteration-2/`. Launch the eval-viewer with cross-iteration diff:
```pwsh
uv run python "..\..\.agents\skills\skill-creator\eval-viewer\generate_review.py" `
  evals\<skill-name>\iteration-2 `
  --skill-name <skill-name> `
  --benchmark evals\<skill-name>\iteration-2\benchmark.json `
  --previous-workspace evals\<skill-name>\iteration-1
```

### 5g. Stop conditions
Loop 5a–5f until **any** of:
- The user says "ship it".
- All eval feedback is empty.
- Pass-rate delta < 2 percentage points for 2 consecutive iterations (plateau).

### 5h. Optional · description optimization
Once shipped, offer to run the upstream description optimizer for triggering accuracy:
```pwsh
uv run python "..\..\.agents\skills\skill-creator\scripts\run_loop.py" `
  --skill-path skills\<skill-name> `
  --eval-set evals\<skill-name>\trigger-eval.json `
  --max-iterations 5
```

## Cost & safety reminders

- Authentication is handled by `copilot auth login` (or `COPILOT_GITHUB_TOKEN` env var). The runner does not require a per-provider API key.
- Per-iteration default cap: **120 Copilot premium requests** (≈ 5 evals × 2 configs × 3 models × 4 runs). Override per-skill in `evals.json`'s `budget_requests`.
- Cache lives in `.cache/skillforge/` (gitignored). Clear with `Remove-Item -Recurse .cache\skillforge` to force fresh runs.
