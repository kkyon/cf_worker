"""Synthetic Bearer token authentication (demo-only).

Derives caller tenant and scopes from the verified Bearer token — never from
the LLM prompt or tool arguments.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import FrozenSet, Optional


@dataclass(frozen=True)
class Caller:
    tenant_id: str
    scopes: FrozenSet[str]



'''
Synthetic demo tokens — replace with real short-lived OAuth JWT verification in production. and get claims from the decoded JWT.
claims = jwt.decode(
    token,
    idp_public_key,            # fetched/cached from IdP JWKS
    algorithms=["RS256"],
    audience="https://mcp-sg.yunhai.example/mcp",
    issuer="https://idp.yunhai.example",
)
'''
SYNTHETIC_TOKENS: dict[str, Caller] = {
    "tok-acme-read": Caller(
        tenant_id="tenant-acme",
        scopes=frozenset({"integrations:read"}),
    ),
    "tok-acme-write": Caller(
        tenant_id="tenant-acme",
        scopes=frozenset({"integrations:read", "webhooks:write"}),
    ),
    "tok-globex-write": Caller(
        tenant_id="tenant-globex",
        scopes=frozenset({"integrations:read", "webhooks:write"}),
    ),
}


def authenticate_bearer_token(authorization_header: Optional[str]) -> Optional[Caller]:
    """Validate Authorization: Bearer <token> header against synthetic tokens."""
    if not authorization_header:
        return None

    parts = authorization_header.strip().split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None

    return SYNTHETIC_TOKENS.get(parts[1].strip())
