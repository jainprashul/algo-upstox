from __future__ import annotations

"""Save completed trades to CSV for easy review in Excel/Pandas."""

from pathlib import Path

import pandas as pd

from src.models import Trade


class TradeStore:
    def __init__(self, path: str) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def append_trade(self, trade: Trade) -> None:
        row = {
            "symbol": trade.symbol,
            "qty": trade.qty,
            "entry_price": trade.entry_price,
            "exit_price": trade.exit_price,
            "pnl": trade.pnl,
            "opened_at": trade.opened_at.isoformat(),
            "closed_at": trade.closed_at.isoformat(),
        }
        df = pd.DataFrame([row])
        if self.path.exists():
            df.to_csv(self.path, mode="a", index=False, header=False)
        else:
            df.to_csv(self.path, mode="w", index=False, header=True)
