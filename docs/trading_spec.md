# v1 Trading Specification

## Instrument & Session
- Symbol: `NIFTYBEES`
- Exchange: `NSE_EQ`
- Timeframe: `15m`
- Trading window: `09:30` to `15:00` IST
- No new entries after: `15:00`
- Force square-off by: `15:20`

## Strategy
- Fast EMA: `9`
- Slow EMA: `21`
- Volume filter: candle volume must be above rolling 20-candle mean volume
- Entry long: fast EMA crosses above slow EMA + volume filter true
- Exit long: fast EMA crosses below slow EMA or stop-loss hit
- v1 supports one direction and one open position at a time

## Risk Defaults (Balanced)
- Per-trade risk: `0.75%` of equity
- Daily max loss halt: `2.75%` of starting-day equity
- Consecutive losing trade circuit breaker: `3`
- Max open positions: `1`
- No averaging down

## Rollout Criteria
- Backtest window: last `6 months` of 15m candles
- Paper validation: minimum `10` trading days
- Go-live gate:
  - Positive expectancy
  - Max drawdown below configured cap
  - No execution mismatches or orphan positions
