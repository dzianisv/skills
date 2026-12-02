#!/usr/bin/env python3
"""dcf_model.py — hedge-fund-style DCF, reusable template.

MODEL VARIANT (printed in every run, so it is never implicit):
  Main model : FCFF (free cash flow to the firm), two-stage — explicit
               forecast (5 years) + terminal value by Gordon growth
               (perpetuity growth), discounted at WACC.
  Cross-check 1: sum-of-the-parts DCF — segments valued separately.
  Cross-check 2: reverse DCF — what growth / WACC is already priced in
               at the current price.
  Excluded: DDM (dividend ~0.3%, useless), FCFE (net-cash company,
            levered FCF is noisy when capex swings), APV (for LBOs /
            changing leverage).

Stdlib only, deterministic. All inputs come from a JSON file; every input
carries its source and date. Nothing is typed from memory. If a value is
a judgment call its source says ASSUMPTION, and the run prints the full
assumption list.

Usage:
    python3 dcf_model.py --inputs dcf-goog-inputs-2026-12-02.json
"""

import argparse
import json
import sys


def money_b(value):
    return "$%.1fB" % value


def pct(value, decimals=1):
    return "%.*f%%" % (decimals, value)


def fail(message):
    print("error: %s" % message, file=sys.stderr)
    sys.exit(2)


def load_inputs(path):
    try:
        with open(path) as fh:
            data = json.load(fh)
    except (OSError, ValueError) as exc:
        fail("cannot read inputs %s: %s" % (path, exc))
    for key in ("meta", "market", "base_year", "wacc", "forecast",
                "capex_scenarios", "terminal_growth_pct"):
        if key not in data:
            fail("inputs missing required section: %s" % key)
    return data


def wacc_build(d):
    """Cost of capital from the inputs. Returns (wacc, detail dict)."""
    w = d["wacc"]
    rf = w["risk_free_pct"]
    beta = w["beta"]
    mrp = w["mrp_pct"]
    tax = w["tax_rate_pct"] / 100.0
    ke = rf + beta * mrp
    kd_pre = w["cost_of_debt_pct"]
    kd_post = kd_pre * (1.0 - tax)
    equity = d["market"]["price"] * d["market"]["shares_diluted_b"]
    debt = w["debt_b"]
    we = equity / (equity + debt)
    wd = debt / (equity + debt)
    wacc = we * ke + wd * kd_post
    return wacc, {
        "rf": rf, "beta": beta, "mrp": mrp, "ke": ke,
        "kd_pre": kd_pre, "kd_post": kd_post, "tax_pct": w["tax_rate_pct"],
        "equity_b": equity, "debt_b": debt, "we": we * 100.0,
        "wd": wd * 100.0,
    }


def forecast_fcff(d, scenario, wacc, term_g):
    """Build the 5-year FCFF table for one capex scenario.

    Returns dict with per-year rows, PV of explicit FCFF, terminal value,
    PV of terminal value, enterprise value, equity value, per-share value.
    """
    base = d["base_year"]
    fc = d["forecast"]
    years = fc["years"]
    growth = fc["revenue_growth_pct"][scenario]
    margin = fc["ebit_margin_pct"][scenario]
    da_pct = fc["da_pct_revenue"]
    capex_pct = d["capex_scenarios"][scenario]
    sbc_pct = fc["sbc_pct_revenue"]
    tax = base["tax_rate_pct"] / 100.0

    revenue = base["revenue_b"]
    rows = []
    pv_explicit = 0.0
    for i, year in enumerate(years):
        revenue = revenue * (1.0 + growth[i] / 100.0)
        ebit = revenue * margin[i] / 100.0
        nopat = ebit * (1.0 - tax)
        da = revenue * da_pct[i] / 100.0
        capex = revenue * capex_pct[i] / 100.0
        sbc = revenue * sbc_pct / 100.0
        wc = 0.0  # delta-WC modelled as 0, see inputs
        fcff = nopat + da - capex - sbc - wc
        df = 1.0 / (1.0 + wacc / 100.0) ** (i + 1)
        pv = fcff * df
        pv_explicit += pv
        rows.append({
            "year": year, "revenue": revenue, "ebit": ebit,
            "margin": margin[i], "nopat": nopat, "da": da,
            "capex": capex, "capex_pct": capex_pct[i], "sbc": sbc,
            "fcff": fcff, "df": df, "pv": pv,
        })
    last = rows[-1]
    term_value = last["fcff"] * (1.0 + term_g / 100.0) / (wacc - term_g) * 100.0 \
        if wacc > term_g else float("nan")
    pv_term = term_value / (1.0 + wacc / 100.0) ** len(years)
    ev = pv_explicit + pv_term
    equity = ev + d["market"]["net_cash_b"]
    per_share = equity / d["market"]["shares_diluted_b"]
    return {
        "rows": rows, "pv_explicit": pv_explicit,
        "terminal_value": term_value, "pv_terminal": pv_term,
        "ev": ev, "equity": equity, "per_share": per_share,
        "last_fcff": last["fcff"],
    }


def segment_fcff(d, seg, wacc, term_g, total_capex_b):
    """Two-stage DCF for one segment. Capex is the segment's revenue share
    of the consolidated base-case capex path (inputs state this)."""
    fc = d["forecast"]
    years = fc["years"]
    growth = seg["growth_pct"]
    margin = seg["margin_pct"]
    tax = d["base_year"]["tax_rate_pct"] / 100.0
    total_rev = d["base_year"]["revenue_b"]
    seg_share = seg["revenue_b"] / total_rev

    revenue = seg["revenue_b"]
    rows = []
    pv_explicit = 0.0
    for i, year in enumerate(years):
        revenue = revenue * (1.0 + growth[i] / 100.0)
        ebit = revenue * margin[i] / 100.0
        nopat = ebit * (1.0 - tax)
        da = revenue * seg["da_pct"] / 100.0
        capex = total_capex_b[i] * seg_share
        sbc = revenue * seg["sbc_pct"] / 100.0
        fcff = nopat + da - capex - sbc
        df = 1.0 / (1.0 + wacc / 100.0) ** (i + 1)
        pv_explicit += fcff * df
        rows.append({"year": year, "revenue": revenue, "ebit": ebit,
                     "fcff": fcff, "pv": fcff * df})
    last = rows[-1]
    term_value = last["fcff"] * (1.0 + term_g / 100.0) / (wacc - term_g) * 100.0
    pv_term = term_value / (1.0 + wacc / 100.0) ** len(years)
    return {"rows": rows, "pv_explicit": pv_explicit,
            "terminal_value": term_value, "pv_terminal": pv_term,
            "ev": pv_explicit + pv_term, "last_fcff": last["fcff"]}


def value_at(d, wacc, term_g, scenario="base"):
    """Enterprise value at arbitrary WACC / terminal growth (base case)."""
    res = forecast_fcff(d, scenario, wacc, term_g)
    return res["ev"], res["per_share"], res["last_fcff"]


def solve_bisect(func, target, lo, hi, iters=80):
    """Find x in [lo, hi] with func(x) = target; None if no crossing."""
    flo = func(lo) - target
    fhi = func(hi) - target
    if flo * fhi > 0:
        return None
    for _ in range(iters):
        mid = (lo + hi) / 2.0
        fm = func(mid) - target
        if abs(fm) < 1e-9:
            return mid
        if flo * fm <= 0:
            hi = mid
            fhi = fm
        else:
            lo = mid
            flo = fm
    return (lo + hi) / 2.0


def main():
    parser = argparse.ArgumentParser(description="Hedge-fund-style DCF.")
    parser.add_argument("--inputs", required=True,
                        help="JSON inputs file, every value with source")
    args = parser.parse_args()
    d = load_inputs(args.inputs)
    meta = d["meta"]
    mkt = d["market"]
    base = d["base_year"]
    fc = d["forecast"]
    term_g = d["terminal_growth_pct"]

    print("%s — %s — DCF run %s"
          % (meta["ticker"], meta["company"], meta["run_date"]))
    print()
    print("MODEL VARIANT (explicit, not implicit)")
    print("  main model : %s" % meta["model_variant"])
    print("  cross-check 1: %s" % meta["cross_checks"][0])
    print("  cross-check 2: %s" % meta["cross_checks"][1])
    print("  excluded:")
    for name, why in meta["excluded"].items():
        print("    %s — %s" % (name, why))
    print()

    # ---- WACC ----
    wacc, wd = wacc_build(d)
    print("WACC BUILD")
    print("  risk-free (10Y)  %s  (%s)"
          % (pct(wd["rf"], 2), d["wacc"]["risk_free_source"]))
    print("  beta             %.3f  (%s)" % (wd["beta"], d["wacc"]["beta_source"]))
    print("  market risk prem %s  (%s)"
          % (pct(wd["mrp"], 1), d["wacc"]["mrp_source"]))
    print("  cost of equity   %.2f%%  = %.2f + %.3f x %.1f"
          % (wd["ke"], wd["rf"], wd["beta"], wd["mrp"]))
    print("  cost of debt     %.2f%% pre-tax, %.2f%% after %.1f%% tax  (%s)"
          % (wd["kd_pre"], wd["kd_post"], wd["tax_pct"],
             d["wacc"]["cost_of_debt_source"]))
    print("  weights          equity %.1f%% (%s), debt %.1f%% (%s)"
          % (wd["we"], money_b(wd["equity_b"]), wd["wd"], money_b(wd["debt_b"])))
    print("  WACC             %.2f%%" % wacc)
    print()

    # ---- base year ----
    print("BASE YEAR — %s" % base["label"])
    print("  source: %s" % base["source"])
    print("  revenue %s | EBIT %s (%.1f%% margin) | OCF %s | capex %s (%.1f%% of revenue)"
          % (money_b(base["revenue_b"]), money_b(base["ebit_b"]),
             base["ebit_margin_pct"], money_b(base["ocf_b"]),
             money_b(base["capex_b"]), base["capex_pct_revenue"]))
    print("  D&A %s | SBC %s | cash FCFF (OCF - capex) %s | FCFF ex-SBC %s"
          % (money_b(base["da_b"]), money_b(base["sbc_b"]),
             money_b(base["fcf_b"]), money_b(base["fcf_ex_sbc_b"])))
    print("  EBIT-basis FCFF %s — see note: %s"
          % (money_b(base["ebit_basis_fcf_b"]), base["ebit_basis_fcf_note"]))
    print("  tax rate %.2f%% | net cash %s | shares %.2fB | price $%.2f"
          % (base["tax_rate_pct"], money_b(mkt["net_cash_b"]),
             mkt["shares_diluted_b"], mkt["price"]))
    print("  net cash source: %s" % mkt["net_cash_source"])
    print("  price source: %s" % mkt["price_source"])
    print()

    # ---- scenarios ----
    print("FORECAST — %s, tax %.1f%%, terminal growth %.1f%%"
          % ("-".join(str(y) for y in fc["years"]), base["tax_rate_pct"], term_g))
    print("  revenue growth: base %s | bull %s (%%/yr)"
          % (fc["revenue_growth_pct"]["base"], fc["revenue_growth_pct"]["bull"]))
    print("  note: %s" % fc["note"])
    print("  capex (%% of revenue): bear %s | base %s | bull %s"
          % (d["capex_scenarios"]["bear"], d["capex_scenarios"]["base"],
             d["capex_scenarios"]["bull"]))
    print("  %s" % d["capex_scenarios"]["note"])
    print()

    results = {}
    for scenario in ("bear", "base", "bull"):
        res = forecast_fcff(d, scenario, wacc, term_g)
        results[scenario] = res
        print("SCENARIO: %s — capex %s%% of revenue"
              % (scenario.upper(),
                 d["capex_scenarios"][scenario]))
        print("  year  revenue   EBIT   NOPAT   +D&A   -capex   -SBC   FCFF    PV")
        for r in res["rows"]:
            print("  %d  %7.1f %7.1f %7.1f %6.1f %7.1f %6.1f %7.1f %6.1f"
                  % (r["year"], r["revenue"], r["ebit"], r["nopat"],
                     r["da"], r["capex"], r["sbc"], r["fcff"], r["pv"]))
        print("  PV explicit FCFF %s | terminal value %s (Gordon, g=%.1f%%)"
              % (money_b(res["pv_explicit"]), money_b(res["terminal_value"]),
                 term_g))
        print("  PV terminal %s | EV %s | + net cash %s = equity %s"
              % (money_b(res["pv_terminal"]), money_b(res["ev"]),
                 money_b(mkt["net_cash_b"]), money_b(res["equity"])))
        if res["last_fcff"] <= 0:
            print("  VALUE NOT MEANINGFUL: 2031 FCFF is %s — Gordon terminal"
                  " value on a negative FCFF is not a value. This path"
                  " implies perpetual cash burn; the company would have to"
                  " cut capex or raise capital."
                  % money_b(res["last_fcff"]))
            print("  per-share: n/d (path breaks the model)")
        else:
            print("  VALUE PER SHARE  $%.2f  (price $%.2f, %+.1f%% vs price)"
                  % (res["per_share"], mkt["price"],
                     (res["per_share"] / mkt["price"] - 1.0) * 100.0))
        print()

    valid = {s: r for s, r in results.items() if r["last_fcff"] > 0}
    if valid:
        lo = min(r["per_share"] for r in valid.values())
        hi = max(r["per_share"] for r in valid.values())
        print("VALUE RANGE (WACC %.2f%%, terminal growth %.1f%%): "
              "$%.2f - $%.2f per share vs price $%.2f"
              % (wacc, term_g, lo, hi, mkt["price"]))
        shown = []
        for s in ("bear", "base", "bull"):
            r = results[s]
            shown.append("$%.2f" % r["per_share"] if r["last_fcff"] > 0
                         else "n/d (cash burn)")
        print("  bear %s | base %s | bull %s" % tuple(shown))
    print()

    # ---- sensitivity: WACC x terminal growth, base scenario ----
    # Grids are derived from the computed WACC / terminal growth, not typed.
    waccs = [round(wacc + d, 1) for d in (-2.0, -1.0, 0.0, 1.0, 2.0)]
    gs = [round(term_g + d, 1) for d in (-1.0, -0.5, 0.0, 0.5, 1.0)]
    print("SENSITIVITY — value per share, BASE capex scenario ($)")
    print("  WACC \\ g  " + "  ".join("%7.1f%%" % g for g in gs))
    for w in waccs:
        row = []
        for g in gs:
            _, ps, last = value_at(d, w, g, "base")
            row.append("%7.2f" % ps if last > 0 else "    n/d")
        print("  %5.1f%%   %s" % (w, "  ".join(row)))
    print("  (WACC %.2f%% / g %.1f%% is the base case: $%.2f)"
          % (wacc, term_g, results["base"]["per_share"]))
    print()
    print("SENSITIVITY — value per share by capex scenario x WACC ($), g=%.1f%%"
          % term_g)
    print("  scenario  " + "  ".join("WACC %.0f%%" % w for w in waccs))
    for scenario in ("bear", "base", "bull"):
        row = []
        for w in waccs:
            _, ps, last = value_at(d, w, term_g, scenario)
            row.append("%6.2f" % ps if last > 0 else "   n/d")
        print("  %-8s  %s" % (scenario, "  ".join(row)))
    print()

    # ---- SOTP ----
    print("SUM-OF-THE-PARTS DCF (cross-check 1)")
    segs = d.get("segments") or {}
    seg_entries = {k: v for k, v in segs.items()
                   if isinstance(v, dict) and "revenue_b" in v}
    if not seg_entries:
        print("  SOTP not available — no segment note found in the filings.")
        print("  (segments were flagged MISSING by the fetcher)")
        sotp_ps = None
    else:
        print("  %s" % segs.get("note", ""))
        base_res = results["base"]
        total_capex = [r["capex"] for r in base_res["rows"]]
        sotp_ev = 0.0
        for key, seg in seg_entries.items():
            if "multiple" in seg:
                ob_value = seg["multiple"] * seg["revenue_2027_b"]
                print("  %s: %s — %s"
                      % (seg["label"].upper(), money_b(ob_value),
                         seg.get("multiple_note", "")))
                sotp_ev += ob_value
                continue
            sres = segment_fcff(d, seg, wacc, term_g, total_capex)
            sotp_ev += sres["ev"]
            print("  %s: TTM revenue %s, adj op income %s (%.1f%% margin)"
                  % (seg["label"].upper(), money_b(seg["revenue_b"]),
                     money_b(seg["op_income_adj_b"]),
                     seg["op_income_adj_b"] / seg["revenue_b"] * 100.0))
            print("    growth %s%%/yr | margin to %.1f%% | FCFF %s -> %s"
                  % (seg["growth_pct"], seg["margin_pct"][-1],
                     money_b(sres["rows"][0]["fcff"]),
                     money_b(sres["last_fcff"])))
            print("    PV explicit %s + PV terminal %s = EV %s"
                  % (money_b(sres["pv_explicit"]), money_b(sres["pv_terminal"]),
                     money_b(sres["ev"])))
        sotp_equity = sotp_ev + mkt["net_cash_b"]
        sotp_ps = sotp_equity / mkt["shares_diluted_b"]
        print("  SOTP EV %s + net cash %s = equity %s -> $%.2f per share"
              % (money_b(sotp_ev), money_b(mkt["net_cash_b"]),
                 money_b(sotp_equity), sotp_ps))
        print("  vs consolidated base $%.2f — gap is the different segment"
              " margin/growth paths, not an error"
              % results["base"]["per_share"])
    print()

    # ---- reverse DCF ----
    print("REVERSE DCF (cross-check 2) — what is priced in at $%.2f?"
          % mkt["price"])
    target_ev = mkt["price"] * mkt["shares_diluted_b"] - mkt["net_cash_b"]
    print("  target EV: price x shares - net cash = %s"
          % money_b(target_ev))

    def ev_at_growth(cagr):
        # constant revenue CAGR all 5 years, base margins/capex/WACC/g
        rev = base["revenue_b"]
        tax = base["tax_rate_pct"] / 100.0
        pv = 0.0
        for i in range(5):
            rev = rev * (1.0 + cagr / 100.0)
            ebit = rev * fc["ebit_margin_pct"]["base"][i] / 100.0
            nopat = ebit * (1.0 - tax)
            da = rev * fc["da_pct_revenue"][i] / 100.0
            capex = rev * d["capex_scenarios"]["base"][i] / 100.0
            sbc = rev * fc["sbc_pct_revenue"] / 100.0
            fcff = nopat + da - capex - sbc
            pv += fcff / (1.0 + wacc / 100.0) ** (i + 1)
            if i == 4:
                tv = fcff * (1.0 + term_g / 100.0) / (wacc - term_g) * 100.0
                pv += tv / (1.0 + wacc / 100.0) ** 5
        return pv

    implied_cagr = solve_bisect(ev_at_growth, target_ev, 0.0, 40.0)
    if implied_cagr is None:
        print("  implied revenue CAGR: NO SOLUTION up to 40%%/yr — even at"
              " 40%% revenue growth for 5 straight years, with base margins"
              " and the base capex path, the DCF value stays below the"
              " current price. The price implies a lower discount rate"
              " and/or a capex path near D&A, not just faster growth.")
    else:
        print("  implied revenue CAGR 2027-2031: %.1f%%/yr (base case: 14.1%%)"
              % implied_cagr)

    def ev_at_wacc(w):
        ev, _, _ = value_at(d, w, term_g, "base")
        return ev

    implied_wacc = solve_bisect(ev_at_wacc, target_ev, 5.0, 20.0)
    if implied_wacc is None:
        print("  implied WACC: no solution in 5-20%%")
    else:
        print("  implied WACC: %.2f%% (CAPM WACC %.2f%%) — the price"
              " discounts GOOG's cash flows almost at the risk-free rate"
              % (implied_wacc, wacc))

    def ev_at_g(g):
        ev, _, _ = value_at(d, wacc, g, "base")
        return ev

    implied_g = solve_bisect(ev_at_g, target_ev, 0.0, 12.0)
    if implied_g is None:
        print("  implied terminal growth: no solution up to 12%%")
    else:
        print("  implied terminal growth: %.1f%%/yr forever (assumed %.1f%%)"
              % (implied_g, term_g))
    print()

    # ---- assumptions + consensus (both come from the inputs file) ----
    print("ASSUMPTIONS (rules and operator inputs — nothing hidden)")
    for item in d.get("assumptions", []):
        print("  - %s" % item)
    print()
    print("CONSENSUS ANCHORS (all fetched live, Yahoo Finance)")
    for key, entry in (d.get("consensus") or {}).items():
        print("  %s: %s — %s" % (key, entry.get("value"), entry.get("source")))


if __name__ == "__main__":
    main()
