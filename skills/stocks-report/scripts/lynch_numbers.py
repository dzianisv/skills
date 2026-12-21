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
takes exactly one growth input — the forecast — and no second one. The script
also prints the market-implied growth (price ÷ forward EPS): the growth rate
the market prices in at the current price, next to the analysts' forecast
growth — a derived read-out from the same inputs, not a second growth input
(Dec 3, 2026, owner: the report must print both what growth analysts expect
and what growth the market expects at the current price).

PEG range (Dec 3, 2026, owner: the range is standard; PEG 1.0 is the standard
fair price): pass --fwd-eps-low / --fwd-eps-high (the Yahoo +1y consensus
low/high forward EPS) and the script also prints the PEG and fair-price
range at constant growth. The range comes from the EPS spread only — Yahoo
publishes no spread for the growth rate, so the range is the floor on the
true analyst disagreement, not the full range: a pessimist gives both lower
EPS and lower growth.

Dividend-adjusted fair (Dec 3, 2026, owner — the CMCSA $2.18 fair): when
--yield is given, the script also prints the dividend-adjusted fair
prices: forward EPS x (growth + yield) at div-adj PEG 1.0 / 0.5 / 2.0.
That is the same formula with the yield included, exactly as the
div-adj PEG already divides by (growth + yield). For a dividend-paying
slow grower the div-adj fair is the operative one: the plain fair is
forward EPS x growth, so at sub-1% growth it collapses to ~$0 and is
degenerate — the script labels it as such and it must never be the
headline or a level. The script prints both; the skill decides which
one is the verdict measure for the name's category.

Usage:
    python3 lynch_numbers.py --ticker GOOG --price 296.60 \
        --price-date "Dec 1, 2026 close" --fwd-eps 15.41 \
        --eps-source "Yahoo earnings estimates +1y, Dec 2026" \
        --growth 19.67 --growth-source "Yahoo earnings estimates +1y, Dec 2026" \
        --yield 0.30
"""

import argparse
import os
import sys


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lynch_guard import NA_TEXT, depressed_eps_reason  # noqa: E402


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
    parser.add_argument("--fwd-eps-low", type=float, default=None,
                        help="consensus low forward EPS in $, for the PEG "
                             "range (with --fwd-eps-high)")
    parser.add_argument("--fwd-eps-high", type=float, default=None,
                        help="consensus high forward EPS in $, for the PEG "
                             "range (with --fwd-eps-low)")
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
    parser.add_argument("--trailing-eps", type=float, default=None,
                        help="trailing GAAP EPS in $ — <= 0 trips the "
                             "depressed-EPS guard")
    parser.add_argument("--base-eps", type=float, default=None,
                        help="reported annual EPS ~3 fiscal years back — a "
                             "forward EPS below it trips the guard")
    parser.add_argument("--base-eps-label", default=None,
                        help="label for --base-eps, e.g. FY2023")
    parser.add_argument("--cyclical", default=None,
                        help="industry label when the name is a Lynch cyclical "
                             "— PEG fair value is then not printed")
    parser.add_argument("--eps-cagr", type=float, default=None,
                        help="multi-year EPS CAGR in percent (e.g. 3y, from "
                             "analyst-peter-lynch lynch_metrics.py) — <= 0 "
                             "trips the guard")
    args = parser.parse_args()

    if args.price <= 0:
        fail("--price must be positive, got %s" % args.price)
    guard = depressed_eps_reason(args.fwd_eps, args.trailing_eps,
                                 args.growth, args.eps_cagr,
                                 args.base_eps, args.base_eps_label,
                                 args.cyclical)
    if guard:
        # Turnaround / cyclical at depressed or falling EPS: PEG fair value is
        # invalid (Lynch, One Up On Wall Street, Ch. 7). Print the inputs and
        # the reason — never a fair price or a level derived from one.
        print("%s — price %s" % (args.ticker, args.price_date))
        print("  inputs:")
        print("    price        %s (%s)" % (money(args.price), args.price_date))
        print("    forward EPS  %s (%s)" % (money(args.fwd_eps), args.eps_source))
        if args.trailing_eps is not None:
            print("    trailing EPS %s" % money(args.trailing_eps))
        print("    growth       %s%% (%s)" % (args.growth, args.growth_source))
        if args.eps_cagr is not None:
            print("    EPS CAGR     %.2f%%" % args.eps_cagr)
        if args.base_eps is not None:
            print("    base EPS     %s (%s, reported)"
                  % (money(args.base_eps), args.base_eps_label or "base year"))
        if args.fwd_eps > 0:
            print("  fwd P/E      = %s / %s = %.2fx"
                  % (money(args.price), money(args.fwd_eps),
                     args.price / args.fwd_eps))
        print("  PEG          = N/A")
        print("  fair PEG 1.0 = " + NA_TEXT)
        print("    reason: " + guard)
        print("    use the turnaround/cyclical checklist in analyst-peter-lynch "
              "(balance sheet, recovery evidence, cycle position) instead")
        return
    if args.div_yield is not None and args.div_yield < 0:
        fail("--yield must not be negative, got %s" % args.div_yield)
    if (args.fwd_eps_low is None) != (args.fwd_eps_high is None):
        fail("--fwd-eps-low and --fwd-eps-high go together")
    if args.fwd_eps_low is not None:
        if args.fwd_eps_low <= 0 or args.fwd_eps_high <= 0:
            fail("--fwd-eps-low/high must be positive")
        if args.fwd_eps_low > args.fwd_eps_high:
            fail("--fwd-eps-low must not exceed --fwd-eps-high")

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
    if args.div_yield is not None:
        # Dividend-adjusted fair: same formula with the yield included —
        # at div-adj PEG 1.0 the P/E equals growth + yield. For a
        # dividend-paying slow grower this is the operative fair.
        div_total = args.growth + args.div_yield
        fair_div_1 = args.fwd_eps * div_total
        fair_div_05 = fair_div_1 * 0.5
        fair_div_2 = fair_div_1 * 2.0
        pct_div = (args.price - fair_div_1) / fair_div_1 * 100.0
        direction_div = "above" if pct_div >= 0 else "below"
        print("  fair PEG 1.0 (div-adj) = %s x (%.2f%% + %.2f%%) = %s"
              % (money(args.fwd_eps), args.growth, args.div_yield,
                 money(fair_div_1)))
        print("  fair PEG 0.5 (div-adj) = %s" % money(fair_div_05))
        print("  fair PEG 2.0 (div-adj) = %s" % money(fair_div_2))
        print("  price vs fair PEG 1.0 (div-adj): %s vs %s = %+.1f%% %s fair"
              % (money(args.price), money(fair_div_1), pct_div,
                 direction_div))
    if args.growth < 1.0:
        # Plain fair is forward EPS x ~0: degenerate, never a level.
        print("  NOTE: plain fair is degenerate at sub-1% growth "
              "(fair = EPS x ~0) — for a dividend payer use the "
              "div-adj fair above; with no yield there is no usable fair")
    print("  price vs fair PEG 1.0: %s vs %s = %+.1f%% %s fair"
          % (money(args.price), money(fair_1), pct_vs_fair, direction))
    # Market-implied growth (Dec 3, 2026, owner: print what growth the market
    # expects at the current price, next to what analysts expect). At PEG 1.0
    # fair = EPS x growth, so the growth priced in by the market is
    # price / forward EPS. Derived from the same inputs, not a second input.
    implied_growth = args.price / args.fwd_eps
    gap = args.growth - implied_growth
    gap_word = "less" if gap >= 0 else "more"
    print("  market-implied growth = %s / %s = %.2f%%"
          % (money(args.price), money(args.fwd_eps), implied_growth))
    print("    (the growth the market prices in at the current price; "
          "analysts expect %.2f%% — the market prices %.2fpp %s)"
          % (args.growth, abs(gap), gap_word))
    if args.fwd_eps_low is not None:
        # Range from the analyst EPS spread at constant growth: the low EPS
        # gives the high PEG (and low fair), the high EPS the low PEG.
        pe_low = args.price / args.fwd_eps_low
        pe_high = args.price / args.fwd_eps_high
        peg_high = pe_low / growth
        peg_low = pe_high / growth
        fair_low = args.fwd_eps_low * growth
        fair_high = args.fwd_eps_high * growth
        print("  range (analyst EPS spread, growth held at %s%% — Yahoo "
              "publishes no growth spread):" % args.growth)
        print("    EPS low  %s -> fwd P/E %.2fx -> PEG %.2f -> "
              "fair PEG 1.0 %s"
              % (money(args.fwd_eps_low), pe_low, peg_high,
                 money(fair_low)))
        print("    EPS high %s -> fwd P/E %.2fx -> PEG %.2f -> "
              "fair PEG 1.0 %s"
              % (money(args.fwd_eps_high), pe_high, peg_low,
                 money(fair_high)))
        print("    PEG %.2f-%.2f, fair %s-%s (avg PEG %.2f, fair %s)"
              % (peg_low, peg_high, money(fair_low), money(fair_high),
                 peg, money(fair_1)))
        if args.div_yield is not None:
            div_total = args.growth + args.div_yield
            div_adj = fwd_pe / div_total
            peg_div_high = pe_low / div_total
            peg_div_low = pe_high / div_total
            fair_div_1 = args.fwd_eps * div_total
            fair_div_low = args.fwd_eps_low * div_total
            fair_div_high = args.fwd_eps_high * div_total
            print("    div-adj: EPS low %s -> PEG %.2f -> fair (div-adj) %s"
                  % (money(args.fwd_eps_low), peg_div_high,
                     money(fair_div_low)))
            print("    div-adj: EPS high %s -> PEG %.2f -> fair (div-adj) %s"
                  % (money(args.fwd_eps_high), peg_div_low,
                     money(fair_div_high)))
            print("    div-adj PEG %.2f-%.2f, fair (div-adj) %s-%s "
                  "(avg div-adj PEG %.2f, fair %s)"
                  % (peg_div_low, peg_div_high, money(fair_div_low),
                     money(fair_div_high), div_adj, money(fair_div_1)))


if __name__ == "__main__":
    main()
