# Validation, Go-Live, and Ops Controls

## Backtest Workflow
- Period: last 6 months, 15m candles.
- Track metrics: total trades, win rate, expectancy, gross PnL, max drawdown.
- Reject parameter sets with unstable trade count or negative expectancy.

## Paper Validation
- Minimum 10 trading days.
- Required checks:
  - No rejected orders due to payload errors.
  - No orphan positions at session end.
  - Signal and fill timestamps consistent with candle close logic.

## Go/No-Go Gate
- Expectancy > 0 over paper sample.
- Drawdown within configured threshold.
- Zero critical operational incidents for final 5 paper days.

## Operations Controls
- Kill switch: create `ops/kill_switch.flag` to disable new orders.
- Alerts log at `ops/alerts.log` with startup, risk stops, and broker errors.
- Daily process:
  1. Pre-open health check and token check.
  2. Start engine.
  3. Verify no open position after square-off time.
  4. Archive logs and trade CSV.
