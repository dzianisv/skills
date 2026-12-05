#!/usr/bin/env python3
"""Alert crypto uptrend — Coinbase premium + big buying volume (BTC).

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

Every alert carries the premium-streak -> P(uptrend) table (STREAK_TABLE
below, round-1 backtest, Dec 4, 2026, >=N counting): the premium value,
the streak in hours, the P(uptrend) at that streak (%, with n), and the
full table. The table is also printed on every run, with the current
streak's row marked. Volume alerts show the same table with the current
premium streak's probability as context.

The script is the only alerter. On ALERT it sends a Telegram message
itself, using the notifier configured in the state file:

    {"chat_id": "<telegram chat id>", "notify_cmd": ["python3", "/path/to/send_message.py"]}

notify_cmd is any command that sends a message when called as
<cmd> <chat_id> <text>. No token or chat id lives in this script.
With no chat_id or no notify_cmd, an alert prints TELEGRAM PENDING
and nothing is sent.

Usage:
    python3 watch.py [--state PATH] [--test-notify]

Prints status lines, and ALERT lines when a signal fires.
State defaults to ~/.cache/alert-crypto-uptrend/state.json.
--test-notify sends a test message through the configured notifier.

Exit 0 on a good premium read (even when the premium is negative),
1 if the premium fetch fails. A failed fetch never touches the state,
so it cannot break or fake the streak. A failed volume fetch is
non-fatal: it prints VOLUME ERROR and the premium result still stands.
"""

import argparse
import json
import os
import statistics
import subprocess
import sys
import urllib.request

COINBASE_TICKER = "https://api.exchange.coinbase.com/products/BTC-USD/ticker"
BINANCE_TICKER = "https://data-api.binance.vision/api/v3/ticker/price?symbol=BTCUSDT"
BINANCE_KLINES = (
    "https://data-api.binance.vision/api/v3/klines"
    "?symbol=BTCUSDT&interval=1h&limit=26"
)
DEFAULT_STATE = os.path.expanduser("~/.cache/alert-crypto-uptrend/state.json")
ALERT_STREAK = 3
VOLUME_MULTIPLE = 2.0

# P(uptrend) by premium-streak length — round-1 backtest (Dec 4, 2026),
# >=N counting: every hour where the current premium streak is >= N
# hours is scored (strict 72h continuation = no new low within 72h AND
# close at +72h above that hour's close).
# Rows: streak hours -> (P(uptrend) %, hits, n) or None (n/d).
# The four known rows are the documented round-1 anchors (main windows):
#   3h 49% (72/147), 6h 52% (48/93), 12h 53% (28/53), 24h 66% (19/29).
# 1h/2h/4h/36h/48h are n/d: round-1's script was never saved, so its
# exact counting cannot be re-run, and a from-scratch reimplementation
# (compute_prem_streaks_geN.py, same dir) does NOT reproduce the anchors:
# the reimplementation's low-reference that reproduces the verified
# round-2 first-completion table exactly (episode-start minimum, diffs
# within +/-2pp on all six rows) gives a FLAT >=N curve, ~46-48% pooled
# for 1-12h and falling after 24h (24h 45.0% pooled vs anchor 66%).
# So the anchors' growth (49 -> 66%) is NOT independently confirmed —
# the table prints the documented anchors, not the reimplementation.
# Full record: ~/workspace/goals/smart-money-lynch-watchlist/hidden_files/
#   uptrend-backtest-crypto-2026-12-04.md (round-1 recap),
#   compute_prem_streaks_geN.py + prem_streaks_geN_out.json (recompute).
# Always print n with %: the 24h anchor rests on n=29 only.
STREAK_TABLE = {
    1: None,
    2: None,
    3: (49, 72, 147),
    4: None,
    6: (52, 48, 93),
    12: (53, 28, 53),
    24: (66, 19, 29),
    36: None,
    48: None,
}


def fetch_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "alert-crypto-uptrend/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def load_state(path):
    try:
        with open(path) as f:
            s = json.load(f)
    except (FileNotFoundError, ValueError):
        s = {}
    # Preserve unknown fields (chat_id, notify_cmd) — only known keys default.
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


def notify(state, text):
    """Send text via the configured notifier. Returns a status line."""
    chat_id = state.get("chat_id")
    cmd = state.get("notify_cmd")
    if not chat_id:
        return "TELEGRAM PENDING: no chat_id in state file"
    if not cmd:
        return "TELEGRAM PENDING: no notify_cmd in state file"
    try:
        r = subprocess.run(
            list(cmd) + [str(chat_id), text],
            capture_output=True, text=True, timeout=60,
        )
    except Exception as e:
        return f"NOTIFY FAILED: {e}"
    if r.returncode != 0:
        return f"NOTIFY FAILED: {r.stderr.strip() or r.stdout.strip()}"
    return f"SENT: {r.stdout.strip()}"


def prob_for_streak(streak):
    """(pct, hits, n, row_hours) for the largest table row <= streak with a
    known value, or (None, None, None, None) when no row applies."""
    best = None
    for hours in sorted(STREAK_TABLE):
        if hours <= streak and STREAK_TABLE[hours] is not None:
            best = hours
    if best is None:
        return None, None, None, None
    pct, hits, n = STREAK_TABLE[best]
    return pct, hits, n, best


def prob_line(streak):
    """One line stating P(uptrend) at the current premium streak."""
    pct, hits, n, row = prob_for_streak(streak)
    if pct is None:
        return (
            f"P(uptrend) при стрике {streak}ч: n/d "
            f"(в round-1 для {streak}ч не посчитано)"
        )
    if row == streak:
        return f"P(uptrend) при стрике {streak}ч: {pct}% (n={n}, round-1)"
    return (
        f"P(uptrend) при стрике {streak}ч: {pct}% "
        f"(ближайшая строка {row}ч, n={n}, round-1)"
    )


def table_text(streak):
    """The streak -> P(uptrend) table, with the current streak's row marked."""
    mark = None
    if streak in STREAK_TABLE:
        mark = streak
    else:
        _, _, _, mark = prob_for_streak(streak)
    lines = ["Вероятность разворота вверх за 72ч (round-1, стрик ≥N, строгий критерий):"]
    cells = []
    for hours in sorted(STREAK_TABLE):
        v = STREAK_TABLE[hours]
        cell = f"{hours}ч: " + (f"{v[0]}% (n={v[2]})" if v else "n/d")
        if hours == mark:
            cell += " <— сейчас"
        cells.append(cell)
    for i in range(0, len(cells), 3):
        lines.append(" | ".join(cells[i:i + 3]))
    return "\n".join(lines)


def check_volume():
    """Returns (fired, detail_ru) or (None, error)."""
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
        f"покупки {buy_vol:,.0f} BTC против среднего {mean_buy:,.0f} BTC "
        f"за 24ч ({buy_vol / mean_buy:.1f}x), час закрылся "
        f"{'в плюс' if close > open_ else 'в минус'} "
        f"(${open_:,.0f} -> ${close:,.0f})"
    )
    return fired, detail


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--state", default=DEFAULT_STATE)
    ap.add_argument("--test-notify", action="store_true",
                    help="send a test message through the configured notifier")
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
    alerted_this_run = False
    if streak >= ALERT_STREAK and not state["alerted"]:
        state["alerted"] = True
        alerted_this_run = True
        vals = ", ".join(f"{p:+.3f}%" for p in state["last_premiums"])
        alert = (
            f"ALERT: PREMIUM — Coinbase premium в плюсе {streak} часа подряд "
            f"({vals}) — капитал США заходит в BTC. "
            f"Coinbase ${cb:,.0f} vs Binance ${bn:,.0f} "
            f"(премия {premium:+.3f}%).\n"
            f"{prob_line(streak)}\n"
            f"{table_text(streak)}"
        )
        print(alert)
        print(notify(state, alert))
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
        alerted_this_run = True
        alert = (
            f"ALERT: BUY VOLUME — большие объёмы покупок на Binance: {detail}.\n"
            f"Контекст — премия сейчас {premium:+.3f}%, стрик {streak}ч. "
            f"{prob_line(streak)}\n"
            f"{table_text(streak)}"
        )
        print(alert)
        print(notify(state, alert))
    elif fired:
        print(f"VOLUME OK (still elevated, already alerted): {detail}.")
    else:
        state["volume_alerted"] = False
        print(f"VOLUME OK: {detail}.")

    if not alerted_this_run:
        print(table_text(streak))

    if args.test_notify:
        print(notify(
            state,
            f"Тест: мониторинг сильных рук работает. Премиум сейчас {premium:+.3f}% "
            f"(Coinbase ${cb:,.0f} vs Binance ${bn:,.0f}).",
        ))

    save_state(args.state, state)
    return 0


if __name__ == "__main__":
    sys.exit(main())
