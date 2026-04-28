# SkillForge tooling — verified facts

## Python invocation
- `uv` is **not** on PATH in this workspace. Use `.\.venv\Scripts\python.exe` directly.
- Repo root must be on `PYTHONPATH` for `tools.skillforge.*` imports outside `python -m`. For ad-hoc scripts under `evals/<skill>/iteration-N/`, run with `$env:PYTHONPATH = "."` set.

## Copilot SDK (`copilot` package) shape that bit us
- `CopilotClient(config)` takes a **`SubprocessConfig` dataclass**, not a dict. Passing a dict raises `'dict' object has no attribute 'env'`.
- `client.create_session(...)` is **keyword-only** (`*`). Passing a dict positionally raises `takes 1 positional argument but 2 were given`.
- `mcp_servers` dict entries **require** a `tools` field per server (`["*"]` for all, `[]` for none).
- `PermissionRequest.kind` values are: `read`, `memory`, `shell`, `write`, `mcp`, `url`, `custom-tool`, `hook`. There is no `tool` or `network` kind.
- `PermissionRequestResult.kind` accepts: `approve-once`, `reject`, `user-not-available`, `no-result`. There is no `approved` / `denied-interactively-by-user`.
- Tool name on MCP requests arrives in `request.tool_name` (bare short name) with `request.server_name` carrying the MCP server. Don't expect `<server>/<tool>` qualified names.
- `session.send_and_wait()` returns only the **last** `AssistantMessage`. To capture every assistant turn (needed for agentic skills), subscribe via `session.on(handler)` and concatenate `AssistantMessageData` events.

## Eval framework gotchas
- Default `runs_per_cell = 5` (per `SETTINGS`), not 3 as docs suggested. Math: 4 evals × 2 configs × 5 models × 3 runs = **120 cells**, not 72.
- Cache key includes the SKILL.md content, but ALSO the assistant-text serialization. Wipe `.cache/skillforge/` after refactoring `_send_via_copilot`.
- The user's configured Copilot account does **not** have every model in the default `_DEFAULT_MODELS` lineup. Always run a `client.list_models()` pre-flight.
- Live MCP-driven cells take 30-90s each. With 4-way parallelism and a 5-page crawl cap, expect ~15 min for 96 cells.

## Skill writing
- The `EvalCase` schema field is `expectations`, not `assertions` (a leftover from upstream skill-creator docs).
- `quick_validate` is strict about frontmatter `name` matching folder name, and bundled file references. It catches markdown-link typos that VS Code fails silently on.
- The grading.json shape the aggregator expects: `expectations: [{text, passed, evidence}]` + `summary: {n, passed, pass_rate}`. The `pass_rate` is what shows in benchmark.md.
