---
name: alert-crypto-uptrend
description: Watch Bitcoin in two states — KNIFE (falling knife, don't buy: weekly close in the bottom third of the week's range while the knife gate holds) and INTEREST RETURNED (weekly close in the top third inside a value zone, forward test) — plus the live hourly signal (Coinbase premium > 0 on 3 consecutive hourly samples, or a Binance taker-buy volume spike), which is suppressed inside a knife. Alerts on Telegram and in chat, each carrying its backtest rates.
---

# Alert Crypto Uptrend

> Renamed from strong-hands-watch on Dec 4, 2026 — same signals, same thresholds (3h premium streak, 2× volume); only the name, home and state path changed. Two-state update Dec 5, 2026 (user decision, voice call): KNIFE + INTEREST RETURNED added; the hourly signal is now gated inside a knife. Three copies, byte-identical: `~/workspace/custom-skills/alert-crypto-uptrend/` (mirror), `~/workspace/repos/trading-harness2/harness2_bench/base/skills/alert-crypto-uptrend/` (canonical), `~/workspace/repos/skills/skills/alert-crypto-uptrend/` (dzianisv/skills copy). `scripts/watch.py` is identical in all three — change it in one place and copy it to the others.

Watch Bitcoin for the moment US capital and big buyers step in, and get told the hour it happens, not the day after — and, since Dec 5, 2026, get told plainly when it is a falling knife (don't buy) and when interest has returned (can buy). No charts, no patterns to guess: every alert states the action in plain words.

## When to use it

- "Is US money moving into BTC?"
- "Are strong hands buying this dip?"
- "Alert me when the Coinbase premium turns positive / when big buying volume appears."
- "Is this a falling knife / has interest returned?"

This skill is the runnable monitor. The theory behind it (why these signals, the LTH/STH cost-basis levels, the entry levels) lives in analyst-weinstein, `references/weinstein-framework.md` ("Strong hands", "On-chain cost-basis levels"). This skill prints signals; Weinstein still decides timing, and only weekly closes decide a trend change.

## STATE 1 — KNIFE (certified, rounds 11–12, Dec 5, 2026)

The knife gate, from daily bars (Binance): drawdown ≤ −10% from the trailing 364-day max of daily closes, OR the close below a falling 210-day MA (30-week MA analogue; slope = ma210 now vs 70 days ago < 0). W-FRI weeks are built from the daily bars. loc = (close − low) / (high − low) of the bar (day or week); zero range counts as 0.5.

- **Weekly (certified):** gate TRUE and the Friday close loc < 0.33. One alert per knife episode. **FAIL4 83.2% (79/95, 2014–2026)**: a new low within 4 weeks. The episode starts on the first loc33 week of a run of consecutive loc33 weeks (round 11 first-completion counting), stays active while the gate holds at weekly closes, ends when the gate clears OR a weekly close prints loc > 0.67. The hourly signal stays suppressed for the whole gate-run, while the KNIFE alert fires once per loc33 run.
- **Daily early warning:** gate TRUE and the day's close loc < 0.33. One warning per run of consecutive qualifying days. **FAIL4 91.9% (638/694) vs the knife base 88.2%** — the lift is small (+3.7pp); the warning says "wait for Friday", it never carries the weekly 83% rate. Median lead over the Friday close: 3 days. The daily warning does NOT fire while the weekly knife episode is already active (the confirmed alert covers it — the warning is an early warning, not a repeat); the daily run is still tracked, because it suppresses the hourly signal.
- **What the knife signal means:** it predicts only that a new low prints first. It does NOT predict that price will be lower in a month, and it is NOT a sell signal for existing holdings. It is about extra dip buys — the regular plan is a separate matter and this alert does not stop it.

**CORRECTION (round 12, Dec 5, 2026) — the LOW30 number was wrong:** round 11's report labelled LOW30 "close lower at +30d" (84.4% for loc33), but the code computed the composite (new low within 30d OR lower close). The pure close-lower rates are **38.5% weekly / 41.5% daily — a coin flip**. The close at +30d is HIGHER than the signal close ~60% of the time on both frames. Never quote LOW30 as "price lower in a month". The certified numbers that stand: FAIL4 83.2% (79/95), loc33+DVOL falling 92.6%, loc33+DVOL rising 84.8%, failed_bounce 83.5%. The alert copy carries the FAIL4 rate only.

**KNIFE alert copy (exact):** "Сейчас нож, не покупать. Неделя закрылась в нижней трети своего диапазона. По истории 2014–2026 покупка в такую неделю проигрывала в 83% случаев: новый минимум за 4 недели (79 из 95). Цена через месяц при этом чаще выше — сигнал значит «жди нового минимума», а не «будет падать дальше». Это про докупки на падении, обычный план не трогаем." Preceded by one factual line (week ending, close, drawdown, loc).

**Daily warning copy (exact):** "Нож формируется. Биткоин падает, день закрылся внизу своего диапазона. По истории после таких дней новый минимум в течение 4 недель — в 92% случаев, но в ноже это почти обычно (88%). Ждём пятницы: если неделя тоже закроется внизу — это нож, не покупать." (Daily FAIL4 91.9%, 638/694, base 88.2% — the small lift is visible in the copy.)

## STATE 2 — INTEREST RETURNED (forward test, rounds 9–10 — NOT a certified rule)

- **Condition:** weekly close loc > 0.67 (top third) AND the value zone holds (≥ 2 of 4 at the Friday close): MVRV < 1.0, Puell < 0.5, % supply in profit < 55%, price ≤ 1.10 × realized price. One alert per run of consecutive qualifying weeks.
- **Backtest (round 9): O1 76.5% (13/17)** — no new low below the signal week's low in 4 weeks AND higher close 4 weeks later. **But: n=17 < 20, holdout 1/1, the 17 signals cluster into 5 episodes, and the +72h rate is only 52.9%.** This is a forward test of the rule in live trading, not a proven signal. The alert copy says so.
- **The round-10 demand check is context, never a gate:** the daily mean Coinbase premium (US buyers paying above/below Binance, averaged over the day) is printed in the interest alert as context. Round 10 found the daily premium level is the one demand detector that beats its control (persistence 63.8%, stabilization 54.2%), but it does not predict price (price lower at +30d in 37% of cases). Interest returning ≠ price stops falling.
- **Value-zone data (round 9 sources, all keyless):** CoinMetrics community (`CapMVRVCur`, `CapMrktCurUSD`, `SplyCur`, `IssTotUSD`) — MVRV is `CapMVRVCur`; Puell = `IssTotUSD` / 365-day MA of `IssTotUSD`; realized price = (`CapMrktCurUSD` / `CapMVRVCur`) / `SplyCur`; % supply in profit = Bitview `supply_in_profit` / `SplyCur` (Bitview series are label-dated; true date = label − 2 days, calibrated in round 9). All components evaluated asof the Friday close (last value on/before Friday). The inputs lag ~1 day; if they are > 7 days old at check time, the interest alert says so. If any zone input is not fetchable, the zone is evaluated honestly on what is known (≥ 2 known-true components still holds; otherwise indeterminate) and the interest state does not fire — never substitute or invent a component, and never ship a different untested rule under the 76.5% number.

**INTEREST alert copy (exact, slots filled):** "Интерес вернулся, можно покупать. Неделя закрылась сильно (верхняя треть диапазона), и биткоин дешёвый по [N] проверкам из 4: [plain-word list of which checks fired]. По истории 2014–2026 в 13 из 17 таких случаев цена не падала ниже минимума этой недели в следующие 4 недели и заканчивала месяц выше (76,5%). Но это всего 17 случаев за 12 лет, 5 эпизодов, только 1 после 2023 года, а за 3 дня — только 52,9% — это проверка правила в деле, а не доказанный сигнал." Plus: "Спрос: американские покупатели сегодня платят [больше/меньше], чем на Binance (дневная премия [положительная/отрицательная], [значение]% за [дата])." Plain-word check names: MVRV — "цена ниже средней цены покупки всех держателей"; Puell — "доход майнеров меньше половины среднего за год"; supply in profit — "меньше 55% монет сейчас в прибыли"; near realized — "цена рядом со средней ценой покупки (не выше её больше чем на 10%)".

## The live hourly signal (settled Dec 4, 2026 — UNCHANGED, but gated)

Two hourly signals, both from public APIs, no keys. Either one fires an alert — **unless a knife is forming or confirmed (see Gating below).**

1. **Coinbase premium.** `premium = (Coinbase BTC-USD − Binance BTCUSDT) / Binance × 100%`. Coinbase is the US institutional venue; Binance is the global price. Positive = US buyers paying above the global price. A single tick means nothing — the premium jumps second to second (Dec 3, 2026: +0.036% then −0.2% within 20 seconds). **Signal: premium > 0 on 3 consecutive hourly samples.** Endpoints: Coinbase Exchange REST `GET https://api.exchange.coinbase.com/products/BTC-USD/ticker`; Binance vision host `GET https://data-api.binance.vision/api/v3/ticker/price?symbol=BTCUSDT` (`api.binance.com` 451s from some VMs — use the vision host).
2. **Big buying volume.** Binance spot 1h klines (vision host). Last completed hour's taker-buy volume (kline field 9) > 2× the mean hourly taker-buy volume of the previous 24 hours, AND that hour closed up (close > open). One alert per episode; the flag resets when the condition clears.

### Gating (Dec 5, 2026)

The hourly signal must NOT fire while a knife is forming (daily warning run active) or confirmed (weekly knife episode active). The script prints `suppressed: inside knife episode` (or `suppressed: inside daily warning run`) instead, sends nothing, and does NOT set the alerted flags — the streak keeps counting, so the signal can fire when the knife ends. When the knife ends (interest fires or the gate clears), hourly signals resume. **The live rule itself is unchanged** — `ALERT_STREAK` is still 3 and the volume baseline is still 24h (`[-26:-2]`). Do NOT apply the premium 24h streak or the 20h volume baseline (still pending user approval — see PENDING below).

### Streak → P(uptrend) table (round-1 backtest, Dec 4, 2026, ≥N counting)

Strict 72h continuation = no new low within 72h AND close at +72h above that hour's close; ≥N counting — every hour where the current premium streak is ≥ N hours is scored (not first completions).

| Streak | P(uptrend) | n |
|---|---|---|
| 1h | n/d | — |
| 2h | n/d | — |
| 3h | 49% | 147 |
| 4h | n/d | — |
| 6h | 52% | 93 |
| 12h | 53% | 53 |
| 24h | 66% | 29 |
| 36h | n/d | — |
| 48h | n/d | — |

1h/2h/4h/36h/48h are n/d: round-1's script was never saved, so its exact counting cannot be re-run. The four known rows are the documented round-1 anchors (main windows). Honest caveat: a from-scratch reimplementation that reproduces the verified round-2 first-completion table exactly (episode-start-minimum low reference, all six rows within ±2pp) does NOT reproduce these anchors — it gives a flat ≥N curve, ~46–48% pooled for 1–12h and falling after 24h (24h 45.0% pooled vs the 66% anchor). So the growth in this table (49% → 66%) is not independently confirmed. The 24h anchor rests on n=29 only — always print n alongside %.

### Alert format

Every alert — premium or volume — reads: the premium value, the streak in hours, the P(uptrend) at that streak (% with n), and the full table above. For a streak without its own row the nearest lower row is shown and labelled as such; for streaks 1–2h the probability is n/d. Volume alerts show the same table with the current premium streak's probability as context. The script prints the table on every run (run log), with the current streak's row marked.

Alerts go to BOTH channels: Telegram (the script's own notify) AND the Crypto chat (the hourly job posts the alert text there too). Clean runs stay silent in both channels.

## Backtest evidence (Dec 4–5, 2026, rounds 1–2 + 9–12)

Strict reversal = no new low within 72h AND close at +72h above the signal close. Episodes: Mar 2020, May–Jun 2021, Jun 2022, Nov 2022 (FTX), Aug 2024, plus 3 holdout windows. The 75% bar counts only with 20+ cases AND per episode separately, with holdout validation.

- **No hourly rule reaches 75%.** Best validated (round 2, first-completion): **Coinbase premium > 0 for 24 consecutive hours, 62% main (13/21) / 55% holdout (11/20) / 59% pooled (24/41).** The round-1 ≥N curve rises with streak length (3h 49% → 24h 66%), but round-1's exact counting is lost and a validated reimplementation does not reproduce it (see the table caveat above) — treat the rise as unconfirmed, not as proof.
- Premium 3h (the live rule): 46% main / 46% holdout — a coin flip, kept because it is fast, not because it is accurate.
- Volume 2×, 2 consecutive hours: 53% / 53% — the only volume variant consistent across main and holdout, but 53%, not 75%.
- Premium AND volume together is worse than premium alone (3h prem + volume 43%).
- **RSI adds nothing** in any combination. **MACD is a lagging confirm, not an entry trigger:** at MACD-cross signal time a median 75% of the low→+72h-close move was already gone (n=109); round 2 measured 10–57% of the bounce gone per episode.
- Full tables, methodology and the verification run: `~/workspace/goals/smart-money-lynch-watchlist/hidden_files/uptrend-backtest-2026-12-04.md` and `uptrend-backtest-crypto-2026-12-04.md`.
- **Round 3 is running** in the Crypto chat (longer streaks, 7/30-day horizons, on-chain metrics, history since 2017). Nothing from round 3 is in this skill yet.

**Rounds 9–12 (Dec 5, 2026) — the two states:**

- **Round 9:** weekly 30w MA reclaim on BTC is 50% (coin flip); loc67 inside a value zone O1 76.5% (13/17) but n=17, holdout 1/1, 5 episodes, +72h 52.9% — rejected as certified, shipped as the INTEREST forward test. Premium inside value zones is actively bad (O1 9.1%).
- **Round 10:** no metric reliably detects interest returning AND predicts price at 75%. One demand detector: premium daily level — persistence 63.8%, stabilization 54.2%, beating its control by +25pp/+21pp — detection without prediction (price lower at +30d in 37% of cases). Funding turn-up +30d 76.5% (n=17, control 73.3%, holdout 1/1) and CVD z>+2 persistence 77.8% (n=18, control 73.5%) both rejected.
- **Round 11:** the knife detector — four certified rules (≥75% failure, n≥20, both halves): loc33 83.2% FAIL4 (79/95) / 84.4% LOW30-composite; loc33+DVOL falling 92.6%; loc33+DVOL rising 84.8%; failed_bounce 83.5%. All contain loc33 — the weekly close location IS the knife detector. SOPR is anti-informative (SOPR<1 fails 50.0%, its opposite fails MORE, 63.8%).
- **Round 12:** the daily version fires a median 3 days earlier and misses 1/97 weekly episodes, but fires 7× as often (699 vs 97 episodes, 64% unconfirmed) — early warning, not a replacement. **And the LOW30 correction above** (pure close-lower 38.5% weekly / 41.5% daily). Daily loc33 FAIL4 91.9% (638/694) vs knife base 88.2%.
- Full reports: `~/workspace/goals/coinbase-premium-buy-volume-watch-btc/hidden_files/uptrend-backtest-crypto-r9-2026-12-05.md`, `-r10-`, `-r11-`, `-r12-`.

**Live state at shipping (Dec 5, 2026): knife episode ACTIVE** — week ending Dec 4 closed loc 0.18 (Binance; 0.191 Coinbase), dd −53.1%, close $45,500; daily warning run Dec 1–4, Dec 5 does not fire (revised bar loc 0.416, close $44,529); interest NOT firing (week loc 0.18, zone 3/4: MVRV ✓, Puell ✗, supply in profit ✓, near realized ✓). Daily mean premium Dec 3 −0.18%, Dec 4 −0.19% (negative).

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

## The levels (Dec 3, 2026)

- $52.8k realized price: the test in progress.
- $48.2k LTH cost (median $47,280): the deep level where strong hands historically enter in size.
- $59–65k: resistance (underwater STH supply, median entry $68,960), not an entry.
- Entry is price near LTH cost PLUS the checklist turning — never the level alone.
- The mean is the wrong summary of the cost distribution — read the clusters and the STH/LTH split, not the average (URPD median $61,630 vs mean $52,598, Dec 3, 2026).

## Running the monitor

```bash
python3 scripts/watch.py [--state PATH] [--test-notify]
```

Prints one status line per check (`KNIFE`, `DAILY`, `INTEREST` lines every run; the premium/volume lines) and `ALERT` lines when a signal fires. A `PROVISIONAL` line means the latest Friday close is not published yet — no alert, no state change. State defaults to `~/.cache/alert-crypto-uptrend/state.json` and holds the premium streak, the last premiums, the alert flags, plus `knife_episode_active`, `knife_episode_start`, `daily_warning_run` (start date of the current run of qualifying days), `interest_run_start` and `interest_last_week`. Missing new keys are computed from the data on the first run (the episode and the run are derived from the daily bars each run; the state only records what was already alerted). Exit 0 on a good run (including a suppressed signal or a provisional week), 1 if a required data fetch fails. A failed fetch never touches the state, so it cannot break or fake the streak or an episode. A failed volume fetch is non-fatal: it prints `VOLUME ERROR` and the premium result still stands. A failed value-zone fetch is non-fatal: it prints `ZONE UNAVAILABLE` and the interest state is skipped.

## Telegram alerts

The script sends nothing on its own. To get alerts on Telegram, put two fields in the state file:

```json
{
  "chat_id": "<your Telegram chat id with the bot>",
  "notify_cmd": ["python3", "/path/to/send_message.py"]
}
```

`notify_cmd` is any command that sends a message when called as `<cmd> <chat_id> <text>`. The token and the chat id never go in this skill or in the script — the notifier owns authentication, and the chat id lives only in the local state file. With no `chat_id` or no `notify_cmd`, an alert prints `TELEGRAM PENDING` and nothing is sent. `--test-notify` sends a test message through the configured notifier.

Every alert also goes to the Crypto chat — the hourly job posts the alert text there. Clean runs stay silent in both channels.

Baseline (Dec 4, 2026): premium −0.13%, no signal; LTH distributing (−119,888 BTC/week).

## Rules

1. Never alert on a single positive premium tick — only consecutive hourly samples count (3 live; 24 pending approval).
2. The script is the only alerter. A schedule runs the script; the script decides whether to send. No agent judgment in between.
3. Do not apply the PENDING tier split, the 24h streak, or the volume-baseline fix without the user's explicit approval.
4. No private data in this skill: no tokens, no chat ids, no holdings, no prices of the user's positions.
5. **The hourly signal never fires inside a knife.** While a daily warning run is active or a weekly knife episode is active, premium/volume signals print `suppressed: inside knife episode` and send nothing; the alerted flags stay unset so the signal can fire when the knife ends.
6. **One alert per episode / per run.** KNIFE fires once per loc33 run; the daily warning once per run of qualifying days; INTEREST once per run of consecutive qualifying weeks. A repeated run does not re-alert.
7. **Provisional week: never alert on it.** If the latest Friday's price is not published yet (no daily bar on that Friday), the weekly bar silently reuses an earlier close. The script prints PROVISIONAL, returns QUIET and leaves the state untouched; the alert fires when the week completes.
8. **Never quote the old LOW30 as "price lower in a month".** The knife copy carries the FAIL4 rate only (83.2%, 79/95). The pure close-lower rate is 38.5% weekly / 41.5% daily — a coin flip.
9. **The interest state is a forward test, not a certified signal.** Every interest alert carries the caveats (n=17, 5 episodes, holdout 1/1, +72h 52.9%). Never present it as a 75%+ confirmation.
10. **If the data fetch fails, log the failure and stay silent.** Never alert on stale data. A failed value-zone fetch skips the interest state only; it never blocks the knife or the hourly signal.

## Available connectors

- [Telegram](~/workspace/custom-connectors/custom.telegram/CONNECTOR.md) — local connector for the alert bot; the skill only needs a `notify_cmd` that calls it.

## Done when

- A run prints an alert only on a live-rule signal (3h premium streak or 2× volume + up close), with the streak counted from hourly closes, never from ticks.
- Every run prints the streak → P(uptrend) table with the current streak's row marked; every alert carries the premium value, the streak hours, the P(uptrend) at that streak (pooled % with n), and the full table.
- The PENDING section is untouched: `ALERT_STREAK` is still 3 and the volume slice is still `[-26:-2]` until the user approves the change.
- `scripts/watch.py` is byte-identical in all three homes.
- A run prints KNIFE only on the first week of a new loc33 run (gate true, weekly loc < 0.33), DAILY WARNING only on the first day of a new qualifying daily run (and never while a weekly knife episode is already active), INTEREST only on a new run of qualifying weeks (loc > 0.67 + zone ≥ 2/4), QUIET otherwise.
- A premium/volume signal inside a knife prints `suppressed: inside knife episode`, sends nothing, and leaves the alerted flags unset.
- A run on a provisional week (latest Friday price missing) prints PROVISIONAL, returns QUIET and leaves the state file untouched.
- A mid-week run never alerts on the unfinished week.
- The state file records the current knife episode, the daily warning run, and the interest run, so a repeated run does not re-alert.
