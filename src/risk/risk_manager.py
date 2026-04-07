from __future__ import annotations

"""Risk rules for when and how much to trade.

This module prevents oversized trades and forces the strategy to stop
when daily loss or losing streak limits are breached.
"""

from dataclasses import dataclass


@dataclass(slots=True)
class RiskState:
    day_start_equity: float
    day_realized_pnl: float = 0.0
    consecutive_losses: int = 0


class RiskManager:
    def __init__(self, risk_cfg: dict) -> None:
        self.per_trade_risk_pct = float(risk_cfg["per_trade_risk_pct"])
        self.daily_max_loss_pct = float(risk_cfg["daily_max_loss_pct"])
        self.max_consecutive_losses = int(risk_cfg["max_consecutive_losses"])
        self.max_open_positions = int(risk_cfg["max_open_positions"])
        self.stop_loss_pct = float(risk_cfg["stop_loss_pct"])

    def can_trade(self, state: RiskState, open_positions: int) -> tuple[bool, str]:
        # Daily loss cap: stop trading for the day after crossing threshold.
        max_loss_amount = state.day_start_equity * (self.daily_max_loss_pct / 100.0)
        if state.day_realized_pnl <= -max_loss_amount:
            return False, "Daily max loss reached"
        if state.consecutive_losses >= self.max_consecutive_losses:
            return False, "Consecutive loss circuit breaker active"
        if open_positions >= self.max_open_positions:
            return False, "Max open positions reached"
        return True, "OK"

    def position_size(self, equity: float, entry_price: float) -> int:
        # Position sizing uses "risk per trade / stop distance".
        risk_amount = equity * (self.per_trade_risk_pct / 100.0)
        sl_distance = entry_price * (self.stop_loss_pct / 100.0)
        if sl_distance <= 0:
            return 0
        qty = int(risk_amount // sl_distance)
        return max(qty, 0)

    def stop_loss_price(self, entry_price: float) -> float:
        return entry_price * (1.0 - self.stop_loss_pct / 100.0)
