#!/usr/bin/env python3
"""lynch_numbers.py — compute Peter Lynch valuation numbers from run inputs.

Stdlib only, no network. The stocks-report run feeds this script the run's
own inputs — price, forward EPS and forecast forward EPS growth, each with
its source — and the script prints every Lynch number with its arithmetic
shown. Hand-computed Lynch arithmetic is not accepted in a report: the
script's output, pasted into the run record with its inputs, is the only
source for fwd P/E, PEG, div-adj PEG and the fair prices.

Fair price is forward EPS x forecast forward EPS growth (PEG 1.0):
a PEG of 1.0 means the P/E equals the growth rate, so the fair price is
EPS times the growth number (e.g. Yahoo forward EPS x Yahoo +1y growth).
Growth is the forecast growth rate from the run's source, nothing else: this script
takes exactly one growth input — the forecast — and no second one.

Usage:
    python3 lynch_numbers.py --ticker GOOG --price 296.60 \
        --price-date "Dec 1, 2026 close" --fwd-eps 15.41 \
        --eps-source "Yahoo earnings estimates +1y, Dec 2026" \
        --growth 19.67 --growth-source "Yahoo earnings estimates +1y, Dec 2026" \
        --yield 0.30
"""

import argparse
import sys


def fail(message):
    print("error: %s" % message, file=sys.stderr)
    sys.exit(2)


def money(value):
    return "$%s" % format(value, ",.2f")


def main():
    parser = argparse.ArgumentParser(
        description="Compute Lynch valuation numbers (fwd P/E, PEG, fair "
                    "prices) from a run's price, forward EPS and forecast "
                    "forward EPS growth.")
    parser.add_argument("--ticker", required=True,
                        help="ticker, e.g. GOOG")
    parser.add_argument("--price", required=True, type=float,
                        help="current price in $")
    parser.add_argument("--price-date", required=True,
                        help="date/label of the price, e.g. 'Nov 30, 2026 close'")
    parser.add_argument("--fwd-eps", required=True, type=float,
                        help="forward EPS in $")
    parser.add_argument("--eps-source", required=True,
                        help="source of the forward EPS, e.g. "
                             "'Yahoo earnings estimates +1y, Dec 2026'")
    parser.add_argument("--growth", required=True, type=float,
                        help="forecast forward EPS growth, in percent, "
                             "e.g. 19.67")
    parser.add_argument("--growth-source", required=True,
                        help="source of the growth rate, e.g. "
                             "'Yahoo earnings estimates +1y, Dec 2026'")
    parser.add_argument("--yield", dest="div_yield", type=float, default=None,
                        help="dividend yield in percent, for div-adj PEG")
    args = parser.parse_args()

    if args.price <= 0:
        fail("--price must be positive, got %s" % args.price)
    if args.fwd_eps <= 0:
        fail("--fwd-eps must be positive, got %s" % args.fwd_eps)
    if args.growth <= 0:
        fail("--growth must be positive, got %s" % args.growth)
    if args.div_yield is not None and args.div_yield < 0:
        fail("--yield must not be negative, got %s" % args.div_yield)

    growth = args.growth  # percent points, e.g. 19.67 — the P/E at PEG 1.0
    fwd_pe = args.price / args.fwd_eps
    peg = fwd_pe / growth
    fair_1 = args.fwd_eps * growth
    fair_05 = fair_1 * 0.5
    fair_2 = fair_1 * 2.0
    pct_vs_fair = (args.price - fair_1) / fair_1 * 100.0
    direction = "above" if pct_vs_fair >= 0 else "below"

    print("%s — price %s" % (args.ticker, args.price_date))
    print("  inputs:")
    print("    price        %s (%s)" % (money(args.price), args.price_date))
    print("    forward EPS  %s (%s)" % (money(args.fwd_eps), args.eps_source))
    print("    growth       %s%% (%s)" % (args.growth, args.growth_source))
    if args.div_yield is not None:
        print("    yield        %.2f%%" % args.div_yield)
    print("  fwd P/E      = %s / %s = %.2fx"
          % (money(args.price), money(args.fwd_eps), fwd_pe))
    print("  PEG          = %.2f / %s = %.2f" % (fwd_pe, args.growth, peg))
    if args.div_yield is not None:
        div_adj = fwd_pe / (args.growth + args.div_yield)
        print("  div-adj PEG  = %.2f / (%.2f + %.2f) = %.2f"
              % (fwd_pe, args.growth, args.div_yield, div_adj))
    print("  fair PEG 1.0 = %s x %s%% = %s"
          % (money(args.fwd_eps), args.growth, money(fair_1)))
    print("  fair PEG 0.5 = %s x %s%% = %s"
          % (money(args.fwd_eps), args.growth * 0.5, money(fair_05)))
    print("  fair PEG 2.0 = %s x %s%% = %s"
          % (money(args.fwd_eps), args.growth * 2.0, money(fair_2)))
    print("  price vs fair PEG 1.0: %s vs %s = %+.1f%% %s fair"
          % (money(args.price), money(fair_1), pct_vs_fair, direction))


if __name__ == "__main__":
    main()
