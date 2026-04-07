from __future__ import annotations

"""Startup flow for the trading app.

Think of this as a pre-flight checklist:
1) load config
2) verify kill switch
3) wire brokers
4) resolve instrument token (live mode)
5) run session + risk checks
"""

from datetime import datetime
from pathlib import Path
from time import sleep
from typing import Any

from src.brokers.upstox_client import UpstoxClient
from src.config import load_settings
from src.data.market_data import candles_from_upstox, to_dataframe
from src.data.instrument_lookup import resolve_instrument_token
from src.execution.router import ExecutionRouter
from src.models import Trade
from src.ops.alerts import Alerts
from src.risk.risk_manager import RiskManager, RiskState
from src.storage.trade_store import TradeStore
from src.strategy.ema_crossover import generate_signal


def _parse_hhmm(value: str) -> tuple[int, int]:
    hour, minute = value.split(":")
    return int(hour), int(minute)


def _within_trading_window(now: datetime, session_cfg: dict[str, Any]) -> bool:
    start_h, start_m = _parse_hhmm(session_cfg["start_time"])
    last_h, last_m = _parse_hhmm(session_cfg["last_entry_time"])
    mins = now.hour * 60 + now.minute
    return (start_h * 60 + start_m) <= mins <= (last_h * 60 + last_m)


def _after_square_off(now: datetime, session_cfg: dict[str, Any]) -> bool:
    sq_h, sq_m = _parse_hhmm(session_cfg["square_off_time"])
    mins = now.hour * 60 + now.minute
    return mins >= (sq_h * 60 + sq_m)


def _before_session_start(now: datetime, session_cfg: dict[str, Any]) -> bool:
    start_h, start_m = _parse_hhmm(session_cfg["start_time"])
    mins = now.hour * 60 + now.minute
    return mins < (start_h * 60 + start_m)


def _exit_position(
    *,
    router: ExecutionRouter,
    trade_store: TradeStore,
    state: RiskState,
    instrument_token: str,
    qty: int,
    entry_price: float,
    price: float,
    opened_at: datetime,
    reason: str,
    alerts: Alerts,
) -> None:
    router.place_market_order(instrument_token=instrument_token, qty=qty, side="SELL")
    pnl = (price - entry_price) * qty
    state.day_realized_pnl += pnl
    state.consecutive_losses = (state.consecutive_losses + 1) if pnl < 0 else 0
    trade_store.append_trade(
        Trade(
            symbol=instrument_token,
            qty=qty,
            entry_price=entry_price,
            exit_price=price,
            pnl=pnl,
            opened_at=opened_at,
            closed_at=datetime.now(),
        )
    )
    alerts.log(
        f"EXIT | token={instrument_token} | qty={qty} | entry={entry_price:.2f} | "
        f"exit={price:.2f} | pnl={pnl:.2f} | reason={reason}"
    )


def run_loop(
    *,
    settings: dict[str, Any],
    alerts: Alerts,
    router: ExecutionRouter,
    market_client: UpstoxClient,
    instrument_token: str,
    risk_manager: RiskManager,
    risk_state: RiskState,
) -> None:
    app_cfg = settings["app"]
    risk_cfg = settings["risk"]
    session_cfg = settings["session"]
    strategy_cfg = settings["strategy"]
    instrument_cfg = settings["instrument"]
    ops_cfg = settings["ops"]

    poll_interval = int(app_cfg["poll_interval_seconds"])
    interval = f"{instrument_cfg['timeframe_minutes']}minute"
    trade_store = TradeStore(path=ops_cfg["trade_log_file"])
    last_candle_ts = None

    position_qty = 0
    entry_price = 0.0
    stop_loss_price = 0.0
    opened_at = datetime.now()

    alerts.log("Run loop started.")
    print("Run loop started. Press Ctrl+C to stop.")

    while True:
        if alerts.kill_switch_active():
            alerts.log("Kill switch active during loop. Exiting.")
            print("Kill switch active. Stopping loop.")
            return

        now = datetime.now()
        if _before_session_start(now, session_cfg):
            sleep(poll_interval)
            continue

        to_date = now.strftime("%Y-%m-%d")
        try:
            raw = market_client.get_historical_candles(
                instrument_token=instrument_token, interval=interval, to_date=to_date
            )
            candles = candles_from_upstox(raw)
            df = to_dataframe(candles)
        except Exception as exc:
            alerts.log(f"Candle fetch failed: {exc}")
            sleep(poll_interval)
            continue

        if df.empty:
            alerts.log("No candle data returned; retrying.")
            sleep(poll_interval)
            continue

        current_ts = df.iloc[-1]["ts"]
        if last_candle_ts is not None and current_ts <= last_candle_ts:
            sleep(poll_interval)
            continue
        last_candle_ts = current_ts

        signal = generate_signal(
            df=df,
            ema_fast=int(strategy_cfg["ema_fast"]),
            ema_slow=int(strategy_cfg["ema_slow"]),
            volume_window=int(strategy_cfg["volume_window"]),
        )
        price = float(df.iloc[-1]["close"])

        if position_qty > 0:
            stop_hit = price <= stop_loss_price
            signal_exit = signal.action == "EXIT_LONG"
            square_off_exit = _after_square_off(now, session_cfg)
            if stop_hit or signal_exit or square_off_exit:
                exit_reason = (
                    "stop-loss"
                    if stop_hit
                    else ("signal-exit" if signal_exit else "session-square-off")
                )
                _exit_position(
                    router=router,
                    trade_store=trade_store,
                    state=risk_state,
                    instrument_token=instrument_token,
                    qty=position_qty,
                    entry_price=entry_price,
                    price=price,
                    opened_at=opened_at,
                    reason=exit_reason,
                    alerts=alerts,
                )
                position_qty = 0
                entry_price = 0.0
                stop_loss_price = 0.0
                if square_off_exit:
                    alerts.log("Square-off reached. Ending loop for the day.")
                    print("Square-off time reached. Loop stopped.")
                    return

        session_ok = _within_trading_window(now, session_cfg)
        allowed, reason = risk_manager.can_trade(risk_state, open_positions=1 if position_qty > 0 else 0)

        if position_qty == 0 and session_ok and allowed and signal.action == "ENTER_LONG":
            equity = max(risk_state.day_start_equity + risk_state.day_realized_pnl, 0.0)
            qty = risk_manager.position_size(equity=equity, entry_price=price)
            if qty > 0:
                router.place_market_order(instrument_token=instrument_token, qty=qty, side="BUY")
                position_qty = qty
                entry_price = price
                stop_loss_price = risk_manager.stop_loss_price(entry_price)
                opened_at = datetime.now()
                alerts.log(
                    f"ENTER | token={instrument_token} | qty={qty} | "
                    f"entry={entry_price:.2f} | stop={stop_loss_price:.2f}"
                )
            else:
                alerts.log("Skipped entry because computed quantity was 0.")
        elif position_qty == 0 and signal.action == "ENTER_LONG" and (not session_ok or not allowed):
            alerts.log(f"Entry blocked | session_ok={session_ok} | risk_ok={allowed}:{reason}")

        if risk_state.day_realized_pnl <= -(risk_state.day_start_equity * (float(risk_cfg["daily_max_loss_pct"]) / 100.0)):
            alerts.log("Daily max loss breached during loop. Exiting.")
            print("Daily max loss reached. Loop stopped.")
            return

        sleep(poll_interval)


def bootstrap() -> None:
    settings = load_settings()
    app_cfg = settings["app"]
    risk_cfg = settings["risk"]
    ops_cfg = settings["ops"]

    alerts = Alerts(alerts_file=ops_cfg["alerts_file"], kill_switch_file=ops_cfg["kill_switch_file"])
    # Hard stop before any trading work if operator kill-switch is enabled.
    # This is your emergency brake in production.
    if alerts.kill_switch_active():
        alerts.log("Kill switch active. Aborting startup.")
        print("Kill switch active. Remove ops/kill_switch.flag to continue.")
        return

    mode = app_cfg["mode"]
    market_client = UpstoxClient(settings)
    live_broker = market_client if mode == "live" else None
    router = ExecutionRouter(mode=mode, live_broker=live_broker)

    # Token can be set manually in config or auto-resolved from Upstox.
    instrument_token = resolve_instrument_token(settings=settings, upstox_client=market_client)
    alerts.log(
        f"Resolved instrument token | symbol={settings['instrument']['symbol']} | token={instrument_token}"
    )

    risk_manager = RiskManager(risk_cfg)
    state = RiskState(day_start_equity=100000.0)
    allowed, reason = risk_manager.can_trade(state=state, open_positions=0)

    now = datetime.now()
    session_ok = _within_trading_window(now, settings["session"])
    alerts.log(
        "Bootstrap complete | "
        f"mode={mode} | token={instrument_token or 'N/A'} | session_ok={session_ok} | risk_ok={allowed}:{reason}"
    )
    print("Startup OK.")

    data_dir = Path("data")
    data_dir.mkdir(exist_ok=True)

    run_loop(
        settings=settings,
        alerts=alerts,
        router=router,
        market_client=market_client,
        instrument_token=instrument_token,
        risk_manager=risk_manager,
        risk_state=state,
    )


if __name__ == "__main__":
    bootstrap()
