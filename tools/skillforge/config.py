"""Configuration, default model lineup, and pydantic schemas for SkillForge.

Single source of truth for everything tunable. Keep this file small and well-commented;
prompts and tooling cite it by path.

Backed by the GitHub Copilot SDK — costs are counted as Copilot "premium requests"
(not USD per token), since billing flows through the user's Copilot subscription.
There is also no `temperature` knob exposed by the SDK, which is why we run N≥3
runs per cell to surface system-level variance.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from pydantic import BaseModel, Field, field_validator

# Load .env once at import time. python-dotenv is a no-op if the file is missing,
# which is fine for unit tests that monkeypatch env vars directly.
load_dotenv()

REPO_ROOT = Path(__file__).resolve().parents[2]


# ---------------------------------------------------------------------------
# Default model lineup (one per major provider, all routed via Copilot CLI)
# ---------------------------------------------------------------------------
# Model IDs come from the Copilot CLI's model registry — call
# `await CopilotClient().list_models()` for the live list. We pin a representative
# model from each provider and let users override via the SKILLFORGE_MODELS env var.
class ModelSpec(BaseModel):
    """A single Copilot-routed model to evaluate against."""

    id: str  # Copilot model id, e.g. "gpt-5", "claude-sonnet-4.5", "gemini-2.5-pro"
    label: str  # Short display label for benchmark tables
    provider: str  # "openai" | "anthropic" | "google" — for reporting only

    # Estimated premium-request weight per call. Used purely for budget accounting,
    # since the SDK does not expose USD pricing. Defaults to 1.0; tune if a model
    # is known to consume more quota per call (e.g. reasoning-heavy variants).
    request_weight: float = 1.0


_DEFAULT_MODELS: tuple[ModelSpec, ...] = (
    ModelSpec(id="gpt-5", label="gpt-5", provider="openai"),
    ModelSpec(id="claude-sonnet-4.5", label="claude-sonnet-4.5", provider="anthropic"),
    ModelSpec(id="gemini-2.5-pro", label="gemini-2.5-pro", provider="google"),
)


def _models_from_env() -> tuple[ModelSpec, ...]:
    """If SKILLFORGE_MODELS=foo,bar is set, override the default lineup.

    Provider is inferred from the id prefix. Unknown providers fall back to "other".
    """
    raw = os.getenv("SKILLFORGE_MODELS", "").strip()
    if not raw:
        return _DEFAULT_MODELS
    out: list[ModelSpec] = []
    for chunk in (s.strip() for s in raw.split(",") if s.strip()):
        provider = (
            "openai" if chunk.startswith(("gpt", "o"))
            else "anthropic" if chunk.startswith("claude")
            else "google" if chunk.startswith("gemini")
            else "other"
        )
        out.append(ModelSpec(id=chunk, label=chunk, provider=provider))
    return tuple(out)


MODELS: tuple[ModelSpec, ...] = _models_from_env()


def model_by_label(label: str) -> ModelSpec:
    for m in MODELS:
        if m.label == label:
            return m
    raise KeyError(f"Unknown model label: {label}. Known: {[m.label for m in MODELS]}")


# ---------------------------------------------------------------------------
# Runtime settings
# ---------------------------------------------------------------------------
class Settings(BaseModel):
    """Process-wide runtime settings, populated from env with safe defaults."""

    # GitHub token — only required if the Copilot CLI is not already logged in.
    # When this is empty, the SDK falls back to the OAuth credentials stored by
    # `copilot auth login`. We never hard-fail on missing token: the CLI may have
    # auth even when the env doesn't.
    github_token: str = Field(
        default_factory=lambda: (
            os.getenv("COPILOT_GITHUB_TOKEN")
            or os.getenv("GH_TOKEN")
            or os.getenv("GITHUB_TOKEN")
            or ""
        )
    )
    cache_dir: Path = Field(
        default_factory=lambda: REPO_ROOT
        / os.getenv("SKILLFORGE_CACHE_DIR", ".cache/skillforge")
    )
    # Premium-request budget per skill iteration (each `session.send` ≈ 1 request,
    # weighted by ModelSpec.request_weight). Set conservatively so a misconfigured
    # eval can't drain a whole monthly quota.
    default_budget_requests: float = Field(
        default_factory=lambda: float(os.getenv("SKILLFORGE_DEFAULT_BUDGET_REQUESTS", "120"))
    )
    max_parallel: int = Field(
        default_factory=lambda: int(os.getenv("SKILLFORGE_MAX_PARALLEL", "4"))
    )
    runs_per_cell: int = 3  # N runs per (eval, configuration, model) cell
    request_timeout_seconds: float = 300.0  # Agent sessions can take time

    def has_explicit_token(self) -> bool:
        return bool(self.github_token)


SETTINGS = Settings()


# ---------------------------------------------------------------------------
# Eval & run schemas
# ---------------------------------------------------------------------------
Configuration = Literal["with_skill", "without_skill"]

# Permission "kinds" the Copilot SDK reports on permission requests. These are
# the literal values of `PermissionRequestKind` in the SDK; treating anything
# else as opaque keeps us forward-compatible.
KNOWN_PERMISSION_KINDS: frozenset[str] = frozenset(
    {"read", "memory", "shell", "write", "mcp", "url", "custom-tool", "hook"}
)


class EvalPermissions(BaseModel):
    """What the agent is allowed to do during a benchmark run.

    Default deny: only read + memory operations are permitted. This keeps
    plan-only evals comparable across models by walling off side effects.
    Skills that legitimately need tools (e.g. driving an MCP server, writing
    output files, running shell commands) must opt in **explicitly** so the
    policy is auditable from the eval set itself.

    Resolution order: per-`EvalCase` override > suite-level `EvalSet` value >
    this default.

    Kind names match `PermissionRequestKind` in the Copilot SDK:
    ``read``, ``memory``, ``shell``, ``write``, ``mcp``, ``url``,
    ``custom-tool``, ``hook``. The name-level allowlists (`allowed_tools`,
    `allowed_mcp_servers`) only filter requests that actually carry a
    ``tool_name`` — typically ``mcp`` and ``custom-tool`` requests.
    """

    # Coarse-grained gate: which SDK permission `kind`s are permitted at all.
    allowed_tool_kinds: list[str] = Field(default_factory=lambda: ["read", "memory"])

    # Fine-grained allowlist of fully-qualified tool names (e.g.
    # "playwright/browser_navigate") OR short tool names (e.g.
    # "browser_navigate"). When empty, no name-level filter is applied — the
    # `allowed_tool_kinds` gate is the only check. When non-empty, a tool call
    # is approved only if its name (full or short) is listed.
    allowed_tools: list[str] = Field(default_factory=list)

    # MCP server allowlist. Matches `PermissionRequest.server_name` for `mcp`
    # requests, or the prefix before "/" in a fully-qualified tool name.
    # Use this when you want to allow *every* tool from a given server without
    # enumerating each one. Empty means no server-level allowance.
    allowed_mcp_servers: list[str] = Field(default_factory=list)

    @field_validator("allowed_tool_kinds")
    @classmethod
    def _kinds_known(cls, v: list[str]) -> list[str]:
        bad = [k for k in v if k not in KNOWN_PERMISSION_KINDS]
        if bad:
            raise ValueError(
                f"Unknown permission kinds {bad!r}. "
                f"Known kinds: {sorted(KNOWN_PERMISSION_KINDS)}"
            )
        return v


class MCPServerSpec(BaseModel):
    """Pass-through config for an MCP server an eval session should expose.

    Mirrors the VS Code MCP config shape so users can copy entries between
    `mcp.json` and `evals.json` verbatim. The Copilot SDK consumes this dict
    when building the session; the exact key set may evolve with the SDK, so
    we serialize a minimal-but-stable subset and drop None/empty values.

    Listing a server here is **not** sufficient on its own — the corresponding
    `EvalPermissions.allowed_mcp_servers` (or `allowed_tools`) entries must
    also approve the calls.
    """

    name: str  # short id used in tool prefixes, e.g. "playwright"
    type: Literal["stdio", "http"] = "stdio"
    command: str | None = None  # stdio: executable
    args: list[str] = Field(default_factory=list)  # stdio: argv tail
    url: str | None = None  # http: endpoint
    env: dict[str, str] = Field(default_factory=dict)


class EvalCase(BaseModel):
    """One row in evals/<skill>/evals.json."""

    id: int
    name: str  # short slug, used as directory name (e.g. "extracts-titles")
    prompt: str
    expected_output: str = ""
    files: list[str] = Field(default_factory=list)
    expectations: list[str] = Field(default_factory=list)
    # Per-case override; when set, replaces the suite-level permissions for
    # this case only. Use sparingly — most skills want one suite-wide policy.
    permissions: EvalPermissions | None = None


class EvalSet(BaseModel):
    skill_name: str
    evals: list[EvalCase]
    # Per-skill budget override; falls back to SETTINGS.default_budget_requests.
    budget_requests: float | None = None
    # Suite-level default permission policy. Per-case `permissions` overrides.
    permissions: EvalPermissions = Field(default_factory=EvalPermissions)
    # MCP servers to expose to every session in this suite.
    mcp_servers: list[MCPServerSpec] = Field(default_factory=list)

    @field_validator("evals")
    @classmethod
    def _names_unique(cls, v: list[EvalCase]) -> list[EvalCase]:
        names = [e.name for e in v]
        if len(names) != len(set(names)):
            raise ValueError("Eval names must be unique within a skill.")
        return v

    def permissions_for(self, case: EvalCase) -> EvalPermissions:
        """Resolve the effective permission policy for one case."""
        return case.permissions or self.permissions


class RunResult(BaseModel):
    """One result for one (eval, configuration, model, run_number) cell."""

    eval_id: int
    eval_name: str
    configuration: Configuration
    model_label: str
    provider: str
    run_number: int  # 1-indexed
    output_text: str
    duration_seconds: float
    premium_requests: float  # Weighted count, 0 on cache hit
    cached: bool = False
    error: str | None = None
