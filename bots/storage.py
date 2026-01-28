from __future__ import annotations

import itertools
from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass
class TraderProfile:
    trader_id: int
    requisites: str
    requisites_enabled: bool = False
    balance_rub: float = 0.0
    frozen_rub: float = 0.0
    reserved_usdt: float = 0.0
    referral_balance_usdt: float = 0.0
    turnover_day_rur: float = 0.0
    turnover_week_rur: float = 0.0
    turnover_month_rur: float = 0.0
    turnover_all_time_rur: float = 0.0


@dataclass
class PaymentRequest:
    request_id: str
    amount: str
    currency: str
    description: str
    merchant_chat_id: int
    trader_id: Optional[int] = None


class InMemoryStore:
    def __init__(self) -> None:
        self._request_counter = itertools.count(1)
        self._requests: Dict[str, PaymentRequest] = {}
        self._queue: List[str] = []
        self._traders: Dict[int, TraderProfile] = {}

    def register_trader(self, trader_id: int, requisites: str) -> None:
        profile = self._traders.get(trader_id)
        if profile:
            profile.requisites = requisites
            return
        self._traders[trader_id] = TraderProfile(trader_id=trader_id, requisites=requisites)

    def get_trader(self, trader_id: int) -> Optional[TraderProfile]:
        return self._traders.get(trader_id)

    def get_or_create_trader(self, trader_id: int) -> TraderProfile:
        profile = self._traders.get(trader_id)
        if profile:
            return profile
        profile = TraderProfile(trader_id=trader_id, requisites="")
        self._traders[trader_id] = profile
        return profile

    def toggle_requisites(self, trader_id: int, enabled: bool) -> Optional[TraderProfile]:
        profile = self._traders.get(trader_id)
        if not profile:
            return None
        profile.requisites_enabled = enabled
        return profile

    def create_request(
        self,
        amount: str,
        currency: str,
        description: str,
        merchant_chat_id: int,
    ) -> PaymentRequest:
        request_id = f"req-{next(self._request_counter)}"
        payment_request = PaymentRequest(
            request_id=request_id,
            amount=amount,
            currency=currency,
            description=description,
            merchant_chat_id=merchant_chat_id,
        )
        self._requests[request_id] = payment_request
        self._queue.append(request_id)
        return payment_request

    def next_request_for_trader(self) -> Optional[PaymentRequest]:
        while self._queue:
            request_id = self._queue.pop(0)
            payment_request = self._requests.get(request_id)
            if payment_request and payment_request.trader_id is None:
                return payment_request
        return None

    def assign_trader(self, request_id: str, trader_id: int) -> Optional[PaymentRequest]:
        payment_request = self._requests.get(request_id)
        if not payment_request:
            return None
        payment_request.trader_id = trader_id
        return payment_request

    def get_request(self, request_id: str) -> Optional[PaymentRequest]:
        return self._requests.get(request_id)


store = InMemoryStore()
