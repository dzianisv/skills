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

Full five-input Weinstein state (added Dec 13, 2026; definitions are
the analyst-weinstein framework's operational definitions, identical
to scripts/stage_check.py — the simplified `action=` label stays
state-only and never issues a buy call; the full check decides):
  1. Price vs 30-week MA + MA slope: close_adj, ma30, vs_ma, slope10
     (MA change over 10 weeks, %).
  2. Volume: vol_ratio (this week vs 12-week average, excl. this week)
     plus the 12-week up/down-week volume signature — vol_up12 /
     vol_dn12 in billions, distrib=true when down-week average volume
     exceeds up-week average volume (distribution).
  3. Relative strength (Mansfield): ticker/SPY weekly ratio, rs26w =
     26-week change of the ratio, rs_vs_avg52 = ratio vs its own
     52-week average (the zero line). Benchmark SPY unless stated.
     For VOO the ratio is near-flat by construction (VOO tracks SPY).
  4. Base: base_weeks = consecutive weeks back from the latest close
     during which the weekly close stayed within +/-5% of the 30-week
     MA (basing around the average; 0 = not basing); base_range =
     (max-min) weekly close over those base weeks, % of the min.
  5. Breadth / market context: mkt_spy_stage = SPY's own simplified
     stage (same price-vs-MA + slope rules), mkt_spy_slope10, and
     breadth = share of the tickers in this run above their 30-week
     MA (narrow breadth proxy over the checked tickers only).

Usage:
  python3 check_uptrend.py [--tickers VOO QQQ] [--state PATH]
      [--asof YYYY-MM-DD] [--test-notify]
Prints one line per ticker: SIGNAL | KNIFE-BUY | KNIFE | KNIFE-OVER |
QUIET, with close, 30-week MA, volume ratio and the knife legs, plus
the five Weinstein inputs above. A PROVISIONAL tag means the latest
Friday price is missing — no alert, no state change. A week can fire
both SIGNAL and KNIFE-BUY; the verdict is KNIFE-BUY and reclaim=true
is printed. Verdict precedence: KNIFE-BUY > KNIFE > SIGNAL >
KNIFE-OVER > QUIET. KNIFE-OVER fires when a ticker's knife episode
ends (the gate clears after having been true) — the broad-ETF exit
event from the skill.
--asof evaluates as of that US Eastern date (historical reruns only);
the latest completed week on/before that date is used. Default is
today (US Eastern).
Exit 0 when the check ran; exit 1 when the data fetch failed (state
untouched — never alert on stale data).
State: JSON at --state (default ~/.cache/alert-stocks-uptrend/state.json),
per ticker the last alerted signal week, the last alerted knife-buy
week, the first week of the current knife episode, and the last stage.
Top-level keys chat_id / notify_cmd / photo_cmd configure Telegram
delivery (crypto-alert-uptrend pattern, Dec 21, 2026): the script
itself sends each firing alert to Telegram via notify_cmd
(<cmd> <chat_id> <text>) when it fires, and prints TELEGRAM SENT /
TELEGRAM PENDING / TELEGRAM FAILED. A Telegram failure never blocks
the run, the state update, or the chat alert — the job's batched
Telegram message includes any alert whose line says TELEGRAM FAILED,
as fallback. With no chat_id or notify_cmd configured, alerts print
TELEGRAM PENDING and nothing is sent. No token or chat id lives in
this script or in the skill — the notifier owns authentication, and
the chat id lives only in the local state file.
--test-notify sends a test message through the configured notifier
and exits without running the check or touching alert state.
"""
import argparse
import datetime
import json
import os
import subprocess
import sys

import numpy as np
import pandas as pd
import yfinance as yf

DEFAULT_STATE = os.path.expanduser("~/.cache/alert-stocks-uptrend/state.json")
RS_BENCHMARK = "SPY"
BASE_BAND = 0.05  # weekly close within +/-5% of the 30-week MA = basing
# Verdicts that send a Telegram alert (crypto-alert-uptrend pattern).
TELEGRAM_VERDICTS = ("KNIFE", "KNIFE-BUY", "SIGNAL", "KNIFE-OVER")


def send_telegram(state, text):
    """Send one alert text via the state's notify_cmd, crypto-style.

    Returns "sent" / "pending" / "failed". Never raises: a Telegram
    failure must never block the run, the state update, or the chat
    alert — the job falls back to its batched Telegram message for any
    alert whose line says TELEGRAM FAILED.
    """
    chat_id = state.get("chat_id")
    notify_cmd = state.get("notify_cmd")
    if not chat_id or not notify_cmd:
        return "pending"
    try:
        proc = subprocess.run(
            list(notify_cmd) + [str(chat_id), text],
            capture_output=True, text=True, timeout=60)
    except Exception as e:  # noqa: BLE001 - transport failure is a status
        print(f"TELEGRAM FAILED: {e}", file=sys.stderr)
        return "failed"
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "").strip().splitlines()
        print(f"TELEGRAM FAILED: rc={proc.returncode} "
              f"{err[-1] if err else ''}", file=sys.stderr)
        return "failed"
    return "sent"


def alert_text(r):
    """Plain-English alert text for a firing verdict, per the skill's
    message parts (same facts the job puts in the chat batch)."""
    week = r["week"]
    if r["verdict"] == "KNIFE":
        branches = []
        if r["knife_dd"]:
            branches.append(f"drawdown {r['dd']:+.2%} from the 52-week high")
        if r["knife_ma"]:
            branches.append("close below a falling 30-week MA")
        return (
            f"STOCKS ALERT — {r['ticker']} falling knife, don't buy. "
            f"Week ending {week}, close ${r['last_close']:.2f} "
            f"({' and '.join(branches)}). Buys in knife weeks win the "
            f"strict outcome only ~32% of the time. No tranche is due — "
            f"the cash-deployment plan is unapproved. Regular weekly "
            f"buys continue.")
    if r["verdict"] == "KNIFE-BUY":
        text = (
            f"STOCKS ALERT — {r['ticker']} knife-buy signal. Week ending "
            f"{week}, close ${r['last_close']:.2f}. VIX "
            f"{r['vix_prev']:.2f} -> {r['vix_now']:.2f} (fade), close "
            f"location {r['loc']:.2f} (top third), DXY spread "
            f"{r['dxy_spread']:+.2%} (below its 10-week average). "
            f"Backtest O1 90.0% (18/20, both halves 90%). Caveats: n=20 "
            f"on 12 distinct weeks, legs selected on full-history "
            f"evidence, next live fire is the first true out-of-sample "
            f"test. High-conviction signal, not a routine entry. No "
            f"tranche is due — cash allocation is undecided.")
        if r["reclaim"]:
            text += " The same week also reclaimed the 30-week MA."
        return text
    if r["verdict"] == "SIGNAL":
        return (
            f"STOCKS ALERT — {r['ticker']} reclaimed the 30-week MA. "
            f"Week ending {week}, close ${r['last_close']:.2f} vs MA "
            f"${r['last_ma']:.2f}, MA slope {r['slope10']:+.2%}, volume "
            f"ratio {r['vol_ratio']:.2f} vs the 12-week average. The "
            f"reclaim rule is a ~50% signal (50.4% combined) — a watch, "
            f"not an edge. This is the signal to move cash on — your "
            f"decision, not an order.")
    if r["verdict"] == "KNIFE-OVER":
        return (
            f"STOCKS ALERT — {r['ticker']} knife over. Week ending "
            f"{week}, close ${r['last_close']:.2f}, the knife gate has "
            f"cleared. The falling-knife episode that started "
            f"{r['knife_start_week']} is over.")
    return ""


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


def fmt_pct(x):
    """Signed percent, or n/d when the value is missing."""
    try:
        if x is None or (isinstance(x, float) and np.isnan(x)):
            return "n/d"
    except TypeError:
        return "n/d"
    return f"{x:+.2%}"


def check_ticker(ticker, state, vix_w, dxy_w, spy_daily, today):
    daily = load_daily(ticker)
    w = weekly(daily)
    # Only completed weeks: a week labelled by a Friday counts once that
    # Friday is past. (Run on Friday itself still sees the prior week.)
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

    # --- Weinstein input 2: volume signature, last 12 weeks -----------
    # (stage_check.py definition: up weeks vs down weeks by weekly close
    # direction; distribution = down-week average volume above up-week.)
    recent = w.tail(13)
    chg = recent["close"].pct_change().dropna()
    vols = recent["volume"].iloc[1:]
    up_vol = float(vols[chg > 0].mean()) / 1e9 if (chg > 0).any() else 0.0
    dn_vol = float(vols[chg < 0].mean()) / 1e9 if (chg < 0).any() else 0.0
    distrib = dn_vol > up_vol

    # --- Weinstein input 3: Mansfield RS vs SPY ------------------------
    # Ratio ticker/SPY (weekly closes), 26-week change + position vs its
    # own 52-week average. Degrades to n/d if the benchmark fetch failed.
    rs26w = float("nan")
    rs_vs_avg52 = float("nan")
    if spy_daily is not None:
        try:
            ratio = (daily["Adj Close"] / spy_daily["Adj Close"]).dropna()
            rs_w = ratio.resample("W-FRI").last().dropna()
            rs_w = rs_w[rs_w.index <= w.index[-1]]
            if len(rs_w) >= 53:
                rs_now = float(rs_w.iloc[-1])
                rs26w = rs_now / float(rs_w.iloc[-27]) - 1
                rs_vs_avg52 = rs_now / float(rs_w.tail(52).mean()) - 1
        except Exception as e:
            print(f"WARNING: RS for {ticker} unavailable: {e}",
                  file=sys.stderr)

    # --- Weinstein input 4: base ---------------------------------------
    # Consecutive weeks back from the latest close inside +/-5% of the
    # 30-week MA, and the (max-min) weekly-close range over those weeks.
    within = (close / ma30 - 1).abs() <= BASE_BAND
    base_weeks = 0
    for v in reversed(within.tolist()):
        if bool(v):
            base_weeks += 1
        else:
            break
    if base_weeks >= 2:
        seg = close.iloc[-base_weeks:]
        base_range = float(seg.max() / seg.min() - 1)
    else:
        base_range = 0.0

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
    vs_ma = last_close / last_ma - 1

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
    # PROVISIONAL week: Yahoo has a row for the latest Friday (volume)
    # but no price yet (Close NaN) — e.g. Saturday morning before
    # Friday's bar is published. The weekly bar then silently reuses the
    # prior day's close, so the week must never fire an alert or touch
    # state. Found Dec 5, 2026: the Dec 4 week printed Dec 3 closes
    # ($672.16) while Dec 4 Close was NaN. A holiday Friday has no row
    # at all, so this only triggers on a missing price, not a holiday.
    friday = w.index[-1]
    friday_rows = daily[daily.index.date == friday.date()]
    provisional = bool(len(friday_rows)
                       and pd.isna(friday_rows["Close"].iloc[-1]))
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
    elif (not knife and tstate.get("knife_start_week") is not None):
        # Knife episode ends: the gate cleared after having been true.
        # The broad-ETF exit event (and a VOO/QQQ knife ending, same
        # rule) — fires once, when the episode closes.
        verdict = "KNIFE-OVER"
    return {
        "ticker": ticker, "week": week, "last_close": last_close,
        "last_ma": last_ma, "vs_ma": vs_ma, "slope10": slope10,
        "vol_ratio": vol_ratio, "vol_up12": up_vol, "vol_dn12": dn_vol,
        "distrib": distrib, "rs26w": rs26w, "rs_vs_avg52": rs_vs_avg52,
        "base_weeks": base_weeks, "base_range": base_range,
        "stage": stage, "vix_now": vix_now, "vix_prev": vix_prev,
        "loc": loc, "dxy_spread": dxy_spread, "dd": dd_last,
        "knife": knife, "knife_dd": knife_dd, "knife_ma": knife_ma,
        "reclaim": reclaim, "knife_buy": knife_buy, "action": action,
        "verdict": verdict, "above": above, "provisional": provisional,
        "is_new_knife": is_new_knife,
        "knife_start_week": tstate.get("knife_start_week"),
        "close_raw_last": float(close_raw.iloc[-1]),
    }


def market_context(spy_daily):
    """Weinstein input 5 (market layer): SPY's own simplified stage and
    MA slope, from the same weekly definitions. Returns (stage, slope)
    or (None, None) when the benchmark fetch failed."""
    if spy_daily is None:
        return None, None
    try:
        w = weekly(spy_daily)
        close = w["close"]
        ma30 = close.rolling(30).mean()
        slope10 = float((ma30 / ma30.shift(10) - 1).iloc[-1])
        above = float(close.iloc[-1]) > float(ma30.iloc[-1])
        if above and slope10 > 0:
            stage = "stage-2"
        elif not above and slope10 < 0:
            stage = "stage-4"
        else:
            stage = "transition"
        return stage, slope10
    except Exception as e:
        print(f"WARNING: market context unavailable: {e}", file=sys.stderr)
        return None, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tickers", nargs="+", default=["VOO", "QQQ"])
    ap.add_argument("--state", default=DEFAULT_STATE)
    ap.add_argument("--asof", default=None,
                    help="evaluate as of this US Eastern date "
                         "(YYYY-MM-DD); historical reruns only")
    ap.add_argument("--test-notify", action="store_true",
                    help="send a test message through the state's "
                         "notify_cmd and exit without running the check "
                         "or touching alert state")
    args = ap.parse_args()

    try:
        state = {}
        if os.path.exists(args.state):
            with open(args.state) as f:
                state = json.load(f)
    except (OSError, ValueError) as e:
        print(f"ERROR: cannot read state {args.state}: {e}", file=sys.stderr)
        return 1

    if args.test_notify:
        status = send_telegram(
            state,
            "TEST — stocks alert Telegram delivery via check_uptrend.py "
            "notify_cmd (no alert state touched).")
        print(f"TELEGRAM {status.upper()}")
        return 0 if status in ("sent", "pending") else 1

    if args.asof:
        try:
            today = datetime.date.fromisoformat(args.asof)
        except ValueError:
            print(f"ERROR: --asof must be YYYY-MM-DD, got {args.asof}",
                  file=sys.stderr)
            return 1
    else:
        # US Eastern date: Bangkok Saturday is still US Friday
        today = datetime.datetime.now(
            datetime.timezone(datetime.timedelta(hours=-5))).date()

    try:
        vix_w = weekly_close("^VIX")
        dxy_w = weekly_close("DX-Y.NYB")
        try:
            spy_daily = load_daily(RS_BENCHMARK)
        except Exception as e:
            print(f"WARNING: benchmark {RS_BENCHMARK} fetch failed: {e}; "
                  "RS and market context print n/d", file=sys.stderr)
            spy_daily = None
        mkt_stage, mkt_slope = market_context(spy_daily)
        results = [check_ticker(t, state, vix_w, dxy_w, spy_daily, today)
                   for t in args.tickers]
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1

    # Breadth (input 5): share of the checked tickers above their 30w MA.
    n_above = sum(1 for r in results if r["above"])
    breadth = f"{n_above}/{len(results)}"

    for r in results:
        tstate = state.get(r["ticker"], {})
        line = (f"{r['ticker']} {r['week']} close_adj={r['last_close']:.2f} "
                f"close_raw={r['close_raw_last']:.2f} ma30={r['last_ma']:.2f} "
                f"vs_ma={fmt_pct(r['vs_ma'])} slope10={fmt_pct(r['slope10'])} "
                f"vol_ratio={r['vol_ratio']:.2f} "
                f"vol_up12={r['vol_up12']:.2f}B vol_dn12={r['vol_dn12']:.2f}B "
                f"distrib={r['distrib']} "
                f"rs_bench={RS_BENCHMARK} rs26w={fmt_pct(r['rs26w'])} "
                f"rs_vs_avg52={fmt_pct(r['rs_vs_avg52'])} "
                f"base_weeks={r['base_weeks']} "
                f"base_range={fmt_pct(r['base_range'])} "
                f"mkt_spy_stage={mkt_stage or 'n/d'} "
                f"mkt_spy_slope10={fmt_pct(mkt_slope)} "
                f"breadth={breadth} "
                f"stage={r['stage']} vix={r['vix_now']:.2f} "
                f"vix_prev={r['vix_prev']:.2f} loc={r['loc']:.2f} "
                f"dxy_spread={fmt_pct(r['dxy_spread'])} dd={fmt_pct(r['dd'])} "
                f"knife={r['knife']} knife_dd={r['knife_dd']} "
                f"knife_ma={r['knife_ma']} reclaim={r['reclaim']} "
                f"action={r['action']} {r['verdict']}")
        if r["provisional"]:
            print(line + " PROVISIONAL (latest Friday price not published yet)")
            continue
        if r["knife"]:
            tstate["knife_start_week"] = (tstate.get("knife_start_week")
                                          or r["week"])
        else:
            tstate["knife_start_week"] = None
        if r["reclaim"] and not r["knife"]:
            tstate["last_signal_week"] = r["week"]
        if r["verdict"] == "KNIFE-BUY":
            tstate["last_knife_week"] = r["week"]
        tstate["last_stage"] = r["stage"]
        tstate["last_week"] = r["week"]
        state[r["ticker"]] = tstate
        # Telegram, crypto pattern: the script sends each firing alert
        # itself via the state's notify_cmd. Failure never blocks the
        # run or the state write — the line says TELEGRAM FAILED and
        # the job's batched Telegram message covers it as fallback.
        telegram = ""
        if r["verdict"] in TELEGRAM_VERDICTS:
            status = send_telegram(state, alert_text(r))
            telegram = f" TELEGRAM {status.upper()}"
        print(line + telegram)

    try:
        os.makedirs(os.path.dirname(args.state) or ".", exist_ok=True)
        with open(args.state, "w") as f:
            json.dump(state, f, indent=2)
    except OSError as e:
        print(f"ERROR: cannot write state {args.state}: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
