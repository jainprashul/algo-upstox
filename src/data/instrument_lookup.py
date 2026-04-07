from __future__ import annotations

"""Find the correct Upstox instrument token for a symbol."""

from typing import Any

from src.brokers.upstox_client import UpstoxClient


def resolve_instrument_token(settings: dict[str, Any], upstox_client: UpstoxClient) -> str:
    instrument_cfg = settings["instrument"]
    symbol = instrument_cfg["symbol"]
    exchange = instrument_cfg["exchange"]
    configured_token = instrument_cfg.get("instrument_token", "")
    if configured_token:
        return str(configured_token)

    # Resolve by API search so beginners do not need to manually look up tokens.
    search = upstox_client.search_instruments(symbol)
    candidates = search.get("data", [])
    for row in candidates:
        trading_symbol = row.get("trading_symbol", "")
        segment = row.get("segment", "")
        if trading_symbol == symbol and exchange in segment:
            token = row.get("instrument_key", "")
            if token:
                return token

    raise RuntimeError(
        f"Unable to resolve instrument token for symbol='{symbol}', exchange='{exchange}'. "
        "Set instrument.instrument_token in config/settings.yaml if needed."
    )
