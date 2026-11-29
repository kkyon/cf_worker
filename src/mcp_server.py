"""Minimal MCP server using the official Python MCP SDK (v2 MCPServer).

Exposes two synthetic tools (`list_integrations` and `disable_webhook`) with
out-of-prompt authorization: write scope and tenant ownership are enforced
server-side from the authenticated Bearer token.
"""

from __future__ import annotations

import json
from contextvars import ContextVar
from typing import Any, Dict, Optional, Tuple

from mcp.server.mcpserver import MCPServer
from mcp.types import CallToolResult, TextContent, ToolAnnotations

from auth import Caller
from mock_origin import MockOriginClient

# Set by the Worker entrypoint after Bearer token verification.
CURRENT_CALLER: ContextVar[Optional[Caller]] = ContextVar(
    "yunhai_current_caller", default=None
)


def _ok(data: Dict[str, Any]) -> CallToolResult:
    return CallToolResult(
        is_error=False,
        content=[TextContent(type="text", text=json.dumps(data))],
        structured_content=data,
    )


def _error(code: str, message: str) -> CallToolResult:
    payload = {"error_code": code, "message": message}
    return CallToolResult(
        is_error=True,
        content=[TextContent(type="text", text=json.dumps(payload))],
        structured_content=payload,
    )


async def _is_rate_limited(rate_limiter: Any, key: str) -> bool:
    """Check Cloudflare Workers Rate Limiting binding (`env.WRITE_TOOL_LIMITER`)."""
    if rate_limiter is None:
        return False
    try:
        from js import Object
        from pyodide.ffi import to_js

        outcome = await rate_limiter.limit(
            to_js({"key": key}, dict_converter=Object.fromEntries)
        )
    except ImportError:
        outcome = await rate_limiter.limit({"key": key})
    return not bool(outcome.success)


def build_mcp_server(
    origin: MockOriginClient,
    rate_limiter: Any = None,
) -> Tuple[MCPServer, Any]:
    mcp = MCPServer(name="yunhai-mcp-pilot", version="0.1.0")

    @mcp.tool(
        name="list_integrations",
        description="Read-only: list integrations belonging to the caller's tenant.",
        annotations=ToolAnnotations(read_only_hint=True, destructive_hint=False),
    )
    def list_integrations() -> CallToolResult:
        caller = CURRENT_CALLER.get()
        if caller is None:
            return _error("UNAUTHENTICATED", "Valid Bearer token required.")
        if "integrations:read" not in caller.scopes:
            return _error("FORBIDDEN_MISSING_SCOPE", "Requires 'integrations:read' scope.")

        return _ok(
            {
                "tenant_id": caller.tenant_id,
                "integrations": origin.list_integrations(caller.tenant_id),
            }
        )

    @mcp.tool(
        name="disable_webhook",
        description="Write: disable a webhook owned by the caller's tenant. Requires webhooks:write.",
        annotations=ToolAnnotations(read_only_hint=False, destructive_hint=True),
    )
    async def disable_webhook(webhook_id: str) -> CallToolResult:
        caller = CURRENT_CALLER.get()
        if caller is None:
            return _error("UNAUTHENTICATED", "Valid Bearer token required.")
        if "webhooks:write" not in caller.scopes:
            return _error(
                "FORBIDDEN_MISSING_SCOPE",
                "Requires 'webhooks:write' scope (enforced outside the prompt).",
            )

        if await _is_rate_limited(rate_limiter, f"{caller.tenant_id}:disable_webhook"):
            return _error(
                "RATE_LIMITED",
                "Rate limit exceeded for tool 'disable_webhook'.",
            )

        webhook = origin.get_webhook(webhook_id.strip())
        if webhook is None:
            return _error("WEBHOOK_NOT_FOUND", f"Webhook '{webhook_id}' not found.")

        if webhook["tenant_id"] != caller.tenant_id:
            return _error(
                "FORBIDDEN_CROSS_TENANT",
                f"Webhook '{webhook_id}' does not belong to tenant '{caller.tenant_id}'.",
            )

        updated = origin.disable_webhook(webhook["webhook_id"])
        return _ok({"webhook": updated})

    app = mcp.streamable_http_app(
        streamable_http_path="/mcp",
        json_response=True,
        stateless_http=True,
    )
    return mcp, app

