from __future__ import annotations

"""Small Upstox API wrapper.

Keeps HTTP details in one place so strategy and engine code stay clean.
"""

import os
from typing import Any

import requests


class UpstoxClient:
    def __init__(self, settings: dict[str, Any]) -> None:
        upstox = settings["upstox"]
        self.base_url = upstox["base_url"]
        self.api_key = os.getenv(upstox["api_key_env"], "")
        self.access_token = os.getenv(upstox["access_token_env"], "")

    def _headers(self) -> dict[str, str]:
        if not self.access_token:
            raise RuntimeError("UPSTOX access token not configured.")
        return {
            "Authorization": f"Bearer {self.access_token}",
            "Accept": "application/json",
        }

    def get_profile(self) -> dict[str, Any]:
        url = f"{self.base_url}/user/profile"
        response = requests.get(url, headers=self._headers(), timeout=10)
        response.raise_for_status()
        return response.json()

    def place_market_order(self, instrument_token: str, qty: int, side: str) -> dict[str, Any]:
        url = f"{self.base_url}/order/place"
        payload = {
            "quantity": qty,
            "product": "D",
            "validity": "DAY",
            "price": 0,
            "tag": "upstox-algo-v1",
            "instrument_token": instrument_token,
            "order_type": "MARKET",
            "transaction_type": side,
            "disclosed_quantity": 0,
            "trigger_price": 0,
            "is_amo": False,
        }
        response = requests.post(url, headers=self._headers(), json=payload, timeout=10)
        response.raise_for_status()
        return response.json()

    def get_historical_candles(self, instrument_token: str, interval: str, to_date: str) -> dict[str, Any]:
        url = f"{self.base_url}/historical-candle/{instrument_token}/{interval}/{to_date}"
        response = requests.get(url, headers=self._headers(), timeout=10)
        response.raise_for_status()
        return response.json()

    def search_instruments(self, query: str) -> dict[str, Any]:
        url = f"{self.base_url}/search/instruments"
        response = requests.get(url, headers=self._headers(), params={"query": query}, timeout=10)
        response.raise_for_status()
        return response.json()
