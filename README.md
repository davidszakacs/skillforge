# SkillForge

A VS Code-native workshop for designing, writing, and continuously hardening AI agent skills.

SkillForge orchestrates a 5-phase workflow on top of Anthropic's [skill-creator](.agents/skills/skill-creator/SKILL.md) tooling and Vercel's [find-skills](.agents/skills/find-skills/SKILL.md) discovery. Two human-in-the-loop approval gates. Multi-model benchmarking against one model from each major provider — `gpt-5` (OpenAI), `claude-sonnet-4.5` (Anthropic), `gemini-2.5-pro` (Google) — all routed through your existing GitHub Copilot subscription via the [GitHub Copilot SDK](https://github.com/github/copilot-sdk). No per-provider API keys to manage.

## Quickstart

```pwsh
# 1. Install uv (https://docs.astral.sh/uv/)
winget install --id=astral-sh.uv -e

# 2. Install Python deps (Copilot CLI is bundled with the SDK)
uv sync

# 3. Sign into GitHub Copilot once
uv run copilot auth login

# 4. (Optional) override defaults
Copy-Item .env.example .env
# Most users do not need to edit anything here.

# 5. Open this repo in VS Code, then in Copilot Chat:
#    @SkillForge build me a skill that ...
```

## The 5 phases

| # | Phase | Output | Gate |
|---|---|---|---|
| 1 | [Context gathering](.github/prompts/01-context.prompt.md) | `evals/<name>/context.md` | — |
| 2 | [Discover prior art](.github/prompts/02-discover.prompt.md) | "Prior art" in `context.md` | — |
| 3 | [Spec for approval](.github/prompts/03-spec.prompt.md) | `skills/<name>/SPEC.md` | **Approval** |
| 4 | [Build the skill](.github/prompts/04-build.prompt.md) | `skills/<name>/SKILL.md` + assets | — |
| 5 | [Eval, improve, apply](.github/prompts/05-eval-improve.prompt.md) | `evals/<name>/iteration-N/benchmark.md` | **Approval** before applying improvements |

The orchestrator agent that drives all five is [`@SkillForge`](.github/agents/skillforge.agent.md).

## Layout

```
skillforge/
├── .agents/skills/                # Installed source skills (managed by `npx skills`)
│   ├── skill-creator/             # Upstream evaluation tooling we wrap
│   ├── find-skills/               # Discovery
│   ├── template-skill/            # Phase 4 scaffolding source
│   └── caveman/
├── .github/
│   ├── agents/skillforge.agent.md # The orchestrator
│   ├── prompts/0[1-5]-*.prompt.md # One per phase
│   ├── instructions/              # Repo conventions (applyTo: skills/**, evals/**)
│   └── workflows/                 # CI: validate on PR, benchmark on dispatch + nightly
├── tools/skillforge/              # Thin Python orchestration layer
│   ├── config.py                  # Default model lineup, schemas, settings
│   ├── multi_model_eval.py        # Parallel async runner over the Copilot SDK
│   ├── aggregate.py               # benchmark.json + benchmark.md
│   ├── quick_validate.py          # Pre-flight skill validation
│   └── tests/                     # pytest
├── skills/<name>/                 # Authored skills live here
├── evals/<name>/                  # Per-skill eval workspaces (iteration-* are gitignored)
├── pyproject.toml
├── .env.example
└── skills-lock.json               # Managed by `npx skills` (don't edit)
```

## Tooling commands

```pwsh
# Validate a skill (frontmatter, name match, broken refs, unsafe scripts)
uv run python -m tools.skillforge.quick_validate skills\<name>

# Run multi-model evaluation
uv run python -m tools.skillforge.multi_model_eval `
  --skill skills\<name> --out evals\<name>\iteration-1

# Run a subset of models
uv run python -m tools.skillforge.multi_model_eval `
  --skill skills\<name> --out evals\<name>\iteration-1 `
  --models gpt-5 claude-sonnet-4.5

# Aggregate results into benchmark.json + benchmark.md
uv run python -m tools.skillforge.aggregate `
  evals\<name>\iteration-1 --skill-name <name>

# Tests
uv run pytest -q

# Security scan
uv run bandit -r tools\skillforge skills -ll
```

## CI

- **`skill-validate.yml`** — runs on every PR touching `skills/**` or `tools/`. Validates changed skills, runs unit tests, runs bandit. No secrets needed.
- **`skill-benchmark.yml`** — `workflow_dispatch` (one skill) + nightly cron (all skills). Uploads `benchmark.md` as artifacts. Requires a `COPILOT_GITHUB_TOKEN` repo secret containing a PAT with Copilot access (the auto-provided `GITHUB_TOKEN` does not include Copilot scope). Workflow gracefully skips when the secret is absent.

## Publishing

Skills live in this monorepo and are installed downstream via:

```pwsh
npx skills add <owner>/skillforge@<skill-name>
```

Tag a release on `main` and the skill is listable on [skills.sh](https://skills.sh/).

## Determinism & budget

- Models are routed through the GitHub Copilot SDK. The SDK does not expose `temperature`, so N=3 runs per cell quantify the variance you'll see in production.
- Content-hashed response cache in `.cache/skillforge/` (gitignored). Cache key = sha256(model + system + user); any skill edit invalidates.
- Per-iteration default budget: **120 Copilot premium requests** (≈ 5 evals × 2 configs × 3 models × 4 runs). Override per-skill in `evals.json`'s `budget_requests`.
- The runner aborts with `BudgetExceededError` if exceeded.
- Override the model lineup with `SKILLFORGE_MODELS=gpt-5,o1,claude-opus-4.5` in `.env`.

## Security

- Authentication flows through the Copilot CLI (`copilot auth login`) or `COPILOT_GITHUB_TOKEN`. No per-provider API keys live in this repo.
- During eval runs the agent's permission handler **denies everything except read operations** so eval outputs aren't contaminated by side effects.
- Bandit scans `tools/skillforge` and `skills/` in CI.
- Bundled scripts using `os.system` / `subprocess(shell=True)` / `eval` / `exec` are flagged by `quick_validate` and require explicit listing in the skill's `SPEC.md` risk register.
- Web-fetched content during Phase 1 research is treated as untrusted (prompt-injection defense).

## Contributing

Open a PR. CI runs validation and tests. For non-trivial skill changes, attach the `benchmark.md` from a local `iteration-*` run.
