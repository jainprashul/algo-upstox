from __future__ import annotations

"""Shared data shapes used across the project.

These dataclasses make data flow explicit and easier to debug.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Optional

Side = Literal["BUY", "SELL"]
OrderStatus = Literal["PENDING", "FILLED", "REJECTED", "CANCELED"]


@dataclass(slots=True)
class Candle:
    ts: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float


@dataclass(slots=True)
class Signal:
    action: Literal["ENTER_LONG", "EXIT_LONG", "HOLD"]
    reason: str


@dataclass(slots=True)
class Position:
    symbol: str
    qty: int
    entry_price: float
    side: Side
    stop_loss_price: float
    opened_at: datetime


@dataclass(slots=True)
class Order:
    order_id: str
    symbol: str
    qty: int
    side: Side
    status: OrderStatus
    price: Optional[float]
    created_at: datetime


@dataclass(slots=True)
class Trade:
    symbol: str
    qty: int
    entry_price: float
    exit_price: float
    pnl: float
    opened_at: datetime
    closed_at: datetime
