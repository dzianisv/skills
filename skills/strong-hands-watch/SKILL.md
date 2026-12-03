# Strong Hands Watch

Watch Bitcoin for the moment US capital and big buyers step in, and get told the hour it happens, not the day after.

## When to use it

- "Is US money moving into BTC?"
- "Are strong hands buying this dip?"
- "Alert me when the Coinbase premium turns positive / when big buying volume appears."

This skill is the runnable monitor. The theory behind it (why these signals, the LTH/STH cost-basis levels, the entry levels) lives in analyst-weinstein, `references/weinstein-framework.md` ("Strong hands", "On-chain cost-basis levels"). This skill prints signals; Weinstein still decides timing, and only weekly closes decide a trend change.

## The signals

Two hourly signals, both from public APIs, no keys. Either one fires an alert.

1. **Coinbase premium.** `premium = (Coinbase BTC-USD − Binance BTCUSDT) / Binance × 100%`. Coinbase is the US institutional venue; Binance is the global price. Positive = US buyers paying above the global price. A single tick means nothing — the premium jumps second to second (Dec 3, 2026: +0.036% then −0.2% within 20 seconds). **Signal: premium > 0 on 3 consecutive hourly samples.** Endpoints: Coinbase Exchange REST `GET https://api.exchange.coinbase.com/products/BTC-USD/ticker`; Binance vision host `GET https://data-api.binance.vision/api/v3/ticker/price?symbol=BTCUSDT` (`api.binance.com` 451s from some VMs — use the vision host).
2. **Big buying volume.** Binance spot 1h klines (vision host). Last completed hour's taker-buy volume (kline field 9) > 2× the mean hourly taker-buy volume of the previous 24 hours, AND that hour closed up (close > open). One alert per episode; the flag resets when the condition clears.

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

Prints one status line per check and `ALERT` lines when a signal fires. State defaults to `~/.cache/strong-hands-watch/state.json` and holds the premium streak, the last premiums and the alert flags. Exit 0 on a good premium read, 1 if the premium fetch fails. A failed fetch never touches the state, so it cannot break or fake the streak. A failed volume fetch is non-fatal: it prints `VOLUME ERROR` and the premium result still stands.

## Telegram alerts

The script sends nothing on its own. To get alerts on Telegram, put two fields in the state file:

```json
{
  "chat_id": "<your Telegram chat id with the bot>",
  "notify_cmd": ["python3", "/path/to/send_message.py"]
}
```

`notify_cmd` is any command that sends a message when called as `<cmd> <chat_id> <text>`. The token and the chat id never go in this skill or in the script — the notifier owns authentication, and the chat id lives only in the local state file. With no `chat_id` or no `notify_cmd`, an alert prints `TELEGRAM PENDING` and nothing is sent. `--test-notify` sends a test message through the configured notifier.

Baseline (Dec 4, 2026): premium −0.13%, no signal; LTH distributing (−119,888 BTC/week).

## Rules

1. Never alert on a single positive premium tick — only 3 consecutive hourly samples count.
2. The script is the only alerter. A schedule runs the script; the script decides whether to send. No agent judgment in between.
3. No private data in this skill: no tokens, no chat ids, no holdings, no prices of the user's positions.

## Available connectors

- [Telegram](~/workspace/custom-connectors/custom.telegram/CONNECTOR.md) — local connector for the alert bot; the skill only needs a `notify_cmd` that calls it.
