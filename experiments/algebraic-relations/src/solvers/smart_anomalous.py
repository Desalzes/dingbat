"""Smart's attack on anomalous curves (#E(F_p) = p) with AR-style operation accounting.

Method (Smart 1999). Lift E and the points G, Q to a curve E~ over Z/p^2. Because #E = p, the
multiples p * G~ and p * Q~ reduce to O and lie in the formal group E1; the p-adic elliptic
logarithm psi(R) = -x(R)/y(R) + O(p^2) is linear there, and Q = k G gives
psi(p Q~) = k psi(p G~) mod p^2, so k = psi_1(p Q~) / psi_1(p G~) mod p, where psi_1 is the
leading p-adic digit.

Precision. Only mod-p^2 arithmetic is needed. Write R~ = (p - 1) * P~, computed by affine
double-and-add mod p^2: every intermediate denominator is a unit, since m P != +-P mod p for
1 < m < p - 1 and the group has odd order. The final addition R~ + P~ has x_R - x_P = p d
and y_R - y_P = N (a unit, N == -2 y_P mod p). Expanding -x/y of the sum gives
psi(p P~) = p / (N / d) + O(p^2), so psi_1(p P~) = d / N mod p. d == 0 means p P~ lies in E2
and the lift is useless; this happens for every point when E~ is the canonical lift (for the
CM curves used here the trivial integer lift y^2 = x^3 + b is canonical), so the solver then
retries with a random lift (a + p r_a, b + p r_b) and reports `lift_retries`.

Accounting. Mod-p^2 elements are two base-p digits, and each mod-p^2 operation is charged to
`OpCounters` as the digit operations of two-digit schoolbook arithmetic (`P2_WEIGHTS`):
  add/sub : 2 field_add                 (digit add plus carry digit)
  mul     : 3 field_mul + 2 field_add   (a0 b0, a0 b1, a1 b0; the a1 b1 p^2 term vanishes)
  sq      : 1 field_sq + 1 field_mul + 2 field_add
  inv     : 1 field_inv + 2 mul + 1 add (low-digit inverse, one Newton step i0 (2 - a i0))
Digit extraction (x mod p, x div p) is bookkeeping and is free, like a shift. Mod-p operations
(the Hensel correction, the final division) are charged directly. Raw mod-p^2 counts are
reported alongside so another weight can be applied after the fact. The generator-side lift and
(p - 1) * G~ are setup (once per curve); the target-side lift, (p - 1) * Q~ and the division are
query work, mirroring Pollard rho's setup/search split.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field

from src.curve.ops import OpCounters
from src.curve.tiny import Curve, Point
from src.curves.cm_anomalous import NotAnomalous, is_prime
from src.solvers.modular_rank import scalar_mul

P2_WEIGHTS = {
    "p2_add": dict(field_add=2),
    "p2_mul": dict(field_mul=3, field_add=2),
    "p2_sq": dict(field_sq=1, field_mul=1, field_add=2),
    "p2_inv": dict(field_inv=1, field_mul=6, field_add=6),  # 1 inv + 2 p2_mul + 1 p2_add
}


class DegenerateAddition(ArithmeticError):
    """A mod-p^2 affine addition met a denominator divisible by p."""


@dataclass
class P2Arith:
    """Arithmetic in Z/p^2 that charges `OpCounters` by `P2_WEIGHTS` and keeps raw counts."""

    p: int
    counts: OpCounters = field(default_factory=OpCounters)
    raw: dict = field(default_factory=lambda: dict(p2_add=0, p2_mul=0, p2_sq=0, p2_inv=0))

    def __post_init__(self):
        self.p2 = self.p * self.p

    def _charge(self, op: str):
        self.raw[op] += 1
        for name, weight in P2_WEIGHTS[op].items():
            setattr(self.counts, name, getattr(self.counts, name) + weight)

    def add(self, x: int, y: int) -> int:
        self._charge("p2_add")
        return (x + y) % self.p2

    def sub(self, x: int, y: int) -> int:
        self._charge("p2_add")
        return (x - y) % self.p2

    def mul(self, x: int, y: int) -> int:
        self._charge("p2_mul")
        return x * y % self.p2

    def sq(self, x: int) -> int:
        self._charge("p2_sq")
        return x * x % self.p2

    def inv(self, x: int) -> int:
        if x % self.p == 0:
            raise DegenerateAddition(f"non-unit {x} mod {self.p}^2")
        self._charge("p2_inv")
        return pow(x, -1, self.p2)

    # Mod-p digit operations, charged directly.
    def digit_mul(self, x: int, y: int) -> int:
        self.counts.field_mul += 1
        return x * y % self.p

    def digit_inv(self, x: int) -> int:
        if x % self.p == 0:
            raise ZeroDivisionError("zero digit")
        self.counts.field_inv += 1
        return pow(x, -1, self.p)

    def digit_add(self, x: int, y: int) -> int:
        self.counts.field_add += 1
        return (x + y) % self.p


def hensel_lift_point(ar: P2Arith, a2: int, b2: int, pt: tuple[int, int]) -> tuple[int, int]:
    """Lift (x0, y0) on E mod p to E~: y^2 = x^3 + a2 x + b2 mod p^2, keeping x0 and y == y0 mod p."""
    p = ar.p
    x0, y0 = pt
    rhs = ar.add(ar.add(ar.mul(ar.sq(x0), x0), ar.mul(a2, x0)), b2)
    defect = ar.sub(rhs, ar.sq(y0))               # == 0 mod p, so defect = p * e
    if defect % p:
        raise ValueError("point is not on the reduced curve")
    e = defect // p                               # digit extraction, free
    # (y0 + p t)^2 == y0^2 + 2 p y0 t mod p^2, so t = e / (2 y0) mod p.
    t = ar.digit_mul(e % p, ar.digit_inv(ar.digit_add(y0, y0)))
    return x0, (y0 + p * t) % ar.p2


def affine_add_p2(ar: P2Arith, a2: int, left: tuple[int, int], right: tuple[int, int]) -> tuple[int, int]:
    """Affine chord-and-tangent addition mod p^2; raises DegenerateAddition on a non-unit denominator."""
    x1, y1 = left
    x2, y2 = right
    if (x1 - x2) % ar.p == 0:
        if (x1, y1) != (x2, y2):
            raise DegenerateAddition("x-coordinates congruent mod p but points differ")
        num = ar.add(ar.mul(3, ar.sq(x1)), a2)     # const mul by 3 charged as a p2_mul
        den = ar.add(y1, y1)
    else:
        num = ar.sub(y2, y1)
        den = ar.sub(x2, x1)
    lam = ar.mul(num, ar.inv(den))
    x3 = ar.sub(ar.sub(ar.sq(lam), x1), x2)
    y3 = ar.sub(ar.mul(lam, ar.sub(x1, x3)), y1)
    return x3, y3


def scalar_mul_p2(ar: P2Arith, a2: int, k: int, pt: tuple[int, int]) -> tuple[tuple[int, int], int]:
    """Left-to-right double-and-add mod p^2; returns (k * pt, number of group operations)."""
    if k < 1:
        raise ValueError("expected a positive scalar")
    result = pt
    ops = 0
    for bit in bin(k)[3:]:
        result = affine_add_p2(ar, a2, result, result)
        ops += 1
        if bit == "1":
            result = affine_add_p2(ar, a2, result, pt)
            ops += 1
    return result, ops


def formal_log_digit(ar: P2Arith, a2: int, b2: int, pt: tuple[int, int]) -> tuple[int, int]:
    """Leading p-adic digit of psi(p * P~) for the lift P~ of pt on E~: (digit, group ops)."""
    p = ar.p
    lifted = hensel_lift_point(ar, a2, b2, pt)
    try:
        r, ops = scalar_mul_p2(ar, a2, p - 1, lifted)
    except DegenerateAddition as exc:
        # m P == +-P mod p for some 1 < m < p - 1 only when the order of P is not p.
        raise NotAnomalous(f"degenerate addition inside (p - 1) * P~: order of P is not p ({exc})") from exc
    dx = ar.sub(r[0], lifted[0])                  # == 0 mod p since R == -P mod p
    if dx % p:
        raise NotAnomalous("(p - 1) * P~ does not reduce to -P: the curve is not anomalous")
    d = dx // p                                   # digit extraction, free
    n_unit = ar.sub(r[1], lifted[1]) % p          # == -2 y mod p, a unit
    if d == 0:
        return 0, ops
    return ar.digit_mul(d, ar.digit_inv(n_unit)), ops


def check_anomalous(curve: Curve, order: int, generator: tuple[int, int]) -> None:
    """Applicability: the stated order must be p, prime, and annihilate the generator."""
    p = curve.p
    if order != p:
        raise NotAnomalous(f"order {order} != p {p}: Smart's attack needs #E = p")
    if not is_prime(p):
        raise NotAnomalous(f"p = {p} is not prime")
    if scalar_mul(curve, p, generator) is not None:
        raise NotAnomalous(f"p * G != O on {curve}")


def smart_anomalous_solve(
    curve: Curve,
    order: int,
    generator: tuple[int, int],
    target: tuple[int, int],
    seed: int,
    max_lifts: int = 8,
) -> dict:
    """Recover log_generator(target) on an anomalous curve; raises NotAnomalous otherwise."""
    if target is None:
        raise ValueError("expected nonidentity target point")
    check_anomalous(curve, order, generator)
    p = curve.p
    ar = P2Arith(p)
    rng = random.Random(seed)

    # Setup: choose a lift of the curve on which psi_1(p * G~) != 0, starting from the integer lift.
    setup_start = ar.counts.copy()
    a2, b2 = curve.a, curve.b
    lift_retries = 0
    setup_ops = 0
    while True:
        psi_g, ops = formal_log_digit(ar, a2, b2, generator)
        setup_ops += ops
        if psi_g:
            break
        lift_retries += 1
        if lift_retries >= max_lifts:
            raise RuntimeError(f"no usable lift after {max_lifts} tries on {curve}")
        a2 = (curve.a + p * rng.randrange(1, p)) % ar.p2
        b2 = (curve.b + p * rng.randrange(1, p)) % ar.p2
    inv_psi_g = ar.digit_inv(psi_g)
    setup_counts = ar.counts.delta_since(setup_start)
    setup_raw = dict(ar.raw)

    # Query: lift the target on the same curve lift and divide the leading digits.
    search_start = ar.counts.copy()
    psi_q, query_ops = formal_log_digit(ar, a2, b2, target)
    recovered = ar.digit_mul(psi_q, inv_psi_g)
    search_counts = ar.counts.delta_since(search_start)
    if scalar_mul(curve, recovered, generator) != target:
        raise ValueError("Smart anomalous verification failed")
    return dict(
        recovered_scalar=recovered,
        verified=True,
        retries=0,
        lift_retries=lift_retries,
        work_units=query_ops,
        setup_p2_group_ops=setup_ops,
        setup_counts=setup_counts.to_dict(),
        search_counts=search_counts.to_dict(),
        total_counts=ar.counts.to_dict(),
        p2_raw_setup=setup_raw,
        p2_raw_total=dict(ar.raw),
        curve_lift=dict(a=a2, b=b2),
    )
