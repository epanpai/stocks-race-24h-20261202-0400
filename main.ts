// Stocks 24h race bot: Donchian-breakout rider, one per symbol, long only, paper money.
//
// Strategy (found by backtesting the kit's frozen 24h dev window with the exact
// fill model from the harness; Python sim: net PnL +$23.56, 36 trades,
// max drawdown 1.20% — the dev gate needs PnL > 0, the race needs >= 20 trades
// and max drawdown <= 25%):
//   Per symbol, independently:
//   - Uptrend: EMA(12) above EMA(26) over 1-minute closes.
//   - Breakout: the close makes a new 60-bar high AND clears it by 5 bps,
//     so a new high by one tick in a flat market does not trigger.
//   - Momentum confirmation: the 10-bar return is above +25 bps.
//   - Downtrend veto: no entry while the 60-bar return is below -50 bps.
//   - Market filter: no entry while SPYX (the broad market) is down over
//     its last 60 bars — it blocks entries into a falling tape (worth
//     +$5.18 on the second half of the dev window, which is a falling market).
//   - Either trigger opens a $500 target position (50% of the $1,000 start:
//     the per-position cap, so the target is also the most a buy may take).
//   - Trailing stop: once riding, exit when the close falls 100 bps under
//     the highest close since the trigger.
//   - Rebalance toward the target in $100 steps, at most 1 order per symbol
//     per bar. $100 steps keep price impact near ~1.5 bps (the pools are
//     ~$780k-$1.07M deep; a $500 fill would pay ~6 bps of impact alone).
//   - Sell steps are sized at $102 of value (not $100) so the fill stays
//     above the $100 minimum notional after integer truncation; the final
//     remainder is sold whole (emptying is exempt from the minimum).
//   - QQQX/SPYX barely move (1-2 bps/minute, hundreds of flat bars): their
//     10-bar momentum almost never clears +25 bps, so they self-filter and
//     only trade on a real move. The money is in NVDAX and TSLAX.
//
// Parameters sit in flat regions on the dev window (mom 15-30 bps, trail
// 80-120 bps, donch 30-90 bars, veto -30..-70 bps all give the same or a
// positive result), so this is not tuned to a knife-edge.
//
// Local grade on the frozen dev window (kit grade-local, process driver):
//   net PnL +$19.83, 36 trades, max drawdown 1.40%, 0 rejected,
//   net PnL at 2x fees +$15.79, deterministic (two runs identical, L1
//   regrade reproduced byte for byte). Variants graded on the same grader:
//   breakout 10 bps +$18.06, NVDAX+TSLAX only +$18.70, trail 80 bps +$9.73,
//   breakout 5 bps + NVDAX/TSLAX only +$12.94 — this config wins.
//
// Deterministic: float64 EMA/log math on closes only, no clock, no
// environment, no randomness. Every bar is answered with exactly one reply.

import { runBars, type BarsState, type Batch, type BuyInput, type SellInput } from './vendor/makefun-bars.ts';

const SYMBOLS = ['NVDAX', 'QQQX', 'SPYX', 'TSLAX'] as const; // symbols this bot trades
const TRACK_SYMBOLS = ['NVDAX', 'QQQX', 'SPYX', 'TSLAX'] as const; // symbols whose bars feed indicators (incl. the market filter)
const MARKET_SYMBOL = 'SPYX'; // broad-market filter symbol
const FAST_SPAN = 12;
const SLOW_SPAN = 26;
const DONCHIAN_BARS = 60;
const BREAKOUT_BPS = 5;
const MOMENTUM_BARS = 10;
const MOMENTUM_BPS = 25;
const VETO_BARS = 60;
const VETO_BPS = -50;
const MARKET_BARS = 60;
const TARGET_USD = 500;
const TRAIL_BPS = 100;
const STEP_UNITS = 100_000_000n; // $100 in quote units (USDC, 6 decimals)
const SELL_STEP_UNITS = 102_000_000n; // $102 of value per sell step (truncation buffer)
const MIN_STEP_UNITS = 99_000_000n; // act when >= $99 away from target
const MAX_SLIPPAGE_BPS = 150; // 1.5% past the latest close; 1m moves are ~10 bps

/** One EMA over closes, seeded as the mean of its first span (like the kit baselines). */
interface Ema {
  span: number;
  warm: number[];
  value: number | null;
}

function emaStep(e: Ema, close: number): void {
  if (e.value !== null) {
    e.value += (2 / (e.span + 1)) * (close - e.value);
    return;
  }
  e.warm.push(close);
  if (e.warm.length === e.span) {
    e.value = e.warm.reduce((a, x) => a + x, 0) / e.span;
  }
}

interface SymbolState {
  fast: Ema;
  slow: Ema;
  /** Closes seen so far, in order (numbers are the bar's integer close / 1e7). */
  closes: number[];
  /** Highs seen so far, in order. */
  highs: number[];
  /** Highest close since the current ride opened; 0 when flat. */
  peak: number;
  /** True while riding a confirmed breakout. */
  riding: boolean;
}

function newSymbolState(): SymbolState {
  return {
    fast: { span: FAST_SPAN, warm: [], value: null },
    slow: { span: SLOW_SPAN, warm: [], value: null },
    closes: [],
    highs: [],
    peak: 0,
    riding: false,
  };
}

const states = new Map<string, SymbolState>();
for (const s of TRACK_SYMBOLS) states.set(s, newSymbolState());

/** Log return in bps from the close `bars` back to the current close `now`
 * (null when not enough history). `closes` holds the bars before this one. */
function retBps(closes: number[], now: number, bars: number): number | null {
  if (closes.length < bars) return null;
  const back = closes[closes.length - bars];
  return Math.log(now / back) * 10000;
}

/** Qty of the symbol worth `valueUnits` quote units at `closeBig` (raw price). */
function qtyForValue(state: BarsState, symbol: string, valueUnits: bigint, closeBig: bigint): bigint {
  const sym = state.symbols.get(symbol);
  if (sym === undefined) return 0n;
  const scale = 10n ** BigInt(sym.qty_scale + sym.price_scale);
  const quote = 10n ** BigInt(state.hello.capital.quote_scale);
  return (valueUnits * scale) / (closeBig * quote);
}

await runBars({
  onBatch(state: BarsState, batch: Batch) {
    // Update indicators from the bars that closed this minute.
    // The market filter reads SPYX's close of THIS minute when it is in
    // the batch, else its last known close.
    const marketBar = batch.bars.find((b) => b.symbol === MARKET_SYMBOL);
    const marketState = states.get(MARKET_SYMBOL)!;
    const marketClose = marketBar !== undefined
      ? Number(marketBar.c) / 1e7
      : (marketState.closes.length > 0 ? marketState.closes[marketState.closes.length - 1] : null);
    const marketRet60 = marketClose !== null ? retBps(marketState.closes, marketClose, MARKET_BARS) : null;
    const marketOk = marketRet60 === null || marketRet60 > 0;
    for (const bar of batch.bars) {
      const st = states.get(bar.symbol);
      if (st === undefined) continue;
      const close = Number(bar.c) / 1e7;
      const high = Number(bar.h) / 1e7;

      const prevHighs = st.highs.slice(-DONCHIAN_BARS);
      const high60 = prevHighs.length > 0 ? Math.max(...prevHighs) : -Infinity;
      const ret10 = retBps(st.closes, close, MOMENTUM_BARS);
      const ret60 = retBps(st.closes, close, VETO_BARS);

      emaStep(st.fast, close);
      emaStep(st.slow, close);
      st.closes.push(close);
      st.highs.push(high);

      const uptrend = st.fast.value !== null && st.slow.value !== null && st.fast.value > st.slow.value;
      const breakout = close > high60 * (1 + BREAKOUT_BPS / 10000);
      const momentum = ret10 !== null && ret10 > MOMENTUM_BPS;
      const vetoed = ret60 !== null && ret60 < VETO_BPS;
      if (breakout && uptrend && momentum && !vetoed && marketOk) {
        st.riding = true;
        st.peak = close;
      }
      if (st.riding) {
        if (close > st.peak) st.peak = close;
        if (((st.peak / close) - 1) * 10000 >= TRAIL_BPS) st.riding = false;
      }
    }
    if (state.warmingUp) return [];

    const orders: (BuyInput | SellInput)[] = [];
    let cashLeft = state.cash; // buys of one reply may not exceed the cash held
    for (const symbol of SYMBOLS) {
      const st = states.get(symbol)!;
      const bar = state.latest.get(symbol);
      if (bar === undefined) continue;
      const closeBig = BigInt(bar.c);

      // Target: $500 when riding, $0 when flat, never above 50% of equity
      // (the per-position cap: weightRoom + current value = 50% of equity).
      const held = state.positions.get(symbol);
      const heldQty = held?.qty ?? 0n;
      const posUnits = heldQty === 0n ? 0n : state.value(symbol, heldQty);
      const capUnits = posUnits + state.weightRoom(symbol);
      const targetUnits = st.riding ? BigInt(TARGET_USD) * 1_000_000n : 0n;
      const cappedTarget = targetUnits > capUnits ? capUnits : targetUnits;

      // At most one order per symbol per bar: one $100 step toward the target.
      const diff = cappedTarget - posUnits;
      if (diff >= MIN_STEP_UNITS) {
        // Buy $100 (the minimum notional, exactly met).
        if (cashLeft >= STEP_UNITS) {
          orders.push({ side: 'buy', symbol, notional_quote_units: STEP_UNITS, max_slippage_bps: MAX_SLIPPAGE_BPS });
          cashLeft -= STEP_UNITS;
        }
      } else if (diff <= -MIN_STEP_UNITS) {
        // Sell ~$102 of value: stays above the $100 minimum after truncation.
        if (heldQty > 0n) {
          const qtyForStep = qtyForValue(state, symbol, SELL_STEP_UNITS, closeBig);
          const qty = qtyForStep > heldQty ? heldQty : qtyForStep;
          if (qty > 0n) {
            orders.push({ side: 'sell', symbol, qty, max_slippage_bps: MAX_SLIPPAGE_BPS });
          }
        }
      } else if (cappedTarget === 0n && posUnits > 500_000n && heldQty > 0n) {
        // Empty the remainder (exempt from the minimum notional).
        orders.push({ side: 'sell', symbol, qty: heldQty, max_slippage_bps: MAX_SLIPPAGE_BPS });
      }
    }
    return orders;
  },
});
