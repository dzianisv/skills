#!/usr/bin/env python3
"""Print the live 3-month US T-bill yield from Treasury.gov.

FRED DGS3MO CSV is unreliable from this environment (403 / timeout).
The canonical source is the Treasury daily yield-curve CSV:

    https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/{YYYY}/all?type=daily_treasury_yield_curve&field_tdr_date_value={YYYY}&page&_format=csv

Usage:
    python3 tbill.py [--year YYYY]

Prints one line: date, 3 Mo yield percent, source URL.
Exit 0 on a good read, 1 if the CSV cannot be fetched or parsed.
"""

import argparse
import csv
import datetime
import io
import sys
import urllib.request

UA = "analyst-crypto/1.0"
URL = (
    "https://home.treasury.gov/resource-center/data-chart-center/"
    "interest-rates/daily-treasury-rates.csv/{year}/all"
    "?type=daily_treasury_yield_curve&field_tdr_date_value={year}"
    "&page&_format=csv"
)


def fetch_csv(year):
    url = URL.format(year=year)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=25) as r:
        return url, r.read().decode("utf-8", "replace")


def latest_3m(text):
    reader = csv.DictReader(io.StringIO(text))
    rows = list(reader)
    if not rows:
        raise ValueError("Treasury CSV has no rows")
    # Newest date is first in the published file; still pick max date.
    best = None
    for row in rows:
        raw_date = (row.get("Date") or "").strip()
        raw_yield = (row.get("3 Mo") or "").strip()
        if not raw_date or not raw_yield:
            continue
        try:
            dt = datetime.datetime.strptime(raw_date, "%m/%d/%Y").date()
            yld = float(raw_yield)
        except ValueError:
            continue
        if best is None or dt > best[0]:
            best = (dt, yld)
    if best is None:
        raise ValueError("no parseable 3 Mo rows in Treasury CSV")
    return best


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--year", type=int,
                    default=datetime.date.today().year)
    args = ap.parse_args()
    try:
        url, text = fetch_csv(args.year)
        # Year-start: January 1-3 may still need last year's file.
        try:
            asof, yld = latest_3m(text)
        except ValueError:
            url, text = fetch_csv(args.year - 1)
            asof, yld = latest_3m(text)
    except Exception as e:
        print(f"ERROR: Treasury.gov 3M T-bill fetch failed: {e}")
        return 1
    age = (datetime.date.today() - asof).days
    stale = " STALE" if age > 7 else ""
    print(f"3M T-bill: {yld:.2f}% as of {asof.isoformat()} "
          f"(Treasury.gov daily yield curve){stale}")
    print(f"source: {url}")
    if age > 7:
        print(f"WARNING: T-bill print is {age} days old — do not treat as live")
    return 0


if __name__ == "__main__":
    sys.exit(main())
