# Stan Weinstein Stage Analysis

> Governing skill: [`financial-advisor`](../financial-advisor/SKILL.md) is the entry point for any investing advice. Its proof gate governs this skill's output — every suggestion carries a book citation (title + author) or a backtest we ran (suite + head + OOS + n), checked against `backtests/hypotheses.md`; FAIL rows are banned advice, UNTESTED is watch-only.

This repo copy IS the canonical skill (dzianisv/skills, `skills/analyst-weinstein/`). It is self-contained: the framework and all stage criteria live in `references/weinstein-framework.md`, the computation in `scripts/stage_check.py`. The slim copy in the workspace custom-skills folder points here and must never contradict this one.

## When to use it

Timing questions only:

- "Is this drop a dip or a falling knife?"
- "The fundamentals say buy — is now the time, or is the downtrend still in charge?"
- "When would this downtrend become buyable?"
- Stage calls on the market, a sector, or a single stock.

For what a company is worth — earnings, PEG, balance sheet, cycle position in the business sense — use the fundamentals skills (analyst-peter-lynch, analyst-hedgefund). Weinstein reads none of that, on purpose.

## The layer rule (read first)

This layer judges **TIMING only — it never overrides a fundamentals verdict, it sequences it.**

- Fundamentals decide **WHAT** deserves capital. Weinstein decides **WHEN** capital moves.
- A stage-2 breakout does not make a bad business buyable — Weinstein has no view on the business. Weinstein's sell is his own, stated as the book states it: the first stage-3 weekly close below the 30-week MA is the sell; stage 4 means be out, never average down. The call is a timing call, not a value call; whether the portfolio acts on it against a fundamentals verdict is the portfolio's standing arrangement, not a Weinstein rule.
- When the layers conflict (fundamentals say buy, chart says stage 4), the honest output is both verdicts side by side with the tension named — not a blend, and not one layer silently winning. The portfolio's standing compromise (small limit tranches into weakness) is a portfolio rule, not a Weinstein rule, and must be labeled as such when it is used.
- Wired into the weekly report (stocks-report skill, 2026-11-23): every row carries its stage call, stated as the book states it — the first stage-3 close below the 30-week MA is Weinstein's sell, stage 4 means be out, never average down. The report's combination (a stage-4 call caps the row at no-add and flags the exit as a timing call, a stage-3 call blocks adds) is Den's standing arrangement for merging the two layers, not a Weinstein rule.

## Workflow — forest, trees, leaves

1. **Market:** stage-check the index first (`stage_check.py` prints it automatically). A stage-4 market vetoes new longs regardless of what follows.
2. **Sector:** stage-check the stock's group/sector index. Stage-2 stocks in stage-4 groups are downgraded.
3. **Stock:** run the five inputs (price vs MA, MA slope, volume signature, RS, support/resistance) and state each one's value before the stage label.
4. **Apply the checklists** in `references/weinstein-framework.md`: buy checklist for entries, stop/sell rules for holdings, precision rule for labels.

## Computation

```bash
/home/hatch/workspace/.stocks-venv/bin/python /home/hatch/workspace/repos/skills/skills/analyst-weinstein/scripts/stage_check.py NVDA GOOG
```

Prints, per ticker plus the index (SPY) first: last weekly close, 30-week MA, price vs MA %, MA slope over 10 weeks, up/down-week volume averages (12w), RS vs the index (26-week change + position vs its 52-week average), overhead resistance (distance from the 52-week high), and the mechanical stage call per the framework's operational definitions. Definitions are fixed in the framework file so every run — script or hand call — is identical.

On-chain cost-basis chart (BTC): `scripts/btc_cost_basis_chart.py` draws daily closes with the realized / STH / LTH levels and the 30-week MA, all labeled in Russian, and prints the numbers in text. What each level means, where to refresh them, and how to run it live in the script's docstring (Russian). Levels default to Glassnode Dec 1, 2026 — refresh them before running: `python3 scripts/btc_cost_basis_chart.py --fetch-levels` runs the defined discovery chain (BGeometrics API first, CoinMetrics derivation for realized price, manual flags `--realized` / `--sth` / `--lth` / `--levels-date` last). Run with the stocks venv python: `/home/hatch/workspace/.stocks-venv/bin/python scripts/btc_cost_basis_chart.py --out btc_cost_basis.png`.

Coinbase premium monitor (BTC): the alert-crypto-uptrend skill, `scripts/watch.py` (trading-harness2: `harness2_bench/base/skills/alert-crypto-uptrend/`) — it prints the current premium vs Binance, the consecutive-positive-hours streak from its state file, and `ALERT` on the third consecutive positive hour; it also checks the last completed hour's Binance taker-buy volume against its 24h mean and prints `ALERT: BUY VOLUME` on a spike with an up close. The script sends the Telegram alert itself when its state file has chat_id + notify_cmd. State defaults to `~/.cache/alert-crypto-uptrend/state.json` (`--state` overrides). Run with the stocks venv python.

## Diagnosing a drop or dip

When the user asks why something fell — or a stage call shows a sharp drop — diagnose before labeling. Print Fear & Greed first, then work the checklist in order. Separate the **trigger** (what lit the fuse today) from the **trend** (what was already falling for weeks). A one-day headline on top of a multi-week decline is a catalyst, not the cause.

1. **Fear & Greed first.** alternative.me API, no key: `GET https://api.alternative.me/fng/?limit=5&format=json`. Print value + classification + date. Scale: <25 Extreme Fear, 25–44 Fear, 45–55 Neutral, 56–74 Greed, >75 Extreme Greed. `btc_cost_basis_chart.py` prints it as its first output line. (Dec 3, 2026: 13, Extreme Fear — fifth straight day at 11–19.)
2. **ETF flows.** Farside / SoSoValue, one-day lag: net flow, IBIT vs the rest, the streak. (Dec 2, 2026: +$190.2M after −$4.18B over 10 sessions — the inflow was IBIT alone, +$221.5M.)
3. **Macro.** Fed meeting / rate expectations (CME FedWatch), NFP / CPI dates, 10-year yield, DXY. A hawkish Fed repricing is a structural driver, not a headline. (Dec 3, 2026: ~91% odds of a 25 bps hike on Dec 9, core PCE 3.1–3.3%, 10y above 5.00%.)
4. **Liquidations & positioning.** 24h liquidations and the longs share, funding, OI change, most-traded options strikes. (Dec 3, 2026: $1.8B liquidated in 24h, 90% longs; funding negative on every venue; most-traded puts $40k–$52k.)
5. **News — the trigger, with exact wording both ways.** What was announced, by whom — and what the same source also said that cuts the other way. (Dec 2–3, 2026: NSA told national-security operators to migrate to post-quantum cryptography immediately, citing undisclosed AI findings; 8 tech giants backed it; Cloudflare's CEO said to assume RSA / elliptic-curve crypto is affected. But the joint NSA/CISA/White House statement said the advances do **not** present an immediate and widespread threat; Coinbase: the Anthropic papers target lattice schemes, not Bitcoin's elliptic-curve crypto; no demonstrated attack exists. An attack would need ~1,200–1,450 error-corrected logical qubits; today's machines have tens. Nothing is broken — it is a migration problem, not a switch-off.)
6. **On-chain.** Realized losses, STH-MVRV, supply in loss. (Dec 3, 2026: 11.6M BTC underwater, a record; STH-MVRV 0.83.)
7. **Verdict shape.** Name the trigger and the trend separately, with dates. Never present a single headline as the whole reason when the weekly closes were already falling. (Dec 3, 2026: −13.66%, biggest day since FTX — the NSA headline was the trigger; the 9-week decline from $86k on macro tightening, ETF outflows and leverage was the trend.)

## Operating Rules

1. Every number is dated; the stage call names the week of the last close used. An undated stage call is a fabrication.
2. Weekly closes only. A stage is never called off a daily chart or an intraday move.
3. State all five inputs before the label. A label without its inputs is an opinion, not an analysis.
4. Precision rule: price below a still-rising 30-week MA is "late stage 3 transitioning to 4", never "stage 4". Stage 4 requires a declining MA. (NVDA, 2026-11-23: the action was the same, the first label was wrong.)
5. The percentage fallen is never an argument. −30% is a dip in stage 2 and a knife in stage 4; the stage, not the percentage, decides.
6. No portfolio data in this skill. Holdings, sizes and cost basis live in the fundamentals skills' private sources; this skill works on any ticker from market data alone.
7. Never invent a criterion. If a Weinstein rule cannot be sourced from the book with confidence, it is flagged as uncertain, not sharpened into a fake number.
8. Date the call to the last completed week. The week named is the week of the last weekly close — the last completed week, ending Friday. Never the current calendar week while it is still in progress; a stage call dated to a partial week is a fabrication. (2026-12-03: the KO pass dated its call to the week of Dec 4, a partial week — the same error as the CMCSA Dec 1 run; the corrected call uses the week ending Fri Nov 27, 2026. `stage_check.py` prints the last weekly close — that date's week is the call's week.)
9. **Crypto prices: name the venue; weekly closes decide, the exchange API settles intraday levels.** `stage_check.py` (yfinance weekly closes) is the canonical input for a stage call. For "did it break $X / what was the low" use the venue's own public API, never an aggregator's number presented as the venue's — venue lows differ (Dec 3, 2026: BTC 24h low $50,730.05 on Coinbase vs $50,855 on Binance; TradingView showed $50,710, not reproducible from either API). See analyst-crypto for the endpoints (Coinbase Exchange REST, Binance vision host). An intraday pierce of a level that recovers is a test, not a break — only a weekly close below the level counts (rule 2). Print key numbers in text in voice calls; spoken numbers get mangled in transcription.
10. **Crypto stage calls also print the on-chain cost-basis levels** — realized price, STH/LTH realized price, MVRV, STH-MVRV. Definitions and the worked example live in `references/weinstein-framework.md` ("On-chain cost-basis levels"). They refine the support/resistance input; they never change the stage label on their own. **Discovery is by the defined procedure in that same section** — BGeometrics API first, CoinMetrics derivation as the realized-price cross-check, dated Glassnode republications only as a manual last resort; one vendor per run, vendor + as-of date printed with every level. Never from memory, never from an unnamed page, never mixed vendors in one run. Apply the weekly-close rule (rules 2 and 9) to any claimed break.
11. **Chart labels sit on the levels, never in a legend.** `btc_cost_basis_chart.py` has no legend: each line is labeled directly on the chart, in its own color, with a white backing so the price line doesn't strike through the text. Placement: STH left, above its line; realized left, above its line; LTH left, below its line; 30-week MA right, below its line (STH and the MA sit ~$800 apart, so they go on opposite edges); current price next to its dot, "BTC, дневные закрытия" under it. Every number on the chart is sourced: price and the 30-week MA are computed live from Yahoo Finance closes; the three cost-basis levels are dated Glassnode snapshots (see the script's docstring for the per-value source) and must be refreshed before running.
12. **Drops and dips get diagnosed, not just labeled.** Run the "Diagnosing a drop or dip" checklist (Fear & Greed first) before answering why something fell; separate the day's trigger from the multi-week trend.
13. **Strong hands are read on-chain, never off price indicators.** MACD, RSI and the volume profile cannot detect strong-hand buying — they are price-derived. The checklist (LTH supply delta, exchange flows, 1,000+ BTC wallets, Coinbase premium, CME COT) and the sustained-premium rule live in `references/weinstein-framework.md` ("Strong hands"). The hourly monitor lives in the alert-crypto-uptrend skill (`scripts/watch.py`) — premium > 0 on 3 consecutive hourly samples is the alert, and a Binance taker-buy volume spike (> 2× the 24h mean with an up close) is the volume alert; a single positive tick is noise. The script sends the Telegram alert itself.
14. **Market context leads every stage report.** Every stage report, alert or stage-change list produced under this skill opens with the market index (SPY) stage. A stage-2 entry reported while the market is not itself in stage 2 is labeled "not a Weinstein buy setup — market layer fails"; a stage-2 entry is presented as a buy setup only when the market and the stock's group are also stage 2. A bare stage-2 entry with no market context reads as a buy signal and is a reporting defect. (2026-12-26: the stage watch reported VTV and XLE entering stage 2 while SPY sat in late stage 3 transitioning to 4 — under the workflow's own layer rule that is not a buy setup, and the report never said so.)

## Local run notes (merged Dec 16, 2026 reconciliation)

- Wired into the daily report (stocks-report skill, 2026-11-23): every row carries its stage call, stated as the book states it — the first stage-3 close below the 30-week MA is Weinstein's sell, stage 4 means be out, never average down. The report's combination (a stage-4 call caps the row at no-add and flags the exit as a timing call, a stage-3 call blocks adds) is Den's standing arrangement for merging the two layers, not a Weinstein rule.
~/workspace/.venv-stocks/bin/python scripts/stage_check.py NVDA GOOG
Prints, per ticker plus the index (SPY) first: last weekly close, 30-week MA, price vs MA %, MA slope over 10 weeks, up/down-week volume averages (12w), RS vs the index (26-week change + position vs its 52-week average), distance from the 52-week high, and the mechanical stage call per the framework's operational definitions. Definitions are fixed in the framework file so every run — script or hand call — is identical.
