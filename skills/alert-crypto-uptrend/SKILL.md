---
name: alert-crypto-uptrend
description: Watch Bitcoin in three states — KNIFE (falling knife, don't buy: weekly close in the bottom third of the week's range while the knife gate holds), INTEREST RETURNED (weekly close in the top third inside a value zone, forward test), and CAPITULATION (perp funding crosses from negative to positive after a long negative run — shorts crowded, washout advanced, informational only, never a buy signal) — plus the live hourly signal (Coinbase premium > 0 on 3 consecutive hourly samples, or a Binance taker-buy volume spike), which fires regardless of knife state (Dec 7, 2026: the knife governs buy language only, not information flow). Alerts on Telegram and in chat, each carrying its backtest rates.
---

# Alert Crypto Uptrend

> Renamed from strong-hands-watch on Dec 4, 2026 — same signals, same thresholds (3h premium streak, 2× volume); only the name, home and state path changed. Two-state update Dec 5, 2026: KNIFE + INTEREST RETURNED added. The hourly signal was gated inside a knife by agent implementation — the user did NOT approve that gating (corrected Dec 7, 2026); gate REMOVED Dec 7, 2026 on his order — see Gating. Third state Dec 6, 2026 (user decision, voice call, after rounds 15–16): CAPITULATION funding-cross marker added — informational only, the knife still governs buy language, the hourly signal is unchanged. This repo copy (`skills/alert-crypto-uptrend/` in dzianisv/skills) is the canonical skill. `scripts/watch.py`, `scripts/funding_chart.py` and `scripts/volume_chart.py` live next to this file.

Watch Bitcoin for the moment US capital and big buyers step in, and get told the hour it happens, not the day after — and, since Dec 5, 2026, get told plainly when it is a falling knife (don't buy) and when interest has returned (can buy) — plus, since Dec 6, 2026, when shorts have capitulated (funding cross: bottom near, watch for interest, still don't buy). Every alert states the action in plain words, no patterns to guess. Two charts are eyeball aids — funding attached to capitulation alerts (Dec 6, 2026) and hourly volume attached to buy-volume alerts (Dec 7, 2026) — so the move is visible next to the report.

## Sources — every number below cites its backtest

Published backtest scripts live in the public `btc-dip-backtests` tree (`knife.py`, `interest.py`, `funding.py`, `knife_conditions.py`, `threshold_sensitivity.py`, `signal_latency.py`). Report rounds are cited as `[rN]`. Tags: `[rN]` = report round N, `[script]` = published script rerun, `[LIVE]` = live incident snapshot (not a backtest), `[UNVERIFIED]` = no backtest source — do not quote as tested. Audit Dec 14, 2026: every claim below was checked against those sources; wrong/unreferenced claims were fixed or flagged here.

## When to use it

- "Is US money moving into BTC?"
- "Are strong hands buying this dip?"
- "Alert me when the Coinbase premium turns positive / when big buying volume appears."
- "Is this a falling knife / has interest returned?"
- "Have shorts capitulated / is the washout advanced?"

This skill is the runnable monitor. The theory behind it (why these signals, the LTH/STH cost-basis levels, the entry levels) lives in analyst-weinstein, `references/weinstein-framework.md` ("Strong hands", "On-chain cost-basis levels"). This skill prints signals; Weinstein still decides timing, and only weekly closes decide a trend change.

## STATE 1 — KNIFE (certified, rounds 11–12, Dec 5, 2026)

The knife gate, from daily bars (Binance): drawdown ≤ −10% from the trailing 364-day max of daily closes, OR the close below a falling 210-day MA (30-week MA analogue; slope = ma210 now vs 70 days ago < 0). W-FRI weeks are built from the daily bars. loc = (close − low) / (high − low) of the bar (day or week); zero range counts as 0.5.

- **Weekly (certified):** gate TRUE and the Friday close loc < 0.33. One alert per knife episode. **New low within 4 weeks: 87.4% (76/87) Binance 2017–2026, 83.9% (94/112) Bitstamp 2014–2026** [r19 intro; published script `knife.py`, rerun Dec 14, 2026 reproduces both exactly; first knife week of a run, gate on]. Round 11's 83.2% (79/95) was an earlier definition/count and is superseded. The episode starts on the first loc33 week of a run of consecutive loc33 weeks (round 11 first-completion counting), stays active while the gate holds at weekly closes, ends when the gate clears OR a weekly close prints loc > 0.67. The KNIFE alert fires once per loc33 run; the hourly signal is NOT suppressed during the gate-run (Dec 7, 2026).
- **Daily early warning (revised Dec 14, 2026):** gate TRUE and the day's close loc < 0.33. One warning per run of consecutive qualifying days — a new run fires even inside an active weekly knife episode (Dec 7, 2026: information flow is not suppressed; the Dec 13 suppression + 28-day skip were reverted as not common sense). **Per the user's Dec 13, 2026 instruction the alert copy quotes NO daily-warning rate for the current episode** — the r12 FAIL4 rate is a per-run historical figure, not a backtest of this already-fallen-several-times episode; it lives only in the r12 report, never in an alert. Median lead over the Friday close: 3 days [r12 §4]. The warning says "wait for Friday", it never carries the weekly 87% rate. Once the early low has printed, that event is the first-in-cluster conditional 47.1% (8/17), 37.5% (3/8) when depth < −45% (Wilson 95% 26–69% / 14–69%), conditional on the early low having printed in days 1–7 and the fall surviving to day 8, and the inside-knife copy quotes that rate only.
- **What the knife signal means:** it predicts only that a new low prints first. It does NOT predict that price will be lower in a month, and it is NOT a sell signal for existing holdings. It is about extra dip buys — the regular plan is a separate matter and this alert does not stop it.

**CORRECTION (round 12, Dec 5, 2026) — the LOW30 number was wrong:** round 11's report labelled LOW30 "close lower at +30d" (84.4% for loc33), but the code computed the composite (new low within 30d OR lower close). The pure close-lower rates are **38.5% weekly (37/96) / 41.5% daily (288/694) — a coin flip** [r12 §7/§2]. The close at +30d is HIGHER than the signal close ~60% of the time on both frames. Never quote LOW30 as "price lower in a month". The published numbers that stand: new low in 4 weeks 87.4% (76/87) Binance / 83.9% (94/112) Bitstamp (round 11's 83.2% superseded); loc33+DVOL falling 92.6% (25/27), loc33+DVOL rising 84.8% (28/33), failed_bounce 83.5% (71/85) [r11 §2, not in published script]. **Round 19 (Dec 7, 2026), corrected Dec 13, 2026 (first-in-cluster audit): once the predicted new low has already printed in week 1, ANOTHER low in days 8–28 is first-in-cluster 47.1% (8/17) Binance, 37.5% (3/8) in the deep cell (depth <−45% + early low), Wilson 95% 26–69% / 14–69% — a coin flip, not 87%. Pooled counting double-counted overlapping cases from the same falls (one count per fall: cases <56 days apart chained; [r19 §1, pooled; `knife_conditions.py` §8 `first_in_cluster`, Dec 13, 2026; addendum the published r19 addendum]). The rate is conditional on the early low having printed in days 1–7 and the fall surviving to day 8. Depth/duration/zone cells [r19 §§2–4]: depth 80.0–87.5% (does not weaken the rule); duration week-1 91.3–94.7% (higher, not 80–88%); value zone ≥2/4 77.8% Binance / 80.0% Bitstamp and below-LTH 75.0% / 73.3% (weaker than 80%). The earlier blanket claim '80–88% in every cell' was wrong and is struck.** The alert copy carries the first-in-cluster rate.

**KNIFE alert copy (exact):** "Сейчас нож, не покупать одной суммой. Неделя закрылась в нижней трети своего диапазона. По истории после такой недели новый минимум в ближайшие 4 недели был в 87% случаев на Binance (76 из 87) и 84% на Bitstamp (94 из 112). Если минимум уже напечатался в первую неделю, ещё один ниже — примерно в 37–47% случаев, не 87%. Цена через месяц при этом чаще выше — сигнал значит «жди нового минимума», а не «будет падать дальше». Это про докупки на падении, обычный план не трогаем." Preceded by one factual line (week ending, close, drawdown, loc).

**Daily warning copy (exact):** outside a knife: "Нож формируется. Биткоин падает, день закрылся внизу своего диапазона. Это раннее предупреждение, а не подтверждение ножа. Ждём пятницы: если неделя тоже закроется внизу — это нож, не покупать одной суммой." Inside a knife, early low printed: "День закрылся внизу своего диапазона внутри активного ножа по закрытию пятницы. Нож уже подтверждён, это не новый сигнал. Ещё один минимум ниже уже напечатанного [early low $] — в 47,1% (8 из 17; 95% интервал Вилсона 26–69%) / 37,5% (3 из 8, глубина ниже −45%; 95% интервал Вилсона 14–69%) случаев, не 87%. Вероятность условная: ранний минимум уже напечатался в дни 1–7, падение дожило до дня 8. Одной суммой не покупать." Inside a knife, early low not printed: "День закрылся внизу своего диапазона внутри активного ножа по закрытию пятницы. Нож уже подтверждён, это не новый сигнал. Минимум недели ножа в первую неделю пока не обновлён. Одной суммой не покупать." No daily-warning rate is quoted in any branch (Dec 13, 2026 user instruction).

**Early-low tracking (round 19, wired Dec 7, 2026):** after the knife week close the script tracks whether a new low below the knife week's low printed in the first 7 days (state key `knife_early_low`, derived from daily bars each run). The KNIFE log line and the hourly-alert knife context switch once it prints: another low in days 8–28 is first-in-cluster 47.1% (8/17), or 37.5% (3/8) when depth < −45% (Wilson 95% 26–69% / 14–69%) — the 87.4% unconditional rate is never implied after the early low. Live case: week to Dec 4, 2026 low $42,000, early low Dec 5 $40,833, depth −53.1% → another low 37.5% (first-in-cluster, deep).

**Intraweek state (Dec 7, 2026):** every run prints an `INTRAWEEK` line — current Sat–Fri week loc so far, today's daily loc, price vs the knife week's low — and hourly alerts carry it as context. Intraweek loc is UNTESTED as a signal and is labelled as such in both the log line and the alert copy; the Friday close still decides the state. This closes the black-box week between Friday closes without inventing a signal.

## STATE 2 — INTEREST RETURNED (forward test, rounds 9–10 — NOT a certified rule)

- **Condition:** weekly close loc > 0.67 (top third) AND the value zone holds (≥ 2 of 4 at the Friday close): MVRV < 1.0, Puell < 0.5, % supply in profit < 55%, price ≤ 1.10 × realized price. One alert per run of consecutive qualifying weeks.
- **Backtest: original construction O1 76.5% (13/17)** [r9 §2] — no new low below the signal week's low in 4 weeks AND higher close 4 weeks later. **Published script variants, verified by rerunning `interest.py` on both sources: 72.7% (8/11) Binance and 60.9% (14/23) Bitstamp — the same O1 outcome (no new low below the signal week's low in 4 weeks AND higher close 4 weeks later) on different venue bars [r18 comparator; `interest.py` O1, rerun Dec 14, 2026]; missed growth median +10.4% and median +90d +44.9% (Binance) come from `signal_latency.py`/README, not from `interest.py` (which computes O1 only). Note: README also prints +10.3% for the plain weekly top-third signal — a different row, not the interest row.** n is tiny, holdout 1/1, signals cluster into few episodes, +72h rate only 52.9%. Forward test, not a proven signal. Restored in alert copy Dec 13, 2026, clearly labelled interest O1. It is a DIFFERENT statistic from the round-19 another-low rate (47.1% / 37.5% deep) — the same 14/23 digits occur by coincidence in the pooled another-low deep cell; the alert copy labels the 60.9% as interest O1 so the two are never confused.
- **The round-10 demand check is context, never a gate:** the daily mean Coinbase premium (US buyers paying above/below Binance, averaged over the day) is printed in the interest alert as context. Round 10 found the daily premium level is the one demand detector that beats its control (persistence 63.8% (37/58), stabilization 54.2% (32/59), control 38.7%/33.3%) [r10-premium-volume §2], but it does not predict price (price lower at +30d in 37.3% of cases). Interest returning ≠ price stops falling.
- **Value-zone data (round 9 sources, all keyless):** CoinMetrics community (`CapMVRVCur`, `CapMrktCurUSD`, `SplyCur`, `IssTotUSD`) — MVRV is `CapMVRVCur`; Puell = `IssTotUSD` / 365-day MA of `IssTotUSD`; realized price = (`CapMrktCurUSD` / `CapMVRVCur`) / `SplyCur`; % supply in profit = Bitview `supply_in_profit` / `SplyCur` (Bitview series are label-dated; true date = label − 2 days, calibrated in round 9). All components evaluated asof the Friday close (last value on/before Friday). The inputs lag ~1 day; if they are > 7 days old at check time, the interest alert says so. **[UNVERIFIED — skill-only rule]** No 7-day staleness rule exists in r9/r10 or `interest.py` (its `asof()` silently accepts values up to 10 days old); the limit is arbitrary, kept as a safety flag, not a backtested threshold. If any zone input is not fetchable, the zone is evaluated honestly on what is known (≥ 2 known-true components still holds; otherwise indeterminate) and the interest state does not fire — never substitute or invent a component, and never ship a different untested rule under the 72.7% number.

**INTEREST alert copy (exact, slots filled):** "Интерес вернулся, можно покупать. Неделя закрылась сильно (верхняя треть диапазона), и биткоин дешёвый по [N] проверкам из 4: [plain-word list of which checks fired]. По истории в таких случаях цена не падала ниже минимума этой недели в следующие 4 недели и заканчивала месяц выше: 72,7% на Binance (8 из 11); на Bitstamp тот же исход O1 — 60,9% (14 из 23); исходный подсчёт давал 76,5% (13 из 17). 60,9% здесь — это исход O1 интереса, а не вероятность ещё одного минимума после ножа (та — 47,1%, 37,5% в глубокой ячейке). Случаев мало, вход медианно на 10,4% выше минимума — это проверка правила в деле, а не доказанный сигнал." Plus: "Спрос: американские покупатели сегодня платят [больше/меньше], чем на Binance (дневная премия [положительная/отрицательная], [значение]% за [дата])." Plain-word check names: MVRV — "цена ниже средней цены покупки всех держателей"; Puell — "доход майнеров меньше половины среднего за год"; supply in profit — "меньше 55% монет сейчас в прибыли"; near realized — "цена рядом со средней ценой покупки (не выше её больше чем на 10%)".

## STATE 3 — CAPITULATION (funding cross, rounds 15–16, Dec 6, 2026 — informational, NOT a buy signal)

User decision Dec 6, 2026 (voice call), after hearing rounds 15–16: add the bounce marker as one more state. It arms attention for STATE 2; it never says buy, and the knife state still governs.

- **Tested rule (round 15):** Binance BTCUSDT perp funding (8h periods, 2020–2026, n=7,578) crosses from negative to positive after ≥ 3 consecutive negative periods. **win30d 72.5% (79/109, published script `funding.py`, close-entry; median +30d +4.5%), vs the 55.2% unconditional base rate [r15].** Entry-convention split, both sourced: r15's own report/CSV use signal-hour entry and give **70.6% (77/109), median +4.37%**; `funding.py` close-entry gives 72.5%/+4.5% (rerun Dec 14, 2026). Quote 72.5% only as the `funding.py` close-entry figure, never as 'the r15 number'. Deeply negative funding (< −0.01%/8h) is the same tail: win30d 68.2% (n=85), median +8.90% [r15 table]. Note: Dec 14, 2026 `funding.py` rerun gives median +8.40% on extended data — the r15 vintage figure is kept, labelled by vintage. The opposite direction is dead: funding above baseline (longs paying up, perp at a premium) has no buy edge at any streak length and longer is worse (48h streak win30d 37.5%) — crowded longs mark exhaustion, not returning interest.
- **The caveats are the state:** 80.7% of cross fires are inside knife episodes; **97.2% print a lower low first** [`funding.py` close-entry: 106/109 below entry-hour low; r15 signal-hour entry gives 96.3% — same split as above]; median adverse after entry −4.3% on daily closes (−6.6% on hourly lows) [`signal_latency.py`/README §funding; r15's own median max adverse is −6.8% under its entry convention — the skill previously printed −6.6% and −6.8% in different sections without saying they are different conventions; both are now labelled]. Outside knife episodes the edge mostly vanishes (n=21, win30d 61.9%, median +0.64% — thin, unproven). It is a +30d effect only (win72h 51.4% ≈ base). It does not clear the 75% bar and must never be presented as a buy trigger.
- **Round 16 (correlation):** funding/premium levels vs forward returns |r| ≤ 0.053 at 24h/72h/7d/30d on both venues (R² ≤ 0.28%) [r16 §1 — the skill previously said ≤0.05/≤0.25%, wrong: HL premium vs +7d is +0.053, R² 0.28%]; changes |r| ≤ 0.04 [r16 §1]. Tails only — bottom-decile funding precedes +30d medians +3.3…+4.3% (win 66%), top decile slightly negative medians. The inside-knife correlation was r = −0.257 pre-2023 (n=2,091) but **r = −0.052 post-2023** (CI [−0.19, +0.09], covers zero) [r16 §4 — the skill previously said −0.217 pre-2023, wrong: −0.217 is the pooled inside-knife r]: basis-trade capital has compressed funding extremes and the capitulation variance is largely gone. State this weakening honestly — the marker is a forward observation in the current era, not the pre-2023 effect.
- **Live check = hourly proxy on Hyperliquid, backtested round 25 (thin).** Binance fapi is geo-blocked from this VM and the data.binance.vision dumps lag monthly, so the script reads Hyperliquid `fundingHistory` (hourly BTC funding + premium, keyless) and fires on: **funding < 0 for ≥ 24 consecutive hours, then ≥ 0** (the hourly analogue of 3×8h negative periods). Round 25 backtested the proxy on Hyperliquid history 2023-05..2026-12: ≥24h negative then ≥0 fired 19 times (7 clusters), win30d 73.7% (14/19), median +4.21%, new low first 100% — pooled it matches the Binance reference, but n is thin and ≥2025 it weakens to 66.7% (8/12). 12h is base rate (56.7%); 36h/48h n=7/3 untestable as improvements. Keep 24h. The 72.5% still belongs to the Binance 8h rule. One alert per cross (state key `capitulation_last_cross`), only when the cross is ≤ 48h old — a stale cross found on a first run is recorded as seen and never fires late. Funding history is cached next to the state file (`funding_cache.json`, written on every successful fetch). On fetch failure (IncompleteRead / 429, seen Dec 6–7, 2026) a cache younger than 6h is used and the run prints `FUNDING CACHE: ... Nh old`; a stale cache prints `FUNDING UNAVAILABLE` naming the cache age and the capitulation check is skipped explicitly — never silently on fresh data, never on stale data. Every run prints a `FUNDING` status line (current rate %/hr, premium, trailing negative run, last cross, cache age when cached).

**CAPITULATION alert copy (exact, slots filled):** "Капитуляция шортов — не сигнал покупать. Фандинг долго был отрицательным: шорты платили лонгам, толпа стояла в шортах. Теперь он перешёл в плюс. По истории Binance 2020–2026 после такого перехода (3 и больше отрицательных периодов по 8 часов) цена через месяц была выше в 72,5% случаев (79 из 109), медиана +4,5%. Но в 97% случаев сначала был новый минимум, типичная просадка по пути −4,3%. Это значит «дно близко, следи за возвратом интереса», а не «покупай сейчас»: нож по-прежнему главный, покупка — когда сработает «интерес вернулся». Живой чек — почасовой вариант на Hyperliquid (24+ часа в минусе): на его истории 19 случаев, цена выше через месяц в 73,7%, но выборка маленькая и с 2025 года эффект слабее." Preceded by one factual line (cross time UTC, negative hours, current funding %/hr, perp premium %). [Source note: 72.5%/97.2% are `funding.py` close-entry; r15 signal-hour entry gives 70.6%/96.3% — see STATE 3.]

## The live hourly signal (settled Dec 4, 2026 — UNCHANGED, ungated since Dec 7, 2026)

Two hourly signals, both from public APIs, no keys. Either one fires an alert **regardless of knife state** (see Gating below).

1. **Coinbase premium.** `premium = (Coinbase BTC-USD − Binance BTCUSDT) / Binance × 100%`. Coinbase is the US institutional venue; Binance is the global price. Positive = US buyers paying above the global price. A single tick means nothing — the premium jumps second to second (Dec 3, 2026: +0.036% then −0.2% within 20 seconds). **[LIVE anecdote, not a backtest.]** **Signal: premium > 0 on 3 consecutive hourly samples.** Endpoints: Coinbase Exchange REST `GET https://api.exchange.coinbase.com/products/BTC-USD/ticker`; Binance vision host `GET https://data-api.binance.vision/api/v3/ticker/price?symbol=BTCUSDT` (`api.binance.com` 451s from some VMs — use the vision host).
2. **Big buying volume.** Binance spot 1h klines (vision host). Last completed hour's taker-buy volume (kline field 9) > 2× the mean hourly taker-buy volume of the previous 24 hours, AND that hour closed up (close > open). One alert per episode; the flag resets when the condition clears.

### Gating (REMOVED Dec 7, 2026, user decision)

There is no gating. The hourly signal fires while a knife is forming (daily warning run active) and while a weekly knife episode is confirmed. User rationale, Dec 7, 2026: the knife is only determined at the Friday close, so suppressing the hourly signal inside it hides everything that happens during the week — near-threshold example, corrected Dec 7, 2026 audit: Dec 6, 2026 12:00 UTC taker-buy volume was 3,094.7 BTC vs previous-24h mean 1,606.9 BTC = 1.93× (price $44,984 → $46,494), below the >2× rule, so it would not have fired even without suppression; **[LIVE — Dec 6 run observation, arithmetic checks out, no backtest report sources it.]** suppression existed, was never user-approved, and was removed because hourly information must not be hidden intraweek. The knife state remains weekly-close based and governs **buy language only, not information flow**: an hourly alert inside a knife carries the context line «Нож по закрытию пятницы всё ещё активен, это информация, не подтверждение разворота» and never says buy. Volume alerts also carry their backtest rate (one spike hour → strict 72h reversal 42.7%). Dedup is per event: premium alerts once per streak (flag resets when premium ≤ 0), volume once per episode (flag resets when the condition clears), so a rerun in the same hour does not refire. **The live rule itself is unchanged** — `ALERT_STREAK` is still 3 and the volume baseline is still 24h (`[-26:-2]`). Do NOT apply the premium 24h streak or the 20h volume baseline (still pending user approval — see PENDING below).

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

Validated [source: `prem_streaks_geN_out.json` (epstart_win pooled) — the ≥N table rows match that file exactly; the Dec 5, 2026 ≥N recompute has no standalone report file, the JSON is its source]: the same low reference (episode-start minimum) reproduces the verified round-2 first-completion table within ±2pp on all six rows (pooled: 3h 45.9% vs 45.8%, 6h 47.7% vs 48.2%, 12h 52.2% vs 50.7%, 24h 57.9% vs 58.5%, 36h 46.2% vs 48.1%, 48h 43.8% vs 43.8%). **The curve is flat: streak length does not lift P(uptrend)** — ~48% at 1–12h, slightly falling after 24h. The old round-1 anchors that rose with streak length were unreproducible and are struck. Always print n alongside %.

### Alert format

Every alert — premium or volume — reads: the premium value, the streak in hours, the P(uptrend) at that streak (% with n), and the full table above. For a streak without its own row the nearest lower row is shown and labelled as such. Volume alerts show the same table with the current premium streak's probability as context. The script prints the table on every run (run log), with the current streak's row marked.

Alerts go to BOTH channels: Telegram (the script's own notify) AND the Crypto chat (the hourly job posts the alert text there too). Clean runs stay silent in both channels.

## Backtest evidence (Dec 4–6, 2026, rounds 1–2 + 9–12 + 15–16)

Strict reversal = no new low within 72h AND close at +72h above the signal close. Episodes: Mar 2020, May–Jun 2021, Jun 2022, Nov 2022 (FTX), Aug 2024, plus 3 holdout windows. The 75% bar counts only with 20+ cases AND per episode separately, with holdout validation.

- **No hourly rule reaches 75%.** Best validated (round 2, first-completion): **Coinbase premium > 0 for 24 consecutive hours, 62% main (13/21) / 55% holdout (11/20) / 59% pooled (24/41).** The validated ≥N curve is flat: streak length does not lift P(uptrend) (~48% at 1–12h, 45.0% at 24h, 43.0% at 48h). The round-1 anchors that rose with streak length were unreproducible and are struck.
- Premium 3h (the live rule): ~48% strict 72h reversal (streak table above); premium >0 for 24h is 46.0% (133/289) **strict-72h first-completion** [r25], not an unconditional win rate (win30 for the same fires is 53.3%); the ~59% figure is the dip-conditioned variant only [r1/r2: 62% main / 55% holdout / 59% pooled (24/41)]. A coin flip, kept because it is fast, not because it is accurate. Alert copy must not say US capital is entering as fact.
- Volume 2× one hour: 42.7% (994/2328) strict 72h reversal; 2 consecutive hours 47.8% (221/462) [r26 published anchors — not in r1/r2, where vol 2h first-completion dip episodes give 53% (18/34); different counting, do not mix].
- Premium AND volume together is worse than premium alone (3h prem + volume 43% main-episode, 45.3% pooled (48/106) [r1/r2 Round 2 table]).
- **RSI filters worsen every tested combination** (funding cross + RSI<30: 50.0% (4/8) vs 72.5% unfiltered [r17 rule d — the skill previously said 62.5% (5/8), wrong: 62.5% (10/16) is cross3+RSI<35, rule e]; premium + RSI>50: **[UNVERIFIED — removed]** no such rule exists in r17/r1/r2, so the 45.9% figure is struck). **MACD is a lagging confirm:** at MACD cross in a dip a median 75% of the low→+72h move was already gone (n=109) [r1/r2 verification — the skill previously said 72% (n=661), wrong].
- Full tables and methodology: published btc-dip-backtests reports for rounds 1–2.
- Rounds 17–19 (Dec 6–7, 2026): RSI/MACD filters (above); daily-candle turn rules all 33–45% confidence — daily candles cannot confirm a turn earlier than the weekly signal (round 18); knife conditions — after the early low prints, another low is 37–47%, not 87% (round 19, corrected Dec 13, 2026 — first-in-cluster). Published numbers live in btc-dip-backtests (README + scripts); where this skill and the repo disagree, the repo script number wins.

**Rounds 9–12 (Dec 5, 2026) — the two states:**

- **Round 9:** weekly 30w MA reclaim on BTC is 50% (coin flip); loc67 inside a value zone O1 76.5% (13/17) but n=17, holdout 1/1, 5 episodes, +72h 52.9% — rejected as certified, shipped as the INTEREST forward test. Premium inside value zones is actively bad (O1 9.1%).
- **Round 10:** no metric reliably detects interest returning AND predicts price at 75%. One demand detector: premium daily level — persistence 63.8%, stabilization 54.2%, beating its control by +25pp/+21pp — detection without prediction (price lower at +30d in 37% of cases). Funding turn-up +30d 76.5% (n=17, control 73.3%, holdout 1/1) and CVD z>+2 persistence 77.8% (n=18, control 73.5%) both rejected.
- **Round 11:** the knife detector — four certified rules (≥75% failure, n≥20, both halves): loc33 83.2% FAIL4 (79/95) / 84.4% LOW30-composite; loc33+DVOL falling 92.6%; loc33+DVOL rising 84.8%; failed_bounce 83.5%. All contain loc33 — the weekly close location IS the knife detector. SOPR is anti-informative (SOPR<1 fails 50.0%, its opposite fails MORE, 63.8%).
- **Round 12:** the daily version fires a median 3 days earlier and misses 1/97 weekly episodes, but fires 7× as often (699 vs 97 episodes, 64% unconfirmed) — early warning, not a replacement. **And the LOW30 correction above** (pure close-lower 38.5% weekly / 41.5% daily). Daily loc33 FAIL4 91.9% (638/694) vs knife base 88.2% — historical record only, kept in the r12 report; never quoted in any alert (Dec 13, 2026 user instruction).
- Full reports: published btc-dip-backtests rounds 9–12.

**Rounds 15–16 (Dec 6, 2026) — perp funding / premium:**

- **Round 15:** funding above baseline / perp premium > 0 ("everyone expects growth") has no buy edge at any streak length on Binance or Hyperliquid; longer streaks are worse (BN 48h win30d 37.5% vs 55.2% base). Only the capitulation tails beat base: cross neg→pos after ≥3 negative 8h periods win30d 72.5% (79/109, median +4.5%), funding < −0.01%/8h 68.2% (n=85, median +8.90%) — but 81–82% of fires inside knife episodes, 97.2% a new low first, median adverse excursion −6.8%. Extreme-high funding fade dead at +30d. Divergence vs Coinbase premium right-signed but halves flip — unproven, not shipped as a filter.
- **Round 16:** correlation ≈ 0 where it would need to work — levels |r| ≤ 0.053 vs forward returns (R² ≤ 0.28%) [r16 §1], changes |r| ≤ 0.04, quintiles non-monotone, decile tails only. Funding/premium correlate with the Coinbase premium (HL premium r ≈ 0.33) flat across ±24h lags — same weather, neither leads. Inside-knife funding correlation −0.257 pre-2023, −0.052 post-2023 [r16 §4]: the effect has weakened as basis-trade capital compressed funding extremes.
- Shipped Dec 6, 2026 on the user's explicit approval as STATE 3 (informational capitulation marker, Hyperliquid hourly proxy for the live check (backtested round 25, n=19)) — see STATE 3 above. Full reports: published btc-dip-backtests rounds 15–16.

**Live state at shipping (Dec 5, 2026): knife episode ACTIVE** — week ending Dec 4 closed loc 0.18 (Binance daily bars; 0.191 Coinbase), dd −53.1% (Binance daily bars — r11/r14 yfinance bars give −52.4%/−52.5%, venue/vintage difference), close $45,500; daily warning run Dec 1–4, Dec 5 does not fire (revised bar loc 0.416, close $44,529); interest NOT firing (week loc 0.18, zone 3/4: MVRV ✓, Puell ✗, supply in profit ✓, near realized ✓). Daily mean premium Dec 3 −0.18%, Dec 4 −0.19% (negative). **[LIVE — values from the Dec 5 run log, not in any backtest report.]**

## Threshold choices — sensitivity tested round 25 (Dec 7, 2026)

All five formerly-untested choices were sensitivity-tested (script `threshold_sensitivity.py` in dzianisv/btc-dip-backtests, report r25). Verdict on every one: **keep current** — no alternative clearly beat it on holdout. Do not re-litigate without new data:

- **Hyperliquid hourly capitulation proxy ≥24h**: now backtested, win30d 73.7% (14/19, 7 clusters, HL 2023-05..2026-12), median +4.21%. 12h = base rate 56.7%; 36h/48h n=7/3 too thin. ≥2025 weakening 66.7% (8/12).
- **Premium 3h streak trigger**: first-completion strict72 40.1% (604/1507) vs base 39.7%; 12h 44.5% / 24h 46.0% lift strict72 slightly but conf28/win30 do not improve and missed growth rises +12.1% → +15.7%. Keep 3h as attention trigger.
- **Knife gate −10% OR falling 210d MA**: MA leg never binds in OR (0 days in either history below falling MA with drawdown > −10%); gate adds no precision (gate-free loc-only 87.5% Binance / 84.4% Bitstamp vs current 87.4% / 83.9%) — it trades recall for fewer alerts (missed-never 15/14 vs 0). −5% OR dominates on coverage at flat precision (87.8%, holdout 90.0%) but rate gap is inside noise; keep −10% unless user prefers recall. AND variants clearly bad (≤80%).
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

## The levels (Dec 3, 2026 — STALE, recheck before quoting; **[UNVERIFIED in r1–r28]** — no backtest report in this audit's set sources these levels; r10/r11 carry nearby but not equal LTH/STH realized figures)

- $52.8k realized price: the test in progress.
- $48.2k LTH cost (median $47,280): the deep level where strong hands historically enter in size.
- $59–65k: resistance (underwater STH supply, median entry $68,960), not an entry.
- Entry is price near LTH cost PLUS the checklist turning — never the level alone.
- The mean is the wrong summary of the cost distribution — read the clusters and the STH/LTH split, not the average (URPD median $61,630 vs mean $52,598, Dec 3, 2026).

## Running the monitor

```bash
python3 scripts/watch.py [--state PATH] [--test-notify] [--test-funding-chart] [--test-volume-chart]
```

Prints one status line per check (`KNIFE` with early-low status, `INTRAWEEK`, `DAILY`, `INTEREST`, `FUNDING` lines every run; the premium/volume lines) and `ALERT` lines when a signal fires. A `PROVISIONAL` line means the latest Friday close is not published yet — no alert, no state change. State defaults to `~/.cache/alert-crypto-uptrend/state.json` and holds the premium streak, the last premiums, the alert flags, plus `knife_episode_active`, `knife_episode_start`, `daily_warning_run` (start date of the current run of qualifying days), `interest_run_start`, `interest_last_week` and `capitulation_last_cross` (ISO time of the last funding cross already seen). Missing new keys are computed from the data on the first run (the episode and the run are derived from the daily bars each run; the state only records what was already alerted). Exit 0 on a good run (including a provisional week), 1 if a required data fetch fails. A failed fetch never touches the state, so it cannot break or fake the streak or an episode. A failed volume fetch is non-fatal: it prints `VOLUME ERROR` and the premium result still stands. A failed value-zone fetch is non-fatal: it prints `ZONE UNAVAILABLE` and the interest state is skipped. A failed funding fetch falls back to `funding_cache.json` beside the state file when younger than 6h (`FUNDING CACHE` line with age); stale cache prints `FUNDING UNAVAILABLE` with the age and the capitulation state is skipped.

## Funding chart (eyeball aid, Dec 6, 2026)

```bash
python3 scripts/funding_chart.py [--days 60] [--out PATH]
```

Draws hourly BTC funding as green (longs pay) / red (shorts pay) bars around a bold zero line, the standard baseline (+0.00125%/hr) dashed, and capitulation crossings marked with the exact live rule (≥ 24 consecutive negative hours, then ≥ 0). Default window 60 days, default output `~/.cache/alert-crypto-uptrend/btc-funding-chart.png`; prints a one-line summary (current funding, current streak, last crossing in the window). The user asked for it Dec 6, 2026 to see how funding moves negative/positive.

**Data source: Hyperliquid primary** (`fundingHistory`, keyless, hourly) — the same feed the STATE 3 alert runs on, so the chart and the alert always agree; a crossing on the chart is the crossing the alert fires on. The long-history alternative is Binance (data.binance.vision dumps, 8h periods since 2019 — the series the tested round-15 rule ran on), but fapi is geo-blocked from this VM and the dumps lag monthly, so Binance is for multi-year backtest views, not the live chart. The API caps each response at 500 rows; the script pages forward.

The chart changes nothing about decisions: the alert states remain the decision layer — the knife governs, capitulation is context not a buy signal (published: win30d 72.5% but 97.2% print a new low first), and the hourly Hyperliquid cross is the thin-sample proxy for the Binance 8h rule (round 25: n=19, win30d 73.7%). Never read a buy off the chart.

**Chart attached to funding reports (Dec 6, 2026, user request).** The capitulation alert is the only report that mentions funding, so it is the only one that carries the chart. When it fires, `watch.py` sends the full text alert first, unchanged, then generates the chart at a **30-day window** (the negative run and the cross stay clearly visible and the hourly bars stay readable on a phone; the on-request default stays 60d) to `~/.cache/alert-crypto-uptrend/btc-funding-chart-30d.png` and posts it to both channels: Telegram as a photo with a short caption via `photo_cmd` from the state file (the custom.telegram connector's `send_photo.py`; the full alert text already went out as its own message, so the caption never has to fit Telegram's 1024-char caption limit), and the Crypto chat via a `CHART-ATTACH:` line in the script output that the hourly job includes in its report. **Failure isolation is absolute:** chart generation or photo send failing never blocks, delays or replaces the text alert — it only adds a `CHART FAILED` / `CHART PENDING` line to the run log (and the chat attachment still posts when the PNG was written but the photo send failed). No chart on silent/no-change runs. Knife, daily-warning, interest and premium-only alerts keep their current format, no chart. `python3 scripts/watch.py --test-funding-chart` exercises the exact delivery path with a test caption and touches no alert state (verified Dec 6, 2026: Telegram photo message_id 3694). **[LIVE — delivery receipt, appears only in this skill.]**

## Volume chart (eyeball aid, Dec 7, 2026)

```bash
python3 scripts/volume_chart.py [--hours 72] [--out PATH] [--alert-open-ms MS]
```

Draws Binance BTCUSDT hourly taker-buy volume (kline field 9 — the exact series the volume rule reads) for the last 72 completed hours: bars, the alert hour highlighted red, the 2× previous-24h-mean threshold for that hour dashed, the 24h mean dotted, hourly close price overlaid, Russian labels, alert-hour value and multiple annotated. Default output `~/.cache/alert-crypto-uptrend/btc-volume-chart.png`; prints a one-line summary (alert hour UTC, taker-buy BTC, multiple, threshold, price open → close). `--alert-open-ms` pins the highlighted hour to the hour `watch.py` fired on, so generation across an hour boundary cannot shift it.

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

Baseline (Dec 4, 2026): premium −0.13%, no signal; LTH distributing (−119,888 BTC/week). **[LIVE — Dec 4 snapshot, no backtest source; checklist items (LTH delta, exchange outflows, 1,000+ BTC wallets, CME COT) are untested heuristics, not backtested signals.]**

## Rules

1. Never alert on a single positive premium tick — only consecutive hourly samples count (3 live; 24 pending approval).
2. The script is the only alerter. A schedule runs the script; the script decides whether to send. No agent judgment in between.
3. Do not apply the PENDING tier split, the 24h streak, or the volume-baseline fix without the user's explicit approval.
4. No private data in this skill: no tokens, no chat ids, no holdings, no prices of the user's positions.
5. **The hourly signal fires inside a knife too (Dec 7, 2026).** Premium/volume alerts are never suppressed by knife state; inside a knife they carry the context line «Нож по закрытию пятницы всё ещё активен, это информация, не подтверждение разворота» and never say buy. The knife governs buy language only.
6. **One alert per episode / per run.** KNIFE fires once per loc33 run; the daily warning once per run of qualifying days (a new run fires even inside an active weekly knife episode); INTEREST once per run of consecutive qualifying weeks. A repeated run does not re-alert.
7. **Provisional week: never alert on it.** If the latest Friday's price is not published yet (no daily bar on that Friday), the weekly bar silently reuses an earlier close. The script prints PROVISIONAL, returns QUIET and leaves the state untouched; the alert fires when the week completes.
8. **Never quote the old LOW30 as "price lower in a month".** The knife copy carries the published new-low rates (87.4% Binance / 83.9% Bitstamp) plus the round-19 another-low rate (37–47% after the early low printed, first-in-cluster). The pure close-lower rate is 38.5% weekly / 41.5% daily — a coin flip.
9. **The interest state is a forward test, not a certified signal.** Every interest alert carries the Binance variant (72.7% n=11, missed growth +10.4%) and the Bitstamp variant (60.9% n=23), both labelled interest O1; the 60.9% is NOT the another-low rate (47.1% / 37.5% deep). Never present it as a 75%+ confirmation.
10. **If the data fetch fails, log the failure and stay silent.** Never alert on stale data. A failed value-zone fetch skips the interest state only; it never blocks the knife or the hourly signal.
11. **Capitulation is informational, never a buy signal.** The funding cross (STATE 3) arms attention for interest-returned; the knife still governs buy language (the hourly signal is not suppressed inside it since Dec 7, 2026). The 72.5% belongs to the tested Binance 8h rule — the live Hyperliquid hourly proxy (≥24h negative, then ≥ 0) backtested round 25 at win30d 73.7% on n=19/7 clusters and the effect has weakened since 2023 (inside-knife r −0.257 pre-2023 → −0.052 post-2023 [r16 §4]). Every capitulation alert carries the new-low-first caveat (97.2%) and the weakening note. One alert per cross, never on a cross older than 48h.
12. **The funding chart rides with the capitulation alert, never instead of it.** Text first on both channels, then the 30-day chart image (Telegram photo with short caption, chat image attachment). Chart or photo failure only adds a `CHART FAILED` log line — it never blocks, delays or replaces the text alert. No chart on silent runs or on alerts that do not mention funding.
13. **The volume chart rides with the buy-volume alert, never instead of it (Dec 7, 2026).** Text first on both channels, then the 72h hourly-volume chart image (Telegram photo with short caption, chat image attachment via `CHART-ATTACH:`). Chart or photo failure only adds a `CHART FAILED` / `CHART PENDING` log line — it never blocks, delays or replaces the text alert. No volume chart on silent runs, premium-only alerts, or any alert where the volume condition did not fire; one chart per volume episode (same dedup as the alert).

## Available connectors

- Telegram delivery uses whatever `notify_cmd` / `photo_cmd` the local state file configures. Tokens and chat ids never live in this skill.

## Done when

- A run prints an alert only on a live-rule signal (3h premium streak or 2× volume + up close), with the streak counted from hourly closes, never from ticks.
- Every run prints the streak → P(uptrend) table with the current streak's row marked; every alert carries the premium value, the streak hours, the P(uptrend) at that streak (pooled % with n), and the full table.
- The PENDING section is untouched: `ALERT_STREAK` is still 3 and the volume slice is still `[-26:-2]` until the user approves the change.
- `scripts/watch.py`, `scripts/funding_chart.py` and `scripts/volume_chart.py` match this skill's documented flags.
- A run prints KNIFE only on the first week of a new loc33 run (gate true, weekly loc < 0.33), DAILY WARNING only on the first day of a new qualifying daily run (including inside an active weekly knife, with knife-context copy) — INTEREST only on a new run of qualifying weeks (loc > 0.67 + zone ≥ 2/4), QUIET otherwise. Any inside-knife daily copy quotes the first-in-cluster another-low rate (47.1% / 37.5% deep) only, and no daily-warning rate is quoted in any branch.
- Every run prints `INTRAWEEK` (current week loc, today loc, price vs knife week low, labelled untested) and the KNIFE line carries early-low status; after the early low prints, hourly knife context quotes another-low 47.1% / 37.5% deep, never 87%.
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
