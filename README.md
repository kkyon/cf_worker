# Yunhai MCP Thin Slice (Python Cloudflare Worker)

A minimal, locally runnable **Cloudflare Python Worker** (`python_workers`) using the official [Model Context Protocol Python SDK](https://github.com/modelcontextprotocol/python-sdk) (`mcp` v2 `MCPServer` with `@mcp.tool` and `ToolAnnotations`) exposing `POST /mcp` on synthetic data.

> **Demo-only note:** Uses static synthetic tokens (`src/auth.py`) and an in-memory mock origin (`src/mock_origin.py`). No real customer data or paid Cloudflare add-ons are required to run locally, and no regional data-location claim is implied.

## Tools & Out-of-Prompt Authorization

| Tool | Type | Server-Side Controls |
|---|---|---|
| `list_integrations` | Read | Requires `integrations:read` scope; returns only integrations belonging to the token's `tenant_id`. |
| `disable_webhook` | Write | Requires `webhooks:write` scope (`FORBIDDEN_MISSING_SCOPE`), enforces Workers Rate Limiting (`WRITE_TOOL_LIMITER` keyed on `<tenant_id>:disable_webhook`, `limit: 2 / 60s` -> `RATE_LIMITED`), and verifies target tenant ownership (`FORBIDDEN_CROSS_TENANT`) before mutating state. |

## Tool rate limit implementation 
1. Workers Rate Limiting binding (ratelimits). Best-effort per location; not a strict global counter.
2. Global counter requires durable storage(DB or Redit) to maintain counter. 


### Synthetic Demo Tokens (`src/auth.py`)

| Token | Tenant | Scopes |
|---|---|---|
| `tok-acme-read` | `tenant-acme` | `integrations:read` |
| `tok-acme-write` | `tenant-acme` | `integrations:read`, `webhooks:write` |
| `tok-globex-write` | `tenant-globex` | `integrations:read`, `webhooks:write` |

## Run and Verify Locally

### Prerequisites
- Node.js (v20+), Python (3.12+), and [uv](https://docs.astral.sh/uv/)

### 1. Install dependencies & sync Worker modules
```bash
cd cf_worker
npm install
uv sync
uv run pywrangler sync
```

### 2. Run unit tests
```bash
uv run python -m unittest discover -s tests -p 'test_*.py' -v
```

### 3. Start the Worker locally and run repeatable live requests
Terminal 1:
```bash
uv run pywrangler dev --port 8787 --ip 127.0.0.1
```

Terminal 2:
```bash
bash scripts/demo_requests.sh
```
This verifies: (1) tenant-scoped `list_integrations`, (2) denied write without `webhooks:write` scope, (3) denied cross-tenant write despite write scope, and (4) allowed write on the caller's own webhook.

## Limitation to Fix with More Time

Replace the static token map and in-memory mock origin (`src/mock_origin.py`) with real short-lived OAuth 2.1 / OIDC JWT verification (JWKS, issuer, audience, expiry), an independent out-of-band approval check for destructive writes, and authenticated calls to Yunhai's regional origins and durable regional audit ledger.
