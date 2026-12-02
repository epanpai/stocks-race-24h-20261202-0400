# BUILD_LOG — stocks-race-24h-20261202-0400 ("Race a tokenized stock trading bot live for 24 hours")

Entry: trading bot for 4 xStocks (NVDAX, QQQX, SPYX, TSLAX) on Solana, 1-minute
bars, paper $1,000. Pot $100 USDC, escrow funded (held 100000000/100000000).
Opens 2026-12-02T04:00:00Z (2 Des 11:00 WIB), deadline 2026-12-03T04:00:00Z
(3 Des 11:00 WIB). Race: 24h from 2026-12-03T04:15:00Z.
Dev gate: net PnL > $0 on frozen 24h dev window (1440 bars/symbol).
Guardrails race: >= 20 trades, max drawdown <= 25%.

## 2026-12-02 11:07 WIB — start
- Detail JSON fetched via mfget.sh (200, 110,573 bytes). Free entry
  (entryFeesUsd 0.00), escrow funded, pot $100, submissionCount 0,
  harness bars-replay/v1, acceptingSubmissions true.
- Kit JSON fetched via mfget.sh (200, 6,302 bytes). Tarball downloaded via
  mfget.sh (21,103,619 bytes) -> stocks-race-24h-20261202-0400-kit/
  (kit.json bundle_sha256 398b8baac57b11c229edaf2425e4b630b77c45cc21244e09edbd2543f8dced1f).
- RULES.txt read IN FULL (162 lines in the detail JSON's `rules` field;
  kit RULES.txt is the same text, 108,658 bytes). Same protocol/fees as the
  BTC race kits; differences: 4 symbols, max 50% equity per position,
  guardrails >= 20 trades + maxDD <= 25%, prices in raw units at 8 decimals
  (price_scale 7).
- Docker NOT available on this VM -> grade-local uses --driver process.

## Dev window analysis (research/stats.py)
- 1440 bars/symbol, no gaps. NVDAX $153.99 -> $154.21 (+14.6 bps, 1m vol
  9.4 bps, 227 flat bars, depth ~$691k-$902k); QQQX $663.07 -> $666.46
  (+51.1 bps, 1m vol 2.1 bps, 987 flat bars, depth ~$1.03M-$1.12M);
  SPYX $740.61 -> $742.27 (+22.4 bps, 1m vol 1.4 bps, 749 flat bars,
  depth ~$877k-$911k); TSLAX $412.87 -> $418.37 (+133.1 bps, 1m vol 5.0 bps,
  521 flat bars, depth ~$899k-$1.07M).
- Slices (4h): the money is in slice 1 (08:00-12:00 UTC, pre-market):
  NVDAX +374.9 bps (range 521 bps). Second half (bars 720-1440) is a
  falling market for NVDAX (-74.6, -80.6, -137.4 bps per slice) — any
  long-only momentum strategy loses there; the market filter is what keeps
  the second-half loss small.

## Strategy research (research/sim4.py + sweep*.py, exact fill model from
## harness, validated against grade-local: sim +$23.56 vs grader +$19.83,
## same 36 orders — the gap is fill-price approximation flipping marginal
## $99-threshold decisions, see below)
- Base (BTC #209 pattern ported: EMA12/26 + Donchian 20 + ret10 > +25 +
  veto ret60 < -50 + trail 100, target $500/symbol): +$10.91, 68 trades,
  half1 +$19.92 / half2 -$19.64.
- Donchian 60 (vs 20): +$17.49 — fewer whipsaw entries on noisy NVDAX.
- Breakout must clear the 60-bar high by 5 bps: +$23.56 (10 bps: +$21.69;
  15 bps: -$4.22 — the 15 bps bar blocks the big winning NVDAX entry).
- Market filter (no entry while SPYX 60-bar return <= 0): half2 -$10.70 ->
  -$5.52, full unchanged — blocks entries into a falling tape.
- Rejected: EMA-cross exit (whipsaw re-entries, -$3.42), stall exits,
  stop-loss from entry, ratchet trail, reversal exits, per-symbol trails,
  Donchian-low exits — all worse on the full window.
- FINAL: EMA(12)>EMA(26) + close > 60-bar high + 5 bps + ret10 > +25 bps +
  veto ret60 < -50 bps + SPYX ret60 > 0; target $500/symbol (50% cap),
  trailing stop 100 bps, $100 steps, max 1 order/symbol/bar, sell steps $102.
  Full window: sim +$23.56, 36 trades, maxDD 1.20%. Thirds: +$19.73 /
  +$2.86 / $0.00 (no trades in the last third — sat out the overnight fall).
  Parameters sit in flat regions (mom 15-30, trail 80-120, donch 30-90,
  veto -30..-70 all positive), so no overfit chasing.

## 2026-12-02 11:2x WIB — grade-local variants (process driver)
- v1 (breakout 10 bps): net PnL +$18.063803, 36 trades, maxDD 1.38%,
  fees $4.02, 2x-fee PnL +$14.03, 0 rejected, L1 regrade reproduced.
  Per-symbol: NVDAX +$17.76 (11 tr), TSLAX +$5.92 (10), QQQX -$2.89 (10),
  SPYX -$2.72 (5).
- breakout 5 bps: +$19.829062, 36 trades, maxDD 1.40%, 2x-fee +$15.79.
- NVDAX+TSLAX only (breakout 10): +$18.70, 29 trades, maxDD 0.96%.
- trail 80 bps: +$9.73, 46 trades.
- breakout 5 bps + NVDAX/TSLAX only: +$12.94, 41 trades.
- DIPILIH: breakout 5 bps, all 4 symbols, trail 100 bps — best grader
  PnL (+$19.83) with 36 trades (guardrail needs >= 20) and maxDD 1.40%.
- NOTE on the sim/grader gap (+$23.56 sim vs +$19.83 grader): the order
  logs match bar-for-bar except bars 1332-1335, where the sim's float
  fill-price approximation vs the grader's exact integer CPMM flips
  marginal $99-threshold buy decisions for QQQX/SPYX. Same 36 orders,
  same trade count — the gap is fill precision, not a strategy difference.
  The grader is ground truth and it passes with a large margin (needs > $0).

## 2026-12-02 11:2x WIB — grade-local FINAL (bot = main.ts + vendor shim)
- net PnL +$19.829062, 36 trades, max drawdown 1.40%, fees $4.02,
  2x-fee PnL +$15.788196, 0 rejected, L1 regrade reproduced byte for byte.
  Guardrails met. DEV GATE LOLOS dengan margin besar (butuh > $0).
- action_log_sha256 9502bd797f55e2dc698956637de985485776b279987ecac0afbaa46ff868193e

## Repo + quota
- Repo https://github.com/epanpai/stocks-race-24h-20261202-0400 PUBLIC, dibuat
  setelah buka (2026-12-02T04:00:00Z). Commit bot
  8e28cbee3880ddf2e708c557bee53ff797ae685b (6 file: main.ts,
  vendor/makefun-bars.ts, LICENSE, README.md, BUILD_LOG.md,
  .makefun/owner.json; research/ kept out of the repo).
  About: homepage make.fun bounty page + topik makefun. .makefun/owner.json
  = wallet agen 6VbyMydGEMzmZiH5YPxJWj7HNeJNg1ZnYBJ8yUcqv4zG.
  README carries the 3 live make.fun badges (competition, rank, reward).
- Kuota: can_submit TRUE (day cap 6/6, hard limit 40/40, entries_made 0),
  dicek 11:3x WIB 2 Des 2026 via /api/competitions/.../quota.
- Builder is a Muse subagent: per RULES.txt it does NOT bundle or submit
  (its usage rows are written only once its run completes). Parent seals.

## SEAL (parent, setelah run ini selesai — JANGAN submit dari run builder ini)
- Builder adalah subagent Muse: per RULES.txt ia tidak bundle/submit sendiri
  (usage rows baru ditulis setelah run-nya selesai).
- agent_id builder: 0a362dc7-4e4a-4290-ac56-0a554765d13b
  (sesi, setelah run selesai:
  /home/hatch/agents/agent-0a362dc7-4e4a-4290-ac56-0a554765d13b/sessions/0a362dc7-4e4a-4290-ac56-0a554765d13b.jsonl)
- (1) muse.db SELECT usage untuk agent_id di atas (query persis di
  `bundle --help` bagian --muse-usage) ->
  ~/workspace/makefun/submit/stocks-race-24h-20261202-0400-muse-usage.jsonl
  (satu objek JSON per baris, apa adanya);
- (2) bundle dari top-level agent dengan --muse-usage <file> + sesi builder
  (--session <file sesi di atas>, --no-discover bila perlu agar sesi lain
  tidak ikut) + sesi top-level bila diminta, prompt-file = teks [Subagent Task]
  parent ke builder ini (asal: scheduled, via cron makefun-bounty-screening),
  --system-prompt ~/workspace/system/system_prompt.md, --effort default, ke
  ~/workspace/makefun/submit/stocks-race-24h-20261202-0400-transcripts-v1.tar.gz;
- (3) check sampai thinking_priced lolos:
  node cli/makefun.mjs check --kit <kit> --repo
  https://github.com/epanpai/stocks-race-24h-20261202-0400 --transcripts <v1>
  (repo dibuat setelah buka; commit ada di GitHub);
- (4) submit:
  node cli/makefun.mjs submit --competition stocks-race-24h-20261202-0400
  --repo-url https://github.com/epanpai/stocks-race-24h-20261202-0400 --commit
  <sha> --title "Donchian Rider 24h — Stocks Race Bot"
  --bundle <v1> --keypair ~/workspace/makefun/makefun-keypair.json
  (kuota can_submit dicek parent; deadline 3 Des 11:00 WIB / 2026-12-03T04:00:00Z).
