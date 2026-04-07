from __future__ import annotations

"""Convert raw Upstox candle payloads into clean local structures."""

from datetime import datetime
from typing import Any

import pandas as pd

from src.models import Candle


def candles_from_upstox(raw: dict[str, Any]) -> list[Candle]:
    rows = raw.get("data", {}).get("candles", [])
    candles: list[Candle] = []
    # Upstox returns list rows; unpack into named Candle fields.
    for row in rows:
        ts, o, h, l, c, v, _oi = row
        candles.append(
            Candle(
                ts=datetime.fromisoformat(ts.replace("Z", "+00:00")),
                open=float(o),
                high=float(h),
                low=float(l),
                close=float(c),
                volume=float(v),
            )
        )
    return candles


def to_dataframe(candles: list[Candle]) -> pd.DataFrame:
    if not candles:
        return pd.DataFrame(columns=["ts", "open", "high", "low", "close", "volume"])
    return pd.DataFrame(
        [
            {
                "ts": c.ts,
                "open": c.open,
                "high": c.high,
                "low": c.low,
                "close": c.close,
                "volume": c.volume,
            }
            for c in candles
        ]
    ).sort_values("ts")
