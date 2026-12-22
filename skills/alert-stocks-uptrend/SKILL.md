---
name: alert-stocks-uptrend
description: Alert when VOO or QQQ enters a falling knife or when the knife ends and interest returns (knife-buy rule: VIX fade + close in the top third of the week's range + dollar below its 10-week average), or when the 30-week MA is reclaimed outside a knife — and notify each dip level as information only. Also knife-checks the broad ETFs VXUS, VTV, SCHD (state change only, no tranche). Use when asked to "warn me when VOO is a falling knife", "tell me when the dip is safe to buy", "alert me when VOO turns up", or "watch VOO/QQQ for the buy signal". Not a Lynch verdict (indexes are out of Lynch scope) and not a buy order — it flags the states only; any cash-deployment plan is a proposal until the user approves it.
---

# Alert Stocks Uptrend

<role>Uptrend watch for VOO (S&P 500) and QQQ (Nasdaq-100), plus a knife-only check on the broad ETFs VXUS, VTV, SCHD.</role>

<goal>Alert in chat when a ticker ENTERS a falling knife, at each further dip level (−15/−20/−25/−35/−50%, information only), when the knife ends and interest returns (knife-buy), or when it reclaims the 30-week MA outside a knife. Silent every other day. No tranche is due: the hybrid cash-deployment plan is an assistant proposal the user has not approved (correction Dec 7, 2026).</goal>

The daily job is named after this skill: `alert-stocks-uptrend` (renamed Dec 7, 2026 from voo-qqq-uptrend-buy-alert). It also runs the dip check after this one — see stocks-dip-alert. One job, one alert; the separate dip job was removed Dec 5, 2026.

## Broad-ETF knife check: VXUS, VTV, SCHD (Dec 7, 2026)

Consolidated here Dec 7, 2026: VXUS was in nobody's scope — not a weekly-report row, not in the daily alert — so its falling knife was never warned. The same daily run knife-checks VXUS, VTV, SCHD with the same gate (drawdown ≤ −10% from the 52-week high, or weekly close below a falling 30-week MA) via `check_uptrend.py --tickers VXUS VTV SCHD` with its own state file. Notify ONLY on a state change: newly entering KNIFE, exiting KNIFE, or crossing −10% / −15% drawdown, in plain words ("falling knife, don't buy" / "knife over") with close, drawdown %, close vs 30-week MA and MA slope. No reserve tranche is due on these three (nor on VOO/QQQ — the reserve plan is unapproved) — and the regular recurring buys are a separate plan this check does not stop. The weekly stocks report carries the summary block; this skill owns the daily warning.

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

The alert fires once per knife episode, on the week the gate first turns true. Message: ticker, week, close, which branch fired (drawdown −X% from the 52-week high and/or close below a falling 30-week MA), the fail rate above. No tranche is due — the cash-deployment plan below is an unapproved proposal. The regular weekly DCA is a separate plan and this alert does not stop it. (The old PAUSE signal is folded into this one — Stage 4 is a subset of the knife gate.)

## Cash deployment plan (hybrid PROPOSAL, assistant-designed Dec 7, 2026 — NOT user-approved)

Proposal only — the user did not approve the funds, levels, or start date (Dec 7, 2026 correction), so never call any amount 'due'. As proposed: half the cash on a schedule (equal buys over 12 months), half as a dip reserve on progressive levels from each ticker's own 52-week high, as % of the reserve: −10%: 10%; −15%: 15%; −20%: 20%; −25%: 25%; −35%: 20%; −50%: 10%, each level once across VOO+QQQ on first crossing, remainder at the knife-buy triple or month 24. Until he approves it, alerts report levels/signals as information and name the decision as pending. Dollar amounts live in the job body only, never in this skill (no private numbers in the public repo). The reserve buys the dip during the fall; it does not distinguish a V-crash from a grinding bear (in 2008 the levels all fired by October and the market fell another third into March 2009) — only the knife-buy triple discriminates, and it fires late. Backtest (monthly starts 1999–2021): half schedule + half reserve vs lump sum — median final value lower, median deepest underwater −10.9% vs −14.9%; the reserve is insurance, not return.

## The signals

1. **KNIFE.** The knife gate first turns true for a ticker (one alert per knife episode). Message: ticker, week, close, which branch fired (drawdown −X% from the 52-week high and/or below a falling 30-week MA), the fail rate (buys in knife weeks win the strict outcome only ~32% of the time). No tranche is due (unapproved proposal).
2. **KNIFE-BUY.** VIX fade AND close in the top third of the week's range AND DXY below its 10-week average, in a knife week (all legs at the signal week's Friday close, first-completion only). Message: ticker, week, close, VIX last week → this week, close location, DXY spread, the backtest (90.0%, 18/20, both halves 90%) AND the caveats (n=20 on 12 distinct weeks; legs selected on full history; next live fire is the first true out-of-sample test) — and that it is a high-conviction signal, not a routine entry; no tranche due (plan unapproved). No remainder is due — cash allocation is undecided until the user approves a plan. A knife-buy week can coincide with a reclaim week; when both fire, report KNIFE-BUY (the stronger signal) and note the reclaim.
3. **RECLAIM (SIGNAL).** First weekly close above the 30-week SMA after at least one prior weekly close below it — and NOT in a knife week (a reclaim inside a knife is a fade, 26.7%, and does not fire). Message: ticker, week, close, 30-week MA, analysis only, no tranche due. Side note in the message: whether this week's volume was above or below the 12-week average (volume ratio) — context only, never a condition.
4. **KNIFE-OVER.** The knife gate clears after having been true — the episode that started on the recorded `knife_start_week` is over. Fires once, when the episode closes. Message: ticker, week, close, the episode start week, and that the falling-knife episode is over. (The broad-ETF exit event; same rule for VOO/QQQ.)

## Rules

1. **Daily check, weekly-close confirmation only.** Evaluate only the latest COMPLETED week (Friday close). A mid-week poke above the MA is not a signal — the Nov 9, 2026 SPY retest trap (one week above the MA after a breakdown in Stage 3) is a retest, not a Stage 2.
2. **Volume is a side note, not a condition.** The alert reports whether this week's volume was above or below the 12-week average; it never gates the signal. Never alert on volume alone.
3. **One alert per signal.** State tracks the last alerted signal week and last stage per ticker. If nothing changed since the last alert, stay silent.
4. **Never place orders.** Never give a lump-sum buy call.
5. **If the data fetch fails, log the failure and stay silent.** Never alert on stale data.
6. **No private data in this skill:** no holdings, no position sizes, no account ids.
7. **Knife-buy is evaluated exactly as backtested.** Same-week AND of the three legs, knife-gated at the signal week, first-completion only on the VIX fade. Never fire on a mid-week reading, never fire twice on one falling-VIX run, never alert on the VIX fade alone (48.0% on the strict outcome) or on location or the dollar alone.
8. **The knife gate excludes the reclaim, and KNIFE-BUY outranks KNIFE.** Verdict precedence: KNIFE-BUY > KNIFE > SIGNAL > KNIFE-OVER > QUIET. One KNIFE alert per knife episode (state tracks the episode's first week); a knife-buy week inside an open episode reports KNIFE-BUY, not KNIFE.
9. **Provisional week: never alert on it.** If the latest Friday's price is not published yet (Close NaN in Yahoo — the row exists but the price is missing), the weekly bar silently reuses the prior day's close. The script reports the would-be verdict as PROVISIONAL and never alerts on it or touches state; the alert fires when the week completes. Found Dec 5, 2026: the Dec 4 week printed Dec 3 closes while Dec 4 Close was NaN.
10. **QUIET is not "wait" — the script action is the answer (Dec 8, 2026 incident).** Before telling the user to buy or wait on any checked ETF, run `check_uptrend.py` for that ticker and state its `action` verbatim with close, MA, drawdown, knife and stage. `action=stage-2` means only simplified Stage 2 (above the MA, no knife) — not a buy call; the full analyst-weinstein check decides — the latest completed Friday IS the confirmation; never invent an extra Friday wait, and never convert `QUIET` (no new alert) into "do not buy". `QUIET` only means no new notification fired. The reclaim/Friday rule gates tickers BELOW the MA (transition/Stage 4); it never delays a Stage 2 ticker already above it. Incident: Dec 7–8, 2026 the agent told the user all evening to wait on SCHD/VTV although the Dec 4 close already printed Stage 2, no knife, `stage-2` — that error must not repeat.

11. **The alert action is simplified Weinstein, not the full book (Dec 8, 2026).** Before advising a buy on a Stage 2 ETF, read and follow [analyst-weinstein](../analyst-weinstein/SKILL.md) and run its five-input check on the latest completed week. Do not duplicate its criteria here. Never present simplified `stage-2` as a clean full-Weinstein buy when that check conflicts. Since Dec 13, 2026 the script prints the full five-input Weinstein state alongside the simplified action (see "The five-input output" below) — the inputs are there so the conflict is visible in the same line; the script itself still never issues a buy call, and when RS and/or volume conflict with a `stage-2` label the analyst-weinstein downgrade rule ("Stage 2/3 borderline — topping watch") is the call, not the simplified label. (Dec 19, 2026 — retro: the Dec 19 buy screen labelled TSM Stage 4 and SCHD "closest to buyable" without running the five-input check; the redo with `stage_check.py` corrected TSM to stage 1/3 zone and SCHD to Stage 2/3 borderline. Enforcement: a buy-screen answer pastes the script output (`check_uptrend.py` / `stage_check.py`) for every ticker it labels, in the run record, before any stage label is stated — a label with no pasted script output is not delivered.)

## The five-input output (Dec 13, 2026)

`check_uptrend.py` prints the full five-input Weinstein state on every line, next to the simplified `action=` (which stays state-only: `knife-buy` / `knife` / `stage-2` / `transition` / `stage-4`, never a buy call). Definitions are the analyst-weinstein framework's operational definitions, identical to `stage_check.py`:

1. **Price vs 30-week MA + MA slope** — `close_adj` / `close_raw`, `ma30`, `vs_ma` (price vs MA, %), `slope10` (MA change over 10 weeks, %). Source: Yahoo Finance weekly bars, Friday closes, split/dividend-adjusted.
2. **Volume** — `vol_ratio` (this week vs the 12-week average, excluding this week) plus the 12-week signature: `vol_up12` / `vol_dn12` (average weekly volume, billions, of up weeks vs down weeks over the last 12 weeks; a week's direction is its close vs the prior week's close) and `distrib` (true when down-week average volume exceeds up-week average — distribution). Volume is context only, never a condition.
3. **Relative strength (Mansfield)** — `rs_bench=SPY`, `rs26w` (26-week change of the ticker/SPY weekly-close ratio), `rs_vs_avg52` (ratio vs its own 52-week average, the zero line). Positive = beating the market. For VOO the ratio is near-flat by construction (VOO tracks SPY); read QQQ/SCHD/VXUS/VTV against it. Source: Yahoo Finance daily closes, same window as the price series.
4. **Base** — `base_weeks` (consecutive weeks back from the latest close during which the weekly close stayed within ±5% of the 30-week MA — basing around the average; 0 = not basing) and `base_range` ((max−min) weekly close over those base weeks, %). A stage-2 label with no base underneath and no breakout volume is the retest trap, not a breakout (Nov 9, 2026 SPY).
5. **Breadth / market context** — `mkt_spy_stage` (SPY's own simplified stage, same price-vs-MA + slope rules), `mkt_spy_slope10`, and `breadth` (share of the tickers in this run above their 30-week MA, e.g. `1/3` — a narrow breadth proxy over the checked tickers only, not the whole market). A stage-4 market vetoes new longs regardless of the ticker's own inputs.

When reporting a run, the table carries the five inputs per row (or the key ones: vs MA, slope, volume signature, RS, base, market stage) — a stage label without its inputs is not a Weinstein call. `--asof YYYY-MM-DD` reruns the check as of that US Eastern date (historical reruns only; the latest completed week on/before that date is used).

## Telegram delivery (Dec 21, 2026 — crypto-alert-uptrend pattern)

The script owns Telegram delivery, exactly like `watch.py` in
crypto-alert-uptrend. The job posts the same text to the Stocks chat;
the script sends it to Telegram itself when the alert fires.

- Config lives in the state file only, never in this skill or the
  script: `chat_id` (the Telegram chat with the bot), `notify_cmd`
  (any command that sends a message when called as
  `<cmd> <chat_id> <text>`), `photo_cmd` (any command that sends a
  photo when called as `<cmd> <chat_id> <photo_path> <caption>`).
  Both state files carry them
  (`voo-qqq-uptrend-state.md`, `etf-knife-state.json`):
  `notify_cmd` = `["python3", "<workspace>/custom-connectors/custom.telegram/bin/send_message.py"]`,
  `photo_cmd` = the same path with `send_photo.py`. The token and the
  chat id never go in this skill, in the script, or in the job body —
  the notifier owns authentication, and the chat id lives only in the
  local state files.
- Every firing alert (KNIFE, KNIFE-BUY, SIGNAL, KNIFE-OVER) is sent
  to Telegram by the script with the plain-English text from the
  signal sections below, and the run line ends with
  `TELEGRAM SENT`. With no `chat_id` or `notify_cmd` configured, the
  line ends with `TELEGRAM PENDING` and nothing is sent.
- **Failure isolation is absolute:** a Telegram send failure never
  blocks the run, the state update, or the chat alert — the line ends
  with `TELEGRAM FAILED` and the job's batched Telegram message
  includes that alert as fallback. Silent runs stay silent in both
  channels.
- **Verify the path with `--test-notify`:** `check_uptrend.py
  --state <state> --test-notify` sends a test message through the
  configured notifier and exits without running the check or touching
  alert state.
- **Dip chart:** the chart is built by the job's dip step, not by
  this script, so it still goes out from the job — Telegram photo via
  `photo_cmd` from the state file (short caption; the full alert text
  already went out as its own message), chat as an attachment. A
  photo-send failure never blocks, delays or replaces the text alert.
- **Batching change (Dec 21, 2026):** the job's one batched Telegram
  message now covers only the checks the script does not send itself
  (dip, VOO→VTV switch, PHYS/gold, CapEx guides, broad-ETF drawdown
  crossings). Uptrend alerts arrive on Telegram straight from the
  script when they fire — so on a day when both an uptrend alert and
  another check fire, Telegram gets two messages instead of one
  batched message. Chat still gets one batch. This is the crypto
  pattern: per-alert delivery, not per-run batching.

## Running the check

```bash
~/workspace/.stocks-venv/bin/python scripts/check_uptrend.py [--tickers VOO QQQ] [--state PATH] [--asof YYYY-MM-DD] [--test-notify]
```

Prints one line per ticker: `SIGNAL`, `KNIFE-BUY`, `KNIFE`, `KNIFE-OVER`, or `QUIET`, with close, 30-week MA, volume ratio, Weinstein stage, plain action, the knife legs (VIX last week → this week, close location, DXY spread, drawdown, knife-gate state and which branch fired), and the full five-input Weinstein state (price vs MA + slope, 12-week up/down volume signature, Mansfield RS vs SPY, base weeks/range, SPY market stage + breadth — see "The five-input output" above). A firing line ends with `TELEGRAM SENT` / `TELEGRAM PENDING` / `TELEGRAM FAILED` — the script sends the alert to Telegram itself (see "Telegram delivery"). `--test-notify` sends a test message through the configured notifier and exits without running the check or touching alert state. When reporting a run to the user — on an alert, or when he asks to see the results — present ALL checked tickers (VOO, QQQ, VXUS, VTV, SCHD) as one table: Ticker | Close (date) | Drawdown % | 30-week MA | MA slope 10w | Price vs MA | Volume 12w (up/down, distrib) | RS 26w / vs 52w avg | Base weeks | Market (SPY stage) | Knife now | Weinstein stage | Action. Knife now is the current gate (`knife=True/False`), separate from the alert verdict: an already-alerted knife episode can print `QUIET` while the knife is still on, and the table must still say knife = yes. Action mapping: `action` is a state only, never a buy call: `knife-buy` / `knife` / `stage-2` / `transition` / `stage-4`. Never report only the firing ticker and never paste raw script lines as the report. A `PROVISIONAL` tag means the latest Friday price is missing — no alert, no state change. Exit 0 when the check ran, exit 1 when the data fetch failed (state untouched). State defaults to `~/.cache/alert-stocks-uptrend/state.json` and holds, per ticker, the last alerted signal week, the last alerted knife-buy week, the first week of the current knife episode, and the last stage, plus the Telegram config (`chat_id`, `notify_cmd`, `photo_cmd` — see "Telegram delivery"). The script is the only alerter. A schedule runs the script (or an agent runs it and reports); the script decides whether a signal fired. No agent judgment in between.

## Done when

- A run prints KNIFE only on the first week of a new knife episode (gate first true), KNIFE-BUY only on a new knife-buy week (all three legs, knife-gated, first-completion), SIGNAL only on a new weekly-close reclaim outside a knife week, KNIFE-OVER only on the week the gate clears after an episode, QUIET otherwise.
- A firing line ends with `TELEGRAM SENT` (alert delivered to Telegram by the script), `TELEGRAM PENDING` (no notifier configured — nothing sent), or `TELEGRAM FAILED` (send failed — the job's batched Telegram message covers it as fallback). A Telegram failure never blocks the run, the state update, or the chat alert.
- A reclaim inside a knife week never prints SIGNAL.
- A run on a provisional week (latest Friday price missing) prints PROVISIONAL, returns QUIET and leaves the state file untouched.
- A mid-week run never alerts on the unfinished week.
- The state file records the last alerted week per ticker and the current knife episode's first week, so a repeated run does not re-alert.
- A user-facing run report is one table for all checked tickers with current knife state, Weinstein stage, and state for every row — including rows whose alert verdict is QUIET.

## Books for the ETF buy/wait decision (Dec 8, 2026)

Three frameworks, three questions — never mix them into one verdict:
1. **Trend — Weinstein, *Secrets for Profiting in Bull and Bear Markets*** (already the rule): Stage 2 buy, transition/Stage 4 wait.
2. **Trend cross-check — Meb Faber, *The Ivy Portfolio***: month-end Adj Close vs 10-month SMA, completed months only (Yahoo). Above = in, below = out; a mid-month dip below the SMA is not a Faber signal. Compute it — never name the book without its signal and spread %.
3. **Relative momentum — Antonacci, *Dual Momentum Investing***: 12-month Adj Close return, VOO vs VXUS, winner must also beat BIL (absolute momentum). Compute both returns; the GEM pick can disagree with Weinstein — say so explicitly, it does not override the Weinstein rule unless the user changes the rule.
4. **Valuation — Shiller, *Irrational Exuberance***: CAPE = price / 10-year average real earnings. CAPE says expected 10-year return, never timing. Dec 2026 CAPE 38.3, 97.8th percentile since 1881 (Shiller dataset via shillerdata.com, provisional, retrieved Dec 4, 2026) — expensive, weak long-horizon return base rate. Re-pull and date it; never carry a stale CAPE forward.
5. **Allocation — Bernstein, *The Four Pillars of Investing*; Bogle, *The Little Book of Common Sense Investing***: fixed allocation + rebalancing beats timing for money that must be invested; timing rules only size tranches.

Lynch does not apply to ETFs (Dec 7, 2026). A buy/wait answer names each framework's call separately with its computed numbers: Weinstein stage, Faber in/out + spread, Antonacci 12-month returns + pick, CAPE + percentile dated, allocation (recurring continues regardless). Frameworks disagreeing is the answer, not a problem to hide.
