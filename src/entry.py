"""Cloudflare Python Worker entrypoint exposing POST /mcp."""

from __future__ import annotations

import json
from urllib.parse import urlparse

import asgi
from workers import Response, WorkerEntrypoint

from auth import authenticate_bearer_token
from mcp_server import CURRENT_CALLER, build_mcp_server
from mock_origin import MockOriginClient

_MOCK_ORIGIN = MockOriginClient()


def _json_response(payload: dict, status: int = 200) -> Response:
    return Response(
        json.dumps(payload),
        status=status,
        headers={"Content-Type": "application/json"},
    )


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        if urlparse(str(request.url)).path != "/mcp":
            return _json_response({"error": "NOT_FOUND"}, status=404)

        caller = authenticate_bearer_token(request.headers.get("Authorization"))
        if caller is None:
            return _json_response({"error": "UNAUTHORIZED"}, status=401)

        rate_limiter = getattr(self.env, "WRITE_TOOL_LIMITER", None)
        _, app = build_mcp_server(_MOCK_ORIGIN, rate_limiter=rate_limiter)
        token = CURRENT_CALLER.set(caller)
        try:
            return await asgi.fetch(app, request, self.env)
        finally:
            CURRENT_CALLER.reset(token)

