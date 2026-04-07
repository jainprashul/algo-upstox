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
from typing import Any

from src.brokers.upstox_client import UpstoxClient
from src.config import load_settings
from src.data.instrument_lookup import resolve_instrument_token
from src.execution.router import ExecutionRouter
from src.ops.alerts import Alerts
from src.risk.risk_manager import RiskManager, RiskState


def _parse_hhmm(value: str) -> tuple[int, int]:
    hour, minute = value.split(":")
    return int(hour), int(minute)


def _within_trading_window(now: datetime, session_cfg: dict[str, Any]) -> bool:
    start_h, start_m = _parse_hhmm(session_cfg["start_time"])
    last_h, last_m = _parse_hhmm(session_cfg["last_entry_time"])
    mins = now.hour * 60 + now.minute
    return (start_h * 60 + start_m) <= mins <= (last_h * 60 + last_m)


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
    upstox_client = UpstoxClient(settings) if mode == "live" else None
    router = ExecutionRouter(mode=mode, live_broker=upstox_client)
    _ = router

    # Token can be set manually in config or auto-resolved from Upstox.
    instrument_token = settings["instrument"].get("instrument_token", "")
    if mode == "live":
        if upstox_client is None:
            raise RuntimeError("Live mode expected Upstox client, but it was not initialized.")
        instrument_token = resolve_instrument_token(settings=settings, upstox_client=upstox_client)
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


if __name__ == "__main__":
    bootstrap()
