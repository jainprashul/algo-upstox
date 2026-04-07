from __future__ import annotations

"""Single-command backtest + go-live gate report.

Run this module to fetch data, replay the strategy, and print whether
configured go-live thresholds pass or fail.
"""

from datetime import datetime

from src.backtest.backtest_runner import compute_max_drawdown
from src.brokers.upstox_client import UpstoxClient
from src.config import load_settings
from src.data.instrument_lookup import resolve_instrument_token
from src.data.market_data import candles_from_upstox, to_dataframe
from src.strategy.ema_crossover import generate_signal


def _collect_trade_pnls(df, ema_fast: int, ema_slow: int, volume_window: int, stop_loss_pct: float) -> list[float]:
    # Replay candle-by-candle to approximate live decision flow.
    in_position = False
    entry_price = 0.0
    trade_pnls: list[float] = []
    start = max(ema_slow + 2, volume_window + 2)
    for i in range(start, len(df)):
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
                trade_pnls.append(price - entry_price)
                in_position = False
                entry_price = 0.0
    return trade_pnls


def _max_drawdown_pct(trade_pnls: list[float]) -> float:
    # Percent drawdown is measured from each equity peak.
    if not trade_pnls:
        return 0.0
    equity = 0.0
    peak = 0.0
    max_dd_pct = 0.0
    for pnl in trade_pnls:
        equity += pnl
        peak = max(peak, equity)
        if peak > 0:
            dd_pct = ((peak - equity) / peak) * 100.0
            max_dd_pct = max(max_dd_pct, dd_pct)
    return max_dd_pct


def main() -> None:
    # Load configuration and dependencies once for a deterministic run.
    settings = load_settings()
    strategy_cfg = settings["strategy"]
    risk_cfg = settings["risk"]
    validation_cfg = settings["validation"]
    instrument_cfg = settings["instrument"]

    client = UpstoxClient(settings)
    instrument_token = resolve_instrument_token(settings, client)
    interval = f"{instrument_cfg['timeframe_minutes']}minute"
    to_date = datetime.now().strftime("%Y-%m-%d")

    raw = client.get_historical_candles(instrument_token=instrument_token, interval=interval, to_date=to_date)
    candles = candles_from_upstox(raw)
    df = to_dataframe(candles)
    if df.empty:
        raise RuntimeError("No candles returned for backtest.")

    trade_pnls = _collect_trade_pnls(
        df=df,
        ema_fast=int(strategy_cfg["ema_fast"]),
        ema_slow=int(strategy_cfg["ema_slow"]),
        volume_window=int(strategy_cfg["volume_window"]),
        stop_loss_pct=float(risk_cfg["stop_loss_pct"]),
    )

    trades = len(trade_pnls)
    win_rate = (len([p for p in trade_pnls if p > 0]) / trades) if trades else 0.0
    expectancy = (sum(trade_pnls) / trades) if trades else 0.0
    pnl = sum(trade_pnls)
    max_drawdown = compute_max_drawdown(trade_pnls)
    max_drawdown_pct = _max_drawdown_pct(trade_pnls)

    expectancy_ok = expectancy >= float(validation_cfg["go_live_expectancy_min"])
    drawdown_ok = max_drawdown_pct <= float(validation_cfg["go_live_max_drawdown_pct"])
    go_live = expectancy_ok and drawdown_ok

    print("=== Backtest Report ===")
    print(f"symbol: {instrument_cfg['symbol']}")
    print(f"instrument_token: {instrument_token}")
    print(f"interval: {interval}")
    print(f"candles: {len(df)}")
    print(f"trades: {trades}")
    print(f"win_rate: {win_rate:.2%}")
    print(f"expectancy: {expectancy:.4f}")
    print(f"pnl: {pnl:.4f}")
    print(f"max_drawdown: {max_drawdown:.4f}")
    print(f"max_drawdown_pct: {max_drawdown_pct:.2f}%")
    print("=== Go-Live Gate ===")
    print(f"expectancy_threshold: {validation_cfg['go_live_expectancy_min']} -> {'PASS' if expectancy_ok else 'FAIL'}")
    print(
        f"max_drawdown_threshold_pct: {validation_cfg['go_live_max_drawdown_pct']} -> {'PASS' if drawdown_ok else 'FAIL'}"
    )
    print(f"go_live_recommendation: {'PASS' if go_live else 'FAIL'}")


if __name__ == "__main__":
    main()
