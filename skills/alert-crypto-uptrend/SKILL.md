---
name: alert-crypto-uptrend
description: Watch Bitcoin with one decision state and three information states — VALUE BAND (MVRV at the Friday close: VALUE < 1, NEUTRAL 1–2, HOT ≥ 2; the only state that carries buy/no-buy language, audit Dec 9, 2026), KNIFE (weekly close in the bottom third of the range in a ≥10% drawdown: a lower low is likely, but waiting showed no edge, so it never blocks buying), INTEREST RETURNED (weekly close in the top third inside the value zone: no better than buying every value-zone week, information only), and CAPITULATION (perp funding crosses from negative to positive after a long negative run — shorts crowded, washout advanced, informational only, never a buy signal) — plus the live hourly signal (Coinbase premium > 0 on 3 consecutive hourly samples, or a Binance taker-buy volume spike), which fires regardless of knife state (Dec 7, 2026: the knife governs buy language only, not information flow). Alerts on Telegram and in chat, each carrying its backtest rates.
---

# Alert Crypto Uptrend

> Renamed from strong-hands-watch on Dec 4, 2026 — same signals, same thresholds (3h premium streak, 2× volume); only the name, home and state path changed. Two-state update Dec 5, 2026: KNIFE + INTEREST RETURNED added. The hourly signal was gated inside a knife by agent implementation — the user did NOT approve that gating (corrected Dec 7, 2026); gate REMOVED Dec 7, 2026 on his order — see Gating. Third state Dec 6, 2026 (user decision, voice call, after rounds 15–16): CAPITULATION funding-cross marker added — informational only, the knife still governs buy language, the hourly signal is unchanged. Three copies: `~/workspace/custom-skills/alert-crypto-uptrend/` (mirror), `~/workspace/repos/trading-harness2/harness2_bench/base/skills/alert-crypto-uptrend/` (trading-harness2), and `~/workspace/repos/skills/skills/alert-crypto-uptrend/` (this repo, dzianisv/skills). As of the Dec 9, 2026 audit, this repo copy is the source for the change: `SKILL.md` and `scripts/watch.py` here are the version to copy from, and the custom-skills mirror and the trading-harness2 copy need syncing before the three match again. `scripts/funding_chart.py` and `scripts/volume_chart.py` were not changed by this audit.

Watch Bitcoin for the moment US capital and big buyers step in, and get told the hour it happens, not the day after — and, since Dec 5, 2026, get told plainly when it is a falling knife (don't buy) and when interest has returned (can buy) — plus, since Dec 6, 2026, when shorts have capitulated (funding cross: bottom near, watch for interest, still don't buy). Every alert states the action in plain words, no patterns to guess. Two charts are eyeball aids — funding attached to capitulation alerts (Dec 6, 2026) and hourly volume attached to buy-volume alerts (Dec 7, 2026) — so the move is visible next to the report.

## When to use it

- "Is US money moving into BTC?"
- "Are strong hands buying this dip?"
- "Alert me when the Coinbase premium turns positive / when big buying volume appears."
- "Is this a falling knife / has interest returned?"
- "Have shorts capitulated / is the washout advanced?"

This skill is the runnable monitor. BTC is judged only on crypto-native evidence: on-chain valuation (MVRV, realized price, Puell, supply in profit, LTH/STH cost basis), flows (Coinbase premium, taker-buy volume, ETF and exchange flows), funding/derivatives, the supply schedule and macro liquidity. Stock-book frameworks (stage analysis, 30-week moving averages, stock-picking categories) are not used for BTC anywhere in this skill or its script.

## Audit Dec 9, 2026 — what changed and why

The KNIFE / INTEREST rules came from another agent's backtest rounds and were re-tested against forward returns, not only against their own hit-rate definitions. Data: Bitstamp BTC/USD daily 2014-09..2026-12 and Binance BTCUSDT 2017-08..2026-12 (Sat–Fri weeks), CoinMetrics community MVRV/realized price/issuance, Bitview supply in profit. Audit scripts and outputs are in `audit/` in this repo: `audit.py`, `bands.py`, `gate_check.py`, `calib.py`, `extra.py`, `audit_lag0.txt` (zone lag 0), and `audit_lag1.txt` (zone lag 1).

- **KNIFE is real but not actionable as "don't buy".** New low within 28d 83.9% (94/112) Bitstamp / 87.4% (76/87) Binance, but weak closes outside any drawdown also print a new low 88.9% (n=18): it is mostly mechanical (the close already sits near the week's low). Buying at the knife close vs waiting (limit at the week's low, else buy at day 28): median entry advantage of waiting +1.9% / +2.4%, mean −0.3% / +0.7%; +180d median return buy-now +16.8% vs wait +11.0% (Bitstamp), +5.2% vs +6.0% (Binance). Waiting did not pay. Knife weeks do have weaker forward returns than other drawdown weeks (+180d median +16.8% vs +31.2% Bitstamp, +5.2% vs +18.7% Binance), but that is not capturable by a 4-week wait.
- **INTEREST adds no edge over buying every value-zone week.** Forward returns: INTEREST (n=23 Bitstamp) +180d median +50.6%, +365d +85.5%; every value-zone week (n=96) +48.2% / +88.1%. Binance INTEREST (n=11) +80.0% / +85.8% vs every zone week (n=46) +68.3% / +88.6%. Its O1 hit rate (60.9% / 72.7%) beats zone weeks (37%) mainly mechanically: any loc > 0.67 week scores O1 ≈ 51% with no value filter. Signals cluster: 23 signals from 10 zone episodes (3–4 bear markets); Binance 11 from 5. Per-episode weekly DCA got a cheaper average cost than the first INTEREST entry in 3 of 7 Bitstamp episodes that had a signal, and INTEREST never fired in Mar 2020.
- **Look-ahead check: clean.** Bitview's label-minus-2-days shift re-verified against Bitstamp closes (median abs error 0.25% at −2 days vs ≥ 1.3% at any other shift). Lagging all zone inputs one day changes 1 of 23 Bitstamp signals and 0 of 11 Binance. Thresholds are conventional on-chain levels, but every rate here is in-sample on 3–4 cycles; there is no true holdout.
- **The falling-210-day-MA leg of the knife gate never mattered:** 0 days in either history where it was the reason the gate was on. It was a 30-week-MA (stage-analysis) analogue and is removed; the gate is drawdown ≤ −10% only. Results are unchanged.
- **Replacement decision layer: VALUE BAND** (below). MVRV bands sort forward returns far better than either candle rule.

## VALUE BAND (decision state, added Dec 9, 2026 audit)

MVRV (CoinMetrics `CapMVRVCur`) at the latest Friday close. One alert per band change; the first run records the band silently. `DEEP` (MVRV < 0.8) is printed as a sub-label only.

| Band | Bitstamp 2014–2026, weekly entries | Binance 2017–2026 |
|---|---|---|
| VALUE (MVRV < 1.0) | 88 weeks; +180d median +53.8% (win 82%); +365d median +92.4% (win 99%, 86/87) | 45 weeks; +180d +68.3% (89%); +365d +88.6% (100%) |
| NEUTRAL (1.0–2.0) | 367 weeks; +180d +28.7% (63%); +365d +99.6% (75%) | 290 weeks; +180d +16.0% (57%); +365d +70.3% (71%) |
| HOT (≥ 2.0) | 183 weeks; +180d +10.8% (58%); +365d −3.6% (49%) | 151 weeks; +180d −1.7% (50%); +365d −18.0% (38%) |
| DEEP sub-label (< 0.8) | 14 weeks, 2015 and 2018–19 only | 3 weeks |

Honest limits: the VALUE band spans only 3 completed bear markets (2014–15, 2018–19, 2022–23) plus the current one, so "99%" is ~3 independent outcomes, not 87. Inside the band price can keep falling for months (2018–19, 2022). The suggested use is staged accumulation: equal weekly buys while VALUE holds, normal plan in NEUTRAL, no new buys in HOT — without waiting for a candle signal. Sizing beyond that (e.g. doubling in DEEP) is not supported by the sample.

**VALUE BAND alert copy:** header line (week, close, MVRV, old → new band), then the band text in `BAND_COPY` in `scripts/watch.py` — VALUE: below holders' average cost, 99% / +92% at 365d and 82% / +54% at 180d on Bitstamp, only 3 completed bear markets, price can keep falling for months, buy in equal weekly parts while the zone holds; NEUTRAL: no clear historical edge, normal plan; HOT: +365d median −3.6% Bitstamp / −18% Binance, not a sell signal, a reason not to add.

## STATE 1 — KNIFE (information only since the Dec 9, 2026 audit; rounds 11–12)

The knife gate, from daily bars (Binance): drawdown ≤ −10% from the trailing 364-day max of daily closes. (The former falling-210-day-MA leg was removed Dec 9, 2026: it never changed the gate on any day 2014–2026, and moving-average stage logic is not used for BTC.) W-FRI weeks are built from the daily bars. loc = (close − low) / (high − low) of the bar (day or week); zero range counts as 0.5.

- **Weekly (certified):** gate TRUE and the Friday close loc < 0.33. One alert per knife episode. **New low within 4 weeks: 87.4% (76/87) Binance 2017–2026, 83.9% (94/112) Bitstamp 2014–2026** (published script, btc-dip-backtests `knife.py`; first knife week of a run, gate on). Round 11's 83.2% (79/95) was an earlier definition/count and is superseded. The episode starts on the first loc33 week of a run of consecutive loc33 weeks (round 11 first-completion counting), stays active while the gate holds at weekly closes, ends when the gate clears OR a weekly close prints loc > 0.67. The KNIFE alert fires once per loc33 run; the hourly signal is NOT suppressed during the gate-run (Dec 7, 2026).
- **Daily early warning:** gate TRUE and the day's close loc < 0.33. One warning per run of consecutive qualifying days. **FAIL4 91.9% (638/694) vs the knife base 88.2%** — the lift is small (+3.7pp); the warning says "wait for Friday", it never carries the weekly 87% rate. Median lead over the Friday close: 3 days. The daily warning fires inside an active weekly knife episode too (Dec 7, 2026, user: close the gaps — same principle as the hourly unsuppression; information flow is not suppressed). Inside a knife the copy carries the knife context and the 91.9% vs 88.2% base; dedup is once per run of qualifying days.
- **What the knife signal means:** it predicts only that a new low prints first, and that is largely mechanical. It does NOT predict that price will be lower in a month, it is NOT a sell signal, and since the Dec 9, 2026 audit it is NOT a buy blocker: waiting for the new low gained a median ~2% on entry and no edge on average (see Audit). Useful only for placing the next tranche of a staged buy at the week's low.

**CORRECTION (round 12, Dec 5, 2026) — the LOW30 number was wrong:** round 11's report labelled LOW30 "close lower at +30d" (84.4% for loc33), but the code computed the composite (new low within 30d OR lower close). The pure close-lower rates are **38.5% weekly / 41.5% daily — a coin flip**. The close at +30d is HIGHER than the signal close ~60% of the time on both frames. Never quote LOW30 as "price lower in a month". The published numbers that stand: new low in 4 weeks 87.4% (76/87) Binance / 83.9% (94/112) Bitstamp (round 11's 83.2% superseded); loc33+DVOL falling 92.6%, loc33+DVOL rising 84.8%, failed_bounce 83.5% (round 11, not in published script). **Round 19 (Dec 7, 2026): once the predicted new low has already printed in week 1, ANOTHER low in days 8–28 is 53.3% (32/60) Binance / 51.9% (40/77) Bitstamp, 60.9%/58.3% in the deep cell (depth <−45% + early low) — not 87%. Depth, fall duration and value zone do not weaken the rule (80–88% in every such cell).** The alert copy carries both rates.

**KNIFE alert copy (exact):** "Слабая неделя: скорее всего будет ещё один минимум ниже. По истории новый минимум за 4 недели был в 87% случаев на Binance (76 из 87) и 84% на Bitstamp (94 из 112), но это почти механика: закрытие уже у самого минимума недели. Ожидание не давало выгоды: лимит на минимуме этой недели (или покупка через 4 недели, если минимум не обновился) давал вход медианно всего на 2% дешевле, в среднем — без выгоды, а результат через 90 и 180 дней был не лучше покупки сразу (Bitstamp 2014–2026, Binance 2017–2026). Сигнал не запрещает покупать. Если покупаешь частями, следующую часть можно поставить на минимум этой недели." Preceded by one factual line (week ending, close, drawdown, loc).

**Daily warning copy (exact):** outside a knife: "Нож формируется. Биткоин падает, день закрылся внизу своего диапазона. По истории после таких дней новый минимум в течение 4 недель — в 91,9% случаев (638 из 694), но в ноже это почти обычно (база 88,2%). Это информация о свече, не запрет на покупку; решение — по полосе стоимости (MVRV)." Inside a knife: "День закрылся внизу своего диапазона внутри активного ножа по закрытию пятницы. По истории после таких дней новый минимум в течение 4 недель — в 91,9% случаев (638 из 694), но в ноже это почти обычно (база 88,2%). Это информация, не новый сигнал."

**Early-low tracking (round 19, wired Dec 7, 2026):** after the knife week close the script tracks whether a new low below the knife week's low printed in the first 7 days (state key `knife_early_low`, derived from daily bars each run). The KNIFE log line and the hourly-alert knife context switch once it prints: another low in days 8–28 is 53.3% (32/60), or 60.9% (14/23) when depth < −45% — the 87.4% unconditional rate is never implied after the early low. Live case: week to Dec 4, 2026 low $42,000, early low Dec 5 $40,833, depth −53.1% → another low 60.9%.

**Intraweek state (Dec 7, 2026):** every run prints an `INTRAWEEK` line — current Sat–Fri week loc so far, today's daily loc, price vs the knife week's low — and hourly alerts carry it as context. Intraweek loc is UNTESTED as a signal and is labelled as such in both the log line and the alert copy; the Friday close still decides the state. This closes the black-box week between Friday closes without inventing a signal.

## STATE 2 — INTEREST RETURNED (information only since the Dec 9, 2026 audit; rounds 9–10)

- **Condition:** weekly close loc > 0.67 (top third) AND the value zone holds (≥ 2 of 4 at the Friday close): MVRV < 1.0, Puell < 0.5, % supply in profit < 55%, price ≤ 1.10 × realized price. One alert per run of consecutive qualifying weeks.
- **Backtest: original construction O1 76.5% (13/17)** — no new low below the signal week's low in 4 weeks AND higher close 4 weeks later. **Published script variants are lower: 72.7% (8/11) Binance, 60.9% (14/23) Bitstamp; missed growth median +10.4%.** n is tiny, holdout 1/1, signals cluster into few episodes, +72h rate only 52.9%. **Dec 9, 2026 audit: forward returns at +180d/+365d equal those of buying every value-zone week (see Audit), so it no longer says "can buy".** The alert copy carries the variants, not only the best number.
- **The round-10 demand check is context, never a gate:** the daily mean Coinbase premium (US buyers paying above/below Binance, averaged over the day) is printed in the interest alert as context. Round 10 found the daily premium level is the one demand detector that beats its control (persistence 63.8%, stabilization 54.2%), but it does not predict price (price lower at +30d in 37% of cases). Interest returning ≠ price stops falling.
- **Value-zone data (round 9 sources, all keyless):** CoinMetrics community (`CapMVRVCur`, `CapMrktCurUSD`, `SplyCur`, `IssTotUSD`) — MVRV is `CapMVRVCur`; Puell = `IssTotUSD` / 365-day MA of `IssTotUSD`; realized price = (`CapMrktCurUSD` / `CapMVRVCur`) / `SplyCur`; % supply in profit = Bitview `supply_in_profit` / `SplyCur` (Bitview series are label-dated; true date = label − 2 days, calibrated in round 9). All components evaluated asof the Friday close (last value on/before Friday). The inputs lag ~1 day; if they are > 7 days old at check time, the interest alert says so. If any zone input is not fetchable, the zone is evaluated honestly on what is known (≥ 2 known-true components still holds; otherwise indeterminate) and the interest state does not fire — never substitute or invent a component, and never ship a different untested rule under the 72.7%/60.9% numbers.

**INTEREST alert copy (exact, slots filled):** "Сильная неделя внутри зоны стоимости: неделя закрылась в верхней трети диапазона, и биткоин дешёвый по [N] проверкам из 4: [plain-word list of which checks fired]. Это не лучше простых покупок каждую неделю в зоне: через 180 и 365 дней результат почти тот же (Bitstamp 2014–2026: медиана +50,6% и +85,5% у сигнала против +48,2% и +88,1% у покупок каждую неделю в зоне). Случаев мало (23 на Bitstamp, 11 на Binance, из 3–4 медвежьих рынков). Информация, а не отдельный сигнал на покупку." Plus: "Спрос: американские покупатели сегодня платят [больше/меньше], чем на Binance (дневная премия [положительная/отрицательная], [значение]% за [дата])." Plain-word check names: MVRV — "цена ниже средней цены покупки всех держателей"; Puell — "доход майнеров меньше половины среднего за год"; supply in profit — "меньше 55% монет сейчас в прибыли"; near realized — "цена рядом со средней ценой покупки (не выше её больше чем на 10%)".

## STATE 3 — CAPITULATION (funding cross, rounds 15–16, Dec 6, 2026 — informational, NOT a buy signal)

User decision Dec 6, 2026 (voice call), after hearing rounds 15–16: add the bounce marker as one more state. It never says buy; buy language belongs to the VALUE BAND state only (Dec 9, 2026 audit).

- **Tested rule (round 15):** Binance BTCUSDT perp funding (8h periods, 2020–2026, n=7,578) crosses from negative to positive after ≥ 3 consecutive negative periods. **win30d 72.5% (79/109, published script `funding.py`, close-entry; round 15's 70.6% was a different entry convention and is superseded), median +30d +4.5%**, vs the 55.2% unconditional base rate. Deeply negative funding (< −0.01%/8h) is the same tail: win30d 68.2% (n=85), median +8.90%. The opposite direction is dead: funding above baseline (longs paying up, perp at a premium) has no buy edge at any streak length and longer is worse (48h streak win30d 37.5%) — crowded longs mark exhaustion, not returning interest.
- **The caveats are the state:** 80.7% of cross fires are inside knife episodes; **97.2% print a lower low first**; median adverse after entry −4.3% on daily closes (−6.6% on hourly lows). Outside knife episodes the edge mostly vanishes (n=21, win30d 61.9%, median +0.64% — thin, unproven). It is a +30d effect only (win72h 51.4% ≈ base). It does not clear the 75% bar and must never be presented as a buy trigger.
- **Round 16 (correlation):** funding/premium levels vs forward returns |r| ≤ 0.05 at 24h/72h/7d/30d on both venues (R² ≤ 0.25%); changes deader still. Tails only — bottom-decile funding precedes +30d medians +3.3…+4.3% (win 66%), top decile slightly negative medians. The inside-knife correlation was r = −0.217 pre-2023 but **r = −0.052 post-2023** (CI covers zero): basis-trade capital has compressed funding extremes and the capitulation variance is largely gone. State this weakening honestly — the marker is a forward observation in the current era, not the pre-2023 effect.
- **Live check = hourly proxy on Hyperliquid, backtested round 25 (thin).** Binance fapi is geo-blocked from this VM and the data.binance.vision dumps lag monthly, so the script reads Hyperliquid `fundingHistory` (hourly BTC funding + premium, keyless) and fires on: **funding < 0 for ≥ 24 consecutive hours, then ≥ 0** (the hourly analogue of 3×8h negative periods). Round 25 backtested the proxy on Hyperliquid history 2023-05..2026-12: ≥24h negative then ≥0 fired 19 times (7 clusters), win30d 73.7% (14/19), median +4.21%, new low first 100% — pooled it matches the Binance reference, but n is thin and ≥2025 it weakens to 66.7% (8/12). 12h is base rate (56.7%); 36h/48h n=7/3 untestable as improvements. Keep 24h. The 72.5% still belongs to the Binance 8h rule. One alert per cross (state key `capitulation_last_cross`), only when the cross is ≤ 48h old — a stale cross found on a first run is recorded as seen and never fires late. Funding history is cached next to the state file (`funding_cache.json`, written on every successful fetch). On fetch failure (IncompleteRead / 429, seen Dec 6–7, 2026) a cache younger than 6h is used and the run prints `FUNDING CACHE: ... Nh old`; a stale cache prints `FUNDING UNAVAILABLE` naming the cache age and the capitulation check is skipped explicitly — never silently on fresh data, never on stale data. Every run prints a `FUNDING` status line (current rate %/hr, premium, trailing negative run, last cross, cache age when cached).

**CAPITULATION alert copy (exact, slots filled):** "Капитуляция шортов — не сигнал покупать. Фандинг долго был отрицательным: шорты платили лонгам, толпа стояла в шортах. Теперь он перешёл в плюс. По истории Binance 2020–2026 после такого перехода (3 и больше отрицательных периодов по 8 часов) цена через месяц была выше в 72,5% случаев (79 из 109), медиана +4,5%. Но в 97% случаев сначала был новый минимум, типичная просадка по пути −4,3%. Это значит «шорты вымыты, дно может быть близко», а не «покупай сейчас»; решение о покупке — по полосе стоимости (MVRV). Живой чек — почасовой вариант на Hyperliquid (24+ часа в минусе): на его истории 19 случаев, цена выше через месяц в 73,7%, но выборка маленькая и с 2025 года эффект слабее." Preceded by one factual line (cross time UTC, negative hours, current funding %/hr, perp premium %).

## The live hourly signal (settled Dec 4, 2026 — UNCHANGED, ungated since Dec 7, 2026)

Two hourly signals, both from public APIs, no keys. Either one fires an alert **regardless of knife state** (see Gating below).

1. **Coinbase premium.** `premium = (Coinbase BTC-USD − Binance BTCUSDT) / Binance × 100%`. Coinbase is the US institutional venue; Binance is the global price. Positive = US buyers paying above the global price. A single tick means nothing — the premium jumps second to second (Dec 3, 2026: +0.036% then −0.2% within 20 seconds). **Signal: premium > 0 on 3 consecutive hourly samples.** Endpoints: Coinbase Exchange REST `GET https://api.exchange.coinbase.com/products/BTC-USD/ticker`; Binance vision host `GET https://data-api.binance.vision/api/v3/ticker/price?symbol=BTCUSDT` (`api.binance.com` 451s from some VMs — use the vision host).
2. **Big buying volume.** Binance spot 1h klines (vision host). Last completed hour's taker-buy volume (kline field 9) > 2× the mean hourly taker-buy volume of the previous 24 hours, AND that hour closed up (close > open). One alert per episode; the flag resets when the condition clears.

### Gating (REMOVED Dec 7, 2026, user decision)

There is no gating. The hourly signal fires while a knife is forming (daily warning run active) and while a weekly knife episode is confirmed. User rationale, Dec 7, 2026: the knife is only determined at the Friday close, so suppressing the hourly signal inside it hides everything that happens during the week — near-threshold example, corrected Dec 7, 2026 audit: Dec 6, 2026 12:00 UTC taker-buy volume was 3,094.7 BTC vs previous-24h mean 1,606.9 BTC = 1.93× (price $44,984 → $46,494), below the >2× rule, so it would not have fired even without suppression; suppression existed, was never user-approved, and was removed because hourly information must not be hidden intraweek. The knife state remains weekly-close based and governs **buy language only, not information flow**: an hourly alert inside a knife carries the context line «Нож по закрытию пятницы всё ещё активен, это информация, не подтверждение разворота» and never says buy. Volume alerts also carry their backtest rate (one spike hour → strict 72h reversal 42.7%). Dedup is per event: premium alerts once per streak (flag resets when premium ≤ 0), volume once per episode (flag resets when the condition clears), so a rerun in the same hour does not refire. **The live rule itself is unchanged** — `ALERT_STREAK` is still 3 and the volume baseline is still 24h (`[-26:-2]`). Do NOT apply the premium 24h streak or the 20h volume baseline (still pending user approval — see PENDING below).

### Streak → P(uptrend) table (validated ≥N recompute, Dec 5, 2026)

Strict 72h continuation = no new low within 72h AND close at +72h above that hour's close; ≥N counting — every hour where the current premium streak is ≥ N hours is scored (not first completions). Pooled main + holdout windows.

| Streak | P(uptrend) | n |
|---|---|---|
| 1h | 47.5% | 3720 |
| 2h | 48.0% | 3445 |
| 3h | 48.0% | 3247 |
| 4h | 48.1% | 3088 |
| 6h | 48.0% | 2839 |
| 12h | 47.6% | 2324 |
| 24h | 45.0% | 1714 |
| 36h | 44.6% | 1335 |
| 48h | 43.0% | 1083 |

Validated: the same low reference (episode-start minimum) reproduces the verified round-2 first-completion table within ±2pp on all six rows (pooled: 3h 45.9% vs 45.8%, 6h 47.7% vs 48.2%, 12h 52.2% vs 50.7%, 24h 57.9% vs 58.5%, 36h 46.2% vs 48.1%, 48h 43.8% vs 43.8%). **The curve is flat: streak length does not lift P(uptrend)** — ~48% at 1–12h, slightly falling after 24h. The old round-1 anchors that rose with streak length were unreproducible and are struck. Always print n alongside %.

### Alert format

Every alert — premium or volume — reads: the premium value, the streak in hours, the P(uptrend) at that streak (% with n), and the full table above. For a streak without its own row the nearest lower row is shown and labelled as such. Volume alerts show the same table with the current premium streak's probability as context. The script prints the table on every run (run log), with the current streak's row marked.

Alerts go to BOTH channels: Telegram (the script's own notify) AND the Crypto chat (the hourly job posts the alert text there too). Clean runs stay silent in both channels.

## Backtest evidence (Dec 4–6, 2026, rounds 1–2 + 9–12 + 15–16)

Strict reversal = no new low within 72h AND close at +72h above the signal close. Episodes: Mar 2020, May–Jun 2021, Jun 2022, Nov 2022 (FTX), Aug 2024, plus 3 holdout windows. The 75% bar counts only with 20+ cases AND per episode separately, with holdout validation.

- **No hourly rule reaches 75%.** Best validated (round 2, first-completion): **Coinbase premium > 0 for 24 consecutive hours, 62% main (13/21) / 55% holdout (11/20) / 59% pooled (24/41).** The validated ≥N curve is flat: streak length does not lift P(uptrend) (~48% at 1–12h, 45.0% at 24h, 43.0% at 48h). The round-1 anchors that rose with streak length were unreproducible and are struck.
- Premium 3h (the live rule): ~48% strict 72h reversal (streak table above); premium >0 for 24h unconditional is 46.0% (133/289), the ~59% figure is the dip-conditioned variant only. A coin flip, kept because it is fast, not because it is accurate. Alert copy must not say US capital is entering as fact.
- Volume 2× one hour: 42.7% (994/2328) strict 72h reversal; 2 consecutive hours 47.8% (221/462) — published script numbers; the older 53%/53% was a conditioned variant and is superseded as headline.
- Premium AND volume together is worse than premium alone (3h prem + volume 43%).
- **RSI filters worsen every tested combination** (funding cross + RSI<30: 62.5% (5/8) vs 72.5% unfiltered; premium + RSI>50: 45.9% vs 46.0%). **MACD is a lagging confirm:** at MACD cross in a dip a median 72% of the low→+72h move was already gone (n=661).
- Full tables, methodology and the verification run: `~/workspace/goals/smart-money-lynch-watchlist/hidden_files/uptrend-backtest-2026-12-04.md` and `uptrend-backtest-crypto-2026-12-04.md`.
- Rounds 17–19 (Dec 6–7, 2026): RSI/MACD filters (above); daily-candle turn rules all 33–45% confidence — daily candles cannot confirm a turn earlier than the weekly signal (round 18); knife conditions — after the early low prints, another low is 53–61%, not 87% (round 19). Published numbers live in btc-dip-backtests (README + scripts); where this skill and the repo disagree, the repo script number wins.

**Rounds 9–12 (Dec 5, 2026) — the two states:**

- **Round 9:** (a stage-analysis-style weekly 30w MA reclaim test was run and was a 50% coin flip — flagged Dec 9, 2026: such stock-chart rules are not used for BTC); loc67 inside a value zone O1 76.5% (13/17) but n=17, holdout 1/1, 5 episodes, +72h 52.9% — rejected as certified, shipped as the INTEREST forward test. Premium inside value zones is actively bad (O1 9.1%).
- **Round 10:** no metric reliably detects interest returning AND predicts price at 75%. One demand detector: premium daily level — persistence 63.8%, stabilization 54.2%, beating its control by +25pp/+21pp — detection without prediction (price lower at +30d in 37% of cases). Funding turn-up +30d 76.5% (n=17, control 73.3%, holdout 1/1) and CVD z>+2 persistence 77.8% (n=18, control 73.5%) both rejected.
- **Round 11:** the knife detector — four certified rules (≥75% failure, n≥20, both halves): loc33 83.2% FAIL4 (79/95) / 84.4% LOW30-composite; loc33+DVOL falling 92.6%; loc33+DVOL rising 84.8%; failed_bounce 83.5%. All contain loc33 — the weekly close location IS the knife detector. SOPR is anti-informative (SOPR<1 fails 50.0%, its opposite fails MORE, 63.8%).
- **Round 12:** the daily version fires a median 3 days earlier and misses 1/97 weekly episodes, but fires 7× as often (699 vs 97 episodes, 64% unconfirmed) — early warning, not a replacement. **And the LOW30 correction above** (pure close-lower 38.5% weekly / 41.5% daily). Daily loc33 FAIL4 91.9% (638/694) vs knife base 88.2%.
- Full reports: `~/workspace/goals/coinbase-premium-buy-volume-watch-btc/hidden_files/uptrend-backtest-crypto-r9-2026-12-05.md`, `-r10-`, `-r11-`, `-r12-`.

**Rounds 15–16 (Dec 6, 2026) — perp funding / premium:**

- **Round 15:** funding above baseline / perp premium > 0 ("everyone expects growth") has no buy edge at any streak length on Binance or Hyperliquid; longer streaks are worse (BN 48h win30d 37.5% vs 55.2% base). Only the capitulation tails beat base: cross neg→pos after ≥3 negative 8h periods win30d 72.5% (79/109, median +4.5%), funding < −0.01%/8h 68.2% (n=85, median +8.90%) — but 81–82% of fires inside knife episodes, 97.2% a new low first, median adverse excursion −6.8%. Extreme-high funding fade dead at +30d. Divergence vs Coinbase premium right-signed but halves flip — unproven, not shipped as a filter.
- **Round 16:** correlation ≈ 0 where it would need to work — levels |r| ≤ 0.05 vs forward returns (R² ≤ 0.25%), changes |r| ≤ 0.04, quintiles non-monotone, decile tails only. Funding/premium correlate with the Coinbase premium (HL premium r ≈ 0.33) flat across ±24h lags — same weather, neither leads. Inside-knife funding correlation −0.217 pre-2023, −0.052 post-2023: the effect has weakened as basis-trade capital compressed funding extremes.
- Shipped Dec 6, 2026 on the user's explicit approval as STATE 3 (informational capitulation marker, Hyperliquid hourly proxy for the live check (backtested round 25, n=19)) — see STATE 3 above. Full reports: `~/workspace/goals/coinbase-premium-buy-volume-watch-btc/hidden_files/uptrend-backtest-crypto-r15-2026-12-06.md`, `-r16-correlation-2026-12-06.md`.

**Live state at shipping (Dec 5, 2026): knife episode ACTIVE** — week ending Dec 4 closed loc 0.18 (Binance; 0.191 Coinbase), dd −53.1%, close $45,500; daily warning run Dec 1–4, Dec 5 does not fire (revised bar loc 0.416, close $44,529); interest NOT firing (week loc 0.18, zone 3/4: MVRV ✓, Puell ✗, supply in profit ✓, near realized ✓). Daily mean premium Dec 3 −0.18%, Dec 4 −0.19% (negative).

## Threshold choices — sensitivity tested round 25 (Dec 7, 2026)

All five formerly-untested choices were sensitivity-tested (script `threshold_sensitivity.py` in dzianisv/btc-dip-backtests, report r25). Verdict on every one: **keep current** — no alternative clearly beat it on holdout. Do not re-litigate without new data:

- **Hyperliquid hourly capitulation proxy ≥24h**: now backtested, win30d 73.7% (14/19, 7 clusters, HL 2023-05..2026-12), median +4.21%. 12h = base rate 56.7%; 36h/48h n=7/3 too thin. ≥2025 weakening 66.7% (8/12).
- **Premium 3h streak trigger**: first-completion strict72 40.1% (604/1507) vs base 39.7%; 12h 44.5% / 24h 46.0% lift strict72 slightly but conf28/win30 do not improve and missed growth rises +12.1% → +15.7%. Keep 3h as attention trigger.
- **Knife gate −10% OR falling 210d MA** (MA leg removed Dec 9, 2026): MA leg never binds in OR (0 days in either history below falling MA with drawdown > −10%); gate adds no precision (gate-free loc-only 87.5% Binance / 84.4% Bitstamp vs current 87.4% / 83.9%) — it trades recall for fewer alerts (missed-never 15/14 vs 0). −5% OR dominates on coverage at flat precision (87.8%, holdout 90.0%) but rate gap is inside noise; keep −10% unless user prefers recall. AND variants clearly bad (≤80%).
- **Value-zone thresholds**: sensitivity largely untestable at n=11 Binance / 23 Bitstamp (2–3 episodes, holdout n=1). MVRV<1.0 and price≤1.10× realized are near-duplicates (price/realized ≈ MVRV), so ≥2/4 is effectively MVRV<1.0; Puell/SIP thresholds inert on Binance. Loosening consistently hurts; MVRV<0.9 / ≥3/4 in-sample gains fail holdout criterion. Keep current; staleness limit 7d remains arbitrary.
- **Capitulation cross max age 48h**: no outcome decay by delay 0–72h (Binance win30 72.5% → 72.5% at 72h); 48h is the outage-coverage knee (48h outage missed 0% at max-age 48h, 50% at 24h). Keep 48h, one alert per cross.
- **Intraweek loc**: still untested as a signal, information only, labelled as such.
- **Volume baseline 24h / multiple 2×**: rates measured at this setting; 20h baseline pending approval below.

## PENDING — do not apply without the user's explicit approval

Round 2 proposed, user has not approved:

- **Tier split:** Tier 1 ATTENTION (watch wording, no buy language) = green hourly candle AND Binance taker-buy volume ≥ 2× mean of the prior **20** completed hours. Tier 2 ACCEPT ("start buying") = Coinbase premium > 0 for **24** consecutive hourly samples (`ALERT_STREAK` 3 → 24).
- **Volume baseline fix:** 20h mean, not 24h — kline slice `[-26:-2]` → `[-22:-2]`.
- **AND/OR fix:** the current script fires either signal independently; the settled Dec 4 rule is both conditions together. The tiered spec resolves this by making the tiers separate alerts instead of two independent buy signals — this changes the settled rule.
- The 24h switch waits for round 3. Do not change `ALERT_STREAK`, the volume baseline, or the alert text on your own.

## The confirmation checklist (weekly, not hourly)

The two signals say money is moving now. These say it is strong hands, not a bounce. Check them weekly; they are not hourly signals.

- LTH supply delta turning positive (Bitview `lth_supply_delta_1w`; LTH = coins unmoved 150+ days). Negative = long-term holders distributing.
- Exchange net outflows (coins leaving for cold wallets).
- 1,000+ BTC wallet balances growing (paid sources: Glassnode / CryptoQuant).
- CME COT asset-manager net long rising (weekly, Fri).

MACD, RSI and the volume profile cannot detect strong hands — they are price-derived: they show a turn, not who is buying.

## The levels (Dec 3, 2026 — STALE, recheck before quoting)

- $52.8k realized price: the test in progress.
- $48.2k LTH cost (median $47,280): the deep level where strong hands historically enter in size.
- $59–65k: resistance (underwater STH supply, median entry $68,960), not an entry.
- Entry is price near LTH cost PLUS the checklist turning — never the level alone.
- The mean is the wrong summary of the cost distribution — read the clusters and the STH/LTH split, not the average (URPD median $61,630 vs mean $52,598, Dec 3, 2026).

## Running the monitor

```bash
python3 scripts/watch.py [--state PATH] [--test-notify] [--test-funding-chart] [--test-volume-chart]
```

Prints one status line per check (`VALUE BAND`, `KNIFE` with early-low status, `INTRAWEEK`, `DAILY`, `INTEREST`, `FUNDING` lines every run; the premium/volume lines) and `ALERT` lines when a signal fires. A `PROVISIONAL` line means the latest Friday close is not published yet — no alert, no state change. State defaults to `~/.cache/alert-crypto-uptrend/state.json` and holds the premium streak, the last premiums, the alert flags, plus `knife_episode_active`, `knife_episode_start`, `daily_warning_run` (start date of the current run of qualifying days), `interest_run_start`, `interest_last_week`, `value_band` (last recorded MVRV band) and `capitulation_last_cross` (ISO time of the last funding cross already seen). Missing new keys are computed from the data on the first run (the episode and the run are derived from the daily bars each run; the state only records what was already alerted). Exit 0 on a good run (including a provisional week), 1 if a required data fetch fails. A failed fetch never touches the state, so it cannot break or fake the streak or an episode. A failed volume fetch is non-fatal: it prints `VOLUME ERROR` and the premium result still stands. A failed value-zone fetch is non-fatal: it prints `ZONE UNAVAILABLE` and the interest state is skipped. A failed funding fetch falls back to `funding_cache.json` beside the state file when younger than 6h (`FUNDING CACHE` line with age); stale cache prints `FUNDING UNAVAILABLE` with the age and the capitulation state is skipped.

## Funding chart (eyeball aid, Dec 6, 2026)

```bash
python3 scripts/funding_chart.py [--days 60] [--out PATH]
```

Draws hourly BTC funding as green (longs pay) / red (shorts pay) bars around a bold zero line, the standard baseline (+0.00125%/hr) dashed, and capitulation crossings marked with the exact live rule (≥ 24 consecutive negative hours, then ≥ 0). Default window 60 days, default output `~/workspace/your_files/btc-funding-chart.png`; prints a one-line summary (current funding, current streak, last crossing in the window). The user asked for it Dec 6, 2026 to see how funding moves negative/positive.

**Data source: Hyperliquid primary** (`fundingHistory`, keyless, hourly) — the same feed the STATE 3 alert runs on, so the chart and the alert always agree; a crossing on the chart is the crossing the alert fires on. The long-history alternative is Binance (data.binance.vision dumps, 8h periods since 2019 — the series the tested round-15 rule ran on), but fapi is geo-blocked from this VM and the dumps lag monthly, so Binance is for multi-year backtest views, not the live chart. The API caps each response at 500 rows; the script pages forward.

The chart changes nothing about decisions: the alert states remain the decision layer — the knife governs, capitulation is context not a buy signal (published: win30d 72.5% but 97.2% print a new low first), and the hourly Hyperliquid cross is the thin-sample proxy for the Binance 8h rule (round 25: n=19, win30d 73.7%). Never read a buy off the chart.

**Chart attached to funding reports (Dec 6, 2026, user request).** The capitulation alert is the only report that mentions funding, so it is the only one that carries the chart. When it fires, `watch.py` sends the full text alert first, unchanged, then generates the chart at a **30-day window** (the negative run and the cross stay clearly visible and the hourly bars stay readable on a phone; the on-request default stays 60d) to `~/workspace/your_files/btc-funding-chart-30d.png` and posts it to both channels: Telegram as a photo with a short caption via `photo_cmd` from the state file (the custom.telegram connector's `send_photo.py`; the full alert text already went out as its own message, so the caption never has to fit Telegram's 1024-char caption limit), and the Crypto chat via a `CHART-ATTACH:` line in the script output that the hourly job includes in its report. **Failure isolation is absolute:** chart generation or photo send failing never blocks, delays or replaces the text alert — it only adds a `CHART FAILED` / `CHART PENDING` line to the run log (and the chat attachment still posts when the PNG was written but the photo send failed). No chart on silent/no-change runs. Knife, daily-warning, interest and premium-only alerts keep their current format, no chart. `python3 scripts/watch.py --test-funding-chart` exercises the exact delivery path with a test caption and touches no alert state (verified Dec 6, 2026: Telegram photo message_id 3694).

## Volume chart (eyeball aid, Dec 7, 2026)

```bash
python3 scripts/volume_chart.py [--hours 72] [--out PATH] [--alert-open-ms MS]
```

Draws Binance BTCUSDT hourly taker-buy volume (kline field 9 — the exact series the volume rule reads) for the last 72 completed hours: bars, the alert hour highlighted red, the 2× previous-24h-mean threshold for that hour dashed, the 24h mean dotted, hourly close price overlaid, Russian labels, alert-hour value and multiple annotated. Default output `~/workspace/your_files/btc-volume-chart.png`; prints a one-line summary (alert hour UTC, taker-buy BTC, multiple, threshold, price open → close). `--alert-open-ms` pins the highlighted hour to the hour `watch.py` fired on, so generation across an hour boundary cannot shift it.

**Chart attached to volume alerts (Dec 7, 2026, user request).** When the buy-volume condition fires (and only then — not on premium-only, knife, daily-warning, interest, capitulation or silent runs), `watch.py` sends the full text alert first, unchanged, then generates the 72h volume chart and posts it to both channels exactly like the funding chart: Telegram photo with a short caption via `photo_cmd`, Crypto chat via a `CHART-ATTACH:` line in the script output that the hourly job includes in its report. **Failure isolation is absolute:** chart generation or photo send failing never blocks, delays or replaces the text alert — it only adds a `CHART FAILED` / `CHART PENDING` line to the run log (and the chat attachment still posts when the PNG was written but the photo send failed). Dedup is unchanged: one alert — and one chart — per volume episode. `python3 scripts/watch.py --test-volume-chart` exercises the exact delivery path with a test caption and touches no alert state.

## Telegram alerts

The script sends nothing on its own. To get alerts on Telegram, put two fields in the state file:

```json
{
  "chat_id": "<your Telegram chat id with the bot>",
  "notify_cmd": ["python3", "/path/to/send_message.py"],
  "photo_cmd": ["python3", "/path/to/send_photo.py"]
}
```

`notify_cmd` is any command that sends a message when called as `<cmd> <chat_id> <text>`; `photo_cmd` is any command that sends a photo when called as `<cmd> <chat_id> <photo_path> <caption>` (funding chart on capitulation alerts, volume chart on buy-volume alerts — see the chart sections above). The token and the chat id never go in this skill or in the script — the notifier owns authentication, and the chat id lives only in the local state file. With no `chat_id` or no `notify_cmd`, an alert prints `TELEGRAM PENDING` and nothing is sent; with no `photo_cmd`, the chart prints `CHART PENDING` and the text alert still posts. `--test-notify` sends a test message through the configured notifier; `--test-funding-chart` / `--test-volume-chart` send the respective chart through `photo_cmd` with a test caption.

Every alert also goes to the Crypto chat — the hourly job posts the alert text there. Clean runs stay silent in both channels.

Baseline (Dec 4, 2026): premium −0.13%, no signal; LTH distributing (−119,888 BTC/week).

## Rules

1. Never alert on a single positive premium tick — only consecutive hourly samples count (3 live; 24 pending approval).
2. The script is the only alerter. A schedule runs the script; the script decides whether to send. No agent judgment in between.
3. Do not apply the PENDING tier split, the 24h streak, or the volume-baseline fix without the user's explicit approval.
4. No private data in this skill: no tokens, no chat ids, no holdings, no prices of the user's positions.
5. **The hourly signal fires inside a knife too (Dec 7, 2026).** Premium/volume alerts are never suppressed by knife state; inside a knife they carry the context line «Нож по закрытию пятницы всё ещё активен, это информация, не подтверждение разворота» and never say buy. The knife governs buy language only.
6. **One alert per episode / per run.** KNIFE fires once per loc33 run; the daily warning once per run of qualifying days; INTEREST once per run of consecutive qualifying weeks. A repeated run does not re-alert.
7. **Provisional week: never alert on it.** If the latest Friday's price is not published yet (no daily bar on that Friday), the weekly bar silently reuses an earlier close. The script prints PROVISIONAL, returns QUIET and leaves the state untouched; the alert fires when the week completes.
8. **The knife never blocks buying and the copy never says "не покупать" (Dec 9, 2026 audit).** Never quote the old LOW30 as "price lower in a month". The knife copy carries the published new-low rates (87.4% Binance / 83.9% Bitstamp) and the no-edge-from-waiting result; the KNIFE log line and hourly knife context carry the round-19 another-low rate (53–61% after the early low printed). The pure close-lower rate is 38.5% weekly / 41.5% daily — a coin flip.
9. **The interest state is information, not a buy signal.** It matched, not beat, buying every value-zone week (Dec 9, 2026 audit). Never present it as a confirmation.
10. **If the data fetch fails, log the failure and stay silent.** Never alert on stale data. A failed value-zone fetch skips the interest state only; it never blocks the knife or the hourly signal.
11. **Capitulation is informational, never a buy signal.** The funding cross (STATE 3) arms attention for interest-returned; buy language belongs to the VALUE BAND state (the hourly signal is not suppressed inside a knife since Dec 7, 2026). The 72.5% belongs to the tested Binance 8h rule — the live Hyperliquid hourly proxy (≥24h negative, then ≥ 0) backtested round 25 at win30d 73.7% on n=19/7 clusters and the effect has weakened since 2023 (inside-knife r −0.217 → −0.052). Every capitulation alert carries the new-low-first caveat (97.2%) and the weakening note. One alert per cross, never on a cross older than 48h.
12. **The funding chart rides with the capitulation alert, never instead of it.** Text first on both channels, then the 30-day chart image (Telegram photo with short caption, chat image attachment). Chart or photo failure only adds a `CHART FAILED` log line — it never blocks, delays or replaces the text alert. No chart on silent runs or on alerts that do not mention funding.
13. **The volume chart rides with the buy-volume alert, never instead of it (Dec 7, 2026).** Text first on both channels, then the 72h hourly-volume chart image (Telegram photo with short caption, chat image attachment via `CHART-ATTACH:`). Chart or photo failure only adds a `CHART FAILED` / `CHART PENDING` log line — it never blocks, delays or replaces the text alert. No volume chart on silent runs, premium-only alerts, or any alert where the volume condition did not fire; one chart per volume episode (same dedup as the alert).
14. **Buy/no-buy language lives only in the VALUE BAND state** (MVRV < 1 VALUE, 1–2 NEUTRAL, ≥ 2 HOT at the Friday close; one alert per band change; first run silent). Every band alert carries its limits (3 completed bear markets). No stock-book frameworks (stage analysis, moving-average stages, stock categories) are applied to BTC.

## Available connectors

- [Telegram](~/workspace/custom-connectors/custom.telegram/CONNECTOR.md) — local connector for the alert bot; the skill only needs a `notify_cmd` that calls it.

## Done when

- A run prints an alert only on a live-rule signal (3h premium streak or 2× volume + up close), with the streak counted from hourly closes, never from ticks.
- Every run prints the streak → P(uptrend) table with the current streak's row marked; every alert carries the premium value, the streak hours, the P(uptrend) at that streak (pooled % with n), and the full table.
- The PENDING section is untouched: `ALERT_STREAK` is still 3 and the volume slice is still `[-26:-2]` until the user approves the change.
- `SKILL.md` and `scripts/watch.py` in this repo are the source for the Dec 9, 2026 audit change. The custom-skills mirror and the trading-harness2 copy need syncing. `scripts/funding_chart.py` and `scripts/volume_chart.py` were not part of this change.
- Every run prints a `VALUE BAND` line (band, MVRV, asof date, previous band); `ALERT: VALUE BAND` fires only when the band changes from a recorded band, never on the first run.
- A run prints KNIFE only on the first week of a new loc33 run (gate true, weekly loc < 0.33), DAILY WARNING only on the first day of a new qualifying daily run (including inside an active weekly knife, with knife-context copy), INTEREST only on a new run of qualifying weeks (loc > 0.67 + zone ≥ 2/4), QUIET otherwise.
- Every run prints `INTRAWEEK` (current week loc, today loc, price vs knife week low, labelled untested) and the KNIFE line carries early-low status; after the early low prints, hourly knife context quotes another-low 53.3% / 60.9% deep, never 87%.
- Funding fetch failure with a <6h cache still evaluates capitulation (`FUNDING CACHE` + age printed); stale cache skips it with the age named.
- A premium/volume signal inside a knife fires with the knife context line and sets its alerted flag (dedup per event; Dec 7, 2026).
- A run on a provisional week (latest Friday price missing) prints PROVISIONAL, returns QUIET and leaves the state file untouched.
- A mid-week run never alerts on the unfinished week.
- The state file records the current knife episode, the daily warning run, and the interest run, so a repeated run does not re-alert.
- A run prints a `FUNDING` line every time (Hyperliquid hourly rate, premium, trailing negative run, last cross) and `ALERT: CAPITULATION` only on a new funding cross (≥24 consecutive negative hours, then ≥ 0) no older than 48h — once per cross, with the 72.5%/97.2% caveats and the thin-sample proxy label (n=19); a failed funding fetch prints `FUNDING UNAVAILABLE` and changes nothing.
- `scripts/funding_chart.py` draws the hourly funding chart (green/red bars, baseline dashed, crossings marked with the live rule) from the same Hyperliquid feed and prints the one-line summary; it is byte-identical in all three homes.
- A capitulation alert posts the full text first on both channels, then the 30-day funding chart image (Telegram photo via `photo_cmd` with a short caption; `CHART-ATTACH:` line for the chat report). Chart/photo failure adds only a `CHART FAILED` log line and never blocks or delays the text; silent runs and non-funding alerts carry no chart. `--test-funding-chart` proves the delivery path without touching alert state.
- `scripts/volume_chart.py` draws the last 72 completed hours of Binance taker-buy volume with the alert hour highlighted, the 2× previous-24h-mean threshold dashed and price overlaid, from the same klines the volume rule reads; it is byte-identical in all three homes.
- A buy-volume alert posts the full text first on both channels, then the 72h volume chart image (Telegram photo via `photo_cmd` with a short caption; `CHART-ATTACH:` line for the chat report). Chart/photo failure adds only a `CHART FAILED` / `CHART PENDING` log line and never blocks or delays the text; silent runs, premium-only and other non-volume alerts carry no volume chart; one chart per volume episode. `--test-volume-chart` proves the delivery path without touching alert state.
