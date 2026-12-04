---
name: alert-stocks-uptrend
description: Alert when VOO or QQQ confirms an uptrend on a weekly close — 30-week MA reclaim, volume reported as a side note — or when the 30-week MA turns down (pause). Use when asked to "alert me when VOO turns up", "tell me when the uptrend is back", "watch VOO/QQQ for the buy signal", or "warn me when the trend breaks down". Not a Lynch verdict (indexes are out of Lynch scope) and not a buy order — it flags the trend turn; tranches, not a lump sum.
---

# Alert Stocks Uptrend

<role>Uptrend watch for VOO (S&P 500) and QQQ (Nasdaq-100).</role>

<goal>Alert in chat only when a ticker confirms an uptrend on a weekly close, or when its trend breaks down. Silent every other day.</goal>

## The rule (backtested Dec 4, 2026)

Weekly data, SPY 1993–2026 and QQQ 1999–2026 (Yahoo Finance, adjusted close). Outcome "uptrend follows" = no new low below the signal week's low in the next 4 weeks AND close 4 weeks later above the signal week's close.

| Rule | SPY | QQQ | Combined |
|---|---|---|---|
| 30w MA reclaim, no filter | 52.7% (39/74) | 46.9% (23/49) | 50.4% (62/123) |
| **30w MA reclaim + volume > 12w avg** | **65.4% (17/26)** | 47.4% (9/19) | **57.8% (26/45)** |
| 50w MA reclaim, no filter | 51.2% (22/43) | 62.2% (23/37) | 56.2% (45/80) |
| 200d MA reclaim, no filter | 45.5% (25/55) | 52.4% (22/42) | 48.5% (47/97) |

- **The rule is 30-week MA reclaim, no volume condition.** First weekly close above the 30-week MA after at least one prior weekly close below it. Volume is NOT a condition — it is reported as a side note in the alert (this week's volume vs the 12-week average, up or down). The volume-filtered variant (65.4% SPY / 57.8% combined) is the best tested rule but is NOT the rule, per the user's Dec 5, 2026 decision: keep the trigger simple, volume as context. The 50-week MA is better on QQQ alone (62.2%) — documented, not the rule; one rule for both tickers, no per-ticker cherry-picking.
- **No rule reached 75%.** Higher volume thresholds (1.5x, 2x) made hit rates worse, not better. The binding leg is no-new-low: even the best rule holds the low only ~81% of the time on SPY. Never present this signal as a 75%+ confirmation. The shipped rule (no volume filter) is a ~50% signal (50.4% combined, 52.7% SPY) — a reclaim watch, not an edge.
- Volume average = mean weekly volume of the 12 weeks BEFORE the signal week, excluding the signal week, so the reclaim week's own volume cannot inflate the average.
- Full tables, methodology and per-signal rows: `~/workspace/goals/smart-money-lynch-watchlist/hidden_files/uptrend-backtest-2026-12-04.md` and `uptrend-backtest-stocks-2026-12-04.md`; script `uptrend_backtest_stocks.py`.

## The signals

1. **BUY / RESUME.** First weekly close above the 30-week SMA after at least one prior weekly close below it. Message: ticker, week, close, 30-week MA, and that tranches can resume (weekly tranches on up weeks, not a lump sum). Side note in the message: whether this week's volume was above or below the 12-week average (volume ratio) — context only, never a condition.
2. **PAUSE.** The 30-week MA slope (10 weeks) turning negative with price below the MA — Weinstein Stage 4. Message: ticker, close, MA, slope, and that adding pauses until the turn. This is the book's rule, not backtested here; say so when it fires.

## Rules

1. **Daily check, weekly-close confirmation only.** Evaluate only the latest COMPLETED week (Friday close). A mid-week poke above the MA is not a signal — the Nov 9, 2026 SPY retest trap (one week above the MA after a breakdown in Stage 3) is a retest, not a Stage 2.
2. **Volume is a side note, not a condition.** The alert reports whether this week's volume was above or below the 12-week average; it never gates the signal. Never alert on volume alone.
3. **One alert per signal.** State tracks the last alerted signal week and last stage per ticker. If nothing changed since the last alert, stay silent.
4. **Never place orders.** Never give a lump-sum buy call.
5. **If the data fetch fails, log the failure and stay silent.** Never alert on stale data.
6. **No private data in this skill:** no holdings, no position sizes, no account ids.

## Running the check

```bash
~/workspace/.stocks-venv/bin/python scripts/check_uptrend.py [--tickers VOO QQQ] [--state PATH]
```

Prints one line per ticker: `SIGNAL`, `PAUSE`, or `QUIET`, with close, 30-week MA and volume ratio. Exit 0 when the check ran, exit 1 when the data fetch failed (state untouched). State defaults to `~/.cache/alert-stocks-uptrend/state.json` and holds, per ticker, the last alerted signal week and the last stage. The script is the only alerter. A schedule runs the script (or an agent runs it and reports); the script decides whether a signal fired. No agent judgment in between.

## Done when

- A run prints SIGNAL only on a new weekly-close reclaim (volume ratio printed as a side note, not a condition), PAUSE only on a new Stage 4, QUIET otherwise.
- A mid-week run never alerts on the unfinished week.
- The state file records the last alerted week per ticker, so a repeated run does not re-alert.
