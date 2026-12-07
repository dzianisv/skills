#!/usr/bin/env python3
"""Validate a stocks-report/card manifest before delivery.

Root-cause gate added 2026-12-07 after the AVGO one-pager repair fixed layout
and labelling while stale data, missing basis/source fields, conflicting
verdicts, weak Weinstein evidence, and unreadable smart-money gaps remained.

The manifest is the machine-checkable contract behind a report/card. If a
figure cannot be represented here with source + as-of + basis, it does not ship.
"""
import argparse
import json
import sys
from datetime import date


def parse_date(value):
    try:
        return date.fromisoformat(str(value)[:10])
    except Exception:
        return None


def req(errors, obj, path):
    cur = obj
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur or cur[part] in (None, "", []):
            errors.append(f"missing {path}")
            return None
        cur = cur[part]
    return cur


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("manifest")
    ap.add_argument("--run-date", required=True, help="YYYY-MM-DD delivery/run date")
    ap.add_argument("--latest-close-date", required=True, help="YYYY-MM-DD latest completed US session")
    args = ap.parse_args()

    with open(args.manifest) as f:
        m = json.load(f)
    errors = []
    run_date = parse_date(args.run_date)
    latest_close = parse_date(args.latest_close_date)
    if not run_date or not latest_close:
        print("FAIL: bad --run-date or --latest-close-date")
        return 2

    for path in [
        "ticker", "generated_at", "price.value", "price.as_of", "price.session_status", "price.source",
        "lynch.forward_eps", "lynch.eps_basis", "lynch.source", "lynch.as_of", "lynch.growth_pct",
        "lynch.growth_source", "lynch.fair", "lynch.exit", "lynch.peg", "lynch.usable",
        "options.status", "weinstein.stage", "weinstein.ma_30w", "weinstein.ma_slope_window",
        "weinstein.rs_benchmark", "weinstein.rs_period", "weinstein.support", "weinstein.support_derivation",
        "weinstein.chart_series", "verdict.single_synthesis", "verdict.holder_action",
        "verdict.non_holder_action", "smart_money.text_summary", "smart_money.coverage",
        "presentation.mobile_labels_visible", "presentation.tldr_lines", "presentation.flag_scale_consistent",
    ]:
        req(errors, m, path)

    price_as_of = parse_date((m.get("price") or {}).get("as_of"))
    if price_as_of and price_as_of < latest_close:
        errors.append(f"stale price: as_of {price_as_of} before latest completed close {latest_close}")
    if (m.get("price") or {}).get("session_status") not in ("close", "intraday"):
        errors.append("price.session_status must be close or intraday")
    if (m.get("price") or {}).get("session_status") == "intraday" and not (m.get("price") or {}).get("intraday_time_et"):
        errors.append("intraday price missing intraday_time_et")

    lynch = m.get("lynch") or {}
    if lynch.get("eps_basis") not in ("GAAP", "non-GAAP", "clean GAAP", "clean non-GAAP"):
        errors.append("lynch.eps_basis must state GAAP/non-GAAP basis")
    if lynch.get("spike") and lynch.get("usable"):
        errors.append("spike Lynch arithmetic cannot be marked usable")
    if lynch.get("spike") and int(lynch.get("spike_figure_mentions", 99)) > 1:
        errors.append("spike fair/exit/PEG may appear only once, as a footnote")
    if not lynch.get("usable") and not lynch.get("unusable_reason"):
        errors.append("unusable Lynch valuation missing unusable_reason")

    options = m.get("options") or {}
    if options.get("status") == "ok":
        for k in ("as_of", "expiry", "enter", "exit", "chance_pct", "source"):
            if options.get(k) in (None, ""):
                errors.append(f"options ok but missing {k}")
        opt_as_of = parse_date(options.get("as_of"))
        if opt_as_of and opt_as_of < latest_close:
            errors.append(f"stale options chain: as_of {opt_as_of} before latest completed close {latest_close}")
    elif options.get("status") == "n/d":
        for k in ("nd_reason", "available_at"):
            if not options.get(k):
                errors.append(f"options n/d missing {k}")
        if int(options.get("nd_mentions", 99)) > 1:
            errors.append("options n/d may appear only once")
    else:
        errors.append("options.status must be ok or n/d")

    weinstein = m.get("weinstein") or {}
    series = [str(x).lower() for x in weinstein.get("chart_series") or []]
    if not any("30" in x and "week" in x for x in series):
        errors.append("Weinstein chart_series must include the 30-week MA series, not only a 50-day average")
    for k in ("volume", "base", "breadth"):
        if not weinstein.get(k):
            errors.append(f"weinstein missing {k} evidence or explicit n/d reason")

    verdict = m.get("verdict") or {}
    if verdict.get("conflicting_verdicts"):
        errors.append("conflicting verdicts remain; parent must publish one synthesis")
    if len(str(verdict.get("single_synthesis") or "")) < 20:
        errors.append("verdict.single_synthesis too short to resolve holder/non-holder action")

    smart = m.get("smart_money") or {}
    if len(str(smart.get("text_summary") or "")) < 40:
        errors.append("smart_money.text_summary missing or too short; chart footnotes are not the summary")

    figures = m.get("figures")
    if not isinstance(figures, list) or not figures:
        errors.append("figures[] missing; every headline figure needs source/as_of/basis")
    else:
        for i, fig in enumerate(figures):
            for k in ("label", "value", "source", "as_of", "basis"):
                if not isinstance(fig, dict) or fig.get(k) in (None, ""):
                    errors.append(f"figures[{i}] missing {k}")
            if isinstance(fig, dict) and fig.get("additive_uncertain"):
                errors.append(f"figures[{i}] {fig.get('label')} has unresolved additive/double-count uncertainty")

    pres = m.get("presentation") or {}
    if pres.get("mobile_labels_visible") is not True:
        errors.append("mobile section labels must be visible")
    if int(pres.get("tldr_lines", 99)) > 2:
        errors.append("TLDR must be two lines")
    if pres.get("flag_scale_consistent") is not True:
        errors.append("yellow-flag bars must use one consistent scale")

    if errors:
        print("FAIL report manifest gate:")
        for e in errors:
            print(f"- {e}")
        return 1
    print("PASS report manifest gate")
    return 0


if __name__ == "__main__":
    sys.exit(main())
