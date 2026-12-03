#!/usr/bin/env python3
"""Strong-hands watch — Coinbase premium + big buying volume (BTC).

Two signals, both from public APIs, no keys:

1. Coinbase premium = (Coinbase BTC-USD - Binance BTCUSDT) / Binance * 100%.
   Coinbase is the US institutional venue; Binance is the global price.
   Positive premium = US buyers paying above the global price.
   A single tick means nothing — the premium jumps second to second
   (Dec 3, 2026: +0.036% then -0.2% within 20 seconds).
   Signal: premium > 0 on 3 consecutive hourly samples.

2. Big buying volume (Binance spot, 1h klines, vision host).
   Last completed hour's taker-buy volume (kline field 9) > 2x the mean
   hourly taker-buy volume of the previous 24 hours, AND that hour
   closed up (close > open). One alert per episode: the flag resets
   when the condition clears.

Usage:
    python3 coinbase_premium.py [--state PATH]

Prints status lines, and ALERT lines when a signal fires.
State is a JSON file with the premium streak, the last premiums and
the alert flags. Default state: ~/workspace/monitoring/coinbase-premium/state.json.

Exit 0 on a good premium read (even when the premium is negative),
1 if the premium fetch fails. A failed fetch never touches the state,
so it cannot break or fake the streak. A failed volume fetch is
non-fatal: it prints VOLUME ERROR and the premium result still stands.
"""

import argparse
import json
import os
import statistics
import sys
import urllib.request

COINBASE_TICKER = "https://api.exchange.coinbase.com/products/BTC-USD/ticker"
BINANCE_TICKER = "https://data-api.binance.vision/api/v3/ticker/price?symbol=BTCUSDT"
BINANCE_KLINES = (
    "https://data-api.binance.vision/api/v3/klines"
    "?symbol=BTCUSDT&interval=1h&limit=26"
)
DEFAULT_STATE = os.path.expanduser(
    "~/workspace/monitoring/coinbase-premium/state.json"
)
ALERT_STREAK = 3
VOLUME_MULTIPLE = 2.0


def fetch_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "strong-hands-watch/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def load_state(path):
    try:
        with open(path) as f:
            s = json.load(f)
    except (FileNotFoundError, ValueError):
        s = {}
    # Preserve unknown fields (e.g. chat_id) — only the known keys default.
    s.setdefault("consecutive", 0)
    s.setdefault("alerted", False)
    s.setdefault("last_premiums", [])
    s.setdefault("volume_alerted", False)
    return {
        **s,
        "consecutive": int(s["consecutive"]),
        "alerted": bool(s["alerted"]),
        "last_premiums": list(s["last_premiums"])[-2:],
        "volume_alerted": bool(s["volume_alerted"]),
    }


def save_state(path, state):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f, indent=2)
    os.replace(tmp, path)


def check_volume():
    """Returns (fired, detail) or (None, error)."""
    try:
        klines = fetch_json(BINANCE_KLINES)
    except Exception as e:
        return None, f"could not fetch klines: {e}"
    if len(klines) < 26:
        return None, f"only {len(klines)} klines returned, need 26"
    # Last kline is the in-progress hour; [-2] is the last completed hour,
    # [-26:-2] the 24 completed hours before it.
    last = klines[-2]
    baseline = klines[-26:-2]
    buy_vol = float(last[9])
    mean_buy = statistics.fmean(float(k[9]) for k in baseline)
    close = float(last[4])
    open_ = float(last[1])
    fired = buy_vol > VOLUME_MULTIPLE * mean_buy and close > open_
    detail = (
        f"taker-buy {buy_vol:,.0f} BTC vs 24h mean {mean_buy:,.0f} BTC "
        f"({buy_vol / mean_buy:.1f}x), hour {'up' if close > open_ else 'down'} "
        f"(${open_:,.0f} -> ${close:,.0f})"
    )
    return fired, detail


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--state", default=DEFAULT_STATE)
    args = ap.parse_args()

    try:
        cb = float(fetch_json(COINBASE_TICKER)["price"])
        bn = float(fetch_json(BINANCE_TICKER)["price"])
    except Exception as e:
        print(f"ERROR: could not fetch prices: {e}")
        return 1

    premium = (cb - bn) / bn * 100.0
    state = load_state(args.state)
    state["last_premiums"] = (state["last_premiums"] + [round(premium, 4)])[-3:]

    if premium > 0:
        state["consecutive"] += 1
    else:
        state["consecutive"] = 0
        state["alerted"] = False

    streak = state["consecutive"]
    if streak >= ALERT_STREAK and not state["alerted"]:
        state["alerted"] = True
        vals = ", ".join(f"{p:+.3f}%" for p in state["last_premiums"])
        print(
            f"ALERT: PREMIUM — Coinbase premium positive {streak} consecutive "
            f"hourly samples ({vals}) — US capital moving into BTC. "
            f"Coinbase ${cb:,.2f} vs Binance ${bn:,.2f}."
        )
    else:
        print(
            f"OK: premium {premium:+.3f}% (Coinbase ${cb:,.2f} vs Binance "
            f"${bn:,.2f}), streak {streak}/{ALERT_STREAK}"
            + (" — already alerted, waiting for reset" if state["alerted"] else "")
        )

    fired, detail = check_volume()
    if fired is None:
        print(f"VOLUME ERROR: {detail}")
    elif fired and not state["volume_alerted"]:
        state["volume_alerted"] = True
        print(f"ALERT: BUY VOLUME — big buying volume on Binance: {detail}.")
    elif fired:
        print(f"VOLUME OK (still elevated, already alerted): {detail}.")
    else:
        state["volume_alerted"] = False
        print(f"VOLUME OK: {detail}.")

    save_state(args.state, state)
    return 0


if __name__ == "__main__":
    sys.exit(main())
