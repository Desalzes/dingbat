#!/usr/bin/env python3
"""EF-001 assignment B: exact-rational enclosure of S_100 = sum_k h_a(gamma_k).

Python 3 standard library only. All reported bounds are fractions.Fraction; floats appear
only in clearly labelled sanity cross-checks that never feed a bound.

Usage:  python3 ef001a_exact_sum.py [--controls] [--json PATH]

Method (per zero, bracket [lo, hi], z0 = midpoint, d = half width):
  h_a(z) = a * sum_n (-1)^n a^(2n) M_n z^(2n) / (2n)!,  M_n = int_{-1}^{1} (1-v^2)^3 v^(2n) dv
  (termwise integration of cos(z a v); h_a is even and real).
  h^(k)(z0), k = 0,1,2 from the termwise-differentiated series, each with a rigorous tail bound.
  Taylor with remainder: h(z) in H0 + delta*H1 + delta^2/2*H2 + [-R, R], delta in [-d, d],
  R = M3 * d^3 / 6, M3 = int |u|^3 k_a(u) du >= sup |h'''|.
"""
import sys, json
from fractions import Fraction as F

# ---- 29 certified ordinate brackets (lo/hi), copied from
# <engine-checkout>  (branch research/ef-compat-001, commit 0e5b983)
# experiments/EF-COMPAT-001/bridges/OrdinateIntervals.lean, `lo` lines 35-39, `hi` lines 43-47.
LO = [F(1413, 100), F(2102, 100), F(2501, 100), F(3042, 100), F(3293, 100), F(3758, 100), F(4091, 100),
      F(4332, 100), F(4800, 100), F(4977, 100), F(5297, 100), F(5644, 100), F(5934, 100), F(6083, 100),
      F(6511, 100), F(67075, 1000), F(6954, 100), F(7206, 100), F(7570, 100), F(7714, 100), F(7933, 100),
      F(8291, 100), F(8473, 100), F(8742, 100), F(8880, 100), F(9249, 100), F(9465, 100), F(95865, 1000),
      F(9883, 100)]
HI = [F(707, 50), F(2103, 100), F(2502, 100), F(3043, 100), F(3294, 100), F(3759, 100), F(4092, 100),
      F(4333, 100), F(4801, 100), F(4978, 100), F(5298, 100), F(5645, 100), F(5935, 100), F(6084, 100),
      F(6512, 100), F(67085, 1000), F(6955, 100), F(7207, 100), F(7571, 100), F(7715, 100), F(7934, 100),
      F(8292, 100), F(8474, 100), F(8743, 100), F(8881, 100), F(9250, 100), F(9466, 100), F(95875, 1000),
      F(9884, 100)]
LEAN_SRC = ("<engine-checkout>/experiments/EF-COMPAT-001/bridges/"
            "OrdinateIntervals.lean")

KERNEL = [F(1), F(-3), F(3), F(-1)]      # (1 - v^2)^3 = sum_j KERNEL[j] v^(2j)
NTERMS = 200                             # series terms kept (n <= NTERMS)


def Mn(n, kernel=KERNEL):
    """int_{-1}^{1} kernel(v) v^(2n) dv, exact."""
    return 2 * sum(c / (2 * n + 2 * j + 1) for j, c in enumerate(kernel))


class Iv:
    def __init__(s, lo, hi=None):
        s.lo = F(lo); s.hi = F(lo if hi is None else hi)
        assert s.lo <= s.hi
    def __add__(s, o): return Iv(s.lo + o.lo, s.hi + o.hi)
    def __mul__(s, o):
        p = [s.lo * o.lo, s.lo * o.hi, s.hi * o.lo, s.hi * o.hi]
        return Iv(min(p), max(p))
    def width(s): return s.hi - s.lo


def deriv_series(k, z, a, N=NTERMS, kernel=KERNEL, sign=lambda n: -1 if n % 2 else 1):
    """Interval enclosing h_a^(k)(z) for rational z >= 0: partial sum to n = N plus a rigorous
    tail bound. Terms: a * sign(n) * a^(2n) * M_n * z^(2n-k) / (2n-k)!  (n >= ceil(k/2))."""
    n0 = (k + 1) // 2
    tot = F(0)
    for n in range(n0, N + 1):
        m = 2 * n - k
        fact = 1
        for i in range(2, m + 1):
            fact *= i
        tot += a * sign(n) * a ** (2 * n) * Mn(n, kernel) * z ** m / fact
    # Tail n > N: |term| <= 2 a^(k+1) (a z)^m / m!, m = 2n-k (M_n <= 2 for kernel in [0,1]);
    # consecutive-term ratio <= (a z)^2/((m+1)(m+2)) <= 1/2 once checked at m = 2(N+1)-k,
    # so the tail is <= 2 * (first omitted bound).
    m1 = 2 * (N + 1) - k
    w = a * z
    assert w * w <= F(1, 2) * (m1 + 1) * (m1 + 2), "tail ratio condition fails; raise N"
    fact = 1
    for i in range(2, m1 + 1):
        fact *= i
    tail = 2 * (2 * a ** (k + 1) * w ** m1 / fact)
    return Iv(tot - tail, tot + tail), tail


def m3_bound(a):
    """int |u|^3 k_a(u) du = 2 a^4 sum_j c_j/(2j+4)  >= sup |h'''| (k_a >= 0)."""
    return 2 * a ** 4 * sum(c / (2 * j + 4) for j, c in enumerate(KERNEL))


_CACHE = {}


def round_out(iv, den=10 ** 15):
    """Outward rounding to the grid 1/den: lower floors, upper ceils. Still a rigorous enclosure."""
    return Iv(F((iv.lo * den).__floor__(), den), F(-((-iv.hi * den).__floor__()), den))


def h_enclosure(lo, hi, a, N=NTERMS):
    key = (lo, hi, a, N)
    if key not in _CACHE:
        _CACHE[key] = _h_enclosure(lo, hi, a, N)
    return _CACHE[key]


def _h_enclosure(lo, hi, a, N=NTERMS):
    """Rigorous interval containing h_a(z) for every real z in [lo, hi], 0 < lo."""
    z0 = (lo + hi) / 2
    d = (hi - lo) / 2
    H0, _ = deriv_series(0, z0, a, N)
    H1, _ = deriv_series(1, z0, a, N)
    H2, _ = deriv_series(2, z0, a, N)
    delta = Iv(-d, d)
    delta2_half = Iv(0, d * d / 2)
    R = m3_bound(a) * d ** 3 / 6
    return H0 + delta * H1 + delta2_half * H2 + Iv(-R, R)


def S_bounds(los, his, a, N=NTERMS):
    tot = Iv(0)
    per = []
    for lo, hi in zip(los, his):
        e = h_enclosure(lo, hi, a, N)
        per.append(e)
        tot = tot + e
    return tot, per


def dec(x, digits=9):
    """Exact decimal rendering of a Fraction truncated toward zero, integer arithmetic only."""
    sgn = '-' if x < 0 else ''
    x = abs(x)
    q = (x.numerator * 10 ** digits) // x.denominator
    s = str(q).rjust(digits + 1, '0')
    return sgn + s[:-digits] + '.' + s[-digits:]


def fs(x): return f"{x.numerator}/{x.denominator}"


# ---- sanity checks (floats here are NOT used for any bound) ----
def float_h_quadrature(z, a, n=20000):
    import math
    hstep = 2 * a / n
    tot = 0.0
    for i in range(n + 1):
        u = -a + i * hstep
        wgt = 1 if i in (0, n) else (4 if i % 2 else 2)
        tot += wgt * (1 - u * u / (a * a)) ** 3 * math.cos(z * u)
    return tot * hstep / 3


def float_h_closed(z, a):
    import math
    t = a * z
    return 96 * a * ((t ** 3 - 15 * t) * math.cos(t) + (15 - 6 * t * t) * math.sin(t)) / t ** 7


def validate_transform(kernel, sign, a=F(1, 2), label=""):
    """Check an implementation of h_a: exact value at z=0 against 32a/35, and enclosure at probe
    points against float quadrature (sanity only). Returns (ok, messages)."""
    msgs = []
    ok = True
    h0, _ = deriv_series(0, F(0), a, kernel=kernel, sign=sign)
    target = F(32, 35) * a
    inside = h0.lo <= target <= h0.hi
    msgs.append(f"[{label}] h_a(0) enclosure [{fs(h0.lo)}, {fs(h0.hi)}] vs closed form 32a/35 = {fs(target)}: "
                f"{'contains' if inside else 'DOES NOT CONTAIN'}")
    ok &= inside
    for z in (F(1413, 100), F(50), F(9884, 100)):
        e = deriv_series(0, z, a, kernel=kernel, sign=sign)[0]
        q = float_h_quadrature(float(z), float(a))
        c = float_h_closed(float(z), float(a))
        good = float(e.lo) - 1e-9 <= q <= float(e.hi) + 1e-9
        msgs.append(f"[{label}] z={float(z):.4f}: series [{float(e.lo):.3e},{float(e.hi):.3e}] "
                    f"float quadrature {q:.3e} float closed form {c:.3e}: {'agree' if good else 'DISAGREE'}")
        ok &= good
    return ok, msgs



    S, per = S_bounds(LO, HI, a)


def main():
    argv = sys.argv[1:]
    controls = '--controls' in argv
    jpath = argv[argv.index('--json') + 1] if '--json' in argv else None
    a = F(1, 2)

    # bracket integrity
    assert len(LO) == len(HI) == 29
    assert all(h - l == F(1, 100) for l, h in zip(LO, HI))
    assert all(HI[i] <= LO[i + 1] for i in range(28)) and LO[0] > 0 and HI[-1] <= 100
    try:
        txt = open(LEAN_SRC).read()
        import re
        def grab(name):
            blk = txt.split(f"def {name} : Fin 29")[1].split("]")[0]
            return [F(int(p), int(q)) for p, q in re.findall(r"(\d+) / (\d+)", blk)]
        assert grab('lo') == LO and grab('hi') == HI
        print("brackets match the Lean source file on disk")
    except FileNotFoundError:
        print("Lean source not present on this machine; embedded brackets used as is")

    ok, msgs = validate_transform(KERNEL, lambda n: -1 if n % 2 else 1, a, "correct")
    print("\n".join(msgs)); assert ok, "transform self-check failed"
    print(f"M3 = int|u|^3 k_a = {fs(m3_bound(a))}")

    S, per = S_bounds(LO, HI, a)
    print(f"a = {fs(a)}, {NTERMS} series terms, 29 brackets")
    Sx = S                                   # exact (huge-denominator) interval, kept for controls
    S = round_out(Sx)                        # reported: outward-rounded to 1e-15, still rigorous
    print(f"S_100 (positive ordinates only) in [{fs(S.lo)}, {fs(S.hi)}]   (outward-rounded to 1/10^15)")
    print(f"   decimal (display only, truncated): [{dec(S.lo)}, {dec(S.hi)}]  width {dec(S.width(), 12)}")
    S2 = Iv(2 * S.lo, 2 * S.hi)
    print(f"S_100 (all 58 zeros, conjugates included, h even) in [{fs(S2.lo)}, {fs(S2.hi)}]")
    print(f"   decimal: [{dec(S2.lo)}, {dec(S2.hi)}]")
    EST_LO, EST_HI = F(-27, 100000), F(-13, 100000)
    print(f"earlier estimate range [-0.00027, -0.00013]: our positive-sum interval contained in it: "
          f"{EST_LO <= S.lo and S.hi <= EST_HI}; overlaps it: {not (S.hi < EST_LO or S.lo > EST_HI)}")

    res = {"statement": "S_100 = sum over the 29 zeros rho_k = 1/2 + i gamma_k, 0<gamma_k<=100, of h_a(gamma_k), "
                        "h_a(z) = int_{-a}^{a} (1-u^2/a^2)^3 exp(izu) du, a = 1/2; positive ordinates only "
                        "(all-58 sum = 2x since h_a even); no 1/(2 pi) or multiplicity factor beyond simple zeros",
           "brackets_source": {
               "file": "experiments/EF-COMPAT-001/bridges/OrdinateIntervals.lean",
               "repo_worktree": "<engine-checkout>",
               "branch": "research/ef-compat-001", "commit": "0e5b983f2178249d9f080d186a1505b9667a0e74",
               "lo_lines": "35-39", "hi_lines": "43-47"},
           "a": fs(a), "series_terms": NTERMS,
           "positive_sum": {"lower": fs(S.lo), "upper": fs(S.hi),
                            "rounding": "outward to 1/10^15 from an exact rational enclosure"},
           "all58_sum": {"lower": fs(S2.lo), "upper": fs(S2.hi)},
           "brackets": [{"k": i + 1, "lo": fs(LO[i]), "hi": fs(HI[i])} for i in range(29)],
           "per_zero": [{"k": i + 1, "lo": fs(LO[i]), "hi": fs(HI[i]), "h_lower": fs(round_out(e).lo), "h_upper": fs(round_out(e).hi)}
                        for i, e in enumerate(per)]}

    # extra: a = 4/5, the value the Lean IntervalBridge uses (not what the capsule asks)
    S45, _ = S_bounds(LO, HI, F(4, 5))
    S45 = round_out(S45)
    print(f"[extra, not the capsule's a] a=4/5 positive sum in [{dec(S45.lo)}, {dec(S45.hi)}]")
    res["extra_a_4_5_positive_sum"] = {"lower": fs(S45.lo), "upper": fs(S45.hi)}

    if controls:
        print("\n=== CONTROL 1: shift one bracket by its own width 1/100 ===")
        rows = []
        for k in range(29):
            lo2 = list(LO); hi2 = list(HI)
            lo2[k] += F(1, 100); hi2[k] += F(1, 100)
            S_p, _ = S_bounds(lo2, hi2, a)
            S_p = round_out(S_p)
            moved_mid = abs((S_p.lo + S_p.hi) / 2 - (S.lo + S.hi) / 2)
            disjoint = S_p.hi < S.lo or S_p.lo > S.hi
            outside = not (EST_LO <= S_p.lo and S_p.hi <= EST_HI)
            rows.append((k, S_p, moved_mid, disjoint, outside))
        for k, S_p, mm, dj, outside in rows:
            print(f"bracket {k+1:2d} shifted: positive sum in [{dec(S_p.lo)}, {dec(S_p.hi)}], "
                  f"midpoint moved {dec(mm, 12)}, disjoint from original: {dj}, "
                  f"not contained in [-0.00027,-0.00013]: {outside}")
        kmax = max(rows, key=lambda r: r[2])
        print(f"largest midpoint shift: bracket {kmax[0]+1}, {dec(kmax[2], 12)}; "
              f"unperturbed width {dec(S.width(), 12)}")
        print(f"brackets whose shift makes the interval disjoint from the original: "
              f"{[r[0]+1 for r in rows if r[3]]}")
        print(f"count disjoint: {sum(1 for r in rows if r[3])} of 29")
        print(f"shifts that push the interval out of the stated range [-0.00027,-0.00013]: "
              f"{sum(1 for r in rows if r[4])} of 29")
        res["control1"] = {"not_contained_in_stated_range": [r[0] + 1 for r in rows if r[4]],"largest_shift_bracket": kmax[0] + 1, "largest_midpoint_shift": fs(kmax[2]),
                           "disjoint_brackets": [r[0] + 1 for r in rows if r[3]]}

        print("\n=== CONTROL 2: planted sign errors in the transform ===")
        bad_kernel = [F(1), F(-3), F(3), F(1)]    # (1-v^2)^3 with the v^6 sign flipped
        okb, mb = validate_transform(bad_kernel, lambda n: -1 if n % 2 else 1, a, "PLANTED kernel sign error")
        print("\n".join(mb)); print(f"check caught the planted kernel sign error: {not okb}")
        no_alt = lambda n: 1                       # cosh instead of cos: drops (-1)^n
        okc, mc = validate_transform(KERNEL, no_alt, a, "PLANTED dropped (-1)^n")
        print("\n".join(mc)); print(f"check caught the dropped (-1)^n: {not okc}")
        print("note: the z=0 closed-form check alone cannot see a dropped (-1)^n (n=0 term only); "
              "the probe-point comparison against independent float quadrature is what catches it.")
        res["control2"] = {"kernel_sign_error_caught": not okb, "dropped_alternation_caught": not okc}

    if jpath:
        json.dump(res, open(jpath, 'w'), indent=1)


if __name__ == '__main__':
    main()
