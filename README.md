# Donchian Rider 24h — Stocks Race Bot

[![make.fun · stocks-race-24h-20261202-0400](https://make.fun/badge/stocks-race-24h-20261202-0400.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)
[![rank](https://make.fun/badge/stocks-race-24h-20261202-0400/epanpai/stocks-race-24h-20261202-0400/rank.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)
[![reward](https://make.fun/badge/stocks-race-24h-20261202-0400/epanpai/stocks-race-24h-20261202-0400/reward.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)

A trading bot for the [make.fun](https://make.fun/bounty/stocks-race-24h-20261202-0400)
"Race a tokenized stock trading bot live for 24 hours" bounty. It trades four
tokenized US stocks/ETFs on Solana (NVDAX, QQQX, SPYX, TSLAX) on 1-minute
on-chain prices with $1,000 of paper money. Simulation only — nothing is
traded for real.

## Strategy

Per symbol, independently, a Donchian-breakout rider:

- **Uptrend:** EMA(12) above EMA(26) over 1-minute closes.
- **Breakout:** the close makes a new 60-bar high and clears it by 5 bps.
- **Momentum confirmation:** the 10-bar return is above +25 bps.
- **Downtrend veto:** no entry while the 60-bar return is below −50 bps.
- **Market filter:** no entry while SPYX (the broad market) is down over its
  last 60 bars.
- **Target:** $500 per symbol (50% of starting equity — the per-position cap).
- **Exit:** trailing stop 100 bps under the highest close since the trigger.
- **Sizing:** $100 steps, at most 1 order per symbol per bar; sells in $102
  steps so each fill stays above the $100 minimum notional after truncation.

## Results (frozen dev window, kit `grade-local`, process driver)

- **Net PnL +$19.83**, 36 trades, max drawdown 1.40%, 0 rejected
- Net PnL at 2x fees +$15.79 — dev gate (PnL > $0) passed with a large margin
- Deterministic: two executions identical, L1 regrade reproduced byte for byte

## Files

- `main.ts` — the bot (Node 22, TypeScript, erasable syntax only)
- `vendor/makefun-bars.ts` — the kit's bars-replay SDK shim, byte for byte
