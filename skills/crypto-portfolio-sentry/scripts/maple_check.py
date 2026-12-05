#!/usr/bin/env python3
"""Maple credit check — daily loan-book health for the syrup pools.

The daily sentry (watch.py) watches prices and NAVs; it cannot see
inside Maple's loan book. This script is the cheap look inside: one
keyless GraphQL call to Maple's own public API, no auth, stdlib only.

    POST https://api.maple.finance/v2/graphql
    { syrupGlobals { collateralRatio collateralValue loansValue apy
                     aumTimeSeries(range: WEEK) { loansUsd collateralUsd } } }

Field scales (verified live Dec 5, 2026 — the API returns raw strings):
  collateralRatio: percent x 1e6  (136121813 -> 136.12%)
  collateralValue / loansValue: USD x 1e6  (1055153405522185 -> $1,055.15M)
  apy: a FRACTION x 1e30 — percent = raw / 1e28
  (51126132950948152211697801545 -> 0.0511 -> 5.11%). Dividing by 1e30
  gives 0.05, which is the fraction, not the percent.
  aumTimeSeries points: loansUsd / collateralUsd are raw strings on an
  undocumented scale — only PERCENT CHANGES within the series are used,
  so the scale cancels out. The series ratio (collateral/loans per
  point) sits on a different perimeter from syrupGlobals.collateralRatio
  (series ~117-126% vs globals 136.12% on Dec 5) — never mix the two
  levels; the series is used for 7-day DELTAS only.

Schema notes (all found by probing, Dec 5, 2026 — introspection is
disabled on this endpoint):
  - `spotApy` does NOT exist on SyrupGlobals (400s). The APY field is
    named `apy`.
  - `aumTimeSeries` is NOT a top-level Query field; it is nested under
    `syrupGlobals` and REQUIRES a `range: TimeRange!` argument
    (WEEK returns the last 7 daily points, YEAR the trailing year).
  - `AumTimePoint` has NO `date` field; points are ordered oldest to
    newest, so points[0] is 7 days ago and points[-1] is today.
  - `assetsUsd` in the series jumps erratically (100x day-to-day) and
    is NOT used.

Checks — WARN lines, print-only. No Telegram sending: the cron reads
this output and decides delivery, same as watch.py's print-only mode.
  (a) collateralRatio < 150% -> WARN. Observed range: 148.35% (May 18,
      Yearn risk-score), 152.47% (Nov 13), 151.6% (Nov 16), ~153.9%
      (Nov 26, LlamaRisk/TID pool level). 150% sits just below the
      November range, so a breach means worse than any point in the
      Nov window. (Yearn's own monitor uses a looser 140% line.)
  (b) series ratio down >3pp in 7 days -> WARN. Nov 13-26 the ratio
      moved +1.4pp over 13 days; a 3pp weekly drop is outside that.
  (c) series loansUsd down >10% in 7 days -> WARN (deposit flight).
      Reference case: pool assets fell $856M -> $615M (-28%) Nov 19-26,
      2026 (TID Research) — this check is built to catch exactly that.
  (d) syrupUSDC NAV up <0.05% in 7 days (CoinGecko market_chart) while
      apy >4% -> WARN (yield not accruing). NOTE on the threshold: at
      ~5% APY the healthy weekly NAV rise is ~0.096% (5.11/52), and the
      live week of Dec 5 printed +0.094% — a literal 0.1%/7d line would
      fire on a perfectly healthy week, so the line is half the
      expected accrual (0.05%). A stalled NAV with a 5% headline APY
      means the accrual is not reaching holders.

What this script CANNOT see (stays a periodic agent deep-dive,
triggered by these warnings or monthly): borrower identities, the
affiliated-wallet share of loans (the Nov 2026 Bitquery finding: 70%
of loans to Maple-affiliated wallets at 2.7% vs 7% market), loan
rates, borrower concentration (top-3 = 66% of the book, Nov 26), and
per-loan margin-call distance (e.g. the two XRP loans at ~136-139%
coverage, 2-4% from margin call). Those need on-chain tracing and
third-party assessments (Bitquery, LlamaRisk, TID) — no public
endpoint exposes them.

State: ~/.cache/crypto-portfolio-sentry/maple_state.json — a daily
snapshot log (ratio, loans, collateral, apy, NAV), 30 days kept.
A failed Maple fetch exits 1 and never touches state. A failed
CoinGecko fetch only skips check (d).

Usage:
    python3 maple_check.py [--state PATH] [--backtest]

--backtest runs the checks against the published Nov 2026 reference
points and exits 0 only if every case behaves as expected (see
backtest() for the cases). Exit 0 on a good read even with warnings.
"""

import argparse
import json
import os
import sys
import urllib.request
from datetime import date

MAPLE_GRAPHQL = "https://api.maple.finance/v2/graphql"
COINGECKO_NAV = (
    "https://api.coingecko.com/api/v3/coins/syrupusdc/market_chart"
    "?vs_currency=usd&days=7&interval=daily"
)
DEFAULT_STATE = os.path.expanduser("~/.cache/crypto-portfolio-sentry/maple_state.json")

RATIO_FLOOR = 150.0    # (a) collateralRatio below this -> WARN
RATIO_DROP_PP = 3.0    # (b) series ratio down more than this in 7d -> WARN
LOANS_DROP = 0.10      # (c) series loansUsd down more than this in 7d -> WARN
NAV_FLAT = 0.0005      # (d) NAV up less than this in 7d while APY > 4% -> WARN
APY_FLOOR = 4.0        # (d) only meaningful if the pool claims > 4% APY

SYRUP_QUERY = (
    "{ syrupGlobals { collateralRatio collateralValue loansValue apy "
    "aumTimeSeries(range: WEEK) { loansUsd collateralUsd } } }"
)


def fetch_json(url, data=None):
    headers = {"User-Agent": "crypto-portfolio-sentry/1.0",
               "Content-Type": "application/json"}
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(url, data=body, headers=headers)
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.load(r)


def fetch_maple():
    """(ratio %, loans USD, collateral USD, apy %, series points).

    Series points are (loans_raw, collateral_raw) oldest to newest.
    Raises on any fetch/parse problem; the caller exits 1.
    """
    d = fetch_json(MAPLE_GRAPHQL, {"query": SYRUP_QUERY})
    if "errors" in d:
        raise ValueError(f"GraphQL errors: {d['errors']}")
    g = d["data"]["syrupGlobals"]
    ratio = float(g["collateralRatio"]) / 1e6
    loans = float(g["loansValue"]) / 1e6
    collateral = float(g["collateralValue"]) / 1e6
    apy = float(g["apy"]) / 1e28  # fraction x 1e30 -> percent
    # Cross-check: the ratio must equal collateral / loans.
    if loans <= 0 or abs(collateral / loans * 100 - ratio) > 0.5:
        raise ValueError(
            f"ratio {ratio:.2f}% inconsistent with "
            f"collateral ${collateral:,.0f} / loans ${loans:,.0f}")
    series = [(float(p["loansUsd"]), float(p["collateralUsd"]))
              for p in g.get("aumTimeSeries") or []]
    return ratio, loans, collateral, apy, series


def fetch_nav_change_7d():
    """syrupUSDC NAV change over the last 7 days (fraction), CoinGecko."""
    d = fetch_json(COINGECKO_NAV)
    pts = [p[1] for p in d.get("prices", []) if p[1]]
    if len(pts) < 2 or pts[0] <= 0:
        raise ValueError("too few NAV points")
    return pts[-1] / pts[0] - 1, pts[-1]


# --- pure check functions (also used by --backtest) ---

def check_ratio_level(ratio):
    return ratio < RATIO_FLOOR


def check_ratio_drop(ratio_now, ratio_7d_ago):
    return (ratio_7d_ago - ratio_now) > RATIO_DROP_PP


def check_loans_drop(loans_now, loans_7d_ago):
    if loans_7d_ago <= 0:
        return False
    return (loans_now / loans_7d_ago - 1) < -LOANS_DROP


def check_nav_flat(nav_chg_7d, apy):
    return apy > APY_FLOOR and nav_chg_7d < NAV_FLAT


def load_state(path):
    try:
        with open(path) as f:
            s = json.load(f)
    except (FileNotFoundError, ValueError):
        s = {}
    s.setdefault("history", [])
    return s


def save_state(path, state):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f, indent=2)
    os.replace(tmp, path)


def backtest():
    """Run the checks on the published Nov 2026 reference points.

    Returns True iff every case behaves as expected.
    """
    cases = [
        # (name, got, want, note)
        ("(a) ratio 152.47% (Nov 13) does not fire",
         check_ratio_level(152.47), False, "top of Nov range"),
        ("(a) ratio 151.60% (Nov 16) does not fire",
         check_ratio_level(151.60), False, ""),
        ("(a) ratio 153.92% (Nov 26) does not fire",
         check_ratio_level(153.92), False, ""),
        ("(a) ratio 148.35% (May 18) fires",
         check_ratio_level(148.35), True, "below the 150% line"),
        ("(a) ratio 136.12% (live Dec 5) fires",
         check_ratio_level(136.12), True, ""),
        ("(b) ratio 152.47 -> 153.92 (+1.45pp) does not fire",
         check_ratio_drop(153.92, 152.47), False, "Nov 13-26 path"),
        ("(b) ratio 152.47 -> 148.90 (-3.57pp) fires",
         check_ratio_drop(148.90, 152.47), True, ""),
        ("(b) series ratio 126.04 -> 117.27 (-6.88pp, live week) fires",
         check_ratio_drop(117.27, 126.04), True, ""),
        ("(c) AUM 856.42 -> 615.06 (-28.2%, Nov 19-26) fires",
         check_loans_drop(615.06, 856.42), True, "the reference case"),
        ("(c) loans -10.75% (live week) fires",
         check_loans_drop(0.8925, 1.0), True, ""),
        ("(c) loans -5.0% does not fire",
         check_loans_drop(0.95, 1.0), False, ""),
        ("(d) NAV +0.094% (live week) at APY 5.11% does not fire",
         check_nav_flat(0.00094, 5.11), False,
         "healthy week; a literal 0.1% line would have false-fired"),
        ("(d) NAV +0.02% at APY 5.1% fires",
         check_nav_flat(0.0002, 5.1), True, "accrual stalled"),
        ("(d) NAV +0.02% at APY 3.0% does not fire",
         check_nav_flat(0.0002, 3.0), False, "APY gate"),
    ]
    ok = True
    for name, got, want, note in cases:
        status = "PASS" if got == want else "FAIL"
        if got != want:
            ok = False
        extra = f" — {note}" if note else ""
        print(f"{status}: {name} (got {got}, want {want}){extra}")
    print("BACKTEST: " + ("ALL PASS" if ok else "FAILURES — thresholds wrong"))
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--state", default=DEFAULT_STATE)
    ap.add_argument("--backtest", action="store_true",
                    help="run the checks on published Nov 2026 reference "
                         "points instead of a live read")
    args = ap.parse_args()

    if args.backtest:
        return 0 if backtest() else 1

    try:
        ratio, loans, collateral, apy, series = fetch_maple()
    except Exception as e:
        print(f"ERROR: could not fetch Maple syrupGlobals: {e}")
        return 1

    print(f"Maple syrupGlobals: collateralRatio {ratio:.2f}% "
          f"(collateral ${collateral:,.0f} / loans ${loans:,.0f}), "
          f"APY {apy:.2f}%")

    warned = False

    # --- (a) absolute ratio level ---
    if check_ratio_level(ratio):
        warned = True
        print(f"WARN: Maple collateral ratio {ratio:.2f}% is BELOW the "
              f"150% line (Nov range was 151.6-153.9%; Yearn's monitor "
              f"line is 140%). The loan book's buffer is thinner than "
              f"any point in November.")
    else:
        print(f"Maple collateral ratio {ratio:.2f}% OK (>= 150%)")

    # --- (b)+(c) 7-day moves from the API's own WEEK series ---
    if len(series) >= 2:
        l0, c0 = series[0]
        l1, c1 = series[-1]
        r0 = c0 / l0 * 100 if l0 else None
        r1 = c1 / l1 * 100 if l1 else None
        loans_chg = l1 / l0 - 1 if l0 else 0
        print(f"Maple 7d series ({len(series)} daily points): loans "
              f"{loans_chg*100:+.2f}%, collateral "
              f"{(c1/c0-1)*100:+.2f}%, series ratio "
              f"{r0:.2f}% -> {r1:.2f}% ({r1-r0:+.2f}pp)")
        if r0 is not None and check_ratio_drop(r1, r0):
            warned = True
            print(f"WARN: Maple series collateral ratio fell "
                  f"{r0-r1:.2f}pp in 7 days ({r0:.2f}% -> {r1:.2f}%) — "
                  f"collateral is shrinking faster than the loan book. "
                  f"Can fire in a broad crypto selloff (collateral "
                  f"prices falling); check whether the driver is prices "
                  f"or loan-book shrinkage.")
        if check_loans_drop(l1, l0):
            warned = True
            print(f"WARN: Maple loans down {abs(loans_chg)*100:.1f}% in 7 "
                  f"days — deposit flight / loans not being replaced. "
                  f"Nov 19-26 the pool's assets fell 28% the same way.")
    else:
        print("Maple 7d series: too few points returned, (b)/(c) skipped")

    # --- (d) NAV accrual vs headline APY (non-fatal) ---
    nav = None
    try:
        nav_chg, nav_now = fetch_nav_change_7d()
        nav = nav_now
        expected = apy / 52 / 100
        print(f"syrupUSDC NAV 7d: {nav_chg*100:+.3f}% (now ${nav_now:.4f}; "
              f"healthy week at {apy:.2f}% APY is ~{expected*100:.3f}%)")
        if check_nav_flat(nav_chg, apy):
            warned = True
            print(f"WARN: syrupUSDC NAV rose only {nav_chg*100:.3f}% in 7 "
                  f"days while the pool claims {apy:.2f}% APY — yield is "
                  f"not accruing to holders. Confirm against the vault's "
                  f"convertToAssets before acting.")
    except Exception as e:
        print(f"NAV check skipped: CoinGecko market_chart failed ({e})")

    # --- record today's snapshot (30-day log) ---
    state = load_state(args.state)
    today = date.today().isoformat()
    hist = state["history"]
    if not hist or hist[-1].get("date") != today:
        hist.append({"date": today, "ratio": round(ratio, 2),
                     "loans_usd": round(loans, 2),
                     "collateral_usd": round(collateral, 2),
                     "apy": round(apy, 2),
                     "nav": nav})
        state["history"] = hist[-30:]
    save_state(args.state, state)

    print("Maple credit check: " + ("WARNINGS ABOVE — review the book"
                                     if warned else "all checks OK"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
