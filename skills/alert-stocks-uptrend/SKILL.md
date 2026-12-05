---
name: alert-stocks-uptrend
description: Alert when VOO or QQQ confirms an uptrend on a weekly close — 30-week MA reclaim, volume reported as a side note — when the knife-buy rule fires (VIX fade + close in the top third of the week's range + dollar below its 10-week average), or when the 30-week MA turns down (pause). Use when asked to "alert me when VOO turns up", "tell me when the uptrend is back", "watch VOO/QQQ for the buy signal", or "warn me when the trend breaks down". Not a Lynch verdict (indexes are out of Lynch scope) and not a buy order — it flags the trend turn; tranches, not a lump sum.
---

# Alert Stocks Uptrend

<role>Uptrend watch for VOO (S&P 500) and QQQ (Nasdaq-100).</role>

<goal>Alert in chat only when a ticker confirms an uptrend on a weekly close, when the knife-buy rule fires, or when its trend breaks down. Silent every other day.</goal>

## The rule (backtested Dec 4, 2026)

Weekly data, SPY 1993–2026 and QQQ 1999–2026 (Yahoo Finance, adjusted close). Outcome "uptrend follows" = no new low below the signal week's low in the next 4 weeks AND close 4 weeks later above the signal week's close.

| Rule | SPY | QQQ | Combined |
|---|---|---|---|
| 30w MA reclaim, no filter | 52.7% (39/74) | 46.9% (23/49) | 50.4% (62/123) |
| **30w MA reclaim + volume > 12w avg** | **65.4% (17/26)** | 47.4% (9/19) | **57.8% (26/45)** |
| 50w MA reclaim, no filter | 51.2% (22/43) | 62.2% (23/37) | 56.2% (45/80) |
| 200d MA reclaim, no filter | 45.5% (25/55) | 52.4% (22/42) | 48.5% (47/97) |

- **The rule is 30-week MA reclaim, no volume condition.** First weekly close above the 30-week MA after at least one prior weekly close below it. Volume is NOT a condition — it is reported as a side note in the alert (this week's volume vs the 12-week average, up or down). The volume-filtered variant (65.4% SPY / 57.8% combined) is the best tested rule but is NOT the rule, per the user's Dec 5, 2026 decision: keep the trigger simple, volume as context. The 50-week MA is better on QQQ alone (62.2%) — documented, not the rule; one rule for both tickers, no per-ticker cherry-picking.
- **No reclaim-family rule reached 75%.** Higher volume thresholds (1.5x, 2x) made hit rates worse, not better. The binding leg is no-new-low: even the best rule holds the low only ~81% of the time on SPY. Never present the reclaim signal as a 75%+ confirmation. The shipped reclaim rule (no volume filter) is a ~50% signal (50.4% combined, 52.7% SPY) — a reclaim watch, not an edge. The 75% rule is the knife-buy rule below — a different signal, not a reclaim filter.
- Volume average = mean weekly volume of the 12 weeks BEFORE the signal week, excluding the signal week, so the reclaim week's own volume cannot inflate the average.
- Full tables, methodology and per-signal rows: `~/workspace/goals/smart-money-lynch-watchlist/hidden_files/uptrend-backtest-2026-12-04.md` and `uptrend-backtest-stocks-2026-12-04.md`; script `uptrend_backtest_stocks.py`.

## The knife-buy rule (backtested Dec 5, 2026, round 12)

A buy-after-a-falling-knife signal — different from the reclaim: it fires at the fade week, in the knife, not weeks later at the moving average. Backtest: SPY 1993–2026 + QQQ 1999–2026, Yahoo Finance; same strict outcome as above (no new low below the signal week's low in 4 weeks AND higher close 4 weeks later). The live check runs VOO/QQQ (VOO tracks SPY; the backtest was on SPY).

**The rule: VIX fade AND close in the top third of the week's range AND dollar below its 10-week average, in a knife week.** Every leg observable at the signal week's Friday close:
- **Knife gate:** drawdown ≤ −10% from the trailing 52-week high, OR close below a falling 30-week MA (MA slope over 10 weeks < 0 and close < MA).
- **VIX fade (first-completion only):** weekly VIX above 30 last week and falling this week. A run of falling weeks counts once — the second falling week is not a new signal.
- **Close location:** loc = (Friday raw Close − weekly raw Low) ÷ (weekly raw High − weekly raw Low); top third means loc ≥ 0.67. Zero-range week counts as 0.5.
- **Dollar below:** DXY weekly close below its own 10-week MA (spread < 0) at the signal week. A state, not an event.

**Backtest (round 12, family A, cross-checked by family B): O1 90.0% (18/20), main 90.0% / holdout 90.0%; also 95% higher in 8 weeks, 100% in 12 weeks.** Widened to 8 indices the same legs give O1 80.0% (n=80, main 82.9% / holdout 76.9%). Both legs are necessary, neither sufficient: within the fade set, adding the dollar leg lifts O1 43.5% → 90.0%, adding the location leg lifts 38.5% → 90.0%; the negative control (fade with dollar ABOVE its average) is 31.0%.

**Caveats that travel with every knife-buy alert — print them in the message:** n=20 exactly (one flip = 5pp), only 12 distinct weeks behind the 20 rows, legs selected on full-history evidence so the split is not clean out-of-sample validation, and the next live fire is the first true out-of-sample test. ~1 signal per 2–3 years per ticker — a high-conviction tranche signal, not a routine entry. Full tables: `~/workspace/goals/smart-money-lynch-watchlist/hidden_files/uptrend-backtest-2026-12-04.md` Part 14 and `uptrend-backtest-stocks-r12-loc67-dxy.md`.

## The signals

1. **BUY / RESUME.** First weekly close above the 30-week SMA after at least one prior weekly close below it. Message: ticker, week, close, 30-week MA, and that tranches can resume (weekly tranches on up weeks, not a lump sum). Side note in the message: whether this week's volume was above or below the 12-week average (volume ratio) — context only, never a condition.
2. **KNIFE-BUY.** VIX fade AND close in the top third of the week's range AND DXY below its 10-week average, in a knife week (all legs at the signal week's Friday close, first-completion only). Message: ticker, week, close, VIX last week → this week, close location, DXY spread, the backtest (90.0%, 18/20, both halves 90%) AND the caveats (n=20 on 12 distinct weeks; legs selected on full history; next live fire is the first true out-of-sample test) — and that it is a high-conviction tranche signal, not a routine entry (tranches, not a lump sum). A knife-buy week can coincide with a reclaim week; when both fire, report KNIFE-BUY (the stronger signal) and note the reclaim.
3. **PAUSE.** The 30-week MA slope (10 weeks) turning negative with price below the MA — Weinstein Stage 4. Message: ticker, close, MA, slope, and that adding pauses until the turn. This is the book's rule, not backtested here; say so when it fires.

## Rules

1. **Daily check, weekly-close confirmation only.** Evaluate only the latest COMPLETED week (Friday close). A mid-week poke above the MA is not a signal — the Nov 9, 2026 SPY retest trap (one week above the MA after a breakdown in Stage 3) is a retest, not a Stage 2.
2. **Volume is a side note, not a condition.** The alert reports whether this week's volume was above or below the 12-week average; it never gates the signal. Never alert on volume alone.
3. **One alert per signal.** State tracks the last alerted signal week and last stage per ticker. If nothing changed since the last alert, stay silent.
4. **Never place orders.** Never give a lump-sum buy call.
5. **If the data fetch fails, log the failure and stay silent.** Never alert on stale data.
6. **No private data in this skill:** no holdings, no position sizes, no account ids.
7. **Knife-buy is evaluated exactly as backtested.** Same-week AND of the three legs, knife-gated at the signal week, first-completion only on the VIX fade. Never fire on a mid-week reading, never fire twice on one falling-VIX run, never alert on the VIX fade alone (48.0% on the strict outcome) or on location or the dollar alone.

## Running the check

```bash
~/workspace/.stocks-venv/bin/python scripts/check_uptrend.py [--tickers VOO QQQ] [--state PATH]
```

Prints one line per ticker: `SIGNAL`, `KNIFE-BUY`, `PAUSE`, or `QUIET`, with close, 30-week MA, volume ratio, and the knife legs (VIX last week → this week, close location, DXY spread, knife-gate state). Exit 0 when the check ran, exit 1 when the data fetch failed (state untouched). State defaults to `~/.cache/alert-stocks-uptrend/state.json` and holds, per ticker, the last alerted signal week, the last alerted knife week, and the last stage. The script is the only alerter. A schedule runs the script (or an agent runs it and reports); the script decides whether a signal fired. No agent judgment in between.

## Done when

- A run prints SIGNAL only on a new weekly-close reclaim (volume ratio printed as a side note, not a condition), KNIFE-BUY only on a new knife-buy week (all three legs, knife-gated, first-completion), PAUSE only on a new Stage 4, QUIET otherwise.
- A mid-week run never alerts on the unfinished week.
- The state file records the last alerted week per ticker, so a repeated run does not re-alert.
