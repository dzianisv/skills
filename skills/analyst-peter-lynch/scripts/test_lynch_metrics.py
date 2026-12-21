"""Offline tests for analyst-peter-lynch/scripts/lynch_metrics.py (no network)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lynch_metrics as lm  # noqa: E402


def test_peg_guard_declining_brand():
    # FY EPS 3.23 -> 3.73 -> 2.16 -> 2.10, 3y CAGR -13.4%
    r = lm.peg_guard([3.23, 3.73, 2.16, 2.10], -13.4, -13.4)
    assert any("CAGR" in x for x in r) and any("peak" in x for x in r)


def test_peg_guard_depressed_but_positive_cagr():
    # recovering off a deep trough: CAGR positive but latest FY far below peak -> still N/A
    assert lm.peg_guard([2.61, 0.5, 0.6, 0.73], None, -72.0)


def test_peg_guard_healthy_grower():
    assert lm.peg_guard([5.8, 7.5, 10.0, 13.5], 33.3, 33.3) == []


def test_peg_guard_negative_latest_and_cyclical():
    assert lm.peg_guard([1.0, 1.2, -0.4], None, None)
    assert lm.peg_guard([1.0, 1.5, 2.0], 41.0, 41.0, cyclical="Semiconductors")


def test_cyclical_detection():
    assert lm.is_cyclical_industry("Technology", "Semiconductors")
    assert not lm.is_cyclical_industry("Consumer Cyclical", "Footwear & Accessories")


def test_na_text_and_no_personal_data():
    assert lm.NA_PEG == "N/A — depressed/declining EPS (turnaround/cyclical; PEG fair-value invalid)"
    import re
    src = open(os.path.join(HERE, "lynch_metrics.py")).read()
    emails = set(re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", src))
    assert emails <= {"contact@example.com", "you@example.com"}, emails
    for bad in ("fetch_form4", "_growth_ttm_"):
        assert bad not in src, bad


def test_insiders_missing_is_explicit(monkeypatch):
    class Boom:
        def __init__(self, *a, **k):
            raise RuntimeError("offline")
    import types
    fake = types.SimpleNamespace(Ticker=Boom)
    monkeypatch.setitem(sys.modules, "yfinance", fake)
    out = lm.insiders("XYZ", 90)
    assert out["status"] == "MISSING" and "insider feed failed" in out["reason"]


def test_sec_user_agent_default_is_generic(monkeypatch):
    assert "example.com" in lm.SEC_UA or os.environ.get("SEC_USER_AGENT") or os.environ.get("SEC_UA")
