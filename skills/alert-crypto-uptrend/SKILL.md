---
name: alert-crypto-uptrend
description: Watch Bitcoin for the moment US capital and big buyers step in — Coinbase premium > 0 on 3 consecutive hourly samples, or a Binance taker-buy volume spike; alerts on Telegram and in chat, each carrying the premium-streak → P(uptrend) table.
---

# Alert Crypto Uptrend

> Renamed from strong-hands-watch on Dec 4, 2026 — same signals, same thresholds (3h premium streak, 2× volume); only the name, home and state path changed. Canonical home is `trading-harness2/harness2_bench/base/skills/alert-crypto-uptrend/`; this copy is the `dzianisv/skills` mirror. `scripts/watch.py` is identical in both homes — change it in one place and copy it to the other.

Watch Bitcoin for the moment US capital and big buyers step in, and get told the hour it happens, not the day after.

## When to use it

- "Is US money moving into BTC?"
- "Are strong hands buying this dip?"
- "Alert me when the Coinbase premium turns positive / when big buying volume appears."

This skill is the runnable monitor. The theory behind it (why these signals, the LTH/STH cost-basis levels, the entry levels) lives in analyst-weinstein, `references/weinstein-framework.md` ("Strong hands", "On-chain cost-basis levels"). This skill prints signals; Weinstein still decides timing, and only weekly closes decide a trend change.

## The signals (live rule, settled Dec 4, 2026)

Two hourly signals, both from public APIs, no keys. Either one fires an alert.

1. **Coinbase premium.** `premium = (Coinbase BTC-USD − Binance BTCUSDT) / Binance × 100%`. Coinbase is the US institutional venue; Binance is the global price. Positive = US buyers paying above the global price. A single tick means nothing — the premium jumps second to second (Dec 3, 2026: +0.036% then −0.2% within 20 seconds). **Signal: premium > 0 on 3 consecutive hourly samples.** Endpoints: Coinbase Exchange REST `GET https://api.exchange.coinbase.com/products/BTC-USD/ticker`; Binance vision host `GET https://data-api.binance.vision/api/v3/ticker/price?symbol=BTCUSDT` (`api.binance.com` 451s from some VMs — use the vision host).
2. **Big buying volume.** Binance spot 1h klines (vision host). Last completed hour's taker-buy volume (kline field 9) > 2× the mean hourly taker-buy volume of the previous 24 hours, AND that hour closed up (close > open). One alert per episode; the flag resets when the condition clears.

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

## Backtest evidence (Dec 4, 2026, rounds 1–2 + independent verification)

Strict reversal = no new low within 72h AND close at +72h above the signal close. Episodes: Mar 2020, May–Jun 2021, Jun 2022, Nov 2022 (FTX), Aug 2024, plus 3 holdout windows. The 75% bar counts only with 20+ cases AND per episode separately, with holdout validation.

- **No rule reaches 75%.** Best validated (round 2, first-completion): **Coinbase premium > 0 for 24 consecutive hours, 62% main (13/21) / 55% holdout (11/20) / 59% pooled (24/41).** The round-1 ≥N curve rises with streak length (3h 49% → 24h 66%), but round-1's exact counting is lost and a validated reimplementation does not reproduce it (see the table caveat above) — treat the rise as unconfirmed, not as proof.
- Premium 3h (the live rule): 46% main / 46% holdout — a coin flip, kept because it is fast, not because it is accurate.
- Volume 2×, 2 consecutive hours: 53% / 53% — the only volume variant consistent across main and holdout, but 53%, not 75%.
- Premium AND volume together is worse than premium alone (3h prem + volume 43%).
- **RSI adds nothing** in any combination. **MACD is a lagging confirm, not an entry trigger:** at MACD-cross signal time a median 75% of the low→+72h-close move was already gone (n=109); round 2 measured 10–57% of the bounce gone per episode.
- Full tables, methodology and the verification run: `~/workspace/goals/smart-money-lynch-watchlist/hidden_files/uptrend-backtest-2026-12-04.md` and `uptrend-backtest-crypto-2026-12-04.md`.
- **Round 3 is running** in the Crypto chat (longer streaks, 7/30-day horizons, on-chain metrics, history since 2017). Nothing from round 3 is in this skill yet.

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

Prints one status line per check and `ALERT` lines when a signal fires. State defaults to `~/.cache/alert-crypto-uptrend/state.json` and holds the premium streak, the last premiums and the alert flags. Exit 0 on a good premium read, 1 if the premium fetch fails. A failed fetch never touches the state, so it cannot break or fake the streak. A failed volume fetch is non-fatal: it prints `VOLUME ERROR` and the premium result still stands.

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

## Available connectors

- [Telegram](~/workspace/custom-connectors/custom.telegram/CONNECTOR.md) — local connector for the alert bot; the skill only needs a `notify_cmd` that calls it.

## Done when

- A run prints an alert only on a live-rule signal (3h premium streak or 2× volume + up close), with the streak counted from hourly closes, never from ticks.
- Every run prints the streak → P(uptrend) table with the current streak's row marked; every alert carries the premium value, the streak hours, the P(uptrend) at that streak (pooled % with n), and the full table.
- The PENDING section is untouched: `ALERT_STREAK` is still 3 and the volume slice is still `[-26:-2]` until the user approves the change.
- `scripts/watch.py` is byte-identical to the trading-harness2 copy.
