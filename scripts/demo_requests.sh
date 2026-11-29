#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${BASE_URL:-http://127.0.0.1:8787}"
ACCEPT="Accept: application/json, text/event-stream"

echo "==> 1. Read tool: list_integrations (scoped to tenant-a)"
curl -sf -X POST "$BASE_URL/mcp" \
  -H "Authorization: Bearer tok-tenant-a-read" \
  -H "Content-Type: application/json" \
  -H "$ACCEPT" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"list_integrations","arguments":{}}}' | python3 -m json.tool

echo ""
echo "==> 2. DENIED WRITE: read-only token lacks webhooks:write scope"
DENIED_SCOPE=$(curl -sf -X POST "$BASE_URL/mcp" \
  -H "Authorization: Bearer tok-tenant-a-read" \
  -H "Content-Type: application/json" \
  -H "$ACCEPT" \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"disable_webhook","arguments":{"webhook_id":"wh_tenant_a_01"}}}')
echo "$DENIED_SCOPE" | python3 -m json.tool
echo "$DENIED_SCOPE" | grep -q "FORBIDDEN_MISSING_SCOPE"

echo ""
echo "==> 3. DENIED WRITE: cross-tenant webhook rejected even with write scope"
DENIED_TENANT=$(curl -sf -X POST "$BASE_URL/mcp" \
  -H "Authorization: Bearer tok-tenant-a-write" \
  -H "Content-Type: application/json" \
  -H "$ACCEPT" \
  -d '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"disable_webhook","arguments":{"webhook_id":"wh_tenant_b_01"}}}')
echo "$DENIED_TENANT" | python3 -m json.tool
echo "$DENIED_TENANT" | grep -q "FORBIDDEN_CROSS_TENANT"

echo ""
echo "==> 4. ALLOWED WRITE: write token disables own tenant webhook wh_tenant_a_01"
ALLOWED_WRITE=$(curl -sf -X POST "$BASE_URL/mcp" \
  -H "Authorization: Bearer tok-tenant-a-write" \
  -H "Content-Type: application/json" \
  -H "$ACCEPT" \
  -d '{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"disable_webhook","arguments":{"webhook_id":"wh_tenant_a_01"}}}')
echo "$ALLOWED_WRITE" | python3 -m json.tool
echo "$ALLOWED_WRITE" | grep -Eq '"status":[[:space:]]*"disabled"'

echo ""
echo "==> 5. RATE LIMITED: 3rd disable_webhook call for tenant-a exceeds limit (2 per 60s)"
RATE_LIMITED=$(curl -sf -X POST "$BASE_URL/mcp" \
  -H "Authorization: Bearer tok-tenant-a-write" \
  -H "Content-Type: application/json" \
  -H "$ACCEPT" \
  -d '{"jsonrpc":"2.0","id":5,"method":"tools/call","params":{"name":"disable_webhook","arguments":{"webhook_id":"wh_tenant_a_01"}}}')
echo "$RATE_LIMITED" | python3 -m json.tool
echo "$RATE_LIMITED" | grep -q "RATE_LIMITED"

echo ""
echo "All live MCP authorization checks passed."
