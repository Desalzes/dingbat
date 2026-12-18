"""Anomalous j = 0 curves (#E(F_p) = p) from the CM discriminant -3 norm form 4p = 1 + 3v^2.

For a prime p = (1 + 3 v^2) / 4 the six sextic twists y^2 = x^3 + b over F_p have traces
t in {+-1, +-(1 + 3v)/2, +-(1 - 3v)/2}; the twist with t = 1 has exactly p points and is the
anomalous curve Smart's attack applies to. The twist is located by trial over b, and its order
is verified without counting points: a point P != O with p * P = O has order p, so p divides #E,
and the Hasse interval [p + 1 - 2 sqrt(p), p + 1 + 2 sqrt(p)] contains only one multiple of p
once p >= 7. For small p the explicit affine point count is checked as well.
"""
from __future__ import annotations

import argparse
import json
import random
from math import isqrt

from src.curve.tiny import Curve, Point
from src.solvers.modular_rank import scalar_mul

_MR_BASES = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)  # deterministic below 3.3e24


class NotAnomalous(ValueError):
    """Raised when a curve does not have exactly p points."""


def is_prime(n: int) -> bool:
    """Deterministic Miller-Rabin for every n below 3.3e24."""
    if n < 2:
        return False
    for q in _MR_BASES:
        if n % q == 0:
            return n == q
    d, s = n - 1, 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for a in _MR_BASES:
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def anomalous_prime_at_least(lower: int) -> tuple[int, int]:
    """Smallest prime p >= lower with 4p = 1 + 3v^2; returns (p, v)."""
    v = max(1, isqrt((4 * lower - 1) // 3))
    if v % 2 == 0:
        v -= 1
    while True:
        num = 1 + 3 * v * v
        if num % 4 == 0:
            p = num // 4
            if p >= lower and is_prime(p):
                return p, v
        v += 2


def sqrt_mod(a: int, p: int) -> int | None:
    """Tonelli-Shanks square root mod an odd prime, or None when a is a non-residue."""
    a %= p
    if a == 0:
        return 0
    if pow(a, (p - 1) // 2, p) != 1:
        return None
    if p % 4 == 3:
        return pow(a, (p + 1) // 4, p)
    q, s = p - 1, 0
    while q % 2 == 0:
        q //= 2
        s += 1
    z = 2
    while pow(z, (p - 1) // 2, p) != p - 1:
        z += 1
    m, c, t, r = s, pow(z, q, p), pow(a, q, p), pow(a, (q + 1) // 2, p)
    while t != 1:
        i, t2 = 0, t
        while t2 != 1:
            t2 = t2 * t2 % p
            i += 1
        b = pow(c, 1 << (m - i - 1), p)
        m, c, t, r = i, b * b % p, t * b * b % p, r * b % p
    return r


def point_from_x(curve: Curve, x: int) -> Point:
    """The point (x, y) with the smaller square root, or None when x is not on the curve."""
    y = sqrt_mod(curve.rhs(x), curve.p)
    if y is None:
        return None
    return (x, min(y, curve.p - y))


def random_point(curve: Curve, rng: random.Random) -> tuple[int, int]:
    while True:
        pt = point_from_x(curve, rng.randrange(curve.p))
        if pt is not None:
            return pt


def first_point(curve: Curve) -> tuple[int, int]:
    """Deterministic generator: the point with the smallest x and the smaller y."""
    for x in range(curve.p):
        pt = point_from_x(curve, x)
        if pt is not None:
            return pt
    raise ValueError("curve without affine points")


def verify_anomalous_order(curve: Curve, samples: int = 4, seed: int = 0, count_below: int = 5000) -> dict:
    """Prove #E(F_p) = p or raise NotAnomalous.

    Hasse argument: p * P = O for P != O forces p | #E, and for p >= 7 the Hasse interval holds a
    single multiple of p. Several random points are checked; below `count_below` the affine points
    are also counted explicitly.
    """
    p = curve.p
    if p < 7:
        raise NotAnomalous("Hasse argument needs p >= 7")
    rng = random.Random(seed)
    checked = []
    for _ in range(samples):
        pt = random_point(curve, rng)
        if scalar_mul(curve, p, pt) is not None:
            raise NotAnomalous(f"p * {pt} != O on {curve}")
        checked.append(pt)
    result = dict(p=p, order=p, random_points_checked=len(checked), hasse_bound=2 * isqrt(p) + 1)
    if p < count_below:
        affine = len(curve.affine_points())
        if affine + 1 != p:
            raise NotAnomalous(f"explicit count {affine + 1} != p = {p} on {curve}")
        result["explicit_count"] = affine + 1
    return result


def anomalous_curve(p: int, seed: int = 0) -> tuple[Curve, tuple[int, int], dict]:
    """The sextic twist y^2 = x^3 + b with #E = p, its deterministic generator and the order proof."""
    if not is_prime(p) or p % 3 != 1:
        raise ValueError(f"expected a prime p == 1 mod 3, got {p}")
    v2 = (4 * p - 1) // 3
    if 3 * v2 + 1 != 4 * p or isqrt(v2) ** 2 != v2:
        raise ValueError(f"4p = 1 + 3v^2 has no solution for p = {p}")
    rng = random.Random(seed ^ p)
    for b in range(1, p):
        curve = Curve(p, 0, b)
        pt = random_point(curve, rng)
        if scalar_mul(curve, p, pt) is None:
            proof = verify_anomalous_order(curve, seed=seed)
            return curve, first_point(curve), proof
    raise NotAnomalous(f"no anomalous twist found for p = {p}")


def fixture_for(p: int, seed: int = 0) -> dict:
    curve, gen, proof = anomalous_curve(p, seed)
    v = isqrt((4 * p - 1) // 3)
    return dict(p=p, a=0, b=curve.b, order=p, v=v, generator=list(gen), order_proof=proof)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--at-least", type=int, nargs="+", required=True,
                        help="lower bounds; each yields the smallest anomalous prime at or above it")
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    for lower in args.at_least:
        p, _ = anomalous_prime_at_least(lower)
        print(json.dumps(fixture_for(p, args.seed)))


if __name__ == "__main__":
    main()
