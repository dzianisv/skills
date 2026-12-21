#!/usr/bin/env python3
"""lynch_guard.py — shared guard for Lynch PEG / fair-value arithmetic.

Lynch's fair price (forward EPS x growth, PEG 1.0) is only meaningful for a
company whose earnings grow off a normal base. On a turnaround or a cyclical at
a depressed or shrinking EPS the formula prints nonsense — e.g. a consumer
brand whose forward EPS sits far below its EPS of three years ago, with +3%
"growth" off that trough, gets a "fair" price of a few dollars a share. Lynch
does not apply P/E-to-growth there (One Up On Wall Street, Ch. 7: turnarounds
and cyclicals are judged on recovery, balance sheet and cycle position).

depressed_eps_reason() returns a reason string when the arithmetic is invalid,
or None when it may be printed. Callers print NA_TEXT plus the reason instead
of a fair price, and never a sell/trim level derived from it.

Why base EPS and not trailing GAAP EPS: trailing GAAP EPS can be inflated by
one-off paper gains (a forward EPS below it is then not a decline), so the
decline test compares forward EPS with the reported annual EPS ~3 fiscal years
back. A turnaround that has already recovered past that base passes.
"""

CYC_WORDS = ("Auto", "Steel", "Chemical", "Airline", "Semiconductor", "Oil",
             "Metal", "Mining", "Paper", "Homebuild", "Aluminum", "Machinery")


def cyclical_industry(sector=None, industry=None):
    """Return the industry label when it is a classic Lynch cyclical, else None."""
    text = ((sector or "") + " " + (industry or "")).lower()
    if any(w.lower() in text for w in CYC_WORDS):
        return industry or sector
    return None


NA_TEXT = ("N/A — depressed/declining EPS (turnaround/cyclical; "
           "PEG fair-value invalid)")


def depressed_eps_reason(fwd_eps=None, trailing_eps=None, growth=None,
                         eps_cagr=None, base_eps=None, base_label=None,
                         cyclical=None):
    """Return why PEG fair value is invalid, or None if it is usable.

    EPS values in $ per share; growth and eps_cagr in percent.
    base_eps: reported annual EPS ~3 fiscal years back (base_label names it).
    """
    reasons = []
    if cyclical:
        reasons.append("cyclical industry '%s' — Lynch: P/E is lowest at peak "
                       "earnings and highest at the trough, so PEG inverts; "
                       "judge cycle position instead" % cyclical)
    if fwd_eps is not None and fwd_eps <= 0:
        reasons.append("forward EPS %.2f <= 0" % fwd_eps)
    if trailing_eps is not None and trailing_eps <= 0:
        reasons.append("trailing EPS %.2f <= 0" % trailing_eps)
    if growth is not None and growth <= 0:
        reasons.append("forecast growth %.2f%% <= 0" % growth)
    if eps_cagr is not None and eps_cagr <= 0:
        reasons.append("multi-year EPS CAGR %.2f%% <= 0" % eps_cagr)
    if (fwd_eps is not None and base_eps is not None and base_eps > 0
            and 0 < fwd_eps < base_eps):
        reasons.append("forward EPS $%.2f below %s EPS $%.2f (earnings "
                       "shrank over the period)"
                       % (fwd_eps, base_label or "base-year", base_eps))
    return "; ".join(reasons) if reasons else None


def fetch_base_eps(ticker, years_back=3):
    """Reported diluted EPS ~years_back fiscal years before the latest FY.

    Returns (eps, label) or (None, reason). Source: yfinance annual income
    statement (as first reported by Yahoo; split-adjusted)."""
    try:
        import yfinance as yf
        inc = yf.Ticker(ticker).income_stmt
    except Exception as exc:  # noqa: BLE001
        return None, "income statement unavailable: %s" % exc
    if inc is None or getattr(inc, "empty", True):
        return None, "no annual income statement"
    for name in ("Diluted EPS", "Basic EPS"):
        if name in inc.index:
            ser = inc.loc[name].dropna().sort_index()
            if len(ser) < 2:
                return None, "fewer than 2 annual EPS points"
            idx = max(0, len(ser) - 1 - years_back)
            when = ser.index[idx]
            label = "FY%s" % (when.year if hasattr(when, "year") else when)
            return float(ser.iloc[idx]), label
    return None, "no EPS row in annual income statement"
