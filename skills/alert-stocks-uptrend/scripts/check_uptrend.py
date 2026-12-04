#!/usr/bin/env python3
"""Daily check for the alert-stocks-uptrend skill.

Rule (backtested Dec 4, 2026, SPY 1993-2026 + QQQ 1999-2026, Yahoo Finance):
- BUY/RESUME: first weekly close above the 30-week SMA after at least one
  prior weekly close below it. Volume is NOT a condition — the volume ratio
  (this week vs the 12-week average) is printed as a side note only.
  Backtested Dec 4, 2026: the no-filter reclaim is 50.4% combined
  (SPY 52.7%, QQQ 46.9%) for "no new low in 4 weeks AND higher close after
  4 weeks"; the volume-filtered variant was 57.8% combined but is not the
  rule (user decision Dec 5, 2026). NO rule reached 75% — never present
  this signal as a 75%+ confirmation.
- PAUSE: 30-week MA slope (10w) turning negative with price below the MA
  (Weinstein Stage 4). The book's rule, not backtested here.

Only the latest COMPLETED week (Friday close) is evaluated. A mid-week
poke above the MA is not a signal (Nov 9, 2026 SPY retest trap).

Usage:
  python3 check_uptrend.py [--tickers VOO QQQ] [--state PATH]
Prints one line per ticker: SIGNAL | PAUSE | QUIET, with close, 30-week
MA and volume ratio. Exit 0 when the check ran; exit 1 when the data
fetch failed (state untouched — never alert on stale data).
State: JSON at --state (default ~/.cache/alert-stocks-uptrend/state.json),
per ticker the last alerted signal week and the last stage.
"""
import argparse
import datetime
import json
import os
import sys

import pandas as pd
import yfinance as yf

DEFAULT_STATE = os.path.expanduser("~/.cache/alert-stocks-uptrend/state.json")


def load_daily(ticker):
    df = yf.download(ticker, period="3y", auto_adjust=False, progress=False)
    if df is None or df.empty:
        raise RuntimeError(f"no data downloaded for {ticker}")
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df = df.tz_localize(None) if getattr(df.index, "tz", None) else df
    return df[["Adj Close", "Volume"]].copy()


def weekly(daily):
    w = pd.DataFrame({
        "close": daily["Adj Close"].resample("W-FRI").last(),
        "volume": daily["Volume"].resample("W-FRI").sum(),
    }).dropna()
    return w


def check_ticker(ticker, state):
    daily = load_daily(ticker)
    w = weekly(daily)
    # Only completed weeks: a week labelled by a Friday counts once that
    # Friday is past. (Run on Friday itself still sees the prior week.)
    today = datetime.date.today()
    w = w[w.index.date < today]
    if len(w) < 43:  # 30w MA + 12w volume average + 1 prior week
        raise RuntimeError(f"not enough weekly bars for {ticker}: {len(w)}")
    close = w["close"]
    volume = w["volume"]
    ma30 = close.rolling(30).mean()
    slope10 = float(ma30.iloc[-1] / ma30.iloc[-11] - 1.0)
    vol_avg12 = float(volume.iloc[-13:-1].mean())
    vol_ratio = float(volume.iloc[-1] / vol_avg12)

    last_close = float(close.iloc[-1])
    last_ma = float(ma30.iloc[-1])
    prev_close = float(close.iloc[-2])
    prev_ma = float(ma30.iloc[-2])
    week = w.index[-1].date().isoformat()

    reclaim = last_close > last_ma and prev_close <= prev_ma
    # Volume is a side note only (user decision Dec 5, 2026): reported
    # via vol_ratio, never a condition on the signal.
    above = last_close > last_ma
    if above and slope10 > 0:
        stage = "stage-2"
    elif not above and slope10 < 0:
        stage = "stage-4"
    else:
        stage = "transition"

    tstate = state.get(ticker, {})
    verdict = "QUIET"
    if reclaim and tstate.get("last_signal_week") != week:
        verdict = "SIGNAL"
        tstate["last_signal_week"] = week
    elif stage == "stage-4" and tstate.get("last_stage") != "stage-4":
        verdict = "PAUSE"
    tstate["last_stage"] = stage
    tstate["last_week"] = week
    state[ticker] = tstate

    print(f"{ticker} {week} close={last_close:.2f} ma30={last_ma:.2f} "
          f"slope10={slope10:+.1%} vol_ratio={vol_ratio:.2f} "
          f"stage={stage} {verdict}")
    return verdict


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tickers", nargs="+", default=["VOO", "QQQ"])
    ap.add_argument("--state", default=DEFAULT_STATE)
    args = ap.parse_args()

    try:
        state = {}
        if os.path.exists(args.state):
            with open(args.state) as f:
                state = json.load(f)
    except (OSError, ValueError) as e:
        print(f"ERROR: cannot read state {args.state}: {e}", file=sys.stderr)
        return 1

    try:
        for ticker in args.tickers:
            check_ticker(ticker, state)
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1

    try:
        os.makedirs(os.path.dirname(args.state), exist_ok=True)
        with open(args.state, "w") as f:
            json.dump(state, f, indent=2)
    except OSError as e:
        print(f"ERROR: cannot write state {args.state}: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
