"""In-memory mock of Yunhai's regional origin API for the local MCP demo."""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Dict, List, Optional

_INITIAL_INTEGRATIONS: List[Dict[str, Any]] = [
    {
        "integration_id": "int_acme_erp_01",
        "tenant_id": "tenant-acme",
        "name": "Acme ERP Sync",
        "webhook_id": "wh_acme_01",
    },
    {
        "integration_id": "int_globex_billing_01",
        "tenant_id": "tenant-globex",
        "name": "Globex Billing Feed",
        "webhook_id": "wh_globex_01",
    },
]

_INITIAL_WEBHOOKS: Dict[str, Dict[str, Any]] = {
    "wh_acme_01": {
        "webhook_id": "wh_acme_01",
        "tenant_id": "tenant-acme",
        "target_url": "https://hooks.acme.example/erp",
        "status": "enabled",
    },
    "wh_globex_01": {
        "webhook_id": "wh_globex_01",
        "tenant_id": "tenant-globex",
        "target_url": "https://hooks.globex.example/billing",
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
