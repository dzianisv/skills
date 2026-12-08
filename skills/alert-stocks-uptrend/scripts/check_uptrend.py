#!/usr/bin/env python3
"""Daily check for the alert-stocks-uptrend skill.

Three states, all evaluated on the latest COMPLETED week (Friday close)
only. A mid-week poke is not a signal (Nov 9, 2026 SPY retest trap).

1. BUY/RESUME (reclaim, backtested Dec 4, 2026, SPY 1993-2026 + QQQ
   1999-2026, Yahoo Finance): first weekly close above the 30-week SMA
   after at least one prior weekly close below it. Volume is NOT a
   condition — the volume ratio (this week vs the 12-week average) is
   printed as a side note only. The no-filter reclaim is 50.4% combined
   (SPY 52.7%, QQQ 46.9%) for "no new low in 4 weeks AND higher close
   after 4 weeks". NO reclaim-family rule reached 75%.

2. KNIFE-BUY (backtested Dec 5, 2026, round 12, SPY 1993-2026 + QQQ
   1999-2026, Yahoo Finance): VIX fade AND close in the top third of
   the week's range AND DXY below its 10-week average, in a knife week.
   - Knife gate: drawdown <= -10% from the trailing 52-week high, OR
     close below a falling 30-week MA (slope10 < 0 and close < MA).
   - VIX fade (first-completion only): weekly VIX > 30 last week and
     falling this week. A run of falling weeks counts once.
   - Close location: loc = (Friday raw Close - weekly raw Low) /
     (weekly raw High - weekly raw Low); top third means loc >= 0.67.
     Zero-range week counts as 0.5.
   - DXY below: DX-Y.NYB weekly close below its own 10-week MA
     (spread < 0) at the signal week. A state, not an event.
   Backtest: O1 90.0% (18/20), main 90.0% / holdout 90.0%; widened to
   8 indices O1 80.0% (n=80). Caveats: n=20 exactly (one flip = 5pp),
   only 12 distinct weeks, legs selected on full-history evidence, so
   the split is not clean out-of-sample validation — the next live fire
   is the first true out-of-sample test. ~1 signal per 2-3 years per
   ticker; a high-conviction tranche signal, not a routine entry.

3. KNIFE (added Dec 5, 2026): the knife gate first turns true — one
   alert per knife episode. Buying the dip in a knife week wins the
   strict outcome only 31.8% of the time across 5 indices (n=1,989);
   a reclaim inside a knife is 26.7% (n=30) vs 50.4% ungated, so the
   reclaim does NOT fire inside a knife. The old PAUSE (Stage 4) is
   folded into KNIFE — Stage 4 is a subset of the knife gate.

   Provisional weeks: if Yahoo has not published the latest Friday's
   price yet (the day's Close is NaN), the weekly bar silently reuses
   the prior day's close. The script reports the would-be verdict as
   PROVISIONAL, returns QUIET and leaves state untouched — the alert
   fires when the week completes.

Usage:
  python3 check_uptrend.py [--tickers VOO QQQ] [--state PATH]
Prints one line per ticker: SIGNAL | KNIFE-BUY | KNIFE | QUIET, with
close, 30-week MA, volume ratio and the knife legs. A PROVISIONAL tag
means the latest Friday price is missing — no alert, no state change.
A week can fire both SIGNAL and KNIFE-BUY; the verdict is KNIFE-BUY
and reclaim=true is printed. Verdict precedence: KNIFE-BUY > KNIFE >
SIGNAL > QUIET.
Exit 0 when the check ran; exit 1 when the data fetch failed (state
untouched — never alert on stale data).
State: JSON at --state (default ~/.cache/alert-stocks-uptrend/state.json),
per ticker the last alerted signal week, the last alerted knife-buy
week, the first week of the current knife episode, and the last stage.
"""
import argparse
import datetime
import json
import os
import sys

import numpy as np
import pandas as pd
import yfinance as yf

DEFAULT_STATE = os.path.expanduser("~/.cache/alert-stocks-uptrend/state.json")


def load_daily(ticker, period="3y"):
    df = yf.download(ticker, period=period, auto_adjust=False, progress=False)
    if df is None or df.empty:
        raise RuntimeError(f"no data downloaded for {ticker}")
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df = df.tz_localize(None) if getattr(df.index, "tz", None) else df
    return df[["Open", "High", "Low", "Close", "Adj Close", "Volume"]].copy()


def weekly(daily):
    w = pd.DataFrame({
        "close": daily["Adj Close"].resample("W-FRI").last(),
        "close_raw": daily["Close"].resample("W-FRI").last(),
        "high": daily["High"].resample("W-FRI").max(),
        "low": daily["Low"].resample("W-FRI").min(),
        "volume": daily["Volume"].resample("W-FRI").sum(),
    }).dropna()
    return w


def weekly_close(ticker, period="3y"):
    """Weekly Friday closes (Adj Close) for an index series (^VIX, DXY)."""
    df = yf.download(ticker, period=period, auto_adjust=False, progress=False)
    if df is None or df.empty:
        raise RuntimeError(f"no data downloaded for {ticker}")
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df = df.tz_localize(None) if getattr(df.index, "tz", None) else df
    return df["Adj Close"].resample("W-FRI").last().dropna()


def loc_series(close_raw, high, low):
    rng = high - low
    return ((close_raw - low) / rng.replace(0, np.nan)).fillna(0.5)


def check_ticker(ticker, state, vix_w, dxy_w):
    daily = load_daily(ticker)
    w = weekly(daily)
    # Only completed weeks: a week labelled by a Friday counts once that
    # Friday is past. (Run on Friday itself still sees the prior week.)
    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-5))).date()  # US Eastern date: Bangkok Saturday is still US Friday
    w = w[w.index.date < today]
    if len(w) < 55:  # 52w high + 30w MA + 12w volume average + 1 prior week
        raise RuntimeError(f"not enough weekly bars for {ticker}: {len(w)}")
    close = w["close"]
    close_raw = w["close_raw"]
    volume = w["volume"]
    ma30 = close.rolling(30).mean()
    slope10_s = ma30 / ma30.shift(10) - 1
    slope10 = float(slope10_s.iloc[-1])
    vol_avg12 = float(volume.iloc[-13:-1].mean())
    vol_ratio = float(volume.iloc[-1] / vol_avg12)

    # Knife gate (round 3): drawdown <= -10% from trailing 52w high, OR
    # close below a falling 30-week MA.
    hi52 = close.rolling(52).max()
    dd = close / hi52 - 1
    knife_s = ((dd <= -0.10) | ((slope10_s < 0) & (close < ma30))).fillna(False)
    knife = bool(knife_s.iloc[-1])
    dd_last = float(dd.iloc[-1])
    knife_dd = bool(dd.iloc[-1] <= -0.10)
    knife_ma = bool((slope10_s.iloc[-1] < 0)
                    and (close.iloc[-1] < ma30.iloc[-1]))

    # Close location (round-9 convention: raw close vs raw High/Low).
    loc_w = loc_series(close_raw, w["high"], w["low"])
    loc = float(loc_w.iloc[-1])

    # VIX fade, first-completion only (round 12): VIX > 30 last week and
    # falling this week; a run of falling weeks counts once.
    vix = vix_w.reindex(w.index, method="ffill", limit=1)
    vix_raw = ((vix.shift(1) > 30) & (vix < vix.shift(1))).fillna(False)
    vix_fade_s = vix_raw & (~vix_raw.shift(1).fillna(False).astype(bool))
    vix_fade = bool(vix_fade_s.iloc[-1])
    vix_now = float(vix.iloc[-1]) if pd.notna(vix.iloc[-1]) else float("nan")
    vix_prev = float(vix.iloc[-2]) if pd.notna(vix.iloc[-2]) else float("nan")

    # DXY below its 10-week MA (round-11 convention: reindex ffill limit 1).
    dxy_ma10 = dxy_w.rolling(10).mean()
    dxy_spread_all = dxy_w / dxy_ma10 - 1
    dxy_below_all = (dxy_spread_all < 0).fillna(False)
    dxy_below_s = dxy_below_all.reindex(w.index, method="ffill",
                                        limit=1).fillna(False)
    dxy_spread_s = dxy_spread_all.reindex(w.index, method="ffill", limit=1)
    dxy_below = bool(dxy_below_s.iloc[-1])
    dxy_spread = (float(dxy_spread_s.iloc[-1])
                  if pd.notna(dxy_spread_s.iloc[-1]) else float("nan"))

    last_close = float(close.iloc[-1])
    last_ma = float(ma30.iloc[-1])
    prev_close = float(close.iloc[-2])
    prev_ma = float(ma30.iloc[-2])
    week = w.index[-1].date().isoformat()

    reclaim = last_close > last_ma and prev_close <= prev_ma
    knife_buy = knife and vix_fade and loc >= 0.67 and dxy_below
    above = last_close > last_ma
    if above and slope10 > 0:
        stage = "stage-2"
    elif not above and slope10 < 0:
        stage = "stage-4"
    else:
        stage = "transition"

    # Plain action for reports. Knife state is the current gate, separate
    # from the alert verdict: an already-alerted knife episode can print
    # QUIET while knife=True, and the report must still say do not buy.
    if knife_buy:
        action = "knife-buy"
    elif knife:
        action = "knife"
    else:
        action = stage  # stage-2 / transition / stage-4: state only, no buy call

    tstate = state.get(ticker, {})
    # Knife episode tracking: one KNIFE alert per episode. The episode
    # starts the first week the gate turns true and ends when it turns
    # false. A knife-buy inside an open episode reports KNIFE-BUY.
    # PROVISIONAL week: Yahoo has a row for the latest day (volume) but
    # no price yet (Close NaN) — e.g. Saturday morning before Friday's
    # bar is published. The weekly bar then silently reuses the prior
    # day's close, so the week must never fire an alert or touch state.
    # Found Dec 5, 2026: the Dec 4 week printed Dec 3 closes ($672.16)
    # while Dec 4 Close was NaN. A holiday Friday has no row at all, so
    # this only triggers on a missing price, not on a holiday.
    provisional = bool(pd.isna(daily["Close"].iloc[-1]) and daily.index[-1].weekday() == 4)
    is_new_knife = knife and tstate.get("knife_start_week") is None
    # A reclaim inside a knife is a fade (round 7: O1 26.7% gated vs
    # 50.4% ungated) — it is not a signal and is not recorded. Outside
    # a knife it is recorded even on a KNIFE-BUY week (message notes it).
    prev_signal_week = tstate.get("last_signal_week")
    verdict = "QUIET"
    if knife_buy and tstate.get("last_knife_week") != week:
        verdict = "KNIFE-BUY"
    elif knife and is_new_knife:
        verdict = "KNIFE"
    elif reclaim and not knife and prev_signal_week != week:
        verdict = "SIGNAL"
    line = (f"{ticker} {week} close_adj={last_close:.2f} close_raw={float(close_raw.iloc[-1]):.2f} ma30={last_ma:.2f} "
            f"slope10={slope10:+.1%} vol_ratio={vol_ratio:.2f} "
            f"stage={stage} vix={vix_now:.2f} vix_prev={vix_prev:.2f} "
            f"loc={loc:.2f} dxy_spread={dxy_spread:+.2%} dd={dd_last:+.2%} "
            f"knife={knife} knife_dd={knife_dd} knife_ma={knife_ma} "
            f"reclaim={reclaim} action={action} {verdict}")
    if provisional:
        print(line + " PROVISIONAL (latest Friday price not published yet)")
        return "QUIET"
    if knife:
        tstate["knife_start_week"] = tstate.get("knife_start_week") or week
    else:
        tstate["knife_start_week"] = None
    if reclaim and not knife:
        tstate["last_signal_week"] = week
    if verdict == "KNIFE-BUY":
        tstate["last_knife_week"] = week
    tstate["last_stage"] = stage
    tstate["last_week"] = week
    state[ticker] = tstate
    print(line)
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
        vix_w = weekly_close("^VIX")
        dxy_w = weekly_close("DX-Y.NYB")
        for ticker in args.tickers:
            check_ticker(ticker, state, vix_w, dxy_w)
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
