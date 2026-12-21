#!/usr/bin/env python3
"""BTC funding-rate chart (Hyperliquid, hourly) — eyeball aid for STATE 3.

Draws hourly BTC funding as green/red bars around a bold zero line, with
the standard baseline (+0.00125%/hr) dashed and capitulation crossings
marked. A crossing uses the exact live rule from watch.py: funding < 0
for >= 24 consecutive hours, then >= 0 (a gap > 1.5h breaks a run).

Data source: Hyperliquid info API `fundingHistory` (keyless, hourly) —
the same feed the capitulation alert runs on, so chart and alert agree.
The tested rule (round 15, win30d 70.6%) is Binance 8h funding; Binance
fapi is geo-blocked from this VM and data.binance.vision dumps (8h,
since 2019) are the long-history alternative for multi-year views. The
chart is for seeing how funding moves; the alert states are the
decision layer (knife governs; capitulation is context, not a buy
signal — 96.3% of tested fires printed a new low first).

Usage:
    python3 scripts/funding_chart.py [--days 60] [--out PATH]

Prints a one-line summary: current funding, current streak, last
capitulation crossing in the window.
"""

import argparse
import datetime
import json
import os
import sys
import urllib.request

HL_INFO = "https://api.hyperliquid.xyz/info"
BASELINE_PCT = 0.00125  # standard funding, %/hr (0.01% per 8h)
NEG_HOURS = 24  # same threshold as watch.py FUNDING_NEG_HOURS
DEFAULT_OUT = os.path.expanduser("~/.cache/alert-crypto-uptrend/btc-funding-chart.png")


def post_json(url, payload, timeout=30):
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={
            "Content-Type": "application/json",
            "User-Agent": "alert-crypto-uptrend/1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def fetch_funding(days):
    """Hourly BTC funding for the last `days`, oldest first.
    The API caps each response at 500 rows, so page forward by startTime.
    Returns [{time_ms, rate_pct}] with rate in %/hr."""
    now = datetime.datetime.now(datetime.timezone.utc)
    start_ms = int((now - datetime.timedelta(days=days)).timestamp() * 1000)
    by_time = {}
    cursor = start_ms
    for _ in range(50):  # safety bound; 60d needs 3 pages
        rows = post_json(HL_INFO, {
            "type": "fundingHistory", "coin": "BTC", "startTime": cursor,
        })
        if not rows:
            break
        for r in rows:
            by_time[int(r["time"])] = float(r["fundingRate"]) * 100.0
        last_ms = max(int(r["time"]) for r in rows)
        if last_ms <= cursor or len(rows) < 500:
            break
        cursor = last_ms + 1
    out = [{"time_ms": t, "rate_pct": by_time[t]} for t in sorted(by_time)]
    return [r for r in out if r["time_ms"] >= start_ms]


def find_crosses(rows):
    """All capitulation crossings in the window, watch.py rule:
    >= NEG_HOURS consecutive negative hours, then >= 0; gap > 1.5h
    breaks a run. Returns [{time_ms, neg_hours}]."""
    crosses = []
    run = 0
    prev_ms = None
    for r in rows:
        contiguous = prev_ms is not None and r["time_ms"] - prev_ms <= 1.5 * 3600_000
        if r["rate_pct"] < 0:
            run = run + 1 if contiguous else 1
        else:
            if contiguous and run >= NEG_HOURS:
                crosses.append({"time_ms": r["time_ms"], "neg_hours": run})
            run = 0
        prev_ms = r["time_ms"]
    return crosses


def trailing_streak(rows):
    """(sign, hours) of the current same-sign run at the end of rows.
    sign is 'neg' or 'pos' (zero counts as pos, matching watch.py)."""
    if not rows:
        return ("pos", 0)
    neg = rows[-1]["rate_pct"] < 0
    hours = 0
    prev_ms = None
    for r in reversed(rows):
        if (r["rate_pct"] < 0) != neg:
            break
        if prev_ms is not None and prev_ms - r["time_ms"] > 1.5 * 3600_000:
            break
        hours += 1
        prev_ms = r["time_ms"]
    return ("neg" if neg else "pos", hours)


def draw(rows, crosses, days, out_path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt

    times = [datetime.datetime.fromtimestamp(r["time_ms"] / 1000,
                                             datetime.timezone.utc)
             for r in rows]
    rates = [r["rate_pct"] for r in rows]
    colors = ["#1a9850" if v >= 0 else "#d73027" for v in rates]

    sign, streak_h = trailing_streak(rows)
    cur = rates[-1]
    streak_txt = (f"{streak_h}h negative streak" if sign == "neg"
                  else f"{streak_h}h at/above zero")
    if sign == "neg" and streak_h >= NEG_HOURS:
        state_txt = "capitulation-watch: cross would fire the marker"
    elif crosses and (rows[-1]["time_ms"] - crosses[-1]["time_ms"]) <= 48 * 3600_000:
        state_txt = "capitulation cross within last 48h (context, not a buy signal)"
    else:
        state_txt = "no capitulation cross active"

    fig, ax = plt.subplots(figsize=(13, 6.5), dpi=150)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")

    ax.bar(times, rates, width=1 / 24, color=colors, linewidth=0)
    ax.axhline(0, color="black", linewidth=2.2)
    ax.axhline(BASELINE_PCT, color="#555555", linewidth=1.2,
               linestyle=(0, (5, 4)))
    ax.text(times[0], BASELINE_PCT, "  baseline +0.00125%/hr",
            va="bottom", ha="left", fontsize=11, color="#555555")

    lo, hi = min(min(rates), 0.0), max(max(rates), BASELINE_PCT)
    pad = 0.18 * (hi - lo if hi > lo else BASELINE_PCT)
    ax.set_ylim(lo - pad, hi + pad * 1.6)

    for c in crosses:
        ct = datetime.datetime.fromtimestamp(c["time_ms"] / 1000,
                                             datetime.timezone.utc)
        ax.axvline(ct, color="#762a83", linewidth=1.6, alpha=0.85)
        ax.annotate(
            f"capitulation cross\n{ct:%d %b} ({c['neg_hours']}h neg)",
            xy=(ct, hi + pad * 1.45), fontsize=11, color="#762a83",
            ha="center", va="top", fontweight="bold",
        )

    ax.set_title(
        f"BTC funding (Hyperliquid, hourly) — last {days}d\n"
        f"now {cur:+.5f}%/hr · {streak_txt} · {state_txt}",
        fontsize=16, fontweight="bold", loc="left",
    )
    ax.set_ylabel("funding %/hr\n(green: longs pay · red: shorts pay)",
                  fontsize=12)
    ax.tick_params(labelsize=12)
    ax.xaxis.set_major_locator(mdates.DayLocator(interval=7))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    ax.xaxis.set_minor_locator(mdates.DayLocator(interval=1))
    ax.grid(axis="y", color="#dddddd", linewidth=0.7)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    fig.tight_layout()
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    fig.savefig(out_path)
    plt.close(fig)
    return sign, streak_h


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--days", type=int, default=60)
    ap.add_argument("--out", default=DEFAULT_OUT)
    args = ap.parse_args()

    try:
        rows = fetch_funding(args.days)
    except Exception as e:  # network/API failure: say so, write nothing
        print(f"FUNDING CHART UNAVAILABLE: {e}", file=sys.stderr)
        return 1
    if not rows:
        print("FUNDING CHART UNAVAILABLE: no rows returned", file=sys.stderr)
        return 1

    crosses = find_crosses(rows)
    sign, streak_h = draw(rows, crosses, args.days, args.out)

    cur = rows[-1]["rate_pct"]
    streak_txt = (f"{streak_h}h negative" if sign == "neg"
                  else f"{streak_h}h at/above zero")
    if crosses:
        ct = datetime.datetime.fromtimestamp(
            crosses[-1]["time_ms"] / 1000, datetime.timezone.utc)
        cross_txt = (f"last capitulation cross {ct:%Y-%m-%d %H:%M} UTC "
                     f"after {crosses[-1]['neg_hours']}h negative")
    else:
        cross_txt = f"no capitulation cross in last {args.days}d"
    print(f"BTC funding {cur:+.5f}%/hr, streak {streak_txt}, "
          f"{cross_txt}; chart: {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
