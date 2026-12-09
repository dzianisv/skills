#!/usr/bin/env python3
"""Alert crypto uptrend — three states + the live hourly signal (BTC).

AUDIT Dec 9, 2026 (staged rewrite): KNIFE and INTEREST are kept as
INFORMATION about the candle, not as buy/don't-buy gates. Forward returns
showed no edge from waiting at a knife or from waiting for interest vs
buying every value-zone week. The decision layer is the new VALUE BAND
state (MVRV band at the Friday close). No stock-chart / stage-analysis
concepts are used: the knife gate is drawdown-only (the former falling
210-day-MA leg never changed the gate on any day 2014-2026 and is gone).

VALUE BAND (Dec 9, 2026 audit). MVRV (CoinMetrics CapMVRVCur) at the
Friday close: VALUE < 1.0 (price below the holders' average cost),
NEUTRAL 1.0-2.0, HOT >= 2.0; DEEP (< 0.8) is printed as a sub-label
only (2 cycles, too thin to size on). One alert per band change; the
first run records the band silently.

STATE 1 — KNIFE (information, rounds 11-12; reworded Dec 9, 2026). The
knife gate (dd <= -10% from the trailing 364-day max of daily closes)
plus a close in the bottom third of the range (loc < 0.33):
  - Weekly: gate TRUE and the Friday close loc < 0.33. One alert per
    knife episode. New low within 4 weeks: 87.4% (76/87) Binance, 83.9%
    (94/112) Bitstamp (published btc-dip-backtests knife.py;
    round 11's 83.2% superseded). Round 19: after the early low
    prints in week 1, another low days 8-28 is 53.3%/51.9%
    (60.9%/58.3% deep cell), not 87%. The episode starts on the first loc33 week of a run of
    consecutive loc33 weeks (round 11 first-completion counting), stays
    active while the gate holds at weekly closes, ends when the gate
    clears OR a weekly close prints loc > 0.67. The KNIFE alert fires
    once per loc33 run. The hourly signal is NOT suppressed inside the
    episode (Dec 7, 2026 user decision, see GATING below).
  - Daily early warning: gate TRUE and the day's close loc < 0.33. One
    warning per run of consecutive qualifying days. FAIL4 91.9%
    (638/694) vs the knife base 88.2% — the lift is small (+3.7pp);
    the warning says "wait for Friday", it never carries the weekly
    87% rate. Median lead over the Friday close: 3 days.
  CORRECTION (round 12): round 11's "LOW30 84.4%" was the composite
  (new low within 30d OR lower close), mislabelled as "close lower".
  The pure close-lower rate is 38.5% weekly / 41.5% daily — a coin
  flip. The knife signal predicts only that a new low prints first;
  the close at +30d is HIGHER ~60% of the time. Never quote LOW30 as
  "price lower in a month".

STATE 2 — INTEREST RETURNED (forward test, rounds 9-10 — NOT a
certified rule). Weekly close in the top third (loc > 0.67) AND the
value zone holds (>= 2 of 4 at the Friday close): MVRV < 1.0, Puell
< 0.5, % supply in profit < 55%, price <= 1.10 x realized price.
One alert per run of consecutive qualifying weeks. Published
variants 72.7% (8/11) Binance, 60.9% (14/23) Bitstamp (original
construction 76.5% (13/17)); missed growth +10.4% — a forward test of the
rule, not a proven signal. The round-10 demand check (daily mean
Coinbase premium) is CONTEXT in the alert, never a gate.

STATE 3 — CAPITULATION (funding cross, rounds 15-16, Dec 6, 2026 —
informational, NOT a buy signal). Tested rule (Binance BTCUSDT perp
funding, 8h, 2020-2026): funding crosses from negative to positive
after >= 3 consecutive negative periods — win30d 72.5% (79/109, published funding.py close-entry;
round 15's 70.6% superseded), median +30d +4.5% (base rate 55.2%). Deeply negative funding (< -0.01%/8h): win30d 68.2%, median
+8.90%. BUT 80.7% of fires are inside knife episodes, 97.2% print a
lower low first, median adverse -4.3% daily closes — it is
a "shorts crowded, washout advanced" marker that arms attention for
STATE 2, never a buy trigger; the knife state still governs.
Outside knives the edge mostly vanishes (n=21, unproven). Round 16:
linear correlation of funding/premium levels vs forward returns is
~0 (|r| <= 0.05); tails only. The inside-knife correlation was
-0.217 pre-2023 but -0.052 post-2023 — basis-trade capital has
compressed funding extremes and the effect has weakened; the alert
copy says so. LIVE CHECK is the hourly Hyperliquid proxy, backtested round 25 thin (n=19, win30d 73.7%)
fundingHistory (Binance fapi is geo-blocked from this VM, the vision
dumps lag monthly): funding < 0 for >= 24 consecutive hours, then
>= 0. One alert per cross, only if the cross is <= 48h old; a failed
funding fetch is non-fatal (FUNDING UNAVAILABLE, state untouched).

GATING: none (Dec 7, 2026 user decision). The live hourly signal
(premium 3h streak OR volume 2x) fires regardless of knife state —
daily warning run or weekly knife episode. Rationale (user): the knife
is only determined at the Friday close, so suppressing the hourly
signal inside it hides everything that happens during the week (near-threshold example, corrected Dec 7, 2026 audit: Dec 6, 2026
12:00 UTC taker-buy 3,094.7 BTC vs previous-24h mean 1,606.9 BTC =
1.93x, below the >2x rule, so no alert was due even without
suppression; suppression was never user-approved and hourly
information must not be hidden intraweek).
The knife state governs buy language only, not information flow: an
hourly alert inside a knife carries the context line "Нож по закрытию
пятницы всё ещё активен, это информация, не подтверждение разворота"
and never says buy. The live rule itself is unchanged (ALERT_STREAK 3,
volume baseline 24h). The pending tier split (24h streak) and the 20h
volume baseline are still NOT applied.

PROVISIONAL (mirror stocks rule 9): if the latest Friday close is not
yet published (no daily bar on the latest Friday), the weekly bar
would silently reuse an earlier close. The script prints PROVISIONAL,
returns QUIET and leaves the state untouched; the alert fires when the
week completes.

Data: Binance daily klines (vision host) for the knife frame;
CoinMetrics community (CapMVRVCur, CapMrktCurUSD, SplyCur, IssTotUSD)
+ Bitview (supply_in_profit) for the value zone; Coinbase hourly
candles + Binance hourly klines for the daily mean premium;
Hyperliquid fundingHistory (hourly BTC funding + premium) for the
capitulation check. All keyless.
The value-zone inputs lag ~1 day (CoinMetrics) — if they are >7 days
old at check time, the interest alert says so. If any zone input is
not fetchable, the zone is evaluated honestly on what is known
(>= 2 known-true components still holds; otherwise indeterminate) and
the interest state does not fire.

LIVE HOURLY SIGNAL (settled Dec 4, 2026), unchanged:
1. Coinbase premium = (Coinbase BTC-USD - Binance BTCUSDT) / Binance
   * 100%. Signal: premium > 0 on 3 consecutive hourly samples.
2. Big buying volume (Binance spot, 1h klines, vision host). Last
   completed hour's taker-buy volume (kline field 9) > 2x the mean
   hourly taker-buy volume of the previous 24 hours, AND that hour
   closed up (close > open). One alert per episode; the flag resets
   when the condition clears.
Every hourly alert carries the premium-streak -> P(uptrend) table
(STREAK_TABLE below, validated >=N recompute, Dec 5, 2026).

The script is the only alerter. On ALERT it sends a Telegram message
itself, using the notifier configured in the state file:

    {"chat_id": "<telegram chat id>", "notify_cmd": ["python3", "/path/to/send_message.py"]}

notify_cmd is any command that sends a message when called as
<cmd> <chat_id> <text>. No token or chat id lives in this script.
With no chat_id or no notify_cmd, an alert prints TELEGRAM PENDING
and nothing is sent.

CHART ATTACHMENTS (funding Dec 6, 2026; volume Dec 7, 2026, user
requests): the capitulation alert posts the funding chart image
(scripts/funding_chart.py, 30-day window) and the buy-volume alert
posts the hourly volume chart (scripts/volume_chart.py, 72 completed
hours, alert hour highlighted, 2x previous-24h-mean threshold, price
overlay), each to BOTH channels. Telegram: the full text alert sends
first, unchanged, then the chart follows as a photo with a short
caption via photo_cmd from the state file
(<cmd> <chat_id> <photo_path> <caption>; the connector's send_photo.py).
Chat: the script prints a CHART-ATTACH line with the image markdown for
the hourly job to include in its report. Failure isolation is absolute:
chart generation or photo send failing never blocks, delays or replaces
the text alert — it only adds a CHART FAILED / CHART PENDING line to
the run log. No chart on silent runs, premium-only alerts, or
knife/daily/interest alerts.

Usage:
    python3 watch.py [--state PATH] [--test-notify]
                     [--test-funding-chart] [--test-volume-chart]

--test-funding-chart / --test-volume-chart generate the chart and send
it through photo_cmd with a test caption, exercising the exact
delivery path the alert uses. They touch no alert state.

Prints status lines, and ALERT lines when a signal fires.
State defaults to ~/.cache/alert-crypto-uptrend/state.json.
--test-notify sends a test message through the configured notifier.

Exit 0 on a good run (even when the premium is negative or on a
PROVISIONAL week),
1 if a required data fetch fails. A failed fetch never touches the
state, so it cannot break or fake a streak or an episode. A failed
volume fetch is non-fatal: it prints VOLUME ERROR and the premium
result still stands. A failed value-zone fetch is non-fatal: it prints
ZONE UNAVAILABLE and the interest state is skipped. A failed funding
fetch is non-fatal: it prints FUNDING UNAVAILABLE and the capitulation
state is skipped.
"""

import argparse
import datetime
import json
import os
import statistics
import subprocess
import sys
import time
import urllib.request

COINBASE_TICKER = "https://api.exchange.coinbase.com/products/BTC-USD/ticker"
BINANCE_TICKER = "https://data-api.binance.vision/api/v3/ticker/price?symbol=BTCUSDT"
BINANCE_KLINES = (
    "https://data-api.binance.vision/api/v3/klines"
    "?symbol=BTCUSDT&interval=1h&limit=72"
)
BINANCE_DAILY = (
    "https://data-api.binance.vision/api/v3/klines"
    "?symbol=BTCUSDT&interval=1d&limit=1000"
)
COINBASE_CANDLES = (
    "https://api.exchange.coinbase.com/products/BTC-USD/candles"
    "?granularity=3600"
)
CM_BASE = (
    "https://community-api.coinmetrics.io/v4/timeseries/asset-metrics"
    "?assets=btc&metrics=CapMVRVCur,CapMrktCurUSD,SplyCur,IssTotUSD"
    "&frequency=1d&start_time=2025-01-01&page_size=10000"
)
BV_SIP = "https://bitview.space/api/series/supply_in_profit/day1"
BV_GENESIS = datetime.date(2009, 1, 3)
BV_SHIFT_DAYS = 2  # Bitview series are label-dated; true date = label - 2d (r9 calibration)
HL_INFO = "https://api.hyperliquid.xyz/info"
# Capitulation live proxy (hourly version of the round-15 rule, backtested round 25 n=19)
# Binance 8h rule "cross neg->pos after >= 3 negative periods"):
# Hyperliquid hourly funding < 0 for >= 24 consecutive hours, then >= 0.
FUNDING_NEG_HOURS = 24
FUNDING_LOOKBACK_DAYS = 14
FUNDING_CROSS_MAX_AGE_H = 48  # never alert on a stale cross
# Funding chart attached to capitulation alerts (Dec 6, 2026). 30 days:
# the negative run and the cross stay clearly visible and the hourly
# bars stay readable on a phone (the on-request chart defaults to 60d).
FUNDING_CHART_DAYS = 30
FUNDING_CHART_PATH = os.path.expanduser(
    "~/workspace/your_files/btc-funding-chart-30d.png")
# Volume chart attached to buy-volume alerts (Dec 7, 2026). 72 completed
# hours: three days of hourly bars stay readable on a phone and the
# alert hour's 24h baseline window is visible.
VOLUME_CHART_HOURS = 72
VOLUME_CHART_PATH = os.path.expanduser(
    "~/workspace/your_files/btc-volume-chart.png")
DEFAULT_STATE = os.path.expanduser("~/.cache/alert-crypto-uptrend/state.json")
ALERT_STREAK = 3
VOLUME_MULTIPLE = 2.0

# Value-zone thresholds (round 9, pre-registered): MVRV < 1.0, Puell < 0.5,
# % supply in profit < 55%, price <= 1.10 x realized price. Zone holds
# when >= 2 of 4 hold at the Friday close.
ZONE_MVRV = 1.0
ZONE_PUELL = 0.5
ZONE_SIP = 0.55
ZONE_REALIZED_MULT = 1.10
ZONE_STALE_DAYS = 7
# VALUE BAND (Dec 9, 2026 audit): MVRV at the Friday close.
BAND_VALUE_MAX = 1.0
BAND_HOT_MIN = 2.0
BAND_DEEP_MAX = 0.8

# P(uptrend) by premium-streak length — validated >=N recompute (Dec 5, 2026).
# >=N counting: every hour where the current premium streak is >= N
# hours is scored (strict 72h continuation = no new low within 72h AND
# close at +72h above that hour's close). Pooled main + holdout windows.
# Rows: streak hours -> (P(uptrend) %, hits, n).
# Method validated: the same low reference (episode-start minimum)
# reproduces the verified round-2 first-completion table within +/-2pp
# on all six rows (pooled: 3h 45.9% vs 45.8%, 6h 47.7% vs 48.2%,
# 12h 52.2% vs 50.7%, 24h 57.9% vs 58.5%, 36h 46.2% vs 48.1%,
# 48h 43.8% vs 43.8%). Recompute: compute_prem_streaks_geN.py +
# prem_streaks_geN_out.json in
# ~/workspace/goals/smart-money-lynch-watchlist/hidden_files/.
# THE CURVE IS FLAT: streak length does not lift P(uptrend) — ~48% at
# 1-12h, slightly falling after 24h (24h 45.0%, 48h 43.0%). The old
# round-1 anchors were unreproducible and are struck; they appear
# nowhere in this table.
# Always print n with %.
STREAK_TABLE = {
    1: (47.5, 1767, 3720),
    2: (48.0, 1652, 3445),
    3: (48.0, 1558, 3247),
    4: (48.1, 1485, 3088),
    6: (48.0, 1364, 2839),
    12: (47.6, 1107, 2324),
    24: (45.0, 771, 1714),
    36: (44.6, 595, 1335),
    48: (43.0, 466, 1083),
}

# Plain-word names for the four value-zone checks (used in the interest
# alert copy — the user does not read charts or jargon).
ZONE_NAMES = {
    "mvrv": "цена ниже средней цены покупки всех держателей",
    "puell": "доход майнеров меньше половины среднего за год",
    "sip": "меньше 55% монет сейчас в прибыли",
    "near_realized": "цена рядом со средней ценой покупки (не выше её больше чем на 10%)",
}


def _open_json(req, timeout=30, attempts=3):
    # Retry with backoff: Hyperliquid/Binance intermittently truncate
    # responses (IncompleteRead, seen Dec 6-7, 2026) — a truncated read
    # must not silently skip the capitulation check.
    last = None
    for i in range(attempts):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.load(r)
        except Exception as e:
            last = e
            if i + 1 < attempts:
                time.sleep(5 * (i + 1))  # HL rate-limits (429) bursts
    raise last


def fetch_json(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": "alert-crypto-uptrend/1.0"})
    return _open_json(req, timeout=timeout)


def post_json(url, payload, timeout=30):
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={
            "Content-Type": "application/json",
            "User-Agent": "alert-crypto-uptrend/1.0",
        },
    )
    return _open_json(req, timeout=timeout)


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
    s.setdefault("knife_episode_active", False)
    s.setdefault("knife_episode_start", None)
    s.setdefault("daily_warning_run", None)
    s.setdefault("interest_run_start", None)
    s.setdefault("interest_last_week", None)
    s.setdefault("capitulation_last_cross", None)
    s.setdefault("knife_early_low", None)
    return {
        **s,
        "consecutive": int(s["consecutive"]),
        "alerted": bool(s["alerted"]),
        "last_premiums": list(s["last_premiums"])[-2:],
        "volume_alerted": bool(s["volume_alerted"]),
        "knife_episode_active": bool(s["knife_episode_active"]),
        "knife_episode_start": s["knife_episode_start"],
        "daily_warning_run": s["daily_warning_run"],
        "interest_run_start": s["interest_run_start"],
        "interest_last_week": s["interest_last_week"],
        "capitulation_last_cross": s["capitulation_last_cross"],
        "knife_early_low": s["knife_early_low"],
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


def _send_chart(state, caption, chart_script_name, chart_args, chart_path):
    """Generate a chart and send it as a Telegram photo.

    Returns (status_line, chart_path_or_None). NEVER raises: chart
    failure must not block, delay or replace the text alert, which is
    always sent before this is called. photo_cmd in the state file is
    any command called as <cmd> <chat_id> <photo_path> <caption>
    (the custom.telegram connector's send_photo.py). The caption is
    short by design — Telegram caps captions at 1024 chars and the
    full alert text already went out as its own message.
    """
    chart_script = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), chart_script_name)
    try:
        r = subprocess.run(
            [sys.executable, chart_script] + chart_args,
            capture_output=True, text=True, timeout=120,
        )
    except Exception as e:
        return f"CHART FAILED: chart generation error: {e}", None
    if r.returncode != 0 or not os.path.exists(chart_path):
        detail = (r.stderr.strip() or r.stdout.strip()
                  or f"exit {r.returncode}, no file written")
        return f"CHART FAILED: chart generation: {detail}", None
    summary = r.stdout.strip()
    chat_id = state.get("chat_id")
    cmd = state.get("photo_cmd")
    if not chat_id:
        return (f"CHART PENDING: no chat_id in state file "
                f"(chart written: {summary})"), chart_path
    if not cmd:
        return (f"CHART PENDING: no photo_cmd in state file "
                f"(chart written: {summary})"), chart_path
    try:
        r = subprocess.run(
            list(cmd) + [str(chat_id), chart_path, caption],
            capture_output=True, text=True, timeout=90,
        )
    except Exception as e:
        return f"CHART FAILED: photo send error: {e}", chart_path
    if r.returncode != 0:
        detail = r.stderr.strip() or r.stdout.strip()
        return f"CHART FAILED: photo send: {detail}", chart_path
    return f"CHART SENT: {r.stdout.strip()} ({summary})", chart_path


def send_funding_chart(state, caption):
    return _send_chart(
        state, caption, "funding_chart.py",
        ["--days", str(FUNDING_CHART_DAYS), "--out", FUNDING_CHART_PATH],
        FUNDING_CHART_PATH)


def send_volume_chart(state, caption, alert_open_ms=None):
    chart_args = ["--hours", str(VOLUME_CHART_HOURS),
                  "--out", VOLUME_CHART_PATH]
    if alert_open_ms is not None:
        chart_args += ["--alert-open-ms", str(int(alert_open_ms))]
    return _send_chart(
        state, caption, "volume_chart.py", chart_args, VOLUME_CHART_PATH)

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
        return f"P(uptrend) при стрике {streak}ч: n/d (стрик ещё не начался)"
    if row == streak:
        return f"P(uptrend) при стрике {streak}ч: {pct}% (n={n}, ≥N)"
    return (
        f"P(uptrend) при стрике {streak}ч: {pct}% "
        f"(ближайшая строка {row}ч, n={n}, ≥N)"
    )


def table_text(streak):
    """The streak -> P(uptrend) table, with the current streak's row marked."""
    mark = None
    if streak in STREAK_TABLE:
        mark = streak
    else:
        _, _, _, mark = prob_for_streak(streak)
    lines = ["Вероятность разворота вверх за 72ч (стрик ≥N, строгий критерий, проверенный пересчёт):"]
    cells = []
    for hours in sorted(STREAK_TABLE):
        v = STREAK_TABLE[hours]
        cell = f"{hours}ч: " + (f"{v[0]}% (n={v[2]})" if v else "n/d")
        if hours == mark:
            cell += " <— сейчас"
        cells.append(cell)
    for i in range(0, len(cells), 3):
        lines.append(" | ".join(cells[i:i + 3]))
    lines.append("Кривая плоская: длина стрика вероятность не поднимает (~48%).")
    return "\n".join(lines)


# ---------------------------------------------------------------- knife frame
# Daily bars from Binance (UTC days); W-FRI weeks built from them. The
# knife gate: dd <= -10% from the trailing 364-day max of daily closes.
# (The former falling-210d-MA leg was removed Dec 9, 2026: it never
# changed the gate on any day of Bitstamp 2014-2026 or Binance
# 2017-2026, and moving-average stage logic is not used for BTC.)
# loc = (close-low) /
# (high-low) of the bar (day or week); zero range counts as 0.5.

def fetch_daily_bars():
    """Binance daily klines -> list of dicts sorted by date."""
    klines = fetch_json(BINANCE_DAILY, timeout=30)
    bars = []
    for k in klines:
        d = datetime.datetime.fromtimestamp(
            k[0] / 1000, datetime.timezone.utc).date()
        bars.append({
            "date": d,
            "open": float(k[1]), "high": float(k[2]),
            "low": float(k[3]), "close": float(k[4]),
        })
    bars.sort(key=lambda b: b["date"])
    return bars


def loc_of(close, high, low):
    if high <= low:
        return 0.5
    return (close - low) / (high - low)


def knife_gate_at(closes, i):
    """(gate, dd, None, None) at daily-bar index i, or None when there
    is not enough history (needs 364 days for the trailing max). The two
    trailing slots are kept for call-site compatibility."""
    if i < 363:
        return None
    hi = max(closes[i - 363:i + 1])
    dd = closes[i] / hi - 1
    gate = dd <= -0.10
    return gate, dd, None, None


def build_weekly(daily):
    """W-FRI weeks from daily bars. Each week: Friday label, close (last
    bar), high (max), low (min), has_friday (a bar dated exactly on the
    Friday exists — a week without it is not complete)."""
    weeks = {}
    for b in daily:
        fri = b["date"] + datetime.timedelta(days=(4 - b["date"].weekday()) % 7)
        w = weeks.setdefault(fri, {
            "week": fri, "close": b["close"], "high": b["high"],
            "low": b["low"], "n": 0, "has_friday": False,
            "last_idx": None,
        })
        w["close"] = b["close"]
        w["high"] = max(w["high"], b["high"])
        w["low"] = min(w["low"], b["low"])
        w["n"] += 1
        if b["date"] == fri:
            w["has_friday"] = True
    out = [weeks[f] for f in sorted(weeks)]
    for w in out:
        w["loc"] = loc_of(w["close"], w["high"], w["low"])
    return out


def week_gate(weekly, daily, closes):
    """Gate (and dd) at each week's Friday close, from the daily bars.
    The gate is evaluated at the last bar of the week (the Friday bar
    when the week is complete)."""
    # index of each daily bar by date
    idx = {b["date"]: i for i, b in enumerate(daily)}
    for w in weekly:
        # last bar of the week = the daily bar with the latest date <= Friday
        fri = w["week"]
        j = idx.get(fri)
        if j is None:
            # no Friday bar: use the latest bar on/before Friday
            cands = [i for i, b in enumerate(daily) if b["date"] <= fri]
            j = cands[-1] if cands else None
        if j is None:
            w["gate"] = None
            w["dd"] = None
            continue
        g = knife_gate_at(closes, j)
        w["gate"] = g[0] if g else None
        w["dd"] = g[1] if g else None
        w["gate_idx"] = j
    return weekly


# ---------------------------------------------------------------- value zone
# Round 9 sources, keyless: CoinMetrics community (MVRV, market cap,
# supply, issuance) + Bitview supply_in_profit. Puell = IssTotUSD /
# 365-day MA of IssTotUSD. Realized price = (CapMrktCurUSD / CapMVRVCur)
# / SplyCur. % supply in profit = Bitview supply_in_profit / SplyCur.
# All components evaluated asof the Friday close (last value on/before
# Friday). Bitview series are label-dated; true date = label - 2 days.

def fetch_zone_data():
    """Returns (cm, bv_sip) or raises on fetch failure.
    cm: {date: {metric: float}}; bv_sip: {shifted date: float}."""
    rows, url, nxt = [], CM_BASE, None
    while True:
        j = fetch_json(url + (f"&next_page_token={nxt}" if nxt else ""),
                       timeout=30)
        rows += j["data"]
        nxt = j.get("next_page_token")
        if not nxt:
            break
    cm = {}
    for r in rows:
        d = datetime.datetime.strptime(r["time"][:10], "%Y-%m-%d").date()
        cm[d] = {m: (float(r[m]) if r.get(m) not in (None, "") else None)
                 for m in ("CapMVRVCur", "CapMrktCurUSD", "SplyCur", "IssTotUSD")}
    j = fetch_json(BV_SIP, timeout=30)
    bv = {}
    for i, v in enumerate(j["data"]):
        if v is None:
            continue
        label = BV_GENESIS + datetime.timedelta(days=i)
        bv[label - datetime.timedelta(days=BV_SHIFT_DAYS)] = float(v)
    return cm, bv


def _asof(series, day):
    """Last value in a {date: value} dict on/before day, or (None, None)."""
    best = None
    for d in sorted(series):
        if d <= day:
            best = d
        else:
            break
    if best is None:
        return None, None
    return best, series[best]


def zone_asof(cm, bv_sip, friday, friday_close):
    """The four zone components asof a Friday close.
    Returns dict with comps {name: True/False/None}, zone_n (known
    trues), holds (True/False/None — None = indeterminate), realized,
    age_days (today - latest CM date)."""
    dates = sorted(cm)
    if not dates:
        return None
    latest_cm = dates[-1]
    today = datetime.date.today()
    age_days = (datetime.datetime.now(datetime.timezone.utc).date()
                - latest_cm).days
    # asof row for the Friday
    fday, frow = None, None
    for d in dates:
        if d <= friday:
            fday, frow = d, cm[d]
        else:
            break
    if frow is None:
        return {"comps": {k: None for k in ZONE_NAMES}, "zone_n": 0,
                "holds": None, "realized": None, "age_days": age_days,
                "asof": None}
    mvrv = frow["CapMVRVCur"]
    mcap = frow["CapMrktCurUSD"]
    sply = frow["SplyCur"]
    # Puell: IssTotUSD / 365-day MA ending at the asof date
    puell = None
    if frow["IssTotUSD"] is not None:
        window = [cm[d]["IssTotUSD"] for d in dates
                  if fday - datetime.timedelta(days=364) <= d <= fday
                  and cm[d]["IssTotUSD"] is not None]
        if len(window) >= 350:
            puell = frow["IssTotUSD"] / statistics.fmean(window)
    # % supply in profit
    sip = None
    if sply:
        _, sip_abs = _asof(bv_sip, friday)
        if sip_abs is not None:
            sip = sip_abs / sply
    realized = None
    if mvrv and mcap and sply:
        realized = (mcap / mvrv) / sply
    comps = {
        "mvrv": (mvrv < ZONE_MVRV) if mvrv is not None else None,
        "puell": (puell < ZONE_PUELL) if puell is not None else None,
        "sip": (sip < ZONE_SIP) if sip is not None else None,
        "near_realized": ((friday_close <= ZONE_REALIZED_MULT * realized)
                          if realized is not None else None),
    }
    known = [c for c in comps.values() if c is not None]
    trues = sum(1 for c in known if c)
    unknowns = 4 - len(known)
    if trues >= 2:
        holds = True
    elif trues + unknowns < 2:
        holds = False
    else:
        holds = None
    return {"comps": comps, "zone_n": trues, "holds": holds,
            "realized": realized, "mvrv": mvrv, "puell": puell,
            "sip": sip, "age_days": age_days, "asof": fday}


# ---------------------------------------------------------------- daily premium
def daily_mean_premium(day):
    """Mean hourly (Coinbase - Binance)/Binance for one UTC day, or None.
    Best-effort: returns None when the data does not overlap."""
    try:
        bn = fetch_json(BINANCE_KLINES, timeout=30)
        bn_close = {}
        for k in bn:
            t = datetime.datetime.fromtimestamp(
                k[0] / 1000, datetime.timezone.utc)
            bn_close[t] = float(k[4])
        start = day.strftime("%Y-%m-%dT00:00:00Z")
        end = day.strftime("%Y-%m-%dT23:59:59Z")
        cb = fetch_json(f"{COINBASE_CANDLES}&start={start}&end={end}",
                        timeout=30)
        vals = []
        for c in cb:
            t = datetime.datetime.fromtimestamp(c[0], datetime.timezone.utc)
            if t.date() != day:
                continue
            b = bn_close.get(t)
            if b:
                vals.append((c[4] - b) / b * 100.0)
        if len(vals) < 12:
            return None
        return statistics.fmean(vals)
    except Exception:
        return None


# ---------------------------------------------------------------- capitulation
# STATE 3 (rounds 15-16, Dec 6, 2026). Tested rule: Binance 8h funding
# crosses neg->pos after >= 3 negative periods (win30d 72.5%, 79/109).
# Live check is the hourly Hyperliquid proxy (round 25: n=19, win30d 73.7%): funding < 0
# for >= 24 consecutive hours, then >= 0. Informational only — shorts
# crowded / washout advanced; 97.2% of tested fires printed a new low
# first. Never a buy signal; the knife state governs.

FUNDING_CACHE_MAX_AGE_H = 6


def funding_cache_path(state_path):
    return os.path.join(os.path.dirname(os.path.abspath(state_path)),
                        "funding_cache.json")


def save_funding_cache(state_path, rows, now=None):
    now = now or datetime.datetime.now(datetime.timezone.utc)
    path = funding_cache_path(state_path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump({"fetched_at": now.isoformat(), "rows": rows}, f)
    os.replace(tmp, path)


def load_funding_cache(state_path, now=None):
    """(rows, age_h) from cache, or (None, None). Age is hours since
    the successful fetch that wrote the cache."""
    now = now or datetime.datetime.now(datetime.timezone.utc)
    try:
        with open(funding_cache_path(state_path)) as f:
            data = json.load(f)
        fetched = datetime.datetime.fromisoformat(data["fetched_at"])
        rows = data["rows"]
        if not rows:
            return None, None
        return rows, (now - fetched).total_seconds() / 3600
    except (FileNotFoundError, ValueError, KeyError, TypeError):
        return None, None


def fetch_funding_history(state_path=None):
    """Hyperliquid hourly BTC funding, last FUNDING_LOOKBACK_DAYS.
    Returns (rows, source, cache_age_h): source is "live" or "cache".
    Rows sorted by time: {time_ms, rate, premium}, decimal fractions.
    On fetch failure (IncompleteRead / 429, seen Dec 6-7 2026) falls
    back to the cache next to the state file when it is younger than
    FUNDING_CACHE_MAX_AGE_H; a stale cache raises with its age named,
    so the capitulation check never silently skips on fresh data and
    never runs on stale data."""
    start_ms = int(
        (datetime.datetime.now(datetime.timezone.utc)
         - datetime.timedelta(days=FUNDING_LOOKBACK_DAYS)).timestamp() * 1000)
    try:
        rows = post_json(HL_INFO, {
            "type": "fundingHistory", "coin": "BTC", "startTime": start_ms,
        }, timeout=30)
    except Exception as e:
        if state_path is not None:
            cached, age_h = load_funding_cache(state_path)
            if cached is not None and age_h <= FUNDING_CACHE_MAX_AGE_H:
                return cached, "cache", age_h
            if cached is not None:
                raise RuntimeError(
                    f"fetch failed ({e}); funding cache stale "
                    f"({age_h:.1f}h old, limit {FUNDING_CACHE_MAX_AGE_H}h) "
                    "— capitulation not evaluated") from e
        raise
    out = [{
        "time_ms": int(r["time"]),
        "rate": float(r["fundingRate"]),
        "premium": float(r["premium"]),
    } for r in rows]
    out.sort(key=lambda r: r["time_ms"])
    if state_path is not None and out:
        try:
            save_funding_cache(state_path, out)
        except OSError:
            pass  # cache is best-effort; live rows still stand
    return out, "live", 0.0


def check_capitulation(rows):
    """Pure check over hourly funding rows (sorted by time).
    Returns dict: rate/premium of the last hour, neg_run (trailing
    consecutive negative hours, 0 when the last hour is >= 0), and
    cross = {time_ms, neg_hours} for the most recent hour with
    rate >= 0 immediately preceded by >= FUNDING_NEG_HOURS consecutive
    negative hours, else None. A gap > 1.5h breaks a run."""
    if not rows:
        return None
    run = 0
    cross = None
    prev_ms = None
    for r in rows:
        contiguous = prev_ms is not None and r["time_ms"] - prev_ms <= 1.5 * 3600_000
        if r["rate"] < 0:
            run = run + 1 if contiguous else 1
        else:
            if contiguous and run >= FUNDING_NEG_HOURS:
                cross = {"time_ms": r["time_ms"], "neg_hours": run}
            run = 0
        prev_ms = r["time_ms"]
    last = rows[-1]
    return {
        "rate": last["rate"],
        "premium": last["premium"],
        "last_ms": last["time_ms"],
        "neg_run": run,
        "cross": cross,
    }


# ---------------------------------------------------------------- hourly signal
def check_volume(klines):
    """Returns (fired, detail_ru) or (None, error). klines: Binance 1h."""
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


# ---------------------------------------------------------------- knife state
def knife_early_low(week_fri, week_low, daily):
    """Round 19 tracking: did a new low below the knife week's low
    print in the first 7 days after the Friday close? Returns dict
    {printed, low, date} — low/date of the lowest bar in the window
    (None when the window has no bars yet). Once printed, another low
    in days 8-28 is 53.3% (32/60), 60.9% (14/23) when depth < -45% —
    the 87.4% unconditional rate no longer applies."""
    window = [b for b in daily
              if week_fri < b["date"] <= week_fri + datetime.timedelta(days=7)]
    if not window:
        return {"printed": False, "low": None, "date": None}
    lowest = min(window, key=lambda b: b["low"])
    return {
        "printed": lowest["low"] < week_low,
        "low": lowest["low"],
        "date": lowest["date"].isoformat(),
    }


def another_low_rate(dd):
    """(rate_txt, deep) for the another-low probability after the
    early low printed (round 19)."""
    if dd is not None and dd < -0.45:
        return "60,9% (14 из 23, глубина ниже −45%)", True
    return "53,3% (32 из 60)", False


def intraweek_state(daily, today):
    """Current Sat-Fri week so far + today, from daily bars (the last
    bar is the in-progress day). Intraweek loc is UNTESTED as a signal
    — information only, the weekly close still decides the state."""
    fri = today + datetime.timedelta(days=(4 - today.weekday()) % 7)
    start = fri - datetime.timedelta(days=6)
    bars = [b for b in daily if start <= b["date"] <= today]
    if not bars:
        return None
    hi = max(b["high"] for b in bars)
    lo = min(b["low"] for b in bars)
    last = bars[-1]
    return {
        "week_fri": fri, "high": hi, "low": lo,
        "price": last["close"],
        "week_loc": loc_of(last["close"], hi, lo),
        "today_loc": loc_of(last["close"], last["high"], last["low"]),
        "today": last["date"],
    }


def intraweek_line(iw, knife_week_low=None):
    """(log_line, alert_context_ru) for the intraweek state."""
    vs = ""
    if knife_week_low:
        vs = (f", цена {iw['price'] / knife_week_low - 1:+.1%} к минимуму "
              f"недели ножа ${knife_week_low:,.0f}")
    log = (
        f"INTRAWEEK: week to {iw['week_fri']} loc {iw['week_loc']:.2f} "
        f"(low ${iw['low']:,.0f}, high ${iw['high']:,.0f}), today "
        f"{iw['today']} loc {iw['today_loc']:.2f}, price "
        f"${iw['price']:,.0f}{vs} (intraweek loc untested as signal)"
    )
    ru = (
        f"Текущая неделя пока: закрытие в диапазоне loc "
        f"{iw['week_loc']:.2f} (минимум ${iw['low']:,.0f}, максимум "
        f"${iw['high']:,.0f}), сегодня loc {iw['today_loc']:.2f}, цена "
        f"${iw['price']:,.0f}{vs}. Внутринедельный loc как сигнал не "
        "тестировался, это информация; состояние решает закрытие пятницы."
    )
    return log, ru


# ---------------------------------------------------------------- alert copy
def knife_alert_text(week, close, dd, loc):
    dd_txt = f"{dd:+.1%}" if dd is not None else "n/d"
    return (
        f"ALERT: KNIFE — неделя до {week:%d %b %Y}, закрытие ${close:,.0f}, "
        f"падение {dd_txt} от максимума за год, закрытие в нижней трети "
        f"диапазона (loc {loc:.2f}).\n"
        "Слабая неделя: скорее всего будет ещё один минимум ниже. По истории "
        "новый минимум за 4 недели был в 87% случаев на Binance (76 из 87) "
        "и 84% на Bitstamp (94 из 112), но это почти механика: закрытие "
        "уже у самого минимума недели. Ожидание не давало выгоды: лимит на "
        "минимуме этой недели (или покупка через 4 недели, если минимум не "
        "обновился) давал вход медианно всего на 2% дешевле, в среднем — "
        "без выгоды, а результат через 90 и 180 дней был не лучше покупки "
        "сразу (Bitstamp 2014–2026, Binance 2017–2026). Сигнал не "
        "запрещает покупать. Если покупаешь частями, следующую часть "
        "можно поставить на минимум этой недели."
    )


def daily_warning_text(day, close, loc, inside_knife=False):
    head = (
        f"ALERT: DAILY WARNING — день {day:%d %b %Y}, закрытие "
        f"${close:,.0f}, внизу диапазона (loc {loc:.2f}).\n"
    )
    if inside_knife:
        # Dec 7, 2026: daily warning fires inside a weekly knife too,
        # as information (same principle as the hourly unsuppression).
        return head + (
            "День закрылся внизу своего диапазона внутри активного ножа "
            "по закрытию пятницы. По истории после таких дней новый "
            "минимум в течение 4 недель — в 91,9% случаев (638 из 694), "
            "но в ноже это почти обычно (база 88,2%). Это информация, "
            "не новый сигнал."
        )
    return head + (
        "Нож формируется. Биткоин падает, день закрылся внизу своего "
        "диапазона. По истории после таких дней новый минимум в течение "
        "4 недель — в 91,9% случаев (638 из 694), но в ноже это почти "
        "обычно (база 88,2%). Это информация о свече, не запрет на "
        "покупку; решение — по полосе стоимости (MVRV)."
    )


def interest_alert_text(week, close, loc, zone, prem_mean, prem_day):
    fired = [k for k, v in zone["comps"].items() if v is True]
    names = "; ".join(ZONE_NAMES[k] for k in fired)
    text = (
        f"ALERT: INTEREST — неделя до {week:%d %b %Y}, закрытие "
        f"${close:,.0f}, верхняя треть диапазона (loc {loc:.2f}).\n"
        "Сильная неделя внутри зоны стоимости: неделя закрылась в "
        "верхней трети диапазона, и биткоин дешёвый по "
        f"{zone['zone_n']} проверкам из 4: {names}. "
        "Это не лучше простых покупок каждую неделю в зоне: через 180 и "
        "365 дней результат почти тот же (Bitstamp 2014–2026: медиана "
        "+50,6% и +85,5% у сигнала против +48,2% и +88,1% у покупок "
        "каждую неделю в зоне). Случаев мало (23 на Bitstamp, 11 на "
        "Binance, из 3–4 медвежьих рынков). Информация, а не отдельный "
        "сигнал на покупку."
    )
    if prem_mean is None:
        text += "\nСпрос: данные о дневной премии недоступны."
    else:
        more = "больше" if prem_mean > 0 else "меньше"
        sign = "положительная" if prem_mean > 0 else "отрицательная"
        text += (
            f"\nСпрос: американские покупатели сегодня платят {more}, "
            f"чем на Binance (дневная премия {sign}, {prem_mean:+.2f}% "
            f"за {prem_day:%d %b})."
        )
    if zone["age_days"] is not None and zone["age_days"] > ZONE_STALE_DAYS:
        text += (
            f"\nДанные зоны старые: последние данные от "
            f"{zone['asof']:%d %b %Y} ({zone['age_days']} дней давности) — "
            "перепроверь перед покупкой."
        )
    return text


def value_band_of(mvrv):
    if mvrv is None:
        return None
    if mvrv < BAND_VALUE_MAX:
        return "VALUE"
    if mvrv >= BAND_HOT_MIN:
        return "HOT"
    return "NEUTRAL"


BAND_COPY = {
    "VALUE": (
        "Биткоин в зоне стоимости: цена ниже средней цены покупки всех "
        "держателей (MVRV < 1). По истории (Bitstamp 2014–2026, закрытия "
        "пятницы) покупка в любую такую неделю через 365 дней была в плюсе "
        "в 99% случаев (86 из 87 недель), медиана +92%; через 180 дней — "
        "82%, медиана +54%. Но это всего 3 завершённых медвежьих рынка "
        "(2014–15, 2018–19, 2022–23), а внутри зоны цена может падать ещё "
        "месяцы. Подход по данным: покупать равными частями каждую неделю, "
        "пока зона держится, без ожидания нужной свечи."
    ),
    "NEUTRAL": (
        "Биткоин вышел в обычную зону (MVRV 1–2). Здесь у истории нет "
        "явного перевеса: через 365 дней в плюсе 75% недель на Bitstamp, "
        "71% на Binance. Обычный план, без усиленных докупок."
    ),
    "HOT": (
        "Биткоин дорогой (MVRV ≥ 2): цена вдвое выше средней цены покупки "
        "держателей. По истории через 365 дней медиана −3,6% (Bitstamp, "
        "в плюсе 49% недель) и −18% (Binance, 38%). Новые покупки здесь "
        "исторически не окупались; это не сигнал продавать, а повод не "
        "докупать."
    ),
}


def value_band_alert_text(week, close, mvrv, band, prev_band):
    deep = " (глубоко: MVRV < 0,8)" if mvrv < BAND_DEEP_MAX else ""
    return (
        f"ALERT: VALUE BAND — неделя до {week:%d %b %Y}, закрытие "
        f"${close:,.0f}, MVRV {mvrv:.2f}{deep}: {prev_band} → {band}.\n"
        + BAND_COPY[band]
    )


def capitulation_alert_text(cap):
    cross_dt = datetime.datetime.fromtimestamp(
        cap["cross"]["time_ms"] / 1000, datetime.timezone.utc)
    return (
        f"ALERT: CAPITULATION — фандинг BTC на Hyperliquid вышел в плюс "
        f"{cross_dt:%d %b %H:%M} UTC после {cap['cross']['neg_hours']} часов "
        f"в минусе (сейчас фандинг {cap['rate'] * 100:+.5f}%/час, премия "
        f"перпа {cap['premium'] * 100:+.3f}%).\n"
        "Капитуляция шортов — не сигнал покупать. Фандинг долго был "
        "отрицательным: шорты платили лонгам, толпа стояла в шортах. "
        "Теперь он перешёл в плюс. По истории Binance 2020–2026 после "
        "такого перехода (3 и больше отрицательных периодов по 8 часов) "
        "цена через месяц была выше в 72,5% случаев (79 из 109), "
        "медиана +4,5%. Но в 97% случаев сначала был новый минимум, "
        "типичная просадка по пути −4,3%. Это значит «шорты вымыты, "
        "дно может быть близко», а не «покупай сейчас»; решение о покупке "
        "— по полосе стоимости (MVRV). "
        "Живой чек — почасовой вариант на Hyperliquid (24+ часа в "
        "минусе): на его истории 19 случаев, цена выше через месяц в 73,7%, но выборка маленькая; правило тестировалось на "
        "8-часовом фандинге "
        "Binance, и с 2023 года эффект слабее."
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--state", default=DEFAULT_STATE)
    ap.add_argument("--test-notify", action="store_true",
                    help="send a test message through the configured notifier")
    ap.add_argument("--test-funding-chart", action="store_true",
                    help="generate the funding chart and send it through "
                         "photo_cmd with a test caption (delivery-path "
                         "test; touches no alert state)")
    ap.add_argument("--test-volume-chart", action="store_true",
                    help="generate the hourly volume chart and send it "
                         "through photo_cmd with a test caption "
                         "(delivery-path test; touches no alert state)")
    args = ap.parse_args()

    if args.test_funding_chart:
        state = load_state(args.state)
        status, chart_path = send_funding_chart(
            state,
            "Тест: график фандинга будет прикрепляться к алертам "
            "о фандинге")
        print(status)
        if chart_path:
            rel = os.path.relpath(
                chart_path, os.path.expanduser("~/workspace"))
            print(f"CHART-ATTACH: ![BTC funding, {FUNDING_CHART_DAYS}d]"
                  f"(sandbox://workspace/{rel})")
        return 0 if status.startswith("CHART SENT") else 1

    if args.test_volume_chart:
        state = load_state(args.state)
        status, chart_path = send_volume_chart(
            state,
            "Тест: график почасового объёма покупок будет "
            "прикрепляться к алертам об объёме")
        print(status)
        if chart_path:
            rel = os.path.relpath(
                chart_path, os.path.expanduser("~/workspace"))
            print(f"CHART-ATTACH: ![BTC volume, {VOLUME_CHART_HOURS}h]"
                  f"(sandbox://workspace/{rel})")
        return 0 if status.startswith("CHART SENT") else 1

    today_utc = datetime.datetime.now(datetime.timezone.utc).date()
    yesterday = today_utc - datetime.timedelta(days=1)

    # --- daily bars first: everything else depends on them.
    try:
        daily = fetch_daily_bars()
    except Exception as e:
        print(f"ERROR: could not fetch daily bars: {e}")
        return 1
    if not daily:
        print("ERROR: no daily bars returned")
        return 1
    closes = [b["close"] for b in daily]
    last_day = daily[-1]["date"]
    # Last completed UTC day must be present; the last bar is the
    # in-progress day. If yesterday's bar is missing, the data is stale.
    last_completed_idx = None
    for i, b in enumerate(daily):
        if b["date"] <= yesterday:
            last_completed_idx = i
    if last_completed_idx is None or daily[last_completed_idx]["date"] < yesterday:
        print(
            f"PROVISIONAL: latest completed day {yesterday} not published "
            f"yet (last daily bar {last_day}); weekly/daily states not "
            "evaluated, state untouched"
        )
        return 0

    weekly = build_weekly(daily)
    # Only completed weeks: a week labelled by a Friday counts once that
    # Friday is past.
    weekly = [w for w in weekly if w["week"] < today_utc]
    if not weekly:
        print("ERROR: no completed weekly bars")
        return 1
    # Provisional guard (mirror stocks rule 9): the latest completed
    # week must have a bar dated exactly on its Friday. Without it the
    # weekly bar silently reuses an earlier close.
    latest_week = weekly[-1]
    if not latest_week["has_friday"]:
        print(
            f"PROVISIONAL: latest Friday {latest_week['week']} close not "
            "published yet (no daily bar on that Friday); weekly/daily "
            "states not evaluated, state untouched"
        )
        return 0
    week_gate(weekly, daily, closes)

    state = load_state(args.state)

    # --- value zone (best-effort; failure skips the interest state only)
    zone_data = None
    try:
        zone_data = fetch_zone_data()
    except Exception as e:
        print(f"ZONE UNAVAILABLE: could not fetch zone data: {e}")

    # --- capitulation (STATE 3, best-effort; failure skips it only).
    # Informational: fires once per funding cross, never on a stale one.
    cap = None
    fire_capitulation = False
    funding_source = ""
    try:
        funding_rows, source, cache_age_h = fetch_funding_history(args.state)
        cap = check_capitulation(funding_rows)
        if source == "cache":
            funding_source = f" (cache, {cache_age_h:.1f}h old)"
            print(f"FUNDING CACHE: live fetch failed, using cache "
                  f"{cache_age_h:.1f}h old (limit "
                  f"{FUNDING_CACHE_MAX_AGE_H}h)")
    except Exception as e:
        print(f"FUNDING UNAVAILABLE: could not fetch funding history: {e}")
    if cap is not None:
        cross = cap["cross"]
        if cross is None:
            cross_txt = f"no cross after >={FUNDING_NEG_HOURS}h negative in lookback"
        else:
            cross_dt = datetime.datetime.fromtimestamp(
                cross["time_ms"] / 1000, datetime.timezone.utc)
            age_h = (datetime.datetime.now(datetime.timezone.utc).timestamp()
                     - cross["time_ms"] / 1000) / 3600
            cross_txt = (
                f"last cross {cross_dt:%d %b %H:%M} UTC after "
                f"{cross['neg_hours']}h negative ({age_h:.0f}h ago)"
            )
            if state.get("capitulation_last_cross") != cross_dt.isoformat() \
                    and age_h <= FUNDING_CROSS_MAX_AGE_H:
                fire_capitulation = True
            # Record even a stale cross as seen: it must never fire late.
            state["capitulation_last_cross"] = cross_dt.isoformat()
        print(
            f"FUNDING: {cap['rate'] * 100:+.5f}%/hr, premium "
            f"{cap['premium'] * 100:+.3f}%, negative run {cap['neg_run']}h, "
            f"{cross_txt}{funding_source}"
        )

    # --- weekly knife episode, derived from the data.
    # The episode is the gate-run: it starts at a loc33 week, stays
    # active while the gate holds at weekly closes, ends when the gate
    # clears OR a weekly close prints loc > 0.67. The alert fires once
    # per loc33 RUN (round 11 first-completion counting: a run of
    # consecutive loc33 weeks counts once) — the alert identity is the
    # first week of the LAST loc33 run inside the current gate-run, so
    # a new run after a break (e.g. the Dec 4 week after the Nov 27
    # loc 0.51 week) is a new alert, while the episode lasts for
    # the whole gate-run.
    latest_i = len(weekly) - 1
    b = latest_i
    while b >= 0 and weekly[b]["gate"] and weekly[b]["loc"] <= 0.67:
        b -= 1
    # Gate-run = weeks b+1..latest_i (all gate True, loc <= 0.67).
    # Last loc33 week at or before the latest week, inside the run:
    j = latest_i
    while j > b and weekly[j]["loc"] >= 0.33:
        j -= 1
    if j <= b:
        # No loc33 week in the gate-run: no confirmed episode.
        episode_active = False
        ep_start = None
    else:
        # Walk back to the start of that loc33 run.
        k = j
        while k > b and weekly[k - 1]["loc"] < 0.33:
            k -= 1
        episode_active = True
        ep_start = k
    ep_week = weekly[ep_start]["week"] if episode_active else None

    # --- interest: latest week loc > 0.67 AND zone holds. Run start is
    # found by walking back over consecutive qualifying weeks.
    interest_week = weekly[latest_i]
    interest_qualifies = False
    interest_zone = None
    interest_run_start = None
    if interest_week["loc"] > 0.67 and zone_data is not None:
        cm, bv_sip = zone_data
        z = zone_asof(cm, bv_sip, interest_week["week"],
                      interest_week["close"])
        if z is not None and z["holds"] is True:
            interest_qualifies = True
            interest_zone = z
            interest_run_start = latest_i
            j = latest_i - 1
            while j >= 0 and j >= latest_i - 12:
                zj = zone_asof(cm, bv_sip, weekly[j]["week"],
                               weekly[j]["close"])
                if weekly[j]["loc"] > 0.67 and zj is not None \
                        and zj["holds"] is True:
                    interest_run_start = j
                    j -= 1
                else:
                    break

    # --- daily warning run, derived from the data: walk back from the
    # last completed day while gate + loc33 hold.
    last_idx = last_completed_idx
    j = last_idx
    while j >= 0 and j >= last_idx - 90:
        g = knife_gate_at(closes, j)
        if g is None or not g[0]:
            break
        if loc_of(daily[j]["close"], daily[j]["high"], daily[j]["low"]) < 0.33:
            j -= 1
        else:
            break
    daily_run_start = daily[j + 1]["date"] if j + 1 <= last_idx else None
    daily_run_active = daily_run_start is not None

    # --- decide what fires (state changes are saved only at the end)
    alerted_this_run = False
    knife_line = ""
    if episode_active:
        knife_line = (
            f"KNIFE: episode active since {ep_week} "
            f"(loc {weekly[ep_start]['loc']:.2f}, "
            f"dd {weekly[ep_start]['dd']:+.1%}, "
            f"close ${weekly[ep_start]['close']:,.0f})"
        )
    else:
        knife_line = (
            f"KNIFE: no episode (latest week loc "
            f"{interest_week['loc']:.2f}, gate {interest_week['gate']})"
        )

    # Early-low tracking (round 19): once the predicted new low has
    # printed in week 1, another low is 53.3% / 60.9% deep, not 87%.
    early = None
    if episode_active:
        kw = weekly[ep_start]
        early = knife_early_low(kw["week"], kw["low"], daily)
        state["knife_early_low"] = {
            "week": kw["week"].isoformat(), "week_low": kw["low"],
            **early,
        }
        if early["printed"]:
            rate_txt, _ = another_low_rate(kw["dd"])
            knife_line += (
                f"; early low printed {early['date']} "
                f"${early['low']:,.0f} below week low ${kw['low']:,.0f} "
                f"— another low {rate_txt}"
            )
        else:
            knife_line += "; early low not printed yet"
    else:
        state["knife_early_low"] = None

    # Intraweek state (untested as signal; printed every run and
    # carried in hourly alert context so the week is not a black box
    # between Friday closes).
    iw = intraweek_state(daily, today_utc)
    iw_log, iw_ru = ("", "")
    if iw is not None:
        iw_log, iw_ru = intraweek_line(
            iw, weekly[ep_start]["low"] if episode_active else None)

    # Interest outranks knife: a loc67 week ends the episode.
    fire_interest = False
    if interest_qualifies:
        run_week = weekly[interest_run_start]["week"]
        if state.get("interest_run_start") != run_week.isoformat():
            fire_interest = True
        state["interest_run_start"] = run_week.isoformat()
        state["interest_last_week"] = interest_week["week"].isoformat()
        state["knife_episode_active"] = False
        state["knife_episode_start"] = None
        episode_active = False
    else:
        state["interest_run_start"] = None
        if zone_data is None:
            print("INTEREST: not evaluated (zone unavailable)")
        else:
            zl = zone_asof(zone_data[0], zone_data[1],
                           interest_week["week"], interest_week["close"])
            zn = f"{zl['zone_n']}/4" if zl is not None else "n/d"
            print(
                f"INTEREST: not firing (week loc "
                f"{interest_week['loc']:.2f}, zone {zn})"
            )

    # --- VALUE BAND (Dec 9, 2026 audit): MVRV band at the latest
    # Friday close. One alert per band change; first run is silent.
    fire_band = False
    band_info = None
    if zone_data is not None:
        zb = zone_asof(zone_data[0], zone_data[1], interest_week["week"],
                       interest_week["close"])
        mv = zb["mvrv"] if zb is not None else None
        band = value_band_of(mv)
        if band is None:
            print("VALUE BAND: not evaluated (MVRV unavailable)")
        else:
            prev_band = state.get("value_band")
            deep = " DEEP" if mv < BAND_DEEP_MAX else ""
            print(f"VALUE BAND: {band}{deep} (MVRV {mv:.3f} asof "
                  f"{zb['asof']}, week {interest_week['week']}; "
                  f"previous {prev_band or 'none'})")
            if prev_band is None:
                print("VALUE BAND: first run, band recorded, no alert")
            elif prev_band != band:
                fire_band = True
                band_info = (interest_week["week"], interest_week["close"],
                             mv, band, prev_band)
            state["value_band"] = band
    else:
        print("VALUE BAND: not evaluated (zone unavailable)")

    fire_knife = False
    if episode_active:
        if state.get("knife_episode_start") != ep_week.isoformat():
            fire_knife = True
        state["knife_episode_active"] = True
        state["knife_episode_start"] = ep_week.isoformat()
    else:
        state["knife_episode_active"] = False
        state["knife_episode_start"] = None
    print(knife_line)
    if iw_log:
        print(iw_log)

    # Daily warning: fires on a new run of qualifying days, including
    # inside an active weekly knife episode (Dec 7, 2026: information
    # flow is not suppressed; copy carries the knife context).
    fire_daily = False
    if daily_run_active:
        prev = state.get("daily_warning_run")
        same_run = False
        if prev:
            try:
                prev_d = datetime.date.fromisoformat(prev)
                same_run = (daily_run_start <= prev_d
                            <= daily[last_idx]["date"])
            except ValueError:
                same_run = False
        if not same_run:
            fire_daily = True
        state["daily_warning_run"] = daily_run_start.isoformat()
        print(
            f"DAILY: warning run since {daily_run_start} "
            f"(last day {daily[last_idx]['date']}, loc "
            f"{loc_of(daily[last_idx]['close'], daily[last_idx]['high'], daily[last_idx]['low']):.2f})"
        )
    else:
        state["daily_warning_run"] = None
        print("DAILY: no warning run")

    # --- hourly premium + volume (the live rule, unchanged)
    try:
        cb = float(fetch_json(COINBASE_TICKER, timeout=20)["price"])
        bn = float(fetch_json(BINANCE_TICKER, timeout=20)["price"])
    except Exception as e:
        print(f"ERROR: could not fetch prices: {e}")
        return 1

    premium = (cb - bn) / bn * 100.0
    state["last_premiums"] = (state["last_premiums"] + [round(premium, 4)])[-3:]

    if premium > 0:
        state["consecutive"] += 1
    else:
        state["consecutive"] = 0
        state["alerted"] = False

    streak = state["consecutive"]
    # No gating (Dec 7, 2026): the hourly signal fires inside a knife
    # too; the knife only adds a context line and forbids buy language.
    knife_context = ""
    if episode_active and early is not None and early["printed"]:
        rate_txt, _ = another_low_rate(weekly[ep_start]["dd"])
        knife_context = (
            "\nНож по закрытию пятницы активен, но предсказанный "
            f"минимум уже напечатался {early['date']} "
            f"(${early['low']:,.0f}). Ещё один минимум ниже по истории "
            f"— {rate_txt}, не 87%. Это информация, не подтверждение "
            "разворота."
        )
    elif episode_active:
        knife_context = (
            "\nНож по закрытию пятницы всё ещё активен, это информация, "
            "не подтверждение разворота."
        )
    elif daily_run_active:
        knife_context = (
            "\nНож формируется по дневным закрытиям, это информация, "
            "не подтверждение разворота."
        )
    if iw_ru:
        knife_context += "\n" + iw_ru

    if streak >= ALERT_STREAK and not state["alerted"]:
        state["alerted"] = True
        alerted_this_run = True
        vals = ", ".join(f"{p:+.3f}%" for p in state["last_premiums"])
        alert = (
            f"ALERT: PREMIUM — Coinbase premium в плюсе {streak} часа подряд "
            f"({vals}) — в США платят дороже, чем на Binance. "
            f"Coinbase ${cb:,.0f} vs Binance ${bn:,.0f} "
            f"(премия {premium:+.3f}%)."
            f"{knife_context}\n"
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

    # Volume: reuse the hourly klines (limit 72 covers the 24h baseline
    # and the daily-mean premium window).
    klines = None
    try:
        klines = fetch_json(BINANCE_KLINES, timeout=30)
    except Exception as e:
        print(f"VOLUME ERROR: could not fetch klines: {e}")
    fired = None
    detail = ""
    if klines is not None:
        fired, detail = check_volume(klines)
    if fired is None:
        print(f"VOLUME ERROR: {detail}")
    elif fired and not state["volume_alerted"]:
        state["volume_alerted"] = True
        alerted_this_run = True
        alert = (
            f"ALERT: BUY VOLUME — большие объёмы покупок на Binance: {detail}."
            f"{knife_context}\n"
            "По истории один такой час объёма давал строгий разворот за "
            "72 часа в 42,7% случаев — это информация о потоке покупок, "
            "не подтверждение разворота.\n"
            f"Контекст — премия сейчас {premium:+.3f}%, стрик {streak}ч. "
            f"{prob_line(streak)}\n"
            f"{table_text(streak)}"
        )
        print(alert)
        print(notify(state, alert))
        # Volume chart follows the text alert on both channels
        # (Dec 7, 2026). Text first, always: chart failure never
        # blocks it. Alert hour pinned by open time so an hour
        # boundary during generation cannot shift the highlight.
        caption = (
            f"Объём покупок BTC: {detail}. График почасового объёма "
            f"за {VOLUME_CHART_HOURS} часа (Binance taker-buy): "
            "красный столбец — час алерта, пунктир — порог 2× "
            "среднего за предыдущие 24 часа."
        )
        status, chart_path = send_volume_chart(
            state, caption, alert_open_ms=klines[-2][0])
        print(status)
        if chart_path:
            rel = os.path.relpath(
                chart_path, os.path.expanduser("~/workspace"))
            print(f"CHART-ATTACH: ![BTC volume, {VOLUME_CHART_HOURS}h]"
                  f"(sandbox://workspace/{rel})")
    elif fired:
        print(f"VOLUME OK (still elevated, already alerted): {detail}.")
    else:
        state["volume_alerted"] = False
        print(f"VOLUME OK: {detail}.")

    # --- emit the state alerts (after the hourly evaluation, so a
    # fetch failure above aborts before anything is sent or saved)
    if fire_knife:
        alert = knife_alert_text(ep_week, weekly[ep_start]["close"],
                                 weekly[ep_start]["dd"],
                                 weekly[ep_start]["loc"])
        print(alert)
        print(notify(state, alert))
        alerted_this_run = True
    if fire_daily:
        d = daily[last_idx]
        alert = daily_warning_text(
            d["date"], d["close"],
            loc_of(d["close"], d["high"], d["low"]),
            inside_knife=episode_active)
        print(alert)
        print(notify(state, alert))
        alerted_this_run = True
    if fire_interest:
        prem_mean = daily_mean_premium(yesterday)
        alert = interest_alert_text(
            interest_week["week"], interest_week["close"],
            interest_week["loc"], interest_zone, prem_mean, yesterday)
        print(alert)
        print(notify(state, alert))
        alerted_this_run = True
    if fire_band:
        alert = value_band_alert_text(*band_info)
        print(alert)
        print(notify(state, alert))
        alerted_this_run = True
    if fire_capitulation:
        alert = capitulation_alert_text(cap)
        print(alert)
        print(notify(state, alert))
        alerted_this_run = True
        # Funding chart follows the text alert on both channels (Dec 6,
        # 2026). Text first, always: chart failure never blocks it.
        caption = (
            f"Капитуляция шортов: фандинг BTC вышел в плюс после "
            f"{cap['cross']['neg_hours']}ч в минусе. График фандинга за "
            f"{FUNDING_CHART_DAYS} дней (Hyperliquid, по часам): красное — "
            "шорты платят, зелёное — лонги платят."
        )
        status, chart_path = send_funding_chart(state, caption)
        print(status)
        if chart_path:
            # The hourly job includes this line in its chat report so
            # the image posts with the alert there too.
            rel = os.path.relpath(
                chart_path, os.path.expanduser("~/workspace"))
            print(f"CHART-ATTACH: ![BTC funding, {FUNDING_CHART_DAYS}d]"
                  f"(sandbox://workspace/{rel})")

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
