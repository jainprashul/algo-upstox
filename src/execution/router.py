from __future__ import annotations

"""Order execution switchboard.

In paper mode we fake fills.
In live mode we forward orders to Upstox.
"""

from datetime import datetime
from typing import Protocol
from uuid import uuid4

from src.models import Order


class Broker(Protocol):
    def place_market_order(self, instrument_token: str, qty: int, side: str) -> dict:
        ...


class PaperBroker:
    def place_market_order(self, instrument_token: str, qty: int, side: str) -> dict:
        # Paper fills immediately so testing is deterministic and simple.
        return {
            "status": "success",
            "data": {"order_id": f"paper-{uuid4().hex[:12]}"},
            "instrument_token": instrument_token,
            "qty": qty,
            "side": side,
        }


class ExecutionRouter:
    def __init__(self, mode: str, live_broker: Broker | None) -> None:
        self.mode = mode
        self.paper_broker = PaperBroker()
        self.live_broker = live_broker

    def place_market_order(self, instrument_token: str, qty: int, side: str) -> Order:
        # One entry point for order placement keeps strategy code broker-agnostic.
        if self.mode == "live":
            if self.live_broker is None:
                raise RuntimeError("Live mode enabled but live broker is missing.")
            result = self.live_broker.place_market_order(instrument_token, qty, side)
            order_id = result.get("data", {}).get("order_id", f"live-{uuid4().hex[:12]}")
        else:
            result = self.paper_broker.place_market_order(instrument_token, qty, side)
            order_id = result["data"]["order_id"]

        return Order(
            order_id=order_id,
            symbol=instrument_token,
            qty=qty,
            side=side,  # type: ignore[arg-type]
            status="FILLED",
            price=None,
            created_at=datetime.utcnow(),
        )
