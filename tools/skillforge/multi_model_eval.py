"""Multi-model parallel eval runner — backed by the GitHub Copilot SDK.

For each (eval × configuration × model × run_number) cell, open a Copilot session,
send the eval prompt, and capture the assistant's response. The skill's SKILL.md
is injected as the session's system message for `with_skill` runs; `without_skill`
uses a neutral helpful-assistant system message — that delta quantifies the skill's
marginal contribution.

Why Copilot SDK instead of provider APIs:
- Uses the user's existing Copilot subscription (no per-token API keys).
- Single integration covers OpenAI, Anthropic, and Google models via Copilot routing.
- Same auth/rate limits the user already has in VS Code.

Trade-offs vs provider APIs:
- No `temperature` knob — Copilot CLI does not expose it. N≥3 runs per cell are
  the only way to surface variance.
- No per-token USD pricing — billing flows through Copilot premium requests, so
  budgets are counted in weighted requests instead of dollars.
- Sessions are agentic: the model can invoke tools. We deny everything except
  reads via the permission handler so eval runs stay comparable.
"""

from __future__ import annotations

import asyncio
import json
import time
from pathlib import Path
from typing import Any, Literal

from copilot import CopilotClient, SubprocessConfig  # type: ignore[import-not-found]
from rich.console import Console
from rich.progress import (
    BarColumn,
    Progress,
    SpinnerColumn,
    TextColumn,
    TimeElapsedColumn,
)

from . import cache
from .config import (
    MODELS,
    SETTINGS,
    EvalCase,
    EvalPermissions,
    EvalSet,
    MCPServerSpec,
    ModelSpec,
    RunResult,
    model_by_label,
)

DEFAULT_BASELINE_SYSTEM = (
    "You are a helpful, careful assistant. Complete the user's task to the best of your ability."
)


class BudgetExceededError(RuntimeError):
    """Raised when the cumulative premium-request count would exceed the budget."""


def _load_skill_system_prompt(skill_path: Path) -> str:
    """Use the full SKILL.md as the system prompt for `with_skill` runs.

    This mirrors how a real agent loads the skill into context.
    """
    skill_md = skill_path / "SKILL.md"
    if not skill_md.exists():
        raise FileNotFoundError(f"SKILL.md not found at {skill_md}")
    return skill_md.read_text(encoding="utf-8")


def _decide(
    policy: EvalPermissions,
    kind: str,
    tool_name: str | None = None,
    server_name: str | None = None,
) -> Literal["approve-once", "reject"]:
    """Pure permission decision — broken out so it's trivially unit-testable.

    Rules, in order:
      1. If `kind` is not in `policy.allowed_tool_kinds`, reject.
      2. If the call carries a tool name AND any name-level allowlist is
         configured (`allowed_tools` or `allowed_mcp_servers`), the call must
         match one of them; otherwise reject.
      3. Otherwise approve.

    The return values are the literal SDK `PermissionRequestResultKind` strings
    so the handler can pass them through unchanged.
    """
    if kind not in set(policy.allowed_tool_kinds):
        return "reject"

    has_name_filter = bool(policy.allowed_tools) or bool(policy.allowed_mcp_servers)
    if tool_name and has_name_filter:
        # Tool names from the SDK are typically bare short names for MCP tools
        # (the `server_name` field carries the server). Some calls may arrive
        # already qualified as "<server>/<tool>".
        if "/" in tool_name:
            qual_server, _, short = tool_name.partition("/")
        else:
            qual_server, short = "", tool_name
        effective_server = server_name or qual_server
        if tool_name in policy.allowed_tools or short in policy.allowed_tools:
            return "approve-once"
        if effective_server and effective_server in policy.allowed_mcp_servers:
            return "approve-once"
        return "reject"

    return "approve-once"


def _make_permission_handler(policy: EvalPermissions):  # type: ignore[no-untyped-def]
    """Build an SDK-shaped permission handler that enforces `policy`.

    The Copilot SDK calls this synchronously per request with a
    `PermissionRequest` and an env dict. We extract `kind`, `tool_name`, and
    `server_name` from the request and defer to `_decide` so the policy logic
    stays pure.
    """

    def handler(request, _env):  # type: ignore[no-untyped-def]
        from copilot.session import PermissionRequestResult  # type: ignore[import-not-found]

        kind = getattr(request, "kind", None)
        kind_value = kind.value if hasattr(kind, "value") else str(kind)
        tool_name = getattr(request, "tool_name", None)
        server_name = getattr(request, "server_name", None)
        decision = _decide(policy, kind_value, tool_name, server_name)
        return PermissionRequestResult(kind=decision)

    return handler


def _mcp_servers_to_session_dict(
    servers: list[MCPServerSpec],
) -> dict[str, dict[str, Any]]:
    """Convert our schema into the SDK's mcp_servers dict shape.

    The SDK's MCPServerConfig requires a `tools` field (`[]` = none, `["*"]`
    = all). We pass `["*"]` to expose every tool from the server and let the
    permission handler enforce our actual allowlist — this means a single
    name allowlist in `EvalPermissions` is the source of truth, instead of
    splitting policy across two layers.
    """
    out: dict[str, dict[str, Any]] = {}
    for s in servers:
        entry: dict[str, Any] = {"type": s.type, "tools": ["*"]}
        if s.command is not None:
            entry["command"] = s.command
        if s.args:
            entry["args"] = s.args
        if s.url is not None:
            entry["url"] = s.url
        if s.env:
            entry["env"] = s.env
        out[s.name] = entry
    return out


async def _send_via_copilot(
    client: CopilotClient,
    model: ModelSpec,
    system: str,
    user: str,
    policy: EvalPermissions,
    mcp_servers: list[MCPServerSpec],
) -> dict[str, Any]:
    """Open a one-shot session, send the prompt, return concatenated assistant text.

    A new session is created per call so cells stay independent (no cross-eval
    context bleed). `system_message.mode = "replace"` ensures we control exactly
    what the model sees in the system slot. `policy` and `mcp_servers` come
    from the resolved per-case eval config so each session gets the minimum
    surface its task actually needs.

    We capture **every** `AssistantMessage` event (not just the last one
    `send_and_wait` returns) — agentic sessions that drive tools often emit
    multiple assistant messages, and grading the whole transcript instead of
    just the final reply gives a fairer picture of what the skill produced.
    """
    import asyncio

    from copilot.generated.session_events import (  # type: ignore[import-not-found]
        AssistantMessageData,
        SessionErrorData,
        SessionIdleData,
    )

    session_kwargs: dict[str, Any] = {
        "on_permission_request": _make_permission_handler(policy),
        "model": model.id,
        "system_message": {"mode": "replace", "content": system},
        # Disable automatic context compaction — single-turn evals don't need it
        # and it adds variance.
        "infinite_sessions": {"enabled": False},
    }
    if mcp_servers:
        session_kwargs["mcp_servers"] = _mcp_servers_to_session_dict(mcp_servers)

    async with await client.create_session(**session_kwargs) as session:
        chunks: list[str] = []
        idle_event = asyncio.Event()
        error_msg: list[str] = []

        def on_event(event):  # type: ignore[no-untyped-def]
            data = getattr(event, "data", None)
            if isinstance(data, AssistantMessageData):
                content = (getattr(data, "content", "") or "")
                if content:
                    chunks.append(content)
            elif isinstance(data, SessionIdleData):
                idle_event.set()
            elif isinstance(data, SessionErrorData):
                error_msg.append(getattr(data, "message", "") or "session error")
                idle_event.set()

        unsubscribe = session.on(on_event)
        try:
            await session.send(user)
            await asyncio.wait_for(idle_event.wait(), timeout=SETTINGS.request_timeout_seconds)
        finally:
            unsubscribe()

        if error_msg:
            raise RuntimeError(f"Copilot session error: {error_msg[0]}")

        return {"text": "\n\n".join(c.strip() for c in chunks if c.strip()).strip()}


async def _call_model(
    client: CopilotClient,
    model: ModelSpec,
    system: str,
    user: str,
    policy: EvalPermissions,
    mcp_servers: list[MCPServerSpec],
) -> tuple[dict[str, Any], bool]:
    """Return (response_dict, cached)."""
    cached = cache.get(model.id, system, user)
    if cached is not None:
        return cached, True
    record = await _send_via_copilot(client, model, system, user, policy, mcp_servers)
    cache.put(model.id, system, user, record)
    return record, False


async def _run_one(
    client: CopilotClient,
    sem: asyncio.Semaphore,
    eval_case: EvalCase,
    configuration: str,
    model: ModelSpec,
    run_number: int,
    skill_system: str,
    policy: EvalPermissions,
    mcp_servers: list[MCPServerSpec],
) -> RunResult:
    system = skill_system if configuration == "with_skill" else DEFAULT_BASELINE_SYSTEM
    async with sem:
        t0 = time.perf_counter()
        try:
            record, cached = await _call_model(
                client, model, system, eval_case.prompt, policy, mcp_servers
            )
            duration = time.perf_counter() - t0
            return RunResult(
                eval_id=eval_case.id,
                eval_name=eval_case.name,
                configuration=configuration,  # type: ignore[arg-type]
                model_label=model.label,
                provider=model.provider,
                run_number=run_number,
                output_text=record["text"],
                duration_seconds=duration,
                premium_requests=0.0 if cached else model.request_weight,
                cached=cached,
            )
        except Exception as exc:  # noqa: BLE001 — surface as a failed run, don't crash the batch
            return RunResult(
                eval_id=eval_case.id,
                eval_name=eval_case.name,
                configuration=configuration,  # type: ignore[arg-type]
                model_label=model.label,
                provider=model.provider,
                run_number=run_number,
                output_text="",
                duration_seconds=time.perf_counter() - t0,
                premium_requests=0.0,
                cached=False,
                error=f"{type(exc).__name__}: {exc}",
            )


async def run_eval_set(
    eval_set: EvalSet,
    skill_path: Path,
    output_dir: Path,
    models: tuple[ModelSpec, ...] = MODELS,
    runs_per_cell: int | None = None,
    console: Console | None = None,
) -> list[RunResult]:
    """Fan out all (eval, config, model, run) cells in parallel under a semaphore."""
    out: Console = console if console is not None else Console()
    runs_per_cell = runs_per_cell or SETTINGS.runs_per_cell
    budget = eval_set.budget_requests or SETTINGS.default_budget_requests

    skill_system = _load_skill_system_prompt(skill_path)

    # The Copilot CLI handles auth itself (OAuth login or env var). If neither is
    # available the SDK will raise on first session creation — we let that surface
    # naturally rather than guessing here.
    if SETTINGS.has_explicit_token():
        client_cfg = SubprocessConfig(github_token=SETTINGS.github_token)
    else:
        client_cfg = SubprocessConfig()

    sem = asyncio.Semaphore(SETTINGS.max_parallel)

    async with CopilotClient(client_cfg) as client:
        # Pre-flight: filter out models the connected Copilot account can't
        # serve. Otherwise every cell for an unknown model produces a dead run
        # and burns task slots in `as_completed` for nothing.
        try:
            available_ids = {m.id for m in await client.list_models()}
        except Exception as exc:  # noqa: BLE001 — non-fatal; fall back to no filter
            out.print(
                f"[yellow]![/yellow] could not list available models ({exc}); "
                f"running with all configured models"
            )
            available_ids = {m.id for m in models}
        filtered_models = tuple(m for m in models if m.id in available_ids)
        skipped = [m for m in models if m.id not in available_ids]
        for m in skipped:
            out.print(
                f"[yellow]![/yellow] skipping unavailable model `{m.id}` "
                f"({m.provider}); not in this account's model list"
            )
        if not filtered_models:
            raise RuntimeError(
                "No configured models are available in this Copilot account. "
                f"Configured: {[m.id for m in models]}. "
                f"Available sample: {sorted(available_ids)[:5]}"
            )
        models = filtered_models

        tasks: list[asyncio.Task[RunResult]] = []
        for eval_case in eval_set.evals:
            policy = eval_set.permissions_for(eval_case)
            mcp_servers = eval_set.mcp_servers
            for config in ("with_skill", "without_skill"):
                for model in models:
                    for run_number in range(1, runs_per_cell + 1):
                        tasks.append(
                            asyncio.create_task(
                                _run_one(
                                    client,
                                    sem,
                                    eval_case,
                                    config,
                                    model,
                                    run_number,
                                    skill_system,
                                    policy,
                                    mcp_servers,
                                )
                            )
                        )

        results: list[RunResult] = []
        spent = 0.0
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("{task.completed}/{task.total}"),
            TimeElapsedColumn(),
            console=out,
        ) as progress:
            bar = progress.add_task("Running evals", total=len(tasks))
            for coro in asyncio.as_completed(tasks):
                result = await coro
                results.append(result)
                spent += result.premium_requests
                progress.update(bar, advance=1)
                if spent > budget:
                    for t in tasks:
                        if not t.done():
                            t.cancel()
                    raise BudgetExceededError(
                        f"Budget {budget:.0f} premium requests exceeded "
                        f"(spent {spent:.1f}). "
                        f"Completed {len(results)}/{len(tasks)} runs."
                    )

    output_dir.mkdir(parents=True, exist_ok=True)
    raw = output_dir / "runs.json"
    raw.write_text(
        json.dumps([r.model_dump() for r in results], indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    out.print(
        f"[green]✓[/green] {len(results)} runs · "
        f"{spent:.1f} premium requests · "
        f"{sum(r.cached for r in results)} cache hits · saved to {raw}"
    )
    return results


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------
def _main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Run a SkillForge multi-model eval.")
    parser.add_argument("--skill", required=True, type=Path, help="Path to skills/<name>/")
    parser.add_argument(
        "--evals",
        type=Path,
        default=None,
        help="Path to evals.json (defaults to <skill>/evals/evals.json)",
    )
    parser.add_argument(
        "--out",
        type=Path,
        required=True,
        help="Output directory (e.g. evals/<name>/iteration-1/)",
    )
    parser.add_argument(
        "--models",
        nargs="*",
        default=None,
        help="Model labels to run (default: all). e.g. gpt-5 claude-sonnet-4.5",
    )
    parser.add_argument("--runs", type=int, default=None, help="Runs per cell (default 3)")
    args = parser.parse_args()

    evals_path = args.evals or (args.skill / "evals" / "evals.json")
    eval_set = EvalSet.model_validate_json(evals_path.read_text(encoding="utf-8"))
    chosen = (
        tuple(model_by_label(label) for label in args.models) if args.models else MODELS
    )
    asyncio.run(
        run_eval_set(eval_set, args.skill, args.out, models=chosen, runs_per_cell=args.runs)
    )


if __name__ == "__main__":
    _main()
