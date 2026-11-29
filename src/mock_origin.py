"""In-memory mock of Yunhai's regional origin API for the local MCP demo."""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Dict, List, Optional

_INITIAL_INTEGRATIONS: List[Dict[str, Any]] = [
    {
        "integration_id": "int_tenant_a_01",
        "tenant_id": "tenant-a",
        "name": "Tenant A ERP Sync",
        "webhook_id": "wh_tenant_a_01",
    },
    {
        "integration_id": "int_tenant_b_01",
        "tenant_id": "tenant-b",
        "name": "Tenant B Billing Feed",
        "webhook_id": "wh_tenant_b_01",
    },
]

_INITIAL_WEBHOOKS: Dict[str, Dict[str, Any]] = {
    "wh_tenant_a_01": {
        "webhook_id": "wh_tenant_a_01",
        "tenant_id": "tenant-a",
        "target_url": "https://hooks.tenant-a.example/erp",
        "status": "enabled",
    },
    "wh_tenant_b_01": {
        "webhook_id": "wh_tenant_b_01",
        "tenant_id": "tenant-b",
        "target_url": "https://hooks.tenant-b.example/billing",
        "status": "enabled",
    },
}


class MockOriginClient:
    """Adapter stub standing in for authenticated calls to Yunhai's regional origins."""

    def __init__(self) -> None:
        self._integrations: List[Dict[str, Any]] = deepcopy(_INITIAL_INTEGRATIONS)
        self._webhooks: Dict[str, Dict[str, Any]] = deepcopy(_INITIAL_WEBHOOKS)

    def list_integrations(self, tenant_id: str) -> List[Dict[str, Any]]:
        results: List[Dict[str, Any]] = []
        for item in self._integrations:
            if item["tenant_id"] == tenant_id:
                webhook = self._webhooks[item["webhook_id"]]
                results.append({**item, "webhook_status": webhook["status"]})
        return results

    def get_webhook(self, webhook_id: str) -> Optional[Dict[str, Any]]:
        webhook = self._webhooks.get(webhook_id)
        return dict(webhook) if webhook is not None else None

    def disable_webhook(self, webhook_id: str) -> Optional[Dict[str, Any]]:
        webhook = self._webhooks.get(webhook_id)
        if webhook is None:
            return None
        webhook["status"] = "disabled"
        return dict(webhook)
