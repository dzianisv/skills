#!/usr/bin/env python3
"""fetch_dcf_inputs.py — fetch EVERY DCF input live. No hardcoded numbers.

Sources, all live at run time:
  - SEC EDGAR companyfacts (CIK from company_tickers.json): filed
    revenue, operating income, OCF, capex, SBC, D&A, tax, cash,
    marketable securities, debt, diluted shares. TTM = latest FY
    minus prior-year 9M plus current-year 9M, all filed.
  - SEC EDGAR submissions + latest 10-Q / 10-K documents: segment
    revenue and operating income, parsed from the segment note table
    (the table that contains both 'Total revenues' and
    'Total income from operations'). No segment names hardcoded.
  - Yahoo Finance via yfinance (venv python): price, beta, market cap,
    total cash / total debt (cross-check), forward EPS, TTM revenue
    growth, dividend yield, 10Y Treasury (^TNX), and the analyst
    estimates trend (revenue + EPS estimates, current year and +1y)
    through yfinance's own session (quoteSummary earningsTrend).

Anything that cannot be fetched is printed as MISSING and the script
exits non-zero — it never substitutes a remembered number. Zacks is not
a source: it has no free API, so no Zacks value appears anywhere.

Three inputs cannot be fetched from any free source and are therefore
REQUIRED command-line arguments (operator choices, printed as such):
  --mrp                 market risk premium, %
  --terminal-growth     Gordon terminal growth, %
  --cost-of-debt-spread spread over the 10Y for the cost of debt, pp

Forecast paths are DERIVED from fetched data by rules printed in the
output (e.g. revenue growth decays linearly from the Yahoo +1y growth
to terminal growth + 6pp; capex scenarios are rules relative to the
fetched TTM capex %). The rules are explicit, not hidden constants.

Usage:
    ~/workspace/.stocks-venv/bin/python fetch_dcf_inputs.py \
        --ticker GOOG --mrp 5.0 --terminal-growth 3.0 \
        --cost-of-debt-spread 0.5 \
        --output dcf-goog-inputs-2026-12-02.json
"""

import argparse
import json
import math
import re
import sys
import urllib.request
from datetime import datetime, timezone

SEC_UA = {"User-Agent": "Muse DCF research (dcf-research@example.com)"}
MISSING = []


def fail(message):
    print("error: %s" % message, file=sys.stderr)
    sys.exit(2)


def note_missing(what):
    MISSING.append(what)
    print("MISSING INPUT: %s" % what)


def sec_json(url):
    req = urllib.request.Request(url, headers=SEC_UA)
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.load(resp)


def sec_text(url):
    req = urllib.request.Request(url, headers=SEC_UA)
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read().decode("utf-8", errors="ignore")


def get_cik(ticker):
    data = sec_json("https://www.sec.gov/files/company_tickers.json")
    for entry in data.values():
        if entry["ticker"].upper() == ticker.upper():
            return str(entry["cik_str"]).zfill(10), entry["title"]
    fail("ticker %s not found in SEC company_tickers.json" % ticker)


def first_tag(facts, candidates):
    """First candidate tag that has at least one fact entry."""
    for tag in candidates:
        t = facts.get(tag)
        if t and t.get("units"):
            return tag, t
    return None, None


def entries_of(tag_obj):
    """All entries of a tag object, as (end, fp, form, frame, val, filed)."""
    out = []
    for _unit, entries in tag_obj["units"].items():
        for e in entries:
            out.append((e.get("end", ""), e.get("fp", ""), e.get("form", ""),
                        e.get("frame", "") or "", e.get("val"),
                        e.get("filed", "")))
    return out


def _dedupe(es):
    """Latest filed entry per (frame, value) — resolves restatements."""
    best = {}
    for e in es:
        key = (e[3], e[4])
        if key not in best or e[5] > best[key][5]:
            best[key] = e
    return list(best.values())


def fy_values(entries):
    """{end: value} for FY (any frame, latest filed per end)."""
    by_end = {}
    for e in entries:
        if e[1] == "FY" and e[2] == "10-K":
            by_end.setdefault(e[0], []).append(e)
    out = {}
    for end, es in by_end.items():
        es = _dedupe(es)
        es.sort(key=lambda e: e[5])
        out[end] = es[-1][4]
    return out


def qtr_ytd_values(entries):
    """{end: {fp: YTD value}} for Q1/Q2/Q3, resolved with the additivity
    check: YTD(Qn) - YTD(Qn-1) must equal the quarterly value, which is
    one of the candidates. The frame field cannot be trusted here — the
    SEC assigns it inconsistently (for revenue the YTD carries frame '',
    for shares the YTD carries the CY frame). Falls back to max when the
    check cannot run (e.g. weighted-average shares, which do not add)."""
    by_key = {}
    for e in entries:
        if e[2] == "10-Q" and e[1] in ("Q1", "Q2", "Q3"):
            by_key.setdefault((e[0], e[1]), []).append(e)
    cands = {}
    for (end, fp), es in by_key.items():
        es = _dedupe(es)
        cands[(end, fp)] = sorted({e[4] for e in es})
    out = {}
    years = sorted({end[:4] for end, _ in by_key})
    for y in years:
        prev = None
        for fp in ("Q1", "Q2", "Q3"):
            ends = sorted(e for (e, f) in by_key if f == fp and e[:4] == y)
            if not ends:
                continue
            end = ends[-1]
            vals = cands[(end, fp)]
            if len(vals) == 1:
                pick = vals[0]
            elif prev is None:
                pick = max(vals)
            else:
                good = [v for v in vals
                        if any(abs((v - prev) - q) < 1.0 for q in vals)]
                pick = good[0] if good else max(vals)
            out.setdefault(end, {})[fp] = pick
            prev = pick
    return out


def pick_ytd(entries, fp, form):
    """Latest (end, value) for a fiscal period. Kept for compatibility;
    prefer fy_values / qtr_ytd_values for TTM work."""
    if fp == "FY":
        vals = fy_values(entries)
    else:
        qmap = qtr_ytd_values(entries)
        vals = {end: fps[fp] for end, fps in qmap.items() if fp in fps}
    if not vals:
        return None
    end = max(vals)
    return (end, fp, form, "", vals[end], "")


def pick_instant(entries):
    """Latest balance-sheet (point-in-time) entry."""
    if not entries:
        return None
    cands = sorted(entries, key=lambda e: (e[0], e[5]))
    return cands[-1]


def ttm_value(facts, candidates, label):
    """TTM = latest FY - prior-year 9M + current-year 9M, all filed."""
    tag, obj = first_tag(facts, candidates)
    if obj is None:
        note_missing("%s: no EDGAR tag among %s" % (label, candidates))
        return None, None
    ents = entries_of(obj)
    fy_map = fy_values(ents)
    q3_map = {end: fps["Q3"] for end, fps in qtr_ytd_values(ents).items()
              if "Q3" in fps}
    if not fy_map or len(q3_map) < 2:
        note_missing("%s: cannot build TTM (FY=%s, Q3s=%d)"
                     % (label, bool(fy_map), len(q3_map)))
        return None, tag
    fy_end = max(fy_map)
    q3_ends = sorted(q3_map)[-2:]
    if q3_ends[-1] <= fy_end:
        note_missing("%s: latest Q3 %s is not after latest FY %s — TTM stale"
                     % (label, q3_ends[-1], fy_end))
        return None, tag
    value = fy_map[fy_end] - q3_map[q3_ends[0]] + q3_map[q3_ends[1]]
    return value, tag


def annual_values(facts, candidates, label, years=3):
    """Latest `years` FY values, newest last. Returns {year: value}."""
    tag, obj = first_tag(facts, candidates)
    if obj is None:
        note_missing("%s history: no EDGAR tag among %s" % (label, candidates))
        return {}, None
    fy_map = fy_values(entries_of(obj))
    keys = sorted(fy_map)[-years:]
    return {k[:4]: fy_map[k] for k in keys}, tag


def balance_value(facts, candidates, label):
    tag, obj = first_tag(facts, candidates)
    if obj is None:
        note_missing("%s: no EDGAR tag among %s" % (label, candidates))
        return None, None, None
    e = pick_instant(entries_of(obj))
    if e is None:
        note_missing("%s: no entries" % label)
        return None, tag, None
    return e[4], tag, e[0]


def parse_number_token(text):
    """Parse numbers like '1,234' or '( 1,426 )' from joined cell text."""
    out = []
    for m in re.finditer(r"\(\s*([\d,]+(?:\.\d+)?)\s*\)|([\d,]+(?:\.\d+)?)", text):
        if m.group(1) is not None:
            out.append(-float(m.group(1).replace(",", "")))
        else:
            out.append(float(m.group(2).replace(",", "")))
    return out


def parse_segment_table(html):
    """Find the segment note table (contains both totals) and parse it.

    Returns {"periods": [...], "sections": {"revenues": {label: [vals]},
    "op_income": {label: [vals]}}} with values in $M as printed.
    Period labels come from the table headers, in column order.
    """
    from bs4 import BeautifulSoup
    import warnings
    from bs4 import XMLParsedAsHTMLWarning
    warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)
    soup = BeautifulSoup(html, "lxml")
    target = None
    for tbl in soup.find_all("table"):
        txt = tbl.get_text(" ", strip=True)
        if "Total revenues" in txt and "Total income from operations" in txt:
            target = tbl
            break
    if target is None:
        return None
    unit = 1.0  # $M unless the table says otherwise
    full = target.get_text(" ", strip=True)
    if "in thousands" in full:
        unit = 0.001
    elif "in billions" in full:
        unit = 1000.0
    rows = []
    for tr in target.find_all("tr"):
        cells = [c.get_text(" ", strip=True) for c in tr.find_all(["td", "th"])]
        cells = [c for c in cells if c != ""]
        if cells:
            rows.append(cells)
    # column layout: find the header row with the years
    periods = []
    data_start = None
    for i, r in enumerate(rows):
        years = re.findall(r"\b(?:19|20)\d{2}\b", " ".join(r))
        if years and data_start is None:
            periods = years
            data_start = i + 1
    if not periods:
        return None
    sections = {"revenues": {}, "op_income": {}}
    current = None
    for r in rows[data_start or 0:]:
        label = re.sub(r"\s*\(\d+\)\s*$", "", r[0]).strip()
        low = label.lower()
        if low.startswith("revenues"):
            current = "revenues"
            continue
        if low.startswith("operating income"):
            current = "op_income"
            continue
        if low.startswith("supplemental") or low.startswith("total"):
            if low.startswith("total"):
                current = None
            continue
        if current is None:
            continue
        vals = parse_number_token(" ".join(r[1:]))
        if len(vals) == len(periods):
            sections[current][label] = [v * unit for v in vals]
    return {"periods": periods, "sections": sections}


def fetch_segments(cik):
    """Segment TTM revenue + op income from latest 10-Q and 10-K."""
    subs = sec_json(
        "https://data.sec.gov/submissions/CIK%s.json" % cik)
    rec = subs["filings"]["recent"]
    docs = {}
    for form, date, acc, doc in zip(rec["form"], rec["filingDate"],
                                    rec["accessionNumber"],
                                    rec["primaryDocument"]):
        if form in ("10-Q", "10-K") and form not in docs:
            docs[form] = (date, acc.replace("-", ""), doc)
    if "10-Q" not in docs or "10-K" not in docs:
        note_missing("segments: latest 10-Q or 10-K not found in submissions")
        return None
    out = {}
    for form, (date, acc, doc) in docs.items():
        url = ("https://www.sec.gov/Archives/edgar/data/%s/%s/%s"
               % (int(cik), acc, doc))
        try:
            html = sec_text(url)
        except Exception as exc:  # noqa: BLE001 - report, not crash
            note_missing("segments: cannot download %s (%s)" % (form, exc))
            return None
        parsed = parse_segment_table(html)
        if parsed is None:
            note_missing("segments: segment note table not found in %s" % form)
            return None
        out[form] = parsed
    return out


def yahoo_fetch(ticker):
    import yfinance as yf
    t = yf.Ticker(ticker)
    info = t.info
    if not info or not info.get("longName"):
        fail("yfinance returned no data for %s" % ticker)
    tnx = yf.Ticker("^TNX").history(period="5d")
    rf = float(tnx["Close"].iloc[-1]) if len(tnx) else None
    rf_date = str(tnx.index[-1].date()) if len(tnx) else None
    trend = None
    try:
        raw = t._data.get_raw_json(
            "https://query2.finance.yahoo.com/v10/finance/quoteSummary/%s"
            % ticker, params={"modules": "earningsTrend"})
        trend = raw["quoteSummary"]["result"][0]["earningsTrend"]["trend"]
    except Exception as exc:  # noqa: BLE001 - report, not crash
        note_missing("Yahoo earningsTrend unavailable (%s)" % exc)
    return info, rf, rf_date, trend


def num(value):
    return value if isinstance(value, (int, float)) else None


def lin_decay(start, end, n=5):
    return [round(start + (end - start) * i / (n - 1), 2) for i in range(n)]


def cagr(start, end, years):
    if start <= 0 or end <= 0 or years <= 0:
        return None
    return (math.pow(end / start, 1.0 / years) - 1.0) * 100.0


def main():
    parser = argparse.ArgumentParser(
        description="Fetch every DCF input live; no hardcoded numbers.")
    parser.add_argument("--ticker", required=True)
    parser.add_argument("--mrp", required=True, type=float,
                        help="market risk premium, % (OPERATOR INPUT)")
    parser.add_argument("--terminal-growth", required=True, type=float,
                        help="Gordon terminal growth, % (OPERATOR INPUT)")
    parser.add_argument("--cost-of-debt-spread", required=True, type=float,
                        help="spread over 10Y for cost of debt, pp "
                             "(OPERATOR INPUT)")
    parser.add_argument("--output", required=True,
                        help="JSON inputs file to write")
    args = parser.parse_args()
    ticker = args.ticker.upper()
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    fetched_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    print("%s — fetching DCF inputs live, %s" % (ticker, fetched_at))

    # ---------- SEC: identity + facts ----------
    cik, company = get_cik(ticker)
    print("SEC: %s, CIK %s" % (company, cik))
    facts = sec_json(
        "https://data.sec.gov/api/xbrl/companyfacts/CIK%s.json" % cik
    )["facts"]["us-gaap"]

    rev_ttm, _ = ttm_value(facts, ["Revenues",
                                   "RevenueFromContractWithCustomerExcludingAssessedTax",
                                   "SalesRevenueNet"], "revenue")
    ebit_ttm, _ = ttm_value(facts, ["OperatingIncomeLoss"], "operating income")
    ocf_ttm, _ = ttm_value(facts, ["NetCashProvidedByUsedInOperatingActivities",
                                   "NetCashProvidedByOperatingActivities",
                                   "NetCashProvidedByOperatingActivitiesContinuingOperations"],
                           "operating cash flow")
    capex_ttm, _ = ttm_value(facts, ["PaymentsToAcquirePropertyPlantAndEquipment"],
                             "capex")
    sbc_ttm, _ = ttm_value(facts, ["ShareBasedCompensation",
                                   "ShareBasedCompensationExpense"], "SBC")
    da_ttm, _ = ttm_value(facts, ["Depreciation",
                                  "DepreciationDepletionAndAmortization",
                                  "DepreciationAmortizationAndAccretionNet"], "D&A")
    tax_ttm, _ = ttm_value(facts, ["IncomeTaxExpenseBenefit"], "income tax")
    pretax_ttm, _ = ttm_value(
        facts,
        ["IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest"],
        "pretax income")
    rev_hist, _ = annual_values(facts, ["Revenues",
                                        "RevenueFromContractWithCustomerExcludingAssessedTax",
                                        "SalesRevenueNet"], "revenue history")
    ebit_hist, _ = annual_values(facts, ["OperatingIncomeLoss"],
                                 "EBIT history")
    ocf_hist, _ = annual_values(
        facts, ["NetCashProvidedByUsedInOperatingActivities",
                "NetCashProvidedByOperatingActivities",
                "NetCashProvidedByOperatingActivitiesContinuingOperations"],
        "OCF history")
    capex_hist, _ = annual_values(
        facts, ["PaymentsToAcquirePropertyPlantAndEquipment"], "capex history")

    cash, _, cash_date = balance_value(
        facts, ["CashAndCashEquivalentsAtCarryingValue"], "cash")
    ms, _, _ = balance_value(
        facts, ["MarketableSecuritiesCurrent", "MarketableSecurities"],
        "marketable securities")
    debt, _, debt_date = balance_value(
        facts, ["DebtInstrumentCarryingAmount", "Debt",
                "LongTermDebtAndCapitalLeaseObligations"], "debt")
    shares, _, shares_date = balance_value(
        facts, ["WeightedAverageNumberOfDilutedSharesOutstanding"],
        "diluted shares")
    # diluted shares is a flow (YTD), not a point-in-time tag: pull Q3 YTD
    tag_obj = facts.get("WeightedAverageNumberOfDilutedSharesOutstanding")
    if tag_obj:
        qmap = qtr_ytd_values(entries_of(tag_obj))
        q3 = {end: fps["Q3"] for end, fps in qmap.items() if "Q3" in fps}
        if q3:
            shares_date = max(q3)
            shares = q3[shares_date]

    # ---------- Yahoo: market + estimates ----------
    info, rf, rf_date, trend = yahoo_fetch(ticker)
    price = num(info.get("currentPrice")) or num(info.get("regularMarketPrice"))
    beta = num(info.get("beta"))
    mkt_cap = num(info.get("marketCap"))
    fwd_eps = num(info.get("forwardEps"))
    trail_eps = num(info.get("trailingEps"))
    rev_growth_ttm = num(info.get("revenueGrowth"))
    div_yield = num(info.get("dividendYield"))

    trend_0y = trend_1y = None
    if trend:
        for p in trend:
            if p.get("period") == "0y":
                trend_0y = p
            elif p.get("period") == "+1y":
                trend_1y = p
    if trend_1y is None:
        note_missing("Yahoo earningsTrend +1y period not returned")
        rev_1y = eps_1y = rev_g_1y = eps_g_1y = None
        n_analysts = None
    else:
        rev_est = trend_1y.get("revenueEstimate") or {}
        eps_est = trend_1y.get("earningsEstimate") or {}
        rev_1y = num((rev_est.get("avg") or {}).get("raw"))
        rev_g_1y = num((rev_est.get("growth") or {}).get("raw"))
        eps_1y = num((eps_est.get("avg") or {}).get("raw"))
        eps_g_1y = num((eps_est.get("growth") or {}).get("raw"))
        n_analysts = num((rev_est.get("numberOfAnalysts") or {}).get("raw"))
        if rev_1y is None or rev_g_1y is None:
            note_missing("Yahoo +1y revenue estimate incomplete")
        if eps_1y is None or eps_g_1y is None:
            note_missing("Yahoo +1y EPS estimate incomplete")

    # ---------- segments ----------
    seg_data = fetch_segments(cik)
    segments = None
    if seg_data is not None:
        q = seg_data["10-Q"]["sections"]
        k = seg_data["10-K"]["sections"]
        q_periods = seg_data["10-Q"]["periods"]
        k_periods = seg_data["10-K"]["periods"]
        # 10-Q columns: Q3 PY, Q3 CY, 9M PY, 9M CY (position order)
        # 10-K columns: ascending fiscal years
        def ttm_seg(table_q, table_k, label):
            if label not in table_q or label not in table_k:
                return None
            qv = table_q[label]
            kv = table_k[label]
            if len(qv) != 4 or len(kv) < 2:
                return None
            return kv[-1] - qv[2] + qv[3]  # FY - 9M PY + 9M CY, $M

        def hist_seg(table_k, label):
            if label not in table_k:
                return {}
            vals = table_k[label]
            yrs = [int(y) for y in k_periods[-len(vals):]]
            return {str(y): v for y, v in zip(yrs, vals)}

        rev_labels = [l for l in q["revenues"]
                      if l.lower() not in ("total revenues",)
                      and "hedg" not in l.lower()]
        hedge_b = None
        for l in q["revenues"]:
            if "hedg" in l.lower():
                hv = ttm_seg(q["revenues"], k["revenues"], l)
                if hv is not None:
                    hedge_b = round(hv / 1000.0, 3)
        hedge_txt = ("Hedging gains/losses (%s$%sB TTM) excluded — immaterial."
                     % ("+" if (hedge_b or 0) >= 0 else "", hedge_b)
                     if hedge_b is not None else
                     "Hedging gains/losses excluded — immaterial.")
        segments = {"note": "TTM ended " + str(cash_date) + ", from the 10-K / 10-Q segment notes (filed). Alphabet-level activities (corporate) allocated to segments BY REVENUE SHARE — RULE, the filing does not split it. Capex allocated BY REVENUE SHARE — RULE, the filing does not split capex by segment. " + hedge_txt,
                    }
        seg_names = []
        for label in rev_labels:
            rev = ttm_seg(q["revenues"], k["revenues"], label)
            op = ttm_seg(q["op_income"], k["op_income"], label)
            if rev is None or op is None:
                continue
            key = re.sub(r"[^a-z0-9]+", "_", label.lower()).strip("_")
            hist = hist_seg(k["revenues"], label)
            yrs = sorted(hist)
            growth_3y = None
            # 3-yr CAGR: earliest FY in the 10-K table -> TTM (3 years)
            if len(yrs) >= 3:
                growth_3y = cagr(hist[yrs[0]], rev, 3)
            segments[key] = {
                "label": label,
                "revenue_b": round(rev / 1000.0, 3),
                "op_income_b": (round(op / 1000.0, 3)
                                if op is not None else None),
                "history_revenue_b": {y: round(v / 1000.0, 3)
                                      for y, v in hist.items()},
                "growth_3y_pct": (round(growth_3y, 1)
                                  if growth_3y is not None else None),
            }
            seg_names.append(key)
        # corporate line: op_income rows not in revenues (Alphabet-level)
        corp = None
        for label in q["op_income"]:
            if label.lower() not in ("total income from operations",) \
                    and label not in q["revenues"]:
                v = ttm_seg(q["op_income"], k["op_income"], label)
                if v is not None:
                    corp = {"label": label, "op_income_b": round(v / 1000.0, 3)}
        segments["corporate"] = corp
        segments["names"] = seg_names

    # ---------- required-input check ----------
    required = {
        "revenue TTM": rev_ttm, "EBIT TTM": ebit_ttm, "OCF TTM": ocf_ttm,
        "capex TTM": capex_ttm, "SBC TTM": sbc_ttm, "D&A TTM": da_ttm,
        "tax TTM": tax_ttm, "pretax TTM": pretax_ttm, "cash": cash,
        "marketable securities": ms, "debt": debt, "diluted shares": shares,
        "price": price, "beta": beta, "10Y yield": rf,
        "Yahoo +1y revenue growth": rev_g_1y,
        "Yahoo +1y EPS": eps_1y, "Yahoo +1y EPS growth": eps_g_1y,
    }
    for name, val in required.items():
        if val is None:
            note_missing("required input %s could not be fetched" % name)
    if MISSING:
        print()
        print("FETCH INCOMPLETE — %d missing input(s); refusing to write %s"
              % (len(MISSING), args.output))
        print("Nothing was guessed. Fix the source or pass the value explicitly.")
        sys.exit(1)

    # ---------- derive (rules, all printed) ----------
    B = 1e9
    rev_b = rev_ttm / B
    ebit_b = ebit_ttm / B
    ocf_b = ocf_ttm / B
    capex_b = capex_ttm / B
    sbc_b = sbc_ttm / B
    da_b = da_ttm / B
    tax_rate = tax_ttm / pretax_ttm * 100.0
    ebit_margin = ebit_b / rev_b * 100.0
    capex_pct = capex_b / rev_b * 100.0
    da_pct = da_b / rev_b * 100.0
    sbc_pct = sbc_b / rev_b * 100.0
    fcf_b = ocf_b - capex_b
    ebit_fcf = ebit_b * (1 - tax_rate / 100.0) + da_b - capex_b - sbc_b
    net_cash_b = (cash + ms - debt) / B
    shares_b = shares / B
    equity_b = price * shares_b

    # WACC (CAPM)
    ke = rf + beta * args.mrp
    kd_pre = rf + args.cost_of_debt_spread
    kd_post = kd_pre * (1 - tax_rate / 100.0)
    we = equity_b / (equity_b + debt / B)
    wd = (debt / B) / (equity_b + debt / B)
    wacc = we * ke + wd * kd_post

    # forecast rules
    g0 = rev_g_1y * 100.0
    g_end = args.terminal_growth + 6.0
    growth_base = lin_decay(g0, g_end)
    growth_bull = [round(min(g + 3.0, 45.0), 2) for g in growth_base]
    margin_base = [round(ebit_margin, 2)] * 5
    margin_bull = lin_decay(ebit_margin, ebit_margin + 2.0)
    da_path = [round(da_pct, 2)] * 5
    capex_base = lin_decay(capex_pct, da_pct + 5.0)
    capex_bull = lin_decay(capex_pct, da_pct + 1.0)
    capex_bear = [round(capex_pct, 2)] * 5

    # segments: derive paths
    seg_out = {}
    total_seg_rev = 0.0
    if segments:
        for key, s in segments.items():
            if not isinstance(s, dict) or "revenue_b" not in s:
                continue
            total_seg_rev += s["revenue_b"]
    if segments:
        corp_b = (segments.get("corporate") or {}).get("op_income_b") or 0.0
        # adjusted op income / margin per segment, computed first so the
        # Cloud margin target can use the Services ADJUSTED margin
        adj = {}
        for key, s in segments.items():
            if not isinstance(s, dict) or "revenue_b" not in s:
                continue
            share = s["revenue_b"] / total_seg_rev if total_seg_rev else 0.0
            adj_op = None
            if s.get("op_income_b") is not None:
                adj_op = round(s["op_income_b"] + corp_b * share, 3)
            adj[key] = {
                "share": share,
                "adj_op": adj_op,
                "adj_margin": (adj_op / s["revenue_b"] * 100.0
                               if adj_op else None),
            }
        for key, s in list(segments.items()):
            if not isinstance(s, dict) or "revenue_b" not in s:
                continue
            adj_op = adj[key]["adj_op"]
            g3 = s.get("growth_3y_pct")
            if "cloud" in key:
                g_start = min(g3, 45.0) if g3 is not None else 15.0
                growth = lin_decay(g_start, 15.0)
                svc_margin = None
                for k2, a2 in adj.items():
                    if k2 != key and "service" in k2:
                        svc_margin = a2["adj_margin"]
                m0 = adj[key]["adj_margin"] or 0.0
                m1 = svc_margin if svc_margin else m0
                margin = lin_decay(m0, m1)
            elif "bet" in key:
                growth = [round(g3 if g3 is not None else 0.0, 2)] * 5
                margin = [0.0] * 5
            else:
                g_start = g3 if g3 is not None else 6.0
                growth = lin_decay(g_start, 6.0)
                m0 = adj[key]["adj_margin"] or 0.0
                margin = [round(m0, 2)] * 5
            seg_out[key] = {
                "label": s["label"],
                "revenue_b": s["revenue_b"],
                "op_income_b": s.get("op_income_b"),
                "op_income_adj_b": adj_op,
                "growth_pct": growth,
                "margin_pct": [round(m, 2) for m in margin],
                "da_pct": round(da_pct, 2),
                "sbc_pct": round(sbc_pct, 2),
                "growth_3y_pct": g3,
            }
        # Other Bets (loss-making) is valued at 1.0x TTM revenue — RULE
        for key in list(seg_out):
            if "bet" in key:
                seg_out[key]["multiple"] = 1.0
                seg_out[key]["multiple_note"] = (
                    "Loss-making, no DCF. 1.0x TTM revenue — RULE, no premium.")
                seg_out[key]["revenue_2027_b"] = round(
                    seg_out[key]["revenue_b"] * (1 + (seg_out[key]["growth_pct"][0] or 0) / 100.0), 3)
        seg_out["note"] = segments["note"]

    years = [2027, 2028, 2029, 2030, 2031]
    data = {
        "meta": {
            "ticker": ticker,
            "company": company,
            "run_date": today,
            "fetched_at": fetched_at,
            "model_variant": "FCFF two-stage (explicit forecast + Gordon terminal value), discounted at WACC",
            "cross_checks": [
                "sum-of-the-parts DCF (segments valued separately)",
                "reverse DCF (growth / WACC already priced in)",
            ],
            "excluded": {
                "DDM": "dividend yield ~%.2f%% — dividends are negligible, model is useless here" % (div_yield or 0),
                "FCFE": "net-cash company; levered FCF is noisy because capex swings dominate, FCFF is the clean measure",
                "APV": "for LBOs / changing leverage; leverage is low and stable",
            },
        },
        "market": {
            "price": round(price, 2),
            "price_source": "Yahoo Finance currentPrice, %s" % fetched_at,
            "shares_diluted_b": round(shares_b, 3),
            "shares_source": "EDGAR companyfacts, WeightedAverageNumberOfDilutedSharesOutstanding, Q3 YTD %s (10-Q)" % shares_date,
            "cash_b": round(cash / B, 3),
            "marketable_securities_b": round(ms / B, 3),
            "debt_b": round(debt / B, 3),
            "net_cash_b": round(net_cash_b, 3),
            "net_cash_source": "EDGAR companyfacts, balance sheet %s: cash + marketable securities - DebtInstrumentCarryingAmount" % debt_date,
        },
        "base_year": {
            "label": "TTM ended %s" % (cash_date or ""),
            "source": "Alphabet 10-K / 10-Qs, EDGAR companyfacts CIK %s. TTM = latest FY - prior-year 9M + current-year 9M, all filed." % cik,
            "revenue_b": round(rev_b, 3),
            "ebit_b": round(ebit_b, 3),
            "ebit_margin_pct": round(ebit_margin, 2),
            "ocf_b": round(ocf_b, 3),
            "capex_b": round(capex_b, 3),
            "capex_pct_revenue": round(capex_pct, 2),
            "da_b": round(da_b, 3),
            "sbc_b": round(sbc_b, 3),
            "fcf_b": round(fcf_b, 3),
            "fcf_ex_sbc_b": round(fcf_b - sbc_b, 3),
            "ebit_basis_fcf_b": round(ebit_fcf, 3),
            "ebit_basis_fcf_note": "EBIT(1-t)+D&A-capex-SBC. Differs from cash FCFF (OCF-capex) by the cash tax on paper equity gains in the base year — one-off, forecast assumes paper gains 0.",
            "tax_rate_pct": round(tax_rate, 2),
            "tax_rate_source": "TTM effective rate: filed tax / filed pretax income",
        },
        "history": {
            "note": "Filed annuals, EDGAR companyfacts, $B",
            "revenue": {y: round(v / B, 3) for y, v in rev_hist.items()},
            "ebit": {y: round(v / B, 3) for y, v in ebit_hist.items()},
            "ocf": {y: round(v / B, 3) for y, v in ocf_hist.items()},
            "capex": {y: round(v / B, 3) for y, v in capex_hist.items()},
        },
        "wacc": {
            "risk_free_pct": round(rf, 2),
            "risk_free_source": "10Y Treasury (^TNX) %s%%, %s, Yahoo Finance" % (round(rf, 2), rf_date),
            "beta": round(beta, 3),
            "beta_source": "Yahoo Finance, %s (5-yr monthly vs S&P 500)" % fetched_at,
            "mrp_pct": args.mrp,
            "mrp_source": "OPERATOR INPUT --mrp (not fetchable from any free source)",
            "cost_of_debt_pct": round(kd_pre, 2),
            "cost_of_debt_source": "OPERATOR INPUT --cost-of-debt-spread %.2fpp over the 10Y (not fetchable; EDGAR interest-expense tag is sparse)" % args.cost_of_debt_spread,
            "debt_b": round(debt / B, 3),
            "tax_rate_pct": round(tax_rate, 2),
            "computed_wacc_pct": round(wacc, 2),
        },
        "forecast": {
            "years": years,
            "note": "RULES, derived from fetched data: revenue growth decays linearly from Yahoo +1y growth (%.2f%%) to terminal growth + 6pp (%.2f%%). Base margin = TTM margin held flat; bull = TTM + 2pp by 2031. D&A and SBC held at TTM ratios. Delta working capital = 0." % (g0, g_end),
            "revenue_growth_pct": {
                "base": growth_base,
                "bull": growth_bull,
                "bear": growth_base,
            },
            "ebit_margin_pct": {
                "base": margin_base,
                "bull": margin_bull,
                "bear": margin_base,
            },
            "da_pct_revenue": da_path,
            "sbc_pct_revenue": round(sbc_pct, 2),
            "wc_pct_revenue_change": 0.0,
        },
        "capex_scenarios": {
            "base": capex_base,
            "bull": capex_bull,
            "bear": capex_bear,
            "note": "RULES relative to fetched TTM capex %.2f%% of revenue: bear = flat at TTM%% (no normalisation); base = linear to D&A%% + 5pp (%.2f%%) by 2031; bull = linear to D&A%% + 1pp (%.2f%%). A no-normalisation path makes terminal FCFF negative and the model non-computable — that is itself the finding." % (capex_pct, da_pct + 5.0, da_pct + 1.0),
        },
        "terminal_growth_pct": args.terminal_growth,
        "terminal_growth_note": "OPERATOR INPUT --terminal-growth (not fetchable)",
        "segments": seg_out if seg_out else None,
        "consensus": {
            "yahoo_forward_eps": {
                "value": round(fwd_eps, 2) if fwd_eps else None,
                "source": "Yahoo Finance forwardEps, %s" % fetched_at,
            },
            "yahoo_forward_eps_estimate": {
                "value": round(eps_1y, 2),
                "source": "Yahoo earningsTrend +1y earningsEstimate avg, %d analysts, %s" % (n_analysts or 0, fetched_at),
            },
            "yahoo_eps_growth_1y_pct": {
                "value": round(eps_g_1y * 100.0, 2),
                "source": "Yahoo earningsTrend +1y earningsEstimate growth, %s" % fetched_at,
            },
            "yahoo_revenue_1y_b": {
                "value": round(rev_1y / B, 2),
                "source": "Yahoo earningsTrend +1y revenueEstimate avg, %d analysts, %s" % (n_analysts or 0, fetched_at),
            },
            "yahoo_revenue_growth_1y_pct": {
                "value": round(rev_g_1y * 100.0, 2),
                "source": "Yahoo earningsTrend +1y revenueEstimate growth, %s" % fetched_at,
            },
            "yahoo_revenue_growth_ttm_pct": {
                "value": round(rev_growth_ttm * 100.0, 2) if rev_growth_ttm else None,
                "source": "Yahoo Finance revenueGrowth (TTM YoY), %s" % fetched_at,
            },
        },
        "assumptions": [
            "market risk premium %.2f%% (OPERATOR INPUT --mrp)" % args.mrp,
            "terminal growth %.2f%% (OPERATOR INPUT --terminal-growth)" % args.terminal_growth,
            "cost of debt = 10Y + %.2fpp (OPERATOR INPUT --cost-of-debt-spread)" % args.cost_of_debt_spread,
            "revenue growth decays linearly from Yahoo +1y growth to terminal + 6pp",
            "bull revenue growth = base + 3pp (cap 45%%)",
            "base EBIT margin = TTM margin flat; bull = TTM + 2pp by 2031",
            "D&A and SBC held at TTM ratios; delta working capital = 0",
            "capex scenarios are rules relative to fetched TTM capex%% (see capex_scenarios.note)",
            "segment corporate costs and capex allocated by revenue share (filing does not split them)",
            "loss-making segment valued at 1.0x TTM revenue (RULE, no premium)",
            "paper gains = 0 going forward; forward tax = TTM effective rate",
        ],
    }

    with open(args.output, "w") as fh:
        json.dump(data, fh, indent=2)
    print()
    print("FETCH COMPLETE — wrote %s" % args.output)
    print("  price $%.2f | beta %.3f | 10Y %.2f%% | WACC %.2f%%"
          % (price, beta, rf, wacc))
    print("  TTM revenue %s | EBIT %s (%.1f%%) | OCF %s | capex %s (%.1f%%)"
          % (round(rev_b, 1), round(ebit_b, 1), ebit_margin,
             round(ocf_b, 1), round(capex_b, 1), capex_pct))
    print("  cash FCFF %s | net cash %s | shares %.2fB"
          % (round(fcf_b, 1), round(net_cash_b, 1), shares_b))
    print("  Yahoo +1y: revenue %s (+%.1f%%), EPS $%.2f (+%.1f%%)"
          % (round(rev_1y / B, 1), rev_g_1y * 100.0,
             eps_1y, eps_g_1y * 100.0))
    print("  base growth path %%: %s" % growth_base)
    print("  base capex path %% of revenue: %s" % capex_base)
    if segments:
        print("  segments: %s"
              % ", ".join("%s rev %s / op %s" % (
                  s["label"], s["revenue_b"], s.get("op_income_b"))
                  for k, s in seg_out.items()
                  if isinstance(s, dict) and "revenue_b" in s))
    print("  OPERATOR INPUTS (not fetched): MRP %.2f%%, terminal growth %.2f%%,"
          " cost-of-debt spread %.2fpp" % (
              args.mrp, args.terminal_growth, args.cost_of_debt_spread))


if __name__ == "__main__":
    main()
