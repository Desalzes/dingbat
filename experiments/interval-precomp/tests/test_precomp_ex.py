"""Tests for the 2026-11-24 build extensions: budget stop, Bernstein-Lange selection,
walk cap multiplier, build statistics, and the subgroup-order check."""
import random
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from precomp import PrecompTable, Q, check_group, is_prime_u64

GEN = 13
N = 1 << 20
DP = 5
MJ = 256


def _solve_all(tbl, secrets, max_ops=1 << 20, seed0=1000):
    for idx, k in enumerate(secrets):
        target = (k * GEN) % Q
        ok, rec_k, ops = tbl.solve(target, max_ops=max_ops, seed=seed0 + idx)
        assert ok, f"failed at idx={idx}"
        assert rec_k == k
        assert (rec_k * GEN) % Q == target
        assert ops > 0


def _ops_accounted(tbl):
    s = tbl.stats
    return s["ops_new"] + s["ops_dup"] + s["ops_abort"] + s["ops_cut"] + s["ops_setup"]


@pytest.mark.parametrize("use_neg", [False, True])
def test_ex_defaults_match_original_build(use_neg):
    a = PrecompTable(GEN, N, 256, DP, MJ, 64, use_neg, seed=99)
    # walk_cap_mult=16 with keep_T=0, budget 0 forces nothing different, but go through
    # build_table_ex explicitly by asking for an unreachable budget.
    b = PrecompTable(GEN, N, 256, DP, MJ, 64, use_neg, seed=99, budget_ops=1 << 62)
    assert a.count == b.count == 256
    assert a.precomp_ops == b.precomp_ops
    assert sorted(a.keys()) == sorted(b.keys())
    for i in range(20):
        k = (i * 52361) % N
        ra = a.solve((k * GEN) % Q, 1 << 20, seed=7 + i)
        rb = b.solve((k * GEN) % Q, 1 << 20, seed=7 + i)
        assert ra == rb


@pytest.mark.parametrize("use_neg", [False, True])
def test_stats_account_for_every_op(use_neg):
    t = PrecompTable(GEN, N, 256, DP, MJ, 64, use_neg, seed=5)
    s = t.stats
    assert _ops_accounted(t) == t.precomp_ops
    assert s["walks"] == s["walks_new"] + s["walks_dup"] + s["walks_abort"] + s["walks_cut"]
    assert s["walks_new"] == t.count == s["pool"] == 256
    assert s["walks_cut"] == 0


@pytest.mark.parametrize("use_neg", [False, True])
def test_budget_build_stops_at_budget(use_neg):
    ref = PrecompTable(GEN, N, 256, DP, MJ, 64, use_neg, seed=11)
    budget = int(ref.precomp_ops * 1.5)
    t = PrecompTable(GEN, N, 1 << 16, DP, MJ, 64, use_neg, seed=11, budget_ops=budget)
    # The build may overshoot only by the start multiplication of the last walk (~1.5 lg N).
    assert budget <= t.precomp_ops <= budget + 64
    assert t.stats["cap_hit"] == 0
    assert t.count > ref.count
    assert _ops_accounted(t) == t.precomp_ops
    rng = random.Random(3)
    _solve_all(t, [rng.randrange(N) for _ in range(40)])


def test_budget_build_reports_cap_hit():
    t = PrecompTable(GEN, N, 64, DP, MJ, 64, False, seed=11, budget_ops=1 << 40)
    assert t.count == 64
    assert t.stats["cap_hit"] == 1


@pytest.mark.parametrize("use_neg", [False, True])
def test_bl_selection_keeps_heaviest(use_neg):
    budget = 400_000
    pool = PrecompTable(GEN, N, 1 << 16, DP, MJ, 64, use_neg, seed=21, budget_ops=budget)
    sel = PrecompTable(GEN, N, 1 << 16, DP, MJ, 64, use_neg, seed=21, budget_ops=budget,
                       keep_T=128)
    assert pool.count > 128
    assert sel.count == 128
    assert sel.precomp_ops == pool.precomp_ops
    assert sel.stats["pool"] == pool.count
    weighted = sorted(((pool.entry_weight(k)[0], k) for k in pool.keys()),
                      key=lambda wk: (-wk[0], wk[1]))
    expected = {k for _, k in weighted[:128]}
    assert set(sel.keys()) == expected
    for k in sel.keys():
        w, hits = sel.entry_weight(k)
        assert hits >= 1
        assert w >= hits * 4 * (1 << DP)
    rng = random.Random(4)
    _solve_all(sel, [rng.randrange(N) for _ in range(40)])


def test_walk_cap_mult_variant_solves():
    t = PrecompTable(GEN, N, 256, DP, MJ, 64, True, seed=31, walk_cap_mult=4)
    assert t.count == 256
    rng = random.Random(5)
    _solve_all(t, [rng.randrange(N) for _ in range(40)])


def test_check_group():
    assert is_prime_u64(Q)
    assert not is_prime_u64(Q - 2)  # 2^61 - 3 is composite
    assert check_group(7, 1 << 36) == Q
    with pytest.raises(ValueError):
        check_group(Q, 1 << 36)
    with pytest.raises(ValueError):
        check_group(7, Q + 1)
