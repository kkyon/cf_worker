"""Repeatable unit tests for Yunhai's Python MCP Worker authorization controls."""

from __future__ import annotations

import os
import sys
from types import SimpleNamespace
import unittest

SRC_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src"))
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from auth import authenticate_bearer_token  # noqa: E402
from mcp_server import CURRENT_CALLER, build_mcp_server  # noqa: E402
from mock_origin import MockOriginClient  # noqa: E402


class _FakeRateLimiter:
    """Test double matching Cloudflare's Workers Rate Limiting binding."""

    def __init__(self, limit: int) -> None:
        self.limit_count = limit
        self.counts: dict[str, int] = {}

    async def limit(self, options: dict) -> SimpleNamespace:
        key = options["key"]
        self.counts[key] = self.counts.get(key, 0) + 1
        return SimpleNamespace(success=self.counts[key] <= self.limit_count)


class TestYunhaiMcpAuthorization(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.origin = MockOriginClient()
        self.limiter = _FakeRateLimiter(limit=2)
        self.mcp, _ = build_mcp_server(self.origin, rate_limiter=self.limiter)

    async def _call_as(self, token: str, tool_name: str, arguments: dict):
        caller = authenticate_bearer_token(f"Bearer {token}")
        self.assertIsNotNone(caller)
        tok = CURRENT_CALLER.set(caller)
        try:
            return await self.mcp.call_tool(tool_name, arguments)
        finally:
            CURRENT_CALLER.reset(tok)

    async def test_list_integrations_returns_only_caller_tenant(self) -> None:
        result = await self._call_as("tok-acme-read", "list_integrations", {})
        self.assertFalse(result.is_error)
        integrations = result.structured_content["integrations"]
        self.assertEqual(len(integrations), 1)
        self.assertEqual(integrations[0]["tenant_id"], "tenant-acme")

    async def test_denied_write_without_write_scope(self) -> None:
        result = await self._call_as(
            "tok-acme-read", "disable_webhook", {"webhook_id": "wh_acme_01"}
        )
        self.assertTrue(result.is_error)
        self.assertEqual(
            result.structured_content["error_code"], "FORBIDDEN_MISSING_SCOPE"
        )
        self.assertEqual(self.origin.get_webhook("wh_acme_01")["status"], "enabled")

    async def test_denied_write_for_other_tenant_webhook(self) -> None:
        result = await self._call_as(
            "tok-acme-write", "disable_webhook", {"webhook_id": "wh_globex_01"}
        )
        self.assertTrue(result.is_error)
        self.assertEqual(
            result.structured_content["error_code"], "FORBIDDEN_CROSS_TENANT"
        )
        self.assertEqual(self.origin.get_webhook("wh_globex_01")["status"], "enabled")

    async def test_allowed_write_disables_own_tenant_webhook(self) -> None:
        result = await self._call_as(
            "tok-acme-write", "disable_webhook", {"webhook_id": "wh_acme_01"}
        )
        self.assertFalse(result.is_error)
        self.assertEqual(result.structured_content["webhook"]["status"], "disabled")
        self.assertEqual(self.origin.get_webhook("wh_acme_01")["status"], "disabled")

    async def test_rate_limit_blocks_excess_disable_webhook_calls(self) -> None:
        r1 = await self._call_as(
            "tok-acme-write", "disable_webhook", {"webhook_id": "wh_acme_01"}
        )
        r2 = await self._call_as(
            "tok-acme-write", "disable_webhook", {"webhook_id": "wh_acme_01"}
        )
        r3 = await self._call_as(
            "tok-acme-write", "disable_webhook", {"webhook_id": "wh_acme_01"}
        )
        self.assertFalse(r1.is_error)
        self.assertFalse(r2.is_error)
        self.assertTrue(r3.is_error)
        self.assertEqual(r3.structured_content["error_code"], "RATE_LIMITED")


if __name__ == "__main__":
    unittest.main()
