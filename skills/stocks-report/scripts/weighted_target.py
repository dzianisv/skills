#!/usr/bin/env python3
"""weighted_target.py — TipRanks >=4-star weighted analyst target (computation).

Implements the stocks-report skill's analyst-target rule exactly:
  * only analysts with a TipRanks star rating of 4 or more, latest target
    per analyst;
  * weight each target by stars x average return % (average return <= 0
    gets weight 0);
  * a target counts only if issued/reaffirmed AFTER the regime-break
    cutoff (--cutoff) and no more than 90 days before --as-of;
  * if every weight is 0, print the unweighted median of the qualifying
    targets and say so in the cell.

The script COMPUTES from analyst rows; it does not fetch them. Input is a
JSON file (--rows) with one row per analyst:
    {"analyst": "Matt Bryson", "firm": "Wedbush", "stars": 5,
     "avg_return_pct": 75.2, "target": 293.0, "target_date": "2026-11-18",
     "rating": "buy"}
stars and avg_return_pct come from TipRanks (profile / expert page);
target and target_date come from the forecast page. A row missing stars,
average return, or target is excluded, with the reason named.

It NEVER prints the unfiltered headline consensus as the weighted target:
if no star rating is present for any row, or no row qualifies, it exits
non-zero with the reason instead of a number. The unfiltered mean of the
qualifying rows is printed only as a labelled cross-check.

Fetch status (checked Dec 4, 2026 — re-run --fetch-check to re-test):
  * tipranks.com HTML pages answer curl with Cloudflare's "Just a
    moment" challenge (HTTP 403). Direct scraping from this VM is blocked.
  * Legacy /api/stocks/* actions (getForecast, getStock, getStockData,
    getPriceTargets, getForecastData, getStockForecast,
    getAnalystConsensus, getConsensus, getRatings, getStockRatings,
    getStockInfo, getCompanyData, getAnalystPriceTargets,
    getStockForecastData, getTopAnalystsConsensus) all answer 404;
    stock-analysis/payload.json and forecast/payload.json answer 404
    since Nov 2026.
  * /api/experts/getExperts answers 200 but returns TipRanks AI experts
    only (no price targets, no average returns); its Stars field is
    broken (12633.0 for every row).
  * /_tr/api/ redirects to a 404 app shell.
  * browser.open (the crawler) CAN read the forecast page (analyst, firm,
    rating, target, date) and profile pages (rating history, overall
    average return, success rate) — but star ratings are image-rendered
    and never appear in crawlable text (no star character, no word
    "star" in the page text), and the forecast table truncates to the
    15 most recent rows of ~44, so the crawler path cannot supply a
    complete >=4-star set.
  * Live route (verified Dec 4, 2026, from the API.SH docs example
    response): API.SH TipRanks API (/tipranks/v1/forecast, 1 credit per
    call, 1,000 free credits/month, no card) returns per-expert firm,
    success rate, average return, full rating history AND the star
    rating (rankings[].stars / originalStars) — the one field the
    >=4-star filter needs. Fetch + map with
    ~/workspace/custom-connectors/custom.api-sh/bin/fetch_forecast.py
    (custom.api-sh connection, x-api-key header); it writes the rows
    JSON this script consumes. Account + key pending as of Dec 4, 2026
    (free signup at api.sh, email confirmation, key under API keys);
    until the key is stored the cell stays n/d with the reason.

Usage:
    python3 weighted_target.py --ticker NVDA --rows nvda-rows.json \
        --cutoff 2026-11-12 --as-of 2026-12-04 [--out nvda-target.json]
    python3 weighted_target.py --fetch-check
    python3 weighted_target.py --self-test
"""

import argparse
import json
import math
import statistics
import sys
import urllib.request
from datetime import date

MAX_AGE_DAYS = 90
MIN_STARS = 4

# Endpoints probed Dec 4, 2026 (see module docstring). --fetch-check
# re-tests them live; the expected column is what they returned then.
FETCH_PROBES = [
    ("https://www.tipranks.com/stocks/nvda/forecast",
     "403 Cloudflare challenge"),
    ("https://www.tipranks.com/api/stocks/getForecast/?ticker=NVDA",
     "404 action not found"),
    ("https://www.tipranks.com/api/stocks/getStockData/?ticker=NVDA&period=3",
     "404 action not found"),
    ("https://www.tipranks.com/stocks/nvda/forecast/payload.json",
     "404 since Nov 2026"),
    ("https://www.tipranks.com/api/experts/getExperts/?ticker=NVDA",
     "200 but AI experts only, no targets"),
    ("https://www.tipranks.com/_tr/api/stocks/getForecast/?ticker=NVDA",
     "307 then 404 app shell"),
]


def parse_day(value, field, analyst):
    """A YYYY-MM-DD string to a date, or None (never guessed)."""
    if not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value.strip()[:10])
    except ValueError:
        print("warning: %s: unparseable %s %r — row excluded"
              % (analyst, field, value), file=sys.stderr)
        return None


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


def qualify(rows, cutoff, as_of):
    """Split rows into qualifying (>=4 stars, fresh target) and excluded.

    Returns (qualifying, excluded) where each entry is the row plus a
    "_weight" (qualifying) or "_reason" (excluded) field.
    """
    qualifying = []
    excluded = []
    for row in rows:
        name = row.get("analyst") or row.get("name") or "?"
        stars = num(row.get("stars"))
        if stars is None:
            excluded.append((row, "no star rating in input"))
            continue
        if stars < MIN_STARS:
            excluded.append((row, "stars %.1f < %d" % (stars, MIN_STARS)))
            continue
        target = num(row.get("target"))
        if target is None:
            excluded.append((row, "no price target"))
            continue
        target_day = parse_day(row.get("target_date"), "target_date", name)
        if target_day is None:
            excluded.append((row, "no usable target date"))
            continue
        if target_day <= cutoff:
            excluded.append((row, "target %s not after cutoff %s"
                            % (target_day, cutoff)))
            continue
        age = (as_of - target_day).days
        if age < 0:
            excluded.append((row, "target date %s is in the future"
                            % target_day))
            continue
        if age > MAX_AGE_DAYS:
            excluded.append((row, "target %d days old (> %d)"
                            % (age, MAX_AGE_DAYS)))
            continue
        avg = num(row.get("avg_return_pct"))
        if avg is None:
            excluded.append((row, "no average return in input"))
            continue
        weight = stars * max(avg, 0.0)
        entry = dict(row)
        entry["_weight"] = weight
        entry["_target"] = target
        qualifying.append(entry)
    return qualifying, excluded


def compute(ticker, rows, cutoff, as_of):
    """The weighted target, or raises ValueError with the reason."""
    if not rows:
        raise ValueError("no analyst rows in input")
    if all(num(r.get("stars")) is None for r in rows):
        raise ValueError(
            "no star rating present for any row — the >=4-star filter "
            "cannot be applied; refusing to emit the unfiltered average "
            "as the weighted target")
    qualifying, excluded = qualify(rows, cutoff, as_of)
    if not qualifying:
        raise ValueError(
            "no analyst qualifies (%d rows read, %d excluded) — see "
            "excluded reasons" % (len(rows), len(excluded)))
    targets = [q["_target"] for q in qualifying]
    weights = [q["_weight"] for q in qualifying]
    total_weight = sum(weights)
    if total_weight > 0:
        weighted = sum(w * t for w, t in zip(weights, targets)) / total_weight
        method = "weighted"
    else:
        weighted = statistics.median(targets)
        method = "median-fallback (all weights 0)"
    return {
        "ticker": ticker,
        "as_of": as_of.isoformat(),
        "cutoff": cutoff.isoformat(),
        "weighted_target": round(weighted, 2),
        "method": method,
        "analysts_qualifying": len(qualifying),
        "analysts_read": len(rows),
        "analysts_excluded": len(excluded),
        "unweighted_mean": round(statistics.mean(targets), 2),
        "unweighted_median": round(statistics.median(targets), 2),
        "target_low": min(targets),
        "target_high": max(targets),
        "qualifying": [
            {"analyst": q.get("analyst"), "firm": q.get("firm"),
             "stars": q.get("stars"), "avg_return_pct": q.get("avg_return_pct"),
             "target": q["_target"], "target_date": q.get("target_date"),
             "weight": round(q["_weight"], 2)} for q in qualifying],
        "excluded": [
            {"analyst": r.get("analyst"), "reason": reason}
            for r, reason in excluded],
    }


def cell_text(result):
    """The one-line cell text for the report table."""
    as_of = date.fromisoformat(result["as_of"])
    text = "$%.2f (%d analysts, >=4★, TipRanks %s)" % (
        result["weighted_target"], result["analysts_qualifying"],
        as_of.strftime("%b %-d"))
    if result["method"].startswith("median-fallback"):
        text += " [median fallback: all weights 0]"
    return text


def fetch_check():
    """Probe the known TipRanks routes and print what answers."""
    print("TipRanks fetch check (live probe):")
    live = False
    for url, expected in FETCH_PROBES:
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0",
            "Accept": "application/json, text/html",
        })
        try:
            with urllib.request.urlopen(req, timeout=12) as resp:
                body = resp.read(200)
                got = "HTTP %d (%d bytes)" % (resp.status, len(body))
                if resp.status == 200 and b"Just a moment" in body:
                    got += " — Cloudflare challenge page"
                if "getExperts" in url:
                    live = True
        except Exception as exc:  # HTTPError, URLError, timeout
            got = "error: %s" % exc
        print("  %-70s -> %s [Dec 4: %s]" % (url, got, expected))
    print("live pull: %s" % (
        "BLOCKED — no route returns forecast rows with stars"
        if not live else
        "PARTIAL — /api/experts/getExperts answers but carries no "
        "targets; live pull still blocked"))


def self_test():
    """Hand-computed fixture (labelled synthetic) + real-rows refusal test.

    Fixture math, cutoff 2026-11-12, as-of 2026-12-04:
    qualifying rows are Ana (5 stars, +80%, $300, w=400),
    Ben (4 stars, +50%, $200, w=200) and Cat (4 stars, -10%, $250, w=0).
    Weighted = (400*300 + 200*200 + 0*250) / 600 = $266.67.
    Unweighted mean/median of qualifying = $250.00. Range $200-$300.
    """
    cutoff = date(2026, 11, 12)
    as_of = date(2026, 12, 4)
    rows = [
        {"analyst": "Ana One", "firm": "Synthetic", "stars": 5,
         "avg_return_pct": 80.0, "target": 300, "target_date": "2026-11-23"},
        {"analyst": "Ben Two", "firm": "Synthetic", "stars": 4,
         "avg_return_pct": 50.0, "target": 200, "target_date": "2026-11-24"},
        {"analyst": "Cat Three", "firm": "Synthetic", "stars": 4,
         "avg_return_pct": -10.0, "target": 250, "target_date": "2026-11-25"},
        {"analyst": "Dan Four", "firm": "Synthetic", "stars": 3,
         "avg_return_pct": 90.0, "target": 400, "target_date": "2026-11-23"},
        {"analyst": "Eve Five", "firm": "Synthetic", "stars": 5,
         "avg_return_pct": 60.0, "target": 100, "target_date": "2026-11-01"},
        {"analyst": "Fay Six", "firm": "Synthetic", "stars": 5,
         "avg_return_pct": 70.0, "target": 500, "target_date": "2026-08-01"},
        {"analyst": "Gus Seven", "firm": "Synthetic", "stars": 4,
         "avg_return_pct": 40.0, "target": None, "target_date": "2026-11-23"},
        {"analyst": "Hal Eight", "firm": "Synthetic", "stars": 5,
         "avg_return_pct": 90.0, "target": 999, "target_date": "2026-11-12"},
        {"analyst": "Ida Nine", "firm": "Synthetic", "stars": 5,
         "avg_return_pct": 90.0, "target": 888, "target_date": "2026-09-04"},
    ]
    result = compute("TEST", rows, cutoff, as_of)
    assert result["weighted_target"] == 266.67, result
    assert result["method"] == "weighted", result
    assert result["analysts_qualifying"] == 3, result
    assert result["analysts_read"] == 9, result
    assert result["unweighted_mean"] == 250.0, result
    assert result["unweighted_median"] == 250.0, result
    assert result["target_low"] == 200 and result["target_high"] == 300
    assert cell_text(result) == "$266.67 (3 analysts, >=4★, TipRanks Dec 4)"
    # Median fallback: every qualifying weight is 0.
    rows2 = [
        {"analyst": "Hal Zero", "firm": "Synthetic", "stars": 4,
         "avg_return_pct": -5.0, "target": 210, "target_date": "2026-11-20"},
        {"analyst": "Ida Zero", "firm": "Synthetic", "stars": 5,
         "avg_return_pct": 0.0, "target": 230, "target_date": "2026-11-21"},
    ]
    result2 = compute("TEST", rows2, cutoff, as_of)
    assert result2["weighted_target"] == 220.0, result2
    assert result2["method"].startswith("median-fallback"), result2
    # No stars anywhere: refuse, never emit the unfiltered average.
    rows3 = [{"analyst": "No Stars", "firm": "Synthetic", "stars": None,
              "avg_return_pct": 50.0, "target": 300,
              "target_date": "2026-11-23"}]
    try:
        compute("TEST", rows3, cutoff, as_of)
    except ValueError as exc:
        assert "no star rating" in str(exc), exc
    else:
        raise AssertionError("no-stars input did not refuse")
    print("self-test OK: weighted $266.67 (3 qualifying of 9), "
          "median fallback $220.00, no-stars refusal raised")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="TipRanks >=4-star weighted analyst target "
                    "(computation only — see module docstring for fetch status)")
    parser.add_argument("--ticker", help="ticker, e.g. NVDA")
    parser.add_argument("--rows", help="JSON file with analyst rows")
    parser.add_argument("--cutoff", help="regime-break date YYYY-MM-DD; "
                        "targets must be dated after it")
    parser.add_argument("--as-of", help="pull date YYYY-MM-DD "
                        "(default: today)")
    parser.add_argument("--out", help="write result JSON here")
    parser.add_argument("--fetch-check", action="store_true",
                        help="probe the known TipRanks routes and report")
    parser.add_argument("--self-test", action="store_true",
                        help="run the hand-computed fixture checks")
    args = parser.parse_args(argv)

    if args.self_test:
        self_test()
        return 0
    if args.fetch_check:
        fetch_check()
        return 0
    if not (args.ticker and args.rows and args.cutoff):
        parser.error("--ticker, --rows and --cutoff are required "
                     "(or use --fetch-check / --self-test)")
    try:
        with open(args.rows) as handle:
            rows = json.load(handle)
    except (OSError, ValueError) as exc:
        print("error: cannot read rows file %s: %s" % (args.rows, exc),
              file=sys.stderr)
        return 2
    if isinstance(rows, dict):  # fixture files wrap the list in metadata
        rows = rows.get("rows", [])
    cutoff = parse_day(args.cutoff, "cutoff", "args")
    as_of = parse_day(args.as_of, "as-of", "args") if args.as_of else date.today()
    if cutoff is None or as_of is None:
        print("error: --cutoff and --as-of must be YYYY-MM-DD dates",
              file=sys.stderr)
        return 2
    try:
        result = compute(args.ticker.upper(), rows, cutoff, as_of)
    except ValueError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    if args.out:
        with open(args.out, "w") as handle:
            json.dump(result, handle, indent=2)
    print(json.dumps(result, indent=2))
    print("CELL: " + cell_text(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
