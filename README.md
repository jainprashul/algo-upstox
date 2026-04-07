# Upstox Beginner Algo

A simple, paper-first algorithmic trading app scaffold for Upstox.

## v1 Defaults

- Strategy: EMA 9/21 crossover + volume filter
- Instrument: NIFTYBEES
- Timeframe: 15-minute intraday candles
- Rollout: paper mode first, then guarded live mode

## Quick Start

1. Create and activate a Python 3.11+ virtual environment.
2. Install dependencies:
  - `pip install -e .`
3. Create a local env file from the template:
  - `cp .env.example .env` (PowerShell: `Copy-Item .env.example .env`)
4. Fill `.env` values:
  - `UPSTOX_API_KEY`
  - `UPSTOX_API_SECRET`
  - `UPSTOX_REDIRECT_URI`
  - `UPSTOX_ACCESS_TOKEN`
5. Run dry startup:
  - `python -m src.engine.trading_loop`
6. Run one-shot backtest and go-live report:
  - `python -m src.backtest.run_and_report`

## Instrument Token Lookup

- In `live` mode, `NIFTYBEES` token is auto-resolved from Upstox instrument search.
- You can optionally set `instrument.instrument_token` in `config/settings.yaml` to force a specific token.

## Safety

- Keep live mode off until paper validation passes.
- Every order path includes stop-loss metadata and daily risk checks.
- Kill switch is controlled by `ops/kill_switch.flag`.