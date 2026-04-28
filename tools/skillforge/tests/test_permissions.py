"""Unit tests for the policy-driven permission handler.

Covers `_decide` directly so we don't need a live Copilot SDK to verify the
allow/deny logic. The handler factory is a thin SDK-shaped wrapper around it.
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from tools.skillforge.config import EvalCase, EvalPermissions, EvalSet, MCPServerSpec
from tools.skillforge.multi_model_eval import _decide, _mcp_servers_to_session_dict


# ---------------------------------------------------------------------------
# _decide — pure decision logic
# ---------------------------------------------------------------------------
def test_default_policy_rejects_tool_calls() -> None:
    """The out-of-the-box policy must keep evals comparable: only read+memory."""
    p = EvalPermissions()
    assert _decide(p, "read") == "approve-once"
    assert _decide(p, "memory") == "approve-once"
    assert _decide(p, "mcp", "browser_navigate", "playwright") == "reject"
    assert _decide(p, "shell", "bash") == "reject"
    assert _decide(p, "write") == "reject"
    assert _decide(p, "url", "https://example.com") == "reject"


def test_kind_allowed_no_name_filter_approves_any_tool() -> None:
    """If allowed_tool_kinds permits 'mcp' and no name filter is set, any tool passes."""
    p = EvalPermissions(allowed_tool_kinds=["read", "memory", "mcp"])
    assert _decide(p, "mcp", "browser_navigate", "playwright") == "approve-once"
    assert _decide(p, "mcp", "anything_at_all", "some_server") == "approve-once"
    # Non-listed kinds still rejected.
    assert _decide(p, "shell", "bash") == "reject"


def test_short_tool_name_allowlist() -> None:
    p = EvalPermissions(
        allowed_tool_kinds=["read", "memory", "mcp"],
        allowed_tools=["browser_navigate", "browser_snapshot"],
    )
    assert _decide(p, "mcp", "browser_navigate", "playwright") == "approve-once"
    # Qualified form (server in tool name) also matches the short allowlist.
    assert _decide(p, "mcp", "playwright/browser_snapshot") == "approve-once"
    assert _decide(p, "mcp", "browser_click", "playwright") == "reject"


def test_qualified_tool_name_allowlist() -> None:
    p = EvalPermissions(
        allowed_tool_kinds=["read", "memory", "mcp"],
        allowed_tools=["playwright/browser_navigate"],
    )
    assert _decide(p, "mcp", "playwright/browser_navigate") == "approve-once"
    # Same short name from a different server is NOT permitted.
    assert _decide(p, "mcp", "other/browser_navigate") == "reject"


def test_mcp_server_allowlist_permits_all_tools_from_server() -> None:
    p = EvalPermissions(
        allowed_tool_kinds=["read", "memory", "mcp"],
        allowed_mcp_servers=["playwright"],
    )
    # server_name attr is the canonical signal for MCP requests.
    assert _decide(p, "mcp", "browser_navigate", "playwright") == "approve-once"
    assert _decide(p, "mcp", "browser_close", "playwright") == "approve-once"
    assert _decide(p, "mcp", "some_tool", "other_server") == "reject"
    # Qualified tool-name form also resolves the server.
    assert _decide(p, "mcp", "playwright/browser_navigate") == "approve-once"
    # Bare names with no server context don't satisfy server allowlist alone.
    assert _decide(p, "mcp", "browser_navigate") == "reject"


def test_unknown_kind_rejected_even_with_permissive_policy() -> None:
    p = EvalPermissions(allowed_tool_kinds=["read", "memory", "mcp"])
    assert _decide(p, "telepathy", "noop") == "reject"


# ---------------------------------------------------------------------------
# Schema validation
# ---------------------------------------------------------------------------
def test_unknown_permission_kind_rejected_at_load_time() -> None:
    with pytest.raises(ValidationError) as exc:
        EvalPermissions(allowed_tool_kinds=["read", "telepathy"])
    assert "telepathy" in str(exc.value)


def test_eval_set_permissions_for_resolves_case_override() -> None:
    case_with_override = EvalCase(
        id=1,
        name="case-a",
        prompt="...",
        permissions=EvalPermissions(allowed_tool_kinds=["read", "memory", "mcp"]),
    )
    case_without = EvalCase(id=2, name="case-b", prompt="...")
    suite = EvalSet(
        skill_name="x",
        evals=[case_with_override, case_without],
        permissions=EvalPermissions(allowed_tool_kinds=["read"]),
    )
    assert "mcp" in suite.permissions_for(case_with_override).allowed_tool_kinds
    assert "mcp" not in suite.permissions_for(case_without).allowed_tool_kinds


# ---------------------------------------------------------------------------
# MCP server config serialization
# ---------------------------------------------------------------------------
def test_mcp_server_dict_includes_tools_wildcard() -> None:
    """`tools: ['*']` is required by the SDK schema; permissions enforce the real allowlist."""
    servers = [
        MCPServerSpec(name="playwright", command="npx", args=["@playwright/mcp@latest"]),
        MCPServerSpec(name="excalimate", type="http", url="http://localhost:3001/mcp"),
    ]
    d = _mcp_servers_to_session_dict(servers)
    assert d["playwright"] == {
        "type": "stdio",
        "tools": ["*"],
        "command": "npx",
        "args": ["@playwright/mcp@latest"],
    }
    assert d["excalimate"] == {
        "type": "http",
        "tools": ["*"],
        "url": "http://localhost:3001/mcp",
    }


def test_empty_mcp_server_list_yields_empty_dict() -> None:
    assert _mcp_servers_to_session_dict([]) == {}
