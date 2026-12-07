---
name: alert-stocks-uptrend
description: Alert when VOO or QQQ enters a falling knife (first dip tranche due) or when the knife ends and interest returns (knife-buy rule: VIX fade + close in the top third of the week's range + dollar below its 10-week average), or when the 30-week MA is reclaimed outside a knife — and notify the cash-deployment tranche at each dip level. Also knife-checks the broad ETFs VXUS, VTV, SCHD (state change only, no tranche). Use when asked to "warn me when VOO is a falling knife", "tell me when the dip is safe to buy", "alert me when VOO turns up", or "watch VOO/QQQ for the buy signal". Not a Lynch verdict (indexes are out of Lynch scope) and not a buy order — it flags the states and the tranches; tranches, not a lump sum.
---

# Alert Stocks Uptrend

<role>Uptrend watch for VOO (S&P 500) and QQQ (Nasdaq-100), plus a knife-only check on the broad ETFs VXUS, VTV, SCHD.</role>

<goal>Alert in chat when a ticker ENTERS a falling knife (level-1 tranche due), at each further dip level (−15/−20/−25/−35/−50%, next reserve tranche due), when the knife ends and interest returns (knife-buy — remainder due), or when it reclaims the 30-week MA outside a knife. Silent every other day.</goal>

The daily job is named after this skill: `alert-stocks-uptrend` (renamed Dec 7, 2026 from voo-qqq-uptrend-buy-alert). It also runs the dip check after this one — see stocks-dip-alert. One job, one alert; the separate dip job was removed Dec 5, 2026.

## Broad-ETF knife check: VXUS, VTV, SCHD (Dec 7, 2026)

Consolidated here Dec 7, 2026: VXUS was in nobody's scope — not a weekly-report row, not in the daily alert — so its falling knife was never warned. The same daily run knife-checks VXUS, VTV, SCHD with the same gate (drawdown ≤ −10% from the 52-week high, or weekly close below a falling 30-week MA) via `check_uptrend.py --tickers VXUS VTV SCHD` with its own state file. Notify ONLY on a state change: newly entering KNIFE, exiting KNIFE, or crossing −10% / −15% drawdown, in plain words ("falling knife, don't buy" / "knife over") with close, drawdown %, close vs 30-week MA and MA slope. No reserve tranche is due on these three — the cash-deployment reserve is VOO/QQQ only — and the regular recurring buys are a separate plan this check does not stop. The weekly stocks report carries the summary block; this skill owns the daily warning.

Short published backtest (numbers, charts, data sources, where every threshold comes from): `workspace/goals/smart-money-lynch-watchlist/files/knife-buy-backtest.md`.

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

## The knife warning (don't buy the dip)

A knife week is a week when the knife gate is true — drawdown ≤ −10% from the trailing 52-week high, OR close below a falling 30-week MA. Buying the dip in a knife week is the losing side of the backtest: across 5 indices, a buy in a knife week wins the strict outcome (no new low in 4 weeks AND higher close after 4 weeks) only 31.8% of the time (n=1,989) — it fails about 2 times in 3. A reclaim that fires inside a knife is worse still: 26.7% (n=30) vs 50.4% ungated (round 7) — a reclaim ≥10% down is a fade, not a confirmation, so the reclaim signal does NOT fire inside a knife.

The alert fires once per knife episode, on the week the gate first turns true. Message: ticker, week, close, which branch fired (drawdown −X% from the 52-week high and/or close below a falling 30-week MA), the fail rate above. If the drawdown branch fired (dd ≤ −10%), the level-1 reserve tranche (10% of the dip reserve) is due per the cash-deployment plan below — that tranche only, nothing more until the next level. If only the MA branch fired, no tranche is due. The regular weekly DCA is a separate plan and this alert does not stop it. (The old PAUSE signal is folded into this one — Stage 4 is a subset of the knife gate.)

## Cash deployment plan (hybrid, user Dec 7, 2026, replacing the Dec 6 ladder)

Half the cash goes in on a schedule: equal buys over 12 months (his recurring buy; this alert does not execute it). Half is a dip reserve on progressive levels from each ticker's own 52-week high, as % of the reserve: −10%: 10%; −15%: 15%; −20%: 20%; −25%: 25%; −35%: 20%; −50%: 10%. Each level's tranche is due once across VOO+QQQ, on the first crossing, no re-arming within an episode; the −10% level is notified by the KNIFE alert itself, deeper levels by the dip check. If the knife-buy triple fires while reserve cash remains, the remainder is due at the triple; any reserve still unspent at month 24 goes in then. Dollar amounts live in the job body only, never in this skill (no private numbers in the public repo). The reserve buys the dip during the fall; it does not distinguish a V-crash from a grinding bear (in 2008 the levels all fired by October and the market fell another third into March 2009) — only the knife-buy triple discriminates, and it fires late. Backtest (monthly starts 1999–2021): half schedule + half reserve vs lump sum — median final value lower, median deepest underwater −10.9% vs −14.9%; the reserve is insurance, not return.

## The signals

1. **KNIFE.** The knife gate first turns true for a ticker (one alert per knife episode). Message: ticker, week, close, which branch fired (drawdown −X% from the 52-week high and/or below a falling 30-week MA), the fail rate (buys in knife weeks win the strict outcome only ~32% of the time). If the drawdown branch fired, the level-1 reserve tranche (10% of the dip reserve) is due per the cash-deployment plan — that tranche only. If only the MA branch fired, no tranche is due.
2. **KNIFE-BUY.** VIX fade AND close in the top third of the week's range AND DXY below its 10-week average, in a knife week (all legs at the signal week's Friday close, first-completion only). Message: ticker, week, close, VIX last week → this week, close location, DXY spread, the backtest (90.0%, 18/20, both halves 90%) AND the caveats (n=20 on 12 distinct weeks; legs selected on full history; next live fire is the first true out-of-sample test) — and that it is a high-conviction tranche signal, not a routine entry (tranches, not a lump sum). If cash remains undeployed under the plan, the remainder is due at this signal. A knife-buy week can coincide with a reclaim week; when both fire, report KNIFE-BUY (the stronger signal) and note the reclaim.
3. **BUY / RESUME.** First weekly close above the 30-week SMA after at least one prior weekly close below it — and NOT in a knife week (a reclaim inside a knife is a fade, 26.7%, and does not fire). Message: ticker, week, close, 30-week MA, and that tranches can resume (weekly tranches on up weeks, not a lump sum). Side note in the message: whether this week's volume was above or below the 12-week average (volume ratio) — context only, never a condition.

## Rules

1. **Daily check, weekly-close confirmation only.** Evaluate only the latest COMPLETED week (Friday close). A mid-week poke above the MA is not a signal — the Nov 9, 2026 SPY retest trap (one week above the MA after a breakdown in Stage 3) is a retest, not a Stage 2.
2. **Volume is a side note, not a condition.** The alert reports whether this week's volume was above or below the 12-week average; it never gates the signal. Never alert on volume alone.
3. **One alert per signal.** State tracks the last alerted signal week and last stage per ticker. If nothing changed since the last alert, stay silent.
4. **Never place orders.** Never give a lump-sum buy call.
5. **If the data fetch fails, log the failure and stay silent.** Never alert on stale data.
6. **No private data in this skill:** no holdings, no position sizes, no account ids.
7. **Knife-buy is evaluated exactly as backtested.** Same-week AND of the three legs, knife-gated at the signal week, first-completion only on the VIX fade. Never fire on a mid-week reading, never fire twice on one falling-VIX run, never alert on the VIX fade alone (48.0% on the strict outcome) or on location or the dollar alone.
8. **The knife gate excludes the reclaim, and KNIFE-BUY outranks KNIFE.** Verdict precedence: KNIFE-BUY > KNIFE > SIGNAL > QUIET. One KNIFE alert per knife episode (state tracks the episode's first week); a knife-buy week inside an open episode reports KNIFE-BUY, not KNIFE.
9. **Provisional week: never alert on it.** If the latest Friday's price is not published yet (Close NaN in Yahoo — the row exists but the price is missing), the weekly bar silently reuses the prior day's close. The script reports the would-be verdict as PROVISIONAL and never alerts on it or touches state; the alert fires when the week completes. Found Dec 5, 2026: the Dec 4 week printed Dec 3 closes while Dec 4 Close was NaN.

## Running the check

```bash
~/workspace/.stocks-venv/bin/python scripts/check_uptrend.py [--tickers VOO QQQ] [--state PATH]
```

Prints one line per ticker: `SIGNAL`, `KNIFE-BUY`, `KNIFE`, or `QUIET`, with close, 30-week MA, volume ratio, Weinstein stage, plain action, and the knife legs (VIX last week → this week, close location, DXY spread, drawdown, knife-gate state and which branch fired). When reporting a run to the user — on an alert, or when he asks to see the results — present ALL checked tickers (VOO, QQQ, VXUS, VTV, SCHD) as one table: Ticker | Close (date) | Drawdown % | 30-week MA | MA slope 10w | Knife now | Weinstein stage | Action. Knife now is the current gate (`knife=True/False`), separate from the alert verdict: an already-alerted knife episode can print `QUIET` while the knife is still on, and the table must still say knife = yes and action = do not buy. Action mapping: `knife-buy-tranche` = knife-buy signal, tranche only; `do-not-buy-knife` = falling knife, do not buy; `weinstein-buy-allowed` = Stage 2, Weinstein allows buying; `do-not-buy-wait-stage-2` = not Stage 2, do not buy, wait for Stage 2 / reclaim. Never report only the firing ticker and never paste raw script lines as the report. A `PROVISIONAL` tag means the latest Friday price is missing — no alert, no state change. Exit 0 when the check ran, exit 1 when the data fetch failed (state untouched). State defaults to `~/.cache/alert-stocks-uptrend/state.json` and holds, per ticker, the last alerted signal week, the last alerted knife-buy week, the first week of the current knife episode, and the last stage. The script is the only alerter. A schedule runs the script (or an agent runs it and reports); the script decides whether a signal fired. No agent judgment in between.

## Done when

- A run prints KNIFE only on the first week of a new knife episode (gate first true), KNIFE-BUY only on a new knife-buy week (all three legs, knife-gated, first-completion), SIGNAL only on a new weekly-close reclaim outside a knife week, QUIET otherwise.
- A reclaim inside a knife week never prints SIGNAL.
- A run on a provisional week (latest Friday price missing) prints PROVISIONAL, returns QUIET and leaves the state file untouched.
- A mid-week run never alerts on the unfinished week.
- The state file records the last alerted week per ticker and the current knife episode's first week, so a repeated run does not re-alert.
- A user-facing run report is one table for all checked tickers with current knife state, Weinstein stage, and plain buy / do-not-buy action for every row — including rows whose alert verdict is QUIET.
