#!/usr/bin/env python3
"""fetch_lynch_inputs.py — fetch ALL Lynch inputs live from Yahoo Finance.

No hardcoded numbers anywhere: price, trailing/forward P/E, trailing EPS,
forward EPS, dividend yield AND the forecast EPS growth all come from the
Yahoo Finance API (yfinance) at run time. Every number printed here comes
from the API response, with the fetch time — nothing is typed in from
memory. If an input cannot be fetched, the script fails loudly instead of
guessing.

What it fetches (per ticker):
    price, previous close, trailing P/E (GAAP), forward P/E,
    trailing EPS (GAAP), Yahoo trailing PEG (labelled as such,
    NOT the Lynch PEG), earnings growth (GAAP YoY), revenue growth,
    dividend yield.
    forward EPS + forecast growth: from Yahoo's earnings-estimate table,
    +1y row (next fiscal year, normalized consensus). The estimate table
    is the anchor: the quote info field for forward EPS wobbles between
    pulls ($15.30-$15.41 for GOOG on Dec 2, 2026), the table does not.

After fetching, it runs lynch_numbers.py (same directory) with the fetched
price, forward EPS and growth, so the Lynch arithmetic still has exactly
one source — and passes the +1y consensus low/high forward EPS through,
so the script also prints the PEG and fair-price range (Dec 3, 2026: the
range is standard in every Lynch pass).

Usage:
    ~/workspace/.stocks-venv/bin/python fetch_lynch_inputs.py --ticker GOOG
    ~/workspace/.stocks-venv/bin/python fetch_lynch_inputs.py \
        --ticker GOOG META NVDA
"""

import argparse
import math
import os
import subprocess
import sys
from datetime import datetime, timezone

try:
    import yfinance as yf
except ImportError:
    print("error: yfinance is not installed; run with "
          "~/workspace/.stocks-venv/bin/python", file=sys.stderr)
    sys.exit(2)


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lynch_guard import cyclical_industry, fetch_base_eps  # noqa: E402


def money(value):
    return "$%s" % format(value, ",.2f")


def num(value):
    """A usable float or None (catches None, NaN, non-numbers)."""
    if isinstance(value, bool):
        return None
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(out) or math.isinf(out):
        return None
    return out


def get(info, key):
    return num(info.get(key))


def fmt(value, decimals=2):
    if value is None:
        return "n/d"
    return "%.*f" % (decimals, value)


def fetch_info(ticker):
    t = yf.Ticker(ticker)
    info = t.info
    if not info or not info.get("longName"):
        raise ValueError("no data returned for %s" % ticker)
    return info


def fetch_estimates(ticker):
    """Forward EPS + forecast growth from Yahoo's earnings-estimate table."""
    t = yf.Ticker(ticker)
    ee = t.get_earnings_estimate()
    if ee is None or "+1y" not in ee.index:
        raise ValueError("no +1y earnings estimate for %s" % ticker)
    row = ee.loc["+1y"]
    fwd_eps = num(row.get("avg"))
    growth = num(row.get("growth"))
    if fwd_eps is None or growth is None:
        raise ValueError("incomplete +1y estimate for %s" % ticker)
    return {
        "fwd_eps": fwd_eps,
        "growth": growth * 100.0,  # fraction -> percent points
        "low": num(row.get("low")),
        "high": num(row.get("high")),
        "analysts": num(row.get("numberOfAnalysts")),
    }


def main():
    parser = argparse.ArgumentParser(
        description="Fetch all Lynch inputs live from Yahoo Finance.")
    parser.add_argument("--ticker", nargs="+", required=True,
                        help="one or more tickers, e.g. GOOG META NVDA")
    args = parser.parse_args()

    fetched_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    fetch_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    failures = []

    for ticker in args.ticker:
        try:
            info = fetch_info(ticker)
            est = fetch_estimates(ticker)
        except Exception as exc:  # noqa: BLE001 - report and continue
            print("%s: error fetching: %s" % (ticker, exc), file=sys.stderr)
            failures.append(ticker)
            continue

        price = get(info, "currentPrice") or get(info, "regularMarketPrice")
        prev_close = get(info, "previousClose")
        trailing_pe = get(info, "trailingPE")
        forward_pe = get(info, "forwardPE")
        trailing_eps = get(info, "trailingEps")
        forward_eps = est["fwd_eps"]
        growth = est["growth"]
        yahoo_peg = get(info, "pegRatio")
        earnings_growth = get(info, "earningsGrowth")
        revenue_growth = get(info, "revenueGrowth")
        div_yield = get(info, "dividendYield")

        print("%s — %s — fetched %s (Yahoo Finance)"
              % (ticker, info.get("longName", ""), fetched_at))
        print("  price        %s (prev close %s)"
              % (money(price) if price is not None else "n/d",
                 money(prev_close) if prev_close is not None else "n/d"))
        print("  trailing P/E %s (GAAP, trailing EPS %s)"
              % (fmt(trailing_pe),
                 money(trailing_eps) if trailing_eps is not None else "n/d"))
        print("  forward P/E  %s (Yahoo quote field)"
              % fmt(forward_pe))
        print("  forward EPS  %s (+1y consensus avg, %s analysts, "
              "range %s-%s)"
              % (money(forward_eps),
                 fmt(est["analysts"], 0),
                 money(est["low"]) if est["low"] is not None else "n/d",
                 money(est["high"]) if est["high"] is not None else "n/d"))
        print("  growth       %.2f%% (Yahoo +1y normalized growth)"
              % growth)
        print("  Yahoo PEG    %s (trailing-based, NOT the Lynch PEG)"
              % fmt(yahoo_peg))
        print("  earnings growth (GAAP YoY) %s%%, revenue growth %s%%"
              % (fmt(earnings_growth * 100, 1)
                 if earnings_growth is not None else "n/d",
                 fmt(revenue_growth * 100, 1)
                 if revenue_growth is not None else "n/d"))
        print("  dividend yield %s%%"
              % (fmt(div_yield, 2)
                 if div_yield is not None else "n/d"))

        if price is None or forward_pe is None:
            print("  missing price / forward P/E — "
                  "cannot compute Lynch numbers", file=sys.stderr)
            failures.append(ticker)
            continue

        # Cross-check: Yahoo's forward P/E vs price / estimate forward EPS.
        implied_fwd_pe = price / forward_eps
        if abs(implied_fwd_pe - forward_pe) > 0.05:
            print("  NOTE: price / forward EPS = %.2fx vs Yahoo forward "
                  "P/E %.2fx — the quote field and the estimate table "
                  "are different Yahoo snapshots"
                  % (implied_fwd_pe, forward_pe))

        script = __file__.rsplit("/", 1)[0] + "/lynch_numbers.py"
        cmd = [sys.executable, script,
               "--ticker", ticker,
               "--price", str(price),
               "--price-date", "fetched %s" % fetched_at,
               "--fwd-eps", str(round(forward_eps, 2)),
               "--eps-source",
               "Yahoo earnings estimates +1y, %s" % fetch_date,
               "--growth", str(round(growth, 2)),
               "--growth-source",
               "Yahoo earnings estimates +1y, %s" % fetch_date]
        if est["low"] is not None and est["high"] is not None:
            cmd += ["--fwd-eps-low", str(round(est["low"], 2)),
                    "--fwd-eps-high", str(round(est["high"], 2))]
        if div_yield is not None:
            cmd += ["--yield", str(round(div_yield, 2))]
        # depressed/declining-EPS guard inputs (lynch_guard.py)
        if trailing_eps is not None:
            cmd += ["--trailing-eps", str(round(trailing_eps, 2))]
        cyc = cyclical_industry(info.get("sector"), info.get("industry"))
        if cyc:
            print("  category     CYCLICAL industry '%s' — PEG fair value not "
                  "applicable (Lynch, One Up On Wall Street, Ch. 7)" % cyc)
            cmd += ["--cyclical", cyc]
        base_eps, base_label = fetch_base_eps(ticker)
        if base_eps is not None:
            print("  base EPS     %s (%s reported, Yahoo annual income "
                  "statement)" % (money(base_eps), base_label))
            cmd += ["--base-eps", str(round(base_eps, 2)),
                    "--base-eps-label", base_label]
        else:
            print("  base EPS     n/d (%s) — decline guard runs without it"
                  % base_label)
        sys.stdout.flush()
        result = subprocess.run(cmd, capture_output=False)
        if result.returncode != 0:
            failures.append(ticker)

    if failures:
        print("failed tickers: %s" % ", ".join(failures), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
