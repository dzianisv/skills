#!/usr/bin/env python3
"""BTC hourly taker-buy volume chart (Binance) — aid for volume alerts.

Draws the last 72 completed hours of Binance BTCUSDT taker-buy volume
(kline field 9, the exact series watch.py's volume rule reads), the
alert hour highlighted, the 2x previous-24h-mean threshold for that
hour as a dashed line, and the hourly close price overlaid.

Usage:
    python3 scripts/volume_chart.py [--hours 72] [--out PATH]
                                    [--alert-open-ms MS]

--alert-open-ms pins the highlighted hour to the alert hour watch.py
fired on (its kline open time), so a chart generated across an hour
boundary still shows the hour that fired. Without it, the last
completed hour is highlighted.

Prints a one-line summary: alert hour, taker-buy volume, multiple of
the previous-24h mean, threshold, price open -> close.
"""

import argparse
import datetime
import json
import os
import statistics
import sys
import time
import urllib.request

BINANCE_KLINES = "https://data-api.binance.vision/api/v3/klines"
DEFAULT_OUT = os.path.expanduser("~/.cache/alert-crypto-uptrend/btc-volume-chart.png")
MULTIPLE = 2.0  # same threshold as watch.py VOLUME_MULTIPLE
BASELINE_HOURS = 24


def fetch_klines(limit, end_ms=None):
    url = f"{BINANCE_KLINES}?symbol=BTCUSDT&interval=1h&limit={limit}"
    if end_ms is not None:
        url += f"&endTime={end_ms}"
    req = urllib.request.Request(
        url, headers={"User-Agent": "alert-crypto-uptrend/1.0"})
    last = None
    for i in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception as e:  # truncated reads seen Dec 6-7, 2026
            last = e
            if i < 2:
                time.sleep(5 * (i + 1))
    raise last


def select_window(klines, hours, alert_open_ms):
    """(display_klines, alert_kline, baseline_mean) for the chart.

    With alert_open_ms, klines were fetched ending at that hour, so it
    is the last row and already completed. Without it, the last row is
    the in-progress hour and is dropped. Baseline is the 24 completed
    hours before the alert hour — watch.py's exact baseline.
    """
    if alert_open_ms is not None:
        completed = [k for k in klines if int(k[0]) <= alert_open_ms]
    else:
        completed = klines[:-1]
    if len(completed) < BASELINE_HOURS + 1:
        raise ValueError(
            f"only {len(completed)} completed klines, "
            f"need {BASELINE_HOURS + 1}")
    alert = completed[-1]
    if alert_open_ms is not None and int(alert[0]) != alert_open_ms:
        raise ValueError(f"alert hour {alert_open_ms} not in fetched klines")
    baseline = completed[-BASELINE_HOURS - 1:-1]
    mean_buy = statistics.fmean(float(k[9]) for k in baseline)
    return completed[-hours:], alert, mean_buy


def draw(display, alert, mean_buy, hours, out_path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt

    times = [datetime.datetime.fromtimestamp(int(k[0]) / 1000,
                                             datetime.timezone.utc)
             for k in display]
    vols = [float(k[9]) for k in display]
    closes = [float(k[4]) for k in display]
    alert_ms = int(alert[0])
    colors = ["#d73027" if int(k[0]) == alert_ms else "#4575b4"
              for k in display]
    buy_vol = float(alert[9])
    threshold = MULTIPLE * mean_buy
    multiple = buy_vol / mean_buy if mean_buy else float("nan")
    alert_dt = datetime.datetime.fromtimestamp(alert_ms / 1000,
                                               datetime.timezone.utc)

    fig, ax = plt.subplots(figsize=(13, 6.5), dpi=150)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    ax.bar(times, vols, width=1 / 24, color=colors, linewidth=0)
    ax.axhline(threshold, color="#d73027", linewidth=1.6,
               linestyle=(0, (5, 4)))
    ax.axhline(mean_buy, color="#555555", linewidth=1.0,
               linestyle=(0, (2, 3)))
    ax.text(times[0], threshold,
            f"  порог 2× среднего за 24ч: {threshold:,.0f} BTC",
            va="bottom", ha="left", fontsize=11, color="#d73027")
    ax.text(times[0], mean_buy,
            f"  среднее за 24ч до алерта: {mean_buy:,.0f} BTC",
            va="bottom", ha="left", fontsize=11, color="#555555")
    ax.annotate(
        f"час алерта {alert_dt:%d %b %H:%M} UTC\n"
        f"{buy_vol:,.0f} BTC = {multiple:.2f}× среднего",
        xy=(alert_dt, buy_vol), xytext=(-170, 28),
        textcoords="offset points", fontsize=12, color="#d73027",
        fontweight="bold",
        arrowprops={"arrowstyle": "->", "color": "#d73027"})
    ax.set_ylim(0, max(max(vols), threshold) * 1.18)
    ax.set_ylabel("объём покупок taker-buy, BTC/час", fontsize=12)
    ax.tick_params(labelsize=12)
    ax.xaxis.set_major_locator(mdates.HourLocator(interval=12))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b %H:%M"))
    ax.grid(axis="y", color="#dddddd", linewidth=0.7)
    ax.set_axisbelow(True)
    for spine in ("top",):
        ax.spines[spine].set_visible(False)

    ax2 = ax.twinx()
    ax2.plot(times, closes, color="#1a9850", linewidth=1.8)
    ax2.set_ylabel("цена закрытия, USDT", fontsize=12, color="#1a9850")
    ax2.tick_params(labelsize=12, colors="#1a9850")
    ax2.spines["top"].set_visible(False)

    ax.set_title(
        f"BTC: почасовой объём покупок (Binance taker-buy), {hours}ч\n"
        f"час алерта {alert_dt:%d %b %H:%M} UTC: {buy_vol:,.0f} BTC "
        f"({multiple:.2f}× среднего за 24ч), "
        f"цена {float(alert[1]):,.0f} → {float(alert[4]):,.0f}",
        fontsize=14, fontweight="bold", loc="left")
    fig.tight_layout()
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    fig.savefig(out_path)
    plt.close(fig)
    return multiple, threshold


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--hours", type=int, default=72)
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--alert-open-ms", type=int, default=None,
                    help="open time (ms) of the alert hour to highlight")
    args = ap.parse_args()

    # Display window + 24h baseline + in-progress hour headroom.
    limit = args.hours + BASELINE_HOURS + 2
    end_ms = (args.alert_open_ms + 3600_000 - 1
              if args.alert_open_ms is not None else None)
    try:
        klines = fetch_klines(limit, end_ms=end_ms)
        display, alert, mean_buy = select_window(
            klines, args.hours, args.alert_open_ms)
        multiple, threshold = draw(
            display, alert, mean_buy, args.hours, args.out)
    except Exception as e:
        print(f"VOLUME CHART UNAVAILABLE: {e}", file=sys.stderr)
        return 1
    alert_dt = datetime.datetime.fromtimestamp(
        int(alert[0]) / 1000, datetime.timezone.utc)
    print(f"BTC volume alert hour {alert_dt:%Y-%m-%d %H:%M} UTC: "
          f"{float(alert[9]):,.0f} BTC taker-buy = {multiple:.2f}x "
          f"previous-24h mean {mean_buy:,.0f} BTC "
          f"(threshold {threshold:,.0f}), price "
          f"${float(alert[1]):,.0f} -> ${float(alert[4]):,.0f}; "
          f"chart: {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
