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
3. Copy `config/settings.yaml` and fill secrets:
  - `UPSTOX_API_KEY`
  - `UPSTOX_API_SECRET`
  - `UPSTOX_REDIRECT_URI`
  - `UPSTOX_ACCESS_TOKEN`
4. Run dry startup:
  - `python -m src.engine.trading_loop`

## Safety

- Keep live mode off until paper validation passes.
- Every order path includes stop-loss metadata and daily risk checks.
- Kill switch is controlled by `ops/kill_switch.flag`.