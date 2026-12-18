"""Stage C walk tests: exact agreement with kangaroo-n's SOTAv2 on shared seeds, exhaustive
tiny-interval recovery for every herd type used, edge scalars, never a wrong key."""
import math
import random
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "walk"))
sys.path.insert(0, str(Path.home() / "projects" / "Calc_Theory" / "kangaroo-n" / "src"))

from model import Design, Herd, sotav2_design  # noqa: E402
from herd_backend import solve_herd, herd_spec  # noqa: E402

try:
    from kangaroo_n.fast_backend import solve_sota_fast  # noqa: E402
    HAVE_KN = True
except Exception:  # pragma: no cover
    HAVE_KN = False


def _verify(x, N, h_secret):
    Q = (1 << 61) - 1
    return 0 <= x < N and (x % Q) == h_secret % Q


def designs_under_test():
    out = [("sotav2", sotav2_design())]
    for p in sorted((HERE / "designs").glob("n1_*.json")) + sorted((HERE / "designs").glob("n2_*.json")):
        out.append((p.stem, Design.load(p)))
    # a synthetic three-herd multiplier design (m = 4, herd at 2k') so the multiplier path is exercised
    out.append(("m4_synthetic", Design("m4", 4, [
        Herd(0, 0, 0.3, [0.0, 1 / 32], [1.0]),
        Herd(1, 0, 0.25, [-1 / 32, 33 / 32], [1.0]),
        Herd(2, 2, 0.45, [-1 / 32, 65 / 32], [1.0]),
    ])))
    return out


@pytest.mark.skipif(not HAVE_KN, reason="kangaroo-n backend not importable")
def test_sotav2_bit_identical_to_kangaroo_n():
    """Same N, secret, mix key, seed and cell: operation counts and recovered keys agree exactly."""
    for bits, kc, dp, jc in ((20, 48, 1, 128), (24, 64, 1, 256), (28, 96, 2, 256)):
        N = (1 << bits) + 1
        for s in range(6):
            x = random.Random(s).randrange(N)
            mk = s * 7919 + 1
            a = solve_sota_fast(N, x, mk, s, kang_cnt=kc, dp_bits=dp, jmp_cnt=jc, escape_mode=0, jump_table=0)
            b = solve_herd(N, x, mk, s, sotav2_design(), kang_cnt=kc, dp_bits=dp, jmp_cnt=jc)
            assert a.x == x and b.x == x
            assert a.ops == b.ops, (bits, s, a.ops, b.ops)
            assert a.restarts == b.restarts and a.setup_ops == b.setup_ops


def test_sotav2_spec_matches_published_geometry():
    N = (1 << 32) + 1
    sp = herd_spec(sotav2_design(), N, 256)
    x32 = N >> 5
    assert sp.cnt == [85, 171]
    assert sp.bin_lo == [0, 0] and sp.bin_hi == [x32, 34 * x32]
    assert sp.r == [-1, 0] and sp.m == 2


@pytest.mark.parametrize("name,design", designs_under_test())
def test_exhaustive_tiny_interval(name, design):
    """Every x in a small interval, two seeds, is recovered and verified."""
    bits = 12
    N = (1 << bits) + 1
    for s in range(2):
        for x in range(N):
            mk = (x * 7919 + s) | 1
            r = solve_herd(N, x, mk, s + 100 * x, design, kang_cnt=24, dp_bits=1, jmp_cnt=32, budget_factor=60.0)
            assert r.x == x, (name, s, x, r)
            assert _verify(r.x, N, x)


@pytest.mark.parametrize("name,design", designs_under_test())
def test_edge_scalars_mid_size(name, design):
    for bits in (16, 20, 24):
        N = (1 << bits) + 1
        for x in (0, 1, N // 2, N - 2, N - 1):
            r = solve_herd(N, x, x * 7919 + 1, x + 3, design, kang_cnt=48, dp_bits=1, jmp_cnt=128, budget_factor=60.0)
            assert r.x == x, (name, bits, x, r)


@pytest.mark.parametrize("name,design", designs_under_test())
def test_never_wrong_key_and_constant_sane(name, design):
    N = (1 << 28) + 1
    sq = math.sqrt(N)
    cs = []
    for s in range(40):
        x = random.Random(s).randrange(N)
        r = solve_herd(N, x, s * 7919 + 1, s, design, kang_cnt=96, dp_bits=1, jmp_cnt=256)
        assert r.x is None or r.x == x
        if r.x is not None:
            cs.append(r.ops / sq)
    assert len(cs) >= 38
    assert sum(cs) / len(cs) < 1.6, (name, sum(cs) / len(cs))
