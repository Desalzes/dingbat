"""Tests for the statistics and matching helpers of bench_equal_precomp.py (2026-11-24)."""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import bench_equal_precomp as be


def test_verdict_bars():
    assert be.verdict(0.75, 0.85) == "Supported"
    assert be.verdict(0.80, 0.8999) == "Supported"
    assert be.verdict(0.79, 0.91) == "Inconclusive"
    assert be.verdict(0.85, 0.95) == "Inconclusive"
    assert be.verdict(0.90, 0.99) == "Refuted"
    assert be.verdict(1.10, 1.20) == "Refuted"


def test_breakeven_cases():
    assert be.breakeven(150.0, 100.0, 8.0, 10.0) == 25.0
    assert be.breakeven(90.0, 100.0, 8.0, 10.0) == 0.0
    assert be.breakeven(150.0, 100.0, 10.0, 8.0) == math.inf
    assert be.breakeven(90.0, 100.0, 10.0, 8.0) == 0.0


def test_two_stage_ratio_identity_and_scaling():
    rng = np.random.default_rng(1)
    X = rng.exponential(1000.0, size=(10, 100))
    J, I = be.two_stage_indices(10, 100, 500, 7)
    pt, lo, hi = be.two_stage_ratio(X, X, J, I)
    assert pt == 1.0 and lo == 1.0 and hi == 1.0
    pt, lo, hi = be.two_stage_ratio(0.7 * X, X, J, I)
    assert abs(pt - 0.7) < 1e-12 and abs(lo - 0.7) < 1e-12 and abs(hi - 0.7) < 1e-12


def test_two_stage_ratio_coverage():
    # Nominal 95% interval: over 60 synthetic replicates it should cover the true 0.7
    # most of the time (loose bound so the test is not flaky).
    rng = np.random.default_rng(2)
    J, I = be.two_stage_indices(10, 100, 400, 3)
    covered = 0
    for _ in range(60):
        X = rng.exponential(700.0, size=(10, 100))
        Y = rng.exponential(1000.0, size=(10, 100))
        pt, lo, hi = be.two_stage_ratio(X, Y, J, I)
        assert lo < pt < hi
        covered += lo < 0.7 < hi
    assert covered >= 48


def test_two_stage_includes_table_variance():
    # Table-level offsets widen the two-stage interval relative to pure noise.
    rng = np.random.default_rng(4)
    base = rng.exponential(1000.0, size=(10, 100))
    shift = np.linspace(0.5, 1.5, 10)[:, None]
    J, I = be.two_stage_indices(10, 100, 2000, 5)
    m0 = be.two_stage_mean(base, J, I)
    m1 = be.two_stage_mean(base * shift, J, I)
    assert (m1[2] - m1[1]) > (m0[2] - m0[1])


def test_breakeven_ci_point():
    Pn = np.full(10, 150.0)
    Pp = np.full(10, 100.0)
    Cn = np.full((10, 100), 8.0)
    Cp = np.full((10, 100), 10.0)
    J, I = be.two_stage_indices(10, 100, 200, 1)
    pt, lo, hi = be.breakeven_ci(Pn, Pp, Cn, Cp, J, I)
    assert pt == lo == hi == 25.0


def test_choose_matched_interpolates_and_picks_nearer():
    curve = [{"T": 100, "precomp": 1000.0, "cfg": "a"},
             {"T": 200, "precomp": 1414.0, "cfg": "b"},
             {"T": 400, "precomp": 2000.0, "cfg": "c"}]
    t, pick = be.choose_matched(curve, 1500.0)
    assert 200 < t < 400
    assert pick["cfg"] == "b"
    t, pick = be.choose_matched(curve, 1900.0)
    assert pick["cfg"] == "c"
    assert be.choose_matched(curve, 5000.0) == (None, None)


def test_run_table_verifies_recoveries():
    N = 1 << 20
    spec = {"use_neg": True, "cap_T": 1 << 14, "dp": 5, "mj": 256, "budget": 300_000}
    queries = [((i * 7919) % N, 100 + i) for i in range(30)]
    r = be.run_table((N, spec, 3, queries, 1 << 20, False))
    assert not r["aborted"]
    assert r["verified"] == 30 and r["fails"] == 0
    assert 300_000 <= r["precomp"] <= 300_064
