from __future__ import annotations

"""Reusable backtest calculations.

This module is intentionally small so the CLI/report layer can stay simple.
"""

import pandas as pd

from src.strategy.ema_crossover import generate_signal


def run_simple_backtest(
    df: pd.DataFrame, ema_fast: int, ema_slow: int, volume_window: int, stop_loss_pct: float
) -> dict[str, float]:
    in_position = False
    entry_price = 0.0
    trades: list[float] = []

    # Start only after enough candles are available for EMA and volume windows.
    for i in range(max(ema_slow + 2, volume_window + 2), len(df)):
        window = df.iloc[: i + 1]
        signal = generate_signal(window, ema_fast=ema_fast, ema_slow=ema_slow, volume_window=volume_window)
        price = float(window.iloc[-1]["close"])

        if not in_position and signal.action == "ENTER_LONG":
            in_position = True
            entry_price = price
            continue

        if in_position:
            stop_price = entry_price * (1.0 - stop_loss_pct / 100.0)
            if price <= stop_price or signal.action == "EXIT_LONG":
                trades.append(price - entry_price)
                in_position = False
                entry_price = 0.0

    if not trades:
        return {"trades": 0, "win_rate": 0.0, "expectancy": 0.0, "pnl": 0.0}

    wins = [t for t in trades if t > 0]
    expectancy = float(sum(trades) / len(trades))
    return {
        "trades": float(len(trades)),
        "win_rate": float(len(wins) / len(trades)),
        "expectancy": expectancy,
        "pnl": float(sum(trades)),
    }


def compute_max_drawdown(trade_pnls: list[float]) -> float:
    if not trade_pnls:
        return 0.0
    equity = 0.0
    peak = 0.0
    max_dd = 0.0
    for pnl in trade_pnls:
        equity += pnl
        peak = max(peak, equity)
        drawdown = peak - equity
        max_dd = max(max_dd, drawdown)
    return max_dd
