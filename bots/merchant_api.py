from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

import requests

from bots.config import settings


@dataclass
class MerchantRequest:
    request_id: str
    amount: str
    currency: str
    description: str


class MerchantApiClient:
    def __init__(self) -> None:
        self.base_url = settings.merchant_api_base_url.rstrip("/")
        self.api_key = settings.merchant_api_key

    def _headers(self) -> dict[str, str]:
        if not self.api_key:
            return {}
        return {"Authorization": f"Bearer {self.api_key}"}

    def fetch_requests(self) -> list[MerchantRequest]:
        if not self.base_url:
            return []
        response = requests.get(
            f"{self.base_url}/requests",
            headers=self._headers(),
            timeout=10,
        )
        response.raise_for_status()
        payload: list[dict[str, Any]] = response.json()
        return [
            MerchantRequest(
                request_id=str(item.get("id")),
                amount=str(item.get("amount", "")),
                currency=str(item.get("currency", "")),
                description=str(item.get("description", "")),
            )
            for item in payload
        ]

    def notify_trader_assigned(self, request_id: str, trader_id: int, requisites: str) -> None:
        if not self.base_url:
            return
        payload = {
            "request_id": request_id,
            "trader_id": trader_id,
            "requisites": requisites,
        }
        response = requests.post(
            f"{self.base_url}/requests/{request_id}/assign",
            headers=self._headers(),
            data=json.dumps(payload),
            timeout=10,
        )
        response.raise_for_status()
