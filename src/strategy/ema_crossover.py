from __future__ import annotations

"""Beginner-friendly EMA crossover strategy.

This module turns candle data into one of three actions:
- ENTER_LONG: buy signal
- EXIT_LONG: exit signal
- HOLD: do nothing
"""

import pandas as pd

from src.models import Signal


def generate_signal(df: pd.DataFrame, ema_fast: int, ema_slow: int, volume_window: int) -> Signal:
    if len(df) < max(ema_slow + 2, volume_window + 2):
        return Signal(action="HOLD", reason="Not enough candles")

    work = df.copy()
    work["ema_fast"] = work["close"].ewm(span=ema_fast, adjust=False).mean()
    work["ema_slow"] = work["close"].ewm(span=ema_slow, adjust=False).mean()
    work["vol_mean"] = work["volume"].rolling(volume_window).mean()

    # We compare the previous bar and current bar to detect a *new* cross.
    # This avoids repeatedly firing the same signal on every candle.
    prev = work.iloc[-2]
    curr = work.iloc[-1]
    volume_ok = curr["volume"] > curr["vol_mean"]

    cross_up = prev["ema_fast"] <= prev["ema_slow"] and curr["ema_fast"] > curr["ema_slow"]
    cross_down = prev["ema_fast"] >= prev["ema_slow"] and curr["ema_fast"] < curr["ema_slow"]

    if cross_up and volume_ok:
        return Signal(action="ENTER_LONG", reason="EMA cross up + volume filter")
    if cross_down:
        return Signal(action="EXIT_LONG", reason="EMA cross down")
    return Signal(action="HOLD", reason="No edge")
