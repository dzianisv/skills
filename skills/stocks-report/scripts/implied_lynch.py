#!/usr/bin/env python3
"""implied_lynch.py — reverse Lynch: what does a sale price imply?

Given a price you would sell at and the consensus forecast (forward EPS +
forecast EPS growth), the Lynch fair price is forward EPS x growth
(PEG 1.0). When the sale price is below fair, the price implies EITHER
lower earnings than consensus OR lower growth than forecast. This script
prints both implied numbers, so the user can ask: "if I sell at $X, how
far below the forecast earnings am I selling?"

With --shares and --cost-basis it is also the sell sanity check: sale
proceeds, realized P&L in dollars vs cost basis, and how many dollars of
fair value the sale gives up by selling below fair.

Inputs come live from Yahoo Finance by default (same source as
fetch_lynch_inputs.py: the earnings-estimate table, +1y row). Pass
--fwd-eps / --growth to override with your own numbers. Cost basis and
share count always come from the run (Den / his records / his sheet) —
never hardcoded here.

Usage:
    ~/workspace/.stocks-venv/bin/python implied_lynch.py \\
        --ticker GOOG --price 303
    ~/workspace/.stocks-venv/bin/python implied_lynch.py \\
        --ticker GOOG --price 290 --shares 200 --cost-basis 288
    ~/workspace/.stocks-venv/bin/python implied_lynch.py \\
        --ticker NVDA --price 160 --shares 700 --cost-basis 175
"""

import argparse
import math
import sys
from datetime import datetime, timezone

try:
    import yfinance as yf
except ImportError:
    yf = None


def money(value):
    return "$%s" % format(value, ",.2f")


def signed_money(value):
    sign = "+" if value >= 0 else "-"
    return "%s$%s" % (sign, format(abs(value), ",.2f"))


def num(value):
    if isinstance(value, bool):
        return None
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(out) or math.isinf(out):
        return None
    return out


def fetch_estimates(ticker):
    """Forward EPS + forecast growth from Yahoo's earnings-estimate table."""
    if yf is None:
        raise ValueError("yfinance is not installed; run with "
                         "~/workspace/.stocks-venv/bin/python")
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
        "analysts": num(row.get("numberOfAnalysts")),
    }


def main():
    parser = argparse.ArgumentParser(
        description="Reverse Lynch: implied forward EPS and implied growth "
                    "at a given sale price, plus realized P&L vs cost basis.")
    parser.add_argument("--ticker", required=True)
    parser.add_argument("--price", required=True, type=float,
                        help="the price you would sell at, in $")
    parser.add_argument("--price-date", default=None,
                        help="label for the price, e.g. 'Dec 2, 2026 close'")
    parser.add_argument("--fwd-eps", type=float, default=None,
                        help="forward EPS in $ (default: fetch from Yahoo)")
    parser.add_argument("--eps-source", default=None,
                        help="source of the forward EPS")
    parser.add_argument("--growth", type=float, default=None,
                        help="forecast forward EPS growth, in percent "
                             "(default: fetch from Yahoo)")
    parser.add_argument("--growth-source", default=None,
                        help="source of the growth rate")
    parser.add_argument("--shares", type=float, default=None,
                        help="number of shares to sell")
    parser.add_argument("--cost-basis", type=float, default=None,
                        help="cost per share in $ (from the run's records)")
    args = parser.parse_args()

    if args.price <= 0:
        print("error: --price must be positive", file=sys.stderr)
        sys.exit(2)
    if args.shares is not None and args.shares <= 0:
        print("error: --shares must be positive", file=sys.stderr)
        sys.exit(2)
    if args.cost_basis is not None and args.cost_basis <= 0:
        print("error: --cost-basis must be positive", file=sys.stderr)
        sys.exit(2)

    fetch_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    if args.fwd_eps is None or args.growth is None:
        try:
            est = fetch_estimates(args.ticker)
        except Exception as exc:  # noqa: BLE001 - report, do not guess
            print("error fetching Yahoo estimates: %s" % exc, file=sys.stderr)
            sys.exit(2)
        if args.fwd_eps is None:
            args.fwd_eps = est["fwd_eps"]
            args.eps_source = ("Yahoo earnings estimates +1y, %s "
                               "(%s analysts)"
                               % (fetch_date, int(est["analysts"])
                                  if est["analysts"] else "n/d"))
        if args.growth is None:
            args.growth = est["growth"]
            args.growth_source = ("Yahoo earnings estimates +1y, %s"
                                  % fetch_date)
    if args.eps_source is None:
        args.eps_source = "user-supplied"
    if args.growth_source is None:
        args.growth_source = "user-supplied"
    if args.price_date is None:
        args.price_date = "sale price"

    if args.fwd_eps <= 0 or args.growth <= 0:
        print("error: --fwd-eps and --growth must be positive",
              file=sys.stderr)
        sys.exit(2)

    fair = args.fwd_eps * args.growth
    vs_fair = (args.price - fair) / fair * 100.0

    # Implied forward EPS if growth comes in as forecast.
    implied_eps = args.price / args.growth
    eps_shortfall = (implied_eps - args.fwd_eps) / args.fwd_eps * 100.0

    # Implied growth if forward EPS comes in as forecast.
    implied_growth = args.price / args.fwd_eps
    growth_shortfall_pp = implied_growth - args.growth
    growth_shortfall = growth_shortfall_pp / args.growth * 100.0

    print("%s — selling at %s (%s)"
          % (args.ticker, money(args.price), args.price_date))
    print("  inputs (Yahoo unless noted):")
    print("    forward EPS  %s (%s)" % (money(args.fwd_eps),
                                        args.eps_source))
    print("    growth       %.2f%% (%s)" % (args.growth,
                                            args.growth_source))
    print("  fair PEG 1.0 = %s x %.2f%% = %s"
          % (money(args.fwd_eps), args.growth, money(fair)))
    print("  sale price vs fair: %s vs %s = %.1f%% %s"
          % (money(args.price), money(fair), abs(vs_fair),
             "below fair" if vs_fair < 0 else "above fair"))
    print("  ANSWER: selling at %s implies forward EPS %s"
          % (money(args.price), money(implied_eps)))
    print("    i.e. %.1f%% below the %s consensus"
          % (eps_shortfall, money(args.fwd_eps)))
    print("  or, same thing as growth: implied growth %.2f%% "
          "(%.2fpp below forecast, %.1f%%)"
          % (implied_growth, growth_shortfall_pp, growth_shortfall))

    if args.shares is not None:
        proceeds = args.price * args.shares
        print("  sale: %.0f shares x %s = %s proceeds"
              % (args.shares, money(args.price), money(proceeds)))
        fair_value = fair * args.shares
        given_up = (fair - args.price) * args.shares
        if given_up >= 0:
            print("    fair value of the same shares: %s — selling below "
                  "fair gives up %s" % (money(fair_value),
                                        money(given_up)))
        else:
            print("    fair value of the same shares: %s — selling above "
                  "fair captures %s extra" % (money(fair_value),
                                              money(-given_up)))
        if args.cost_basis is not None:
            cost = args.cost_basis * args.shares
            pnl = proceeds - cost
            pnl_pct = (args.price / args.cost_basis - 1) * 100.0
            print("    cost: %.0f shares x %s = %s"
                  % (args.shares, money(args.cost_basis), money(cost)))
            print("    realized P&L: %s (%.1f%%, %s per share)"
                  % (signed_money(pnl), pnl_pct,
                     signed_money(args.price - args.cost_basis)))
        else:
            print("    cost basis n/d — pass --cost-basis for realized P&L")

    print("  fair price if EPS misses consensus:")
    for miss in (5, 10, 15):
        eps = args.fwd_eps * (1 - miss / 100.0)
        print("    EPS -%d%% (%s) -> fair %s"
              % (miss, money(eps), money(eps * args.growth)))
    print("  fair price if growth comes in lower:")
    for cut in (2, 5):
        g = args.growth - cut
        print("    growth %.2f%% (-%dpp) -> fair %s"
              % (g, cut, money(args.fwd_eps * g)))


if __name__ == "__main__":
    main()
