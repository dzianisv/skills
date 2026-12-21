"""Offline tests for the PEG / fair-value guard (lynch_guard.py, lynch_numbers.py)."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lynch_guard import NA_TEXT, cyclical_industry, depressed_eps_reason  # noqa: E402


def test_depressed_brand_is_na():
    # Battered consumer brand: forward EPS far below EPS of 3 FYs ago, small +growth off the trough.
    r = depressed_eps_reason(fwd_eps=1.26, trailing_eps=1.78, growth=2.87, base_eps=3.23, base_label="FY2023")
    assert r and "FY2023" in r


def test_healthy_grower_passes():
    assert depressed_eps_reason(fwd_eps=15.4, trailing_eps=12.0, growth=19.6, base_eps=5.8) is None


def test_gaap_one_off_trailing_does_not_trip():
    # trailing GAAP EPS inflated by a paper gain: forward < trailing is NOT a decline by itself
    assert depressed_eps_reason(fwd_eps=15.4, trailing_eps=19.4, growth=19.6, base_eps=4.6) is None


def test_negative_and_zero_inputs():
    assert depressed_eps_reason(fwd_eps=-0.5)
    assert depressed_eps_reason(fwd_eps=2.0, trailing_eps=-3.98, growth=5)
    assert depressed_eps_reason(fwd_eps=2.0, growth=0)
    assert depressed_eps_reason(fwd_eps=2.0, growth=8, eps_cagr=-13.4)


def test_cyclical():
    assert cyclical_industry("Technology", "Semiconductors") == "Semiconductors"
    assert cyclical_industry("Consumer Cyclical", "Footwear & Accessories") is None
    assert depressed_eps_reason(fwd_eps=10, growth=30, cyclical="Steel")


def run_numbers(*extra):
    cmd = [sys.executable, os.path.join(HERE, "lynch_numbers.py"), "--ticker", "T", "--price", "32.39",
           "--price-date", "test", "--fwd-eps", "1.26", "--eps-source", "test", "--growth", "2.87",
           "--growth-source", "test", "--yield", "4.82"] + list(extra)
    return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout


def test_lynch_numbers_prints_na_not_fair_price():
    out = run_numbers("--base-eps", "3.23", "--base-eps-label", "FY2023")
    assert NA_TEXT in out
    assert "$3.62" not in out and "x 2.87% =" not in out


def test_lynch_numbers_unguarded_still_computes():
    out = run_numbers()
    assert "fair PEG 1.0 = $1.26 x 2.87% = $3.62" in out
