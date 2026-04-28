---
description: "SkillForge Phase 3 — write the skill spec/plan and obtain explicit user approval (HITL gate 1). Use after Phase 2 prior-art review."
agent: "SkillForge"
---

# Phase 3 · Spec for approval *(HITL Gate 1)*

Produce `skills/<skill-name>/SPEC.md` and **stop until the user explicitly approves it**. Do not begin Phase 4 without approval.

## Process

1. **Synthesize** `evals/<skill-name>/context.md` (Phases 1+2) into a concrete plan.
2. **Author** `skills/<skill-name>/SPEC.md` using the template below. The candidate eval prompts and assertions in this spec become the seed for `evals/evals.json` in Phase 4 — invest in them.
3. **Cite** the patterns from [.agents/skills/skill-creator/SKILL.md](../../.agents/skills/skill-creator/SKILL.md) ("Skill Writing Guide"). Do not restate them; link.
4. **Present the spec inline** to the user with a summary of the most important decisions, then ask: *"Approve this spec to proceed to Phase 4? (reply 'approved' or list changes)"*.
5. **Wait.** Treat any reply that is not an explicit affirmative as a request for changes. Iterate until approved.

## SPEC.md template

```markdown
# SPEC · <skill-name>

## Frontmatter (final)
- **name**: <skill-name>
- **description**: <one paragraph; pushy triggering language per skill-creator guidance>

## Scope
- **In**: <bullet list>
- **Out**: <bullet list — what this skill explicitly will not handle>

## Output formats
<file types / structure / example>

## Architecture
- **SKILL.md sections**: <list>
- **scripts/**: <files to bundle, why>
- **references/**: <files to bundle, why>
- **assets/**: <templates / icons>
- **External deps**: <minimal>

## Candidate evals (3-5)
| ID | Name | Prompt | Expected output | Assertions |
|---|---|---|---|---|
| 1 | <slug> | <prompt> | <expected> | <bullet list of objective checks> |

## Risk register
| Risk | Mitigation |
|---|---|
| Prompt injection from <surface> | <defense> |
| Cost ceiling exceeded | per-skill `budget_usd` in evals.json |
| <other> | <other> |

## Budget
- **Per-iteration cap**: <N> Copilot premium requests (default 120)
- Note: billing flows through the user's Copilot subscription, not USD-priced API calls.
```

## Approval contract

The chat must explicitly receive an affirmative ("approved", "ship it", "go ahead", or equivalent) before Phase 4. If the user goes silent or replies ambiguously, re-prompt. **Do not infer approval.**
