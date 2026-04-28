---
description: "SkillForge Phase 4 — write the skill from the approved spec. Use only after Phase 3 spec approval."
agent: "SkillForge"
---

# Phase 4 · Build the skill

Translate the approved `skills/<skill-name>/SPEC.md` into a working skill plus seed evals.

## Process

1. **Verify the spec is approved** — if `skills/<skill-name>/SPEC.md` is missing or the user has not affirmed it in the conversation, stop and route to Phase 3.
2. **Scaffold from the template**:
   ```pwsh
   Copy-Item -Recurse .agents\skills\template-skill skills\<skill-name>
   ```
3. **Author `skills/<skill-name>/SKILL.md`** following the [skill-creator SKILL.md](../../.agents/skills/skill-creator/SKILL.md) "Skill Writing Guide" — especially:
   - Frontmatter `name` matches the folder name exactly.
   - `description` uses pushy triggering language with concrete trigger phrases.
   - Body explains the *why* behind each instruction, not just the *what*.
   - Keep under 500 lines; offload long content to `references/`.
4. **Bundle assets** as specified in `SPEC.md` under `scripts/`, `references/`, `assets/`. Any script that calls `os.system`, `subprocess(... shell=True)`, `eval`, or `exec` must be flagged in `SKILL.md` and was already approved in the spec's risk register.
5. **Write `skills/<skill-name>/evals/evals.json`** from the spec's candidate evals table:
   ```json
   {
     "skill_name": "<skill-name>",
     "evals": [
       { "id": 1, "name": "<slug>", "prompt": "...", "expectations": ["..."] }
     ],
     "budget_requests": 120
   }
   ```
6. **Validate** in the terminal:
   ```pwsh
   uv run python -m tools.skillforge.quick_validate skills\<skill-name>
   ```
   Fix every problem reported. Do not proceed with warnings.
7. **Commit-ready check**: confirm that `skills/<skill-name>/` contains `SKILL.md`, `SPEC.md`, `evals/evals.json`, and any bundled assets — and nothing else (no scratch files, no `.bak`).
8. Suggest moving to Phase 5.
