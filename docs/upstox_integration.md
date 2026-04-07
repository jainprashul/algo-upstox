# Upstox Integration Design

## Auth Lifecycle

- Secrets are sourced from environment variables defined in `config/settings.yaml`.
- Access token is read on startup from `UPSTOX_ACCESS_TOKEN`.
- For production, add token refresh job before market open and rotate token in secret store.

## Instrument Lookup

- v1 is fixed to one symbol for simplicity.
- Recommended token mapping source: Upstox instrument master download at startup.
- Cache token mapping locally and refresh once daily pre-market.

## Market Data Polling

- Poll at `30s` interval and evaluate only on completed 15m candles.
- On fetch failure: retry with exponential backoff and alert after max retry count.
- Data parser normalizes Upstox candles to local `Candle` model.

## Order Flow

- `ExecutionRouter` selects:
  - `PaperBroker` when mode=`paper`
  - `UpstoxClient` when mode=`live`
- Every order call includes strategy tag and strict qty from risk manager.
- Mandatory stop logic is managed by strategy/risk layer and checked each cycle.