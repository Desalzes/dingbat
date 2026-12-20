#!/usr/bin/env python3
"""Certificate for research_notes/glv-c6-folding-geometry-2026-12-20.md.

Verifies, mostly with exact integer arithmetic on secp256k1's actual parameters:

  1. The order-3 subgroup of (Z/n)*: lambda^2 + lambda + 1 == 0 mod n,
     lambda not in {1, n-1}; beta^2 + beta + 1 == 0 mod p.
  2. GLV lattice short vectors: the lattice {(a,b): a + b*lambda == 0 mod n}
     has reduced basis vectors of ~128-bit coefficients (the "~128-bit lattice
     norm" premise of the m=6 folding question).
  3. The unit action on GLV coefficient pairs is a C6 group
     (closure under composition) and preserves the Eisenstein norm
     N(a,b) = a^2 - ab + b^2 (exhaustive on a grid).
  4. A square box B = [-s,s]^2 is NOT C6-invariant: (s,-s) maps to (s,2s).
     The minimal invariant hull C6*B = B cup lambda B cup lambda^2 B (the
     "flower") has area exactly 6 s^2 = 1.5 |B| (closed form via
     inclusion-exclusion, cross-checked by Monte Carlo with a fixed seed).
  5. The central hexagon H' = {|a|,|b|,|a+b| <= s} IS C6-invariant
     (exhaustive on a grid): a 3/4-fraction invariant sub-box of B.
  6. 1D locality obstruction: for I = [0,W) and a in {lambda, lambda^2},
     every gap of a*I mod n is >= min_{1<=d<=W} ||d*a||_n, that minimum
     equals ||q_j*a||_n for the largest CF denominator q_j of a/n with
     q_j <= W (brute-force checked at W = 10^6), hence
     |I n aI| <= 1 + W*(q_j + q_{j+1})/n.  Computed for W in
     {2^40, 2^64, 2^80, 2^128}; plus a direct brute-force count at W = 10^6
     on the real curve and at mock scale on n' = 2^61 - 1.
  7. The bridging multiplier (lambda-1)^{-1} mod n has ~256 bits, i.e. a
     k-herd/lambda-herd collision equation k == (t1-t2)*(lambda-1)^{-1}
     scatters k across [0,n): no 1D locality.
  8. Cost table in the hub's certified stationary-kangaroo model
     cost = sqrt(3*pi/4 * S/m) with S = number of folded-coordinate slots,
     m = fold size; the m=2 row reproduces the certified Jensen floor
     sqrt(3*pi/8) = 1.0854019 sqrt(N) of research_notes/math-audit-2026-11-18.md.

Stdlib only, no inputs. Exit code 0 iff every check passes.
"""

import math
import random
import sys
from fractions import Fraction

P = 2**256 - 2**32 - 977
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141

failures = []


def check(name, ok, detail=""):
    tag = "PASS" if ok else "FAIL"
    print(f"[{tag}] {name}" + (f"  ({detail})" if detail else ""))
    if not ok:
        failures.append(name)


# ---------- 1. the order-3 subgroup ----------

def order3_root(modulus):
    for h in (2, 3, 5, 7, 11, 13):
        r = pow(h, (modulus - 1) // 3, modulus)
        if r != 1:
            return r
    raise RuntimeError("no order-3 element found")


lam = order3_root(N)
lam2 = (lam * lam) % N
check("lambda has order 3 mod n", lam != 1 and lam2 != 1 and (lam * lam2) % N == 1,
      f"lambda = {hex(lam)}")
check("lambda^2 + lambda + 1 == 0 mod n", (lam * lam + lam + 1) % N == 0)
check("lambda^2 != +-lambda mod n", lam2 != lam and lam2 != (N - lam) % N)

beta = order3_root(P)
check("beta^2 + beta + 1 == 0 mod p", (beta * beta + beta + 1) % P == 0,
      f"beta = {hex(beta)}")

# ---------- 2. GLV lattice short vectors ----------

def norm2(v):
    return v[0] * v[0] + v[1] * v[1]


def gauss_reduce(v1, v2):
    # Lagrange-Gauss reduction for 2D integer lattices, Euclidean norm.
    while True:
        if norm2(v1) > norm2(v2):
            v1, v2 = v2, v1
        dot = v1[0] * v2[0] + v1[1] * v2[1]
        n2 = norm2(v1)
        mu = (2 * dot + n2) // (2 * n2)  # nearest integer to dot/|v1|^2
        if mu == 0:
            return v1, v2  # |dot| < |v1|^2/2 and |v1| <= |v2|: reduced
        v2 = (v2[0] - mu * v1[0], v2[1] - mu * v1[1])


# lattice L = {(a,b): a + b*lambda == 0 mod n}, basis (n,0), (-lambda,1)
b1, b2 = gauss_reduce((N, 0), ((-lam) % N, 1))
shortest = min(b1, b2, key=norm2)
check("GLV lattice reduces", (b1[0] + b1[1] * lam) % N == 0 and
      (b2[0] + b2[1] * lam) % N == 0 and b1[0] * b2[1] - b1[1] * b2[0] in (N, -N),
      f"basis coeffs (bits): {(abs(b1[0]).bit_length(), abs(b1[1]).bit_length())} "
      f"and {(abs(b2[0]).bit_length(), abs(b2[1]).bit_length())}")
check("GLV short vector is ~128-bit (premise of the question)",
      100 <= shortest[0].bit_length() <= 156 and 100 <= shortest[1].bit_length() <= 156,
      f"shortest coeffs have {shortest[0].bit_length()} and "
      f"{shortest[1].bit_length()} bits")

# ---------- 3. the unit action is a norm-preserving C6 group ----------

# coefficient pairs (a,b) with k = a + b*lambda mod n
UNIT_MAPS = {
    "1":   lambda a, b: (a, b),
    "-1":  lambda a, b: (-a, -b),
    "l":   lambda a, b: (-b, a - b),
    "-l":  lambda a, b: (b, b - a),
    "l2":  lambda a, b: (b - a, -a),
    "-l2": lambda a, b: (a - b, a),
}

# closure: all 36 compositions land back in the set (distinct results == 6)
names = list(UNIT_MAPS)
composed = set()
for n1 in names:
    for n2 in names:
        f, g = UNIT_MAPS[n1], UNIT_MAPS[n2]
        composed.add(f(*g(1, 0)) + f(*g(0, 1)))
check("coefficient maps close into a group of order 6", len(composed) == 6)


def eisenstein(a, b):
    return a * a - a * b + b * b


ok = True
for f in UNIT_MAPS.values():
    for a in range(-30, 31):
        for b in range(-30, 31):
            x, y = f(a, b)
            if eisenstein(a, b) != eisenstein(x, y):
                ok = False
check("all six maps preserve N(a,b)=a^2-ab+b^2 (grid |a|,|b|<=30)", ok)

# ---------- 4. square box: escape and the exact flower area ----------

s = 10**6
images = {name: f(s, -s) for name, f in UNIT_MAPS.items()}
in_box = {name: (-s <= u <= s and -s <= v <= s) for name, (u, v) in images.items()}
check("corner (s,-s) escapes the square box under l and l2",
      not in_box["l"] and not in_box["l2"],
      f"(s,-s) -> l: {images['l']}, l2: {images['l2']}")

# exact polygons at s = 1.  lambda B = {|u|<=s, |v-u|<=s},
# lambda^2 B = {|v|<=s, |u-v|<=s}; the pairwise/triple cut is the
# difference hexagon {|u|,|v|,|u-v|<=s}.
SQ = [(1, 1), (1, -1), (-1, -1), (-1, 1)]                      # B
LB = [(1, 0), (1, 2), (-1, 0), (-1, -2)]                       # lambda B
L2B = [(0, 1), (2, 1), (0, -1), (-2, -1)]                      # lambda^2 B
HEX = [(1, 0), (1, 1), (0, 1), (-1, 0), (-1, -1), (0, -1)]     # pairwise/triple cut


def shoelace(poly):
    t = 0
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        t += x1 * y2 - x2 * y1
    return Fraction(abs(t), 2)


areas = {name: shoelace(poly) for name, poly in
         (("B", SQ), ("lB", LB), ("l2B", L2B), ("hex", HEX))}
check("component areas: |B|=|lB|=|l2B|=4, hex=3 (all s^2)",
      areas["B"] == 4 and areas["lB"] == 4 and areas["l2B"] == 4 and areas["hex"] == 3)
check("flower area = 3*4 - 3*3 + 3 = 6 s^2 = 1.5 |B|",
      3 * areas["B"] - 3 * areas["hex"] + areas["hex"] == 6)

# Monte Carlo cross-check (fixed seed; the closed form above is the proof)
rng = random.Random(20261220)
trials = 4_000_000
hits = 0
polys = (SQ, LB, L2B)


def in_poly(px, py, poly):
    inside = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > py) != (yj > py):
            xc = (xj - xi) * (py - yi) / (yj - yi) + xi
            if px < xc:
                inside = not inside
        j = i
    return inside


for _ in range(trials):
    u = rng.uniform(-2, 2)
    v = rng.uniform(-2, 2)
    if any(in_poly(u, v, poly) for poly in polys):
        hits += 1
mc_area = (hits / trials) * 16
check("Monte Carlo agrees with flower area 6 (fixed seed)",
      abs(mc_area - 6.0) < 0.02, f"MC estimate {mc_area:.4f}")

# ---------- 5. the central hexagon IS invariant ----------

ok = True
for a in range(-30, 31):
    for b in range(-30, 31):
        if abs(a) <= 30 and abs(b) <= 30 and abs(a - b) <= 30:
            for f in UNIT_MAPS.values():
                x, y = f(a, b)
                if not (abs(x) <= 30 and abs(y) <= 30 and abs(x - y) <= 30):
                    ok = False
check("central hexagon {|a|,|b|,|a-b|<=s} is C6-invariant (grid s=30)", ok)

# ---------- 6. 1D locality obstruction ----------


def continued_fraction(num, den):
    quotients = []
    while den:
        q, num, den = num // den, den, num % den
        quotients.append(q)
    return quotients


def cf_denominators(quotients):
    # denominators of the convergents of the fraction whose CF is `quotients`:
    # k_{-2}=1, k_{-1}=0, k_j = a_j k_{j-1} + k_{j-2}
    qs = []
    k_prev, k_cur = 1, 0
    for a in quotients:
        k_prev, k_cur = k_cur, a * k_cur + k_prev
        qs.append(k_cur)
    return qs


def dist(d, a, modulus):
    r = (d * a) % modulus
    return min(r, modulus - r)


def interval_bound(a, W, modulus):
    """min gap d*lower, then bound on |[0,W) n a[0,W) mod n|."""
    qs = cf_denominators(continued_fraction(a, modulus))
    qj = 0
    qj_next = None
    for q in qs:
        if q <= W:
            qj = q
        elif qj_next is None:
            qj_next = q
            break
    assert qj > 0 and qj_next is not None
    gap = dist(qj, a, modulus)
    # every gap of a*I is >= gap; count in an interval of length W:
    bound = 1 + (W * (qj + qj_next)) // modulus + 1  # conservative ceiling
    return qj, qj_next, gap, bound


# best-approximation step: brute force vs CF at W = 10^6 (real lambda)
W_brute = 10**6
m_brute = min(dist(d, lam, N) for d in range(1, W_brute + 1))
qj, qjn, gap_cf, _ = interval_bound(lam, W_brute, N)
check("min_{d<=1e6} ||d*lambda||_n equals ||q_j*lambda||_n from the CF",
      m_brute == gap_cf, f"brute {m_brute} vs CF(q_j={qj}) {gap_cf}")

print()
print("1D intersection bounds |I n aI| for I = [0,W), a in {lambda, lambda^2}:")
print(f"{'W':>10} {'mult':>7} {'q_j':>10} {'q_(j+1)':>12} "
      f"{'min gap':>12} {'bound':>10} {'bound/W':>10}")
for bits in (40, 64, 80, 128):
    W = 2 ** bits
    for a, nm in ((lam, "lambda"), (lam2, "lambda^2")):
        qj, qjn, gap, bound = interval_bound(a, W, N)
        print(f"{W:>10} {nm:>7} {qj:>10} {qjn:>12} {gap:>12} "
              f"{bound:>10} {bound / W:.2e}")

# direct brute-force count on the real curve at W = 1e6 (i >= 1; i = 0 is the
# trivial self-hit)
W_real = 10**6
cnt_l = sum(1 for i in range(1, W_real) if (lam * i) % N < W_real)
cnt_l2 = sum(1 for i in range(1, W_real) if (lam2 * i) % N < W_real)
_, _, _, bd = interval_bound(lam, W_real, N)
_, _, _, bd2 = interval_bound(lam2, W_real, N)
check("real-curve brute count at W=1e6 respects the CF bound (lambda)",
      cnt_l <= bd, f"count {cnt_l} <= bound {bd}")
check("real-curve brute count at W=1e6 respects the CF bound (lambda^2)",
      cnt_l2 <= bd2, f"count {cnt_l2} <= bound {bd2}")

# mock-group replication of the same experiment at larger W/n ratio
n_mock = 2**61 - 1
lam_mock = order3_root(n_mock)
W_mock = 200_000
cnt_mock = sum(1 for i in range(1, W_mock) if (lam_mock * i) % n_mock < W_mock)
qjm, qjnm, _, bdm = interval_bound(lam_mock, W_mock, n_mock)
check("mock curve (n'=2^61-1): brute count respects the CF bound",
      cnt_mock <= bdm, f"count {cnt_mock} <= bound {bdm} (q_j={qjm})")
naive = W_mock ** 2 / n_mock
check("mock count is far below the naive W^2/n heuristic spread",
      cnt_mock < 20 * max(naive, 1), f"count {cnt_mock}, W^2/n' = {naive:.2e}")

# ---------- 7. the bridging multiplier scatters ----------

w_bridge = pow(lam - 1, -1, N)
check("herd-bridging multiplier (lambda-1)^-1 mod n is ~256-bit (no 1D locality)",
      w_bridge.bit_length() >= 250, f"{w_bridge.bit_length()} bits")

# ---------- 8. cost table (hub model: cost = sqrt(3*pi/4 * S/m)) ----------

c = math.sqrt(3 * math.pi / 4)  # m=1 per-slot constant


def cost(S, m):
    return c * math.sqrt(S / m)


jensen = math.sqrt(3 * math.pi / 8)
check("model m=2 row reproduces the certified Jensen floor 1.0854019",
      abs(cost(1.0, 2) - jensen) < 1e-12 and abs(jensen - 1.0854019) < 1e-6,
      f"{jensen:.7f}")

print()
print("Stationary-kangaroo floors, hub model cost = sqrt(3*pi/4 * S/m),"
      " N = number of keys:")
print(f"{'key shape':>28} {'fold':>5} {'slots S':>10} {'floor x sqrt(N)':>16}")
rows = [
    ("1D interval", 2, 1.0),
    ("1D interval (C6 hull ~3N)", 6, 3.0),
    ("square GLV box, m=2", 2, 1.0),
    ("square GLV box, m=3 (flower)", 3, 1.5),
    ("square GLV box, m=6 (flower)", 6, 1.5),
    ("hex (invariant) box, m=6", 6, 1.0),
]
for name, m, S in rows:
    print(f"{name:>28} {m:>5} {S:>10.2f} {cost(S, m):>16.4f}")

print()
ratio_sq = cost(1.5, 6) / cost(1.0, 2)
ratio_hex = cost(1.0, 6) / cost(1.0, 2)
check("square-box m=6 costs 1/sqrt(2) of the 1D m=2 floor (29.3% saving)",
      abs(ratio_sq - 0.5 ** 0.5) < 1e-9, f"cost ratio {ratio_sq:.4f}")
check("hex-box m=6 costs 1/sqrt(3) of the 1D m=2 floor (42.3% saving)",
      abs(ratio_hex - 3 ** -0.5) < 1e-9, f"cost ratio {ratio_hex:.4f}")
print(f"claimed 0.6267 vs honest square-box 0.7675: over-promise factor "
      f"{cost(1.5, 6) / cost(1.0, 6):.4f} (= sqrt(1.5))")

print()
if failures:
    print(f"{len(failures)} check(s) FAILED: {failures}")
    sys.exit(1)
print("all checks passed")
