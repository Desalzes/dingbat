"""Supersingular j = 0 curves y^2 = x^3 + b over p == 11 (mod 12) for the MOV reduction.

For p == 2 (mod 3) the map x -> x^3 is a bijection of F_p, so every y^2 = x^3 + b (b != 0) has
exactly p + 1 points. Choosing p == 11 (mod 12) gives p == 2 (mod 3) (supersingular) and
p == 3 (mod 4) (F_{p^2} = F_p[i], the Gaussian integers, a UFD used by the index calculus).

Everything here works in the single quadratic extension F_{p^2} = F_p[i], i^2 = -1 (d = -1).
The primitive cube root of unity is zeta = (-1 + s i) / 2 with s^2 = 3 (mod p); s exists since
p == +-1 (mod 12). The sextic distortion map is psi(x, y) = (zeta x, y).
"""
from __future__ import annotations

import argparse
import json
import random
from math import isqrt

from src.curve.tiny import Curve
from src.curves.cm_anomalous import first_point, is_prime, point_from_x, random_point, sqrt_mod
from src.solvers.modular_rank import scalar_mul


class NotSupersingular(ValueError):
    """Raised when a curve is not a verified supersingular y^2 = x^3 + b over p == 11 (mod 12)."""


class Fp2:
    """An element u + v t of F_{p^2} = F_p[t]/(t^2 - d), stored as (u, v)."""

    __slots__ = ("p", "d", "u", "v")

    def __init__(self, p: int, d: int, u: int = 0, v: int = 0):
        self.p = p
        self.d = d % p
        self.u = u % p
        self.v = v % p

    def __add__(self, o):
        return Fp2(self.p, self.d, (self.u + o.u) % self.p, (self.v + o.v) % self.p)

    def __sub__(self, o):
        return Fp2(self.p, self.d, (self.u - o.u) % self.p, (self.v - o.v) % self.p)

    def __neg__(self):
        return Fp2(self.p, self.d, (-self.u) % self.p, (-self.v) % self.p)

    def __mul__(self, o):
        a, b, c, e = self.u, self.v, o.u, o.v
        return Fp2(self.p, self.d, (a * c + self.d * b * e) % self.p, (a * e + b * c) % self.p)

    def __pow__(self, k):
        r = Fp2(self.p, self.d, 1, 0)
        b = self
        while k:
            if k & 1:
                r = r * b
            b = b * b
            k >>= 1
        return r

    def inv(self):
        den = (self.u * self.u - self.d * self.v * self.v) % self.p
        if den == 0:
            raise ZeroDivisionError("Fp2 element is not invertible")
        i = pow(den, -1, self.p)
        return Fp2(self.p, self.d, self.u * i % self.p, (-self.v) * i % self.p)

    def __truediv__(self, o):
        return self * o.inv()

    def conj(self):
        return Fp2(self.p, self.d, self.u, (-self.v) % self.p)

    def norm(self) -> int:
        """Field norm u^2 - d v^2 in F_p."""
        return (self.u * self.u - self.d * self.v * self.v) % self.p

    def norm_int(self) -> int:
        """Integer representative of the norm u^2 - d v^2 (for d < 0 this is u^2 + |d| v^2)."""
        return self.u * self.u - self.d * self.v * self.v

    def __eq__(self, o):
        return isinstance(o, Fp2) and self.p == o.p and self.d == o.d and self.u == o.u and self.v == o.v

    def __hash__(self):
        return hash((self.p, self.d, self.u, self.v))

    def __repr__(self):
        return f"Fp2({self.u},{self.v})"


def zeta(p: int) -> Fp2:
    """The primitive cube root of unity (-1 + s i) / 2 in F_{p^2}, s^2 = 3 (mod p)."""
    s = sqrt_mod(3, p)
    if s is None:
        raise ValueError(f"3 is not a square mod {p}")
    inv2 = pow(2, -1, p)
    return Fp2(p, -1, (-inv2) % p, s * inv2 % p)


def distortion_map(p: int, point):
    """The sextic distortion psi(x, y) = (zeta x, y) in F_{p^2} coordinates."""
    if point is None:
        return None
    z = zeta(p)
    return (z * Fp2(p, -1, point[0], 0), Fp2(p, -1, point[1], 0))


def factor(n: int) -> dict[int, int]:
    """Trial-division prime factorization, returned as {prime: exponent}."""
    fs: dict[int, int] = {}
    d = 2
    while d * d <= n:
        while n % d == 0:
            fs[d] = fs.get(d, 0) + 1
            n //= d
        d += 1
    if n > 1:
        fs[n] = fs.get(n, 0) + 1
    return fs


def supersingular_prime_at_least(lower: int) -> int:
    """Smallest prime p >= lower with p == 11 (mod 12) and (p + 1) / 12 prime."""
    ell = max(5, (lower + 1) // 12)
    if ell % 2 == 0:
        ell += 1
    while True:
        if is_prime(ell):
            p = 12 * ell - 1
            if p >= lower and is_prime(p):
                return p
        ell += 2


def verify_supersingular_order(curve: Curve, p: int, seed: int = 0, count_below: int = 5000) -> dict:
    """Prove #E(F_p) = p + 1 via a full-order point and Hasse uniqueness, or raise."""
    if curve.a != 0 or curve.b == 0 or p % 3 != 2 or not is_prime(p):
        raise NotSupersingular(f"expected y^2 = x^3 + b with p == 2 (mod 3), got {curve}")
    factors = factor(p + 1)
    rng = random.Random(seed ^ p ^ curve.b)
    witness = None
    for _ in range(200):
        pt = random_point(curve, rng)
        if scalar_mul(curve, p + 1, pt) is not None:
            continue
        if all(scalar_mul(curve, (p + 1) // q, pt) is not None for q in factors):
            witness = pt
            break
    if witness is None:
        raise NotSupersingular(f"could not find a point of order p + 1 on {curve}")
    # p + 1 | #E; the Hasse interval [p+1-2sqrt(p), p+1+2sqrt(p)] holds only p+1 once p+1 > 4 sqrt(p).
    hasse_bound = 2 * isqrt(p)
    if p + 1 <= 2 * hasse_bound:
        raise NotSupersingular(f"Hasse uniqueness needs p + 1 > 2*floor(2*sqrt(p)) on p={p}")
    proof = dict(p=p, b=curve.b, order=p + 1, full_order_witness=list(witness), hasse_bound=hasse_bound)
    if p < count_below:
        affine = len(curve.affine_points())
        if affine + 1 != p + 1:
            raise NotSupersingular(f"explicit count {affine + 1} != p + 1 on {curve}")
        proof["explicit_count"] = affine + 1
    return proof


def supersingular_curve(p: int, seed: int = 0):
    """The curve y^2 = x^3 + 1 over p == 11 (mod 12), the prime subgroup ell = (p + 1) / 12, and a generator."""
    if not is_prime(p) or p % 12 != 11:
        raise ValueError(f"expected a prime p == 11 (mod 12), got {p}")
    ell = (p + 1) // 12
    if 12 * ell != p + 1 or not is_prime(ell):
        raise NotSupersingular(f"(p + 1) / 12 = {ell} is not a prime")
    curve = Curve(p, 0, 1)
    rng = random.Random(seed ^ p)
    for _ in range(1000):
        pt = random_point(curve, rng)
        gen = scalar_mul(curve, 12, pt)
        if gen is not None and gen[0] % p != 0 and scalar_mul(curve, ell, gen) is None:
            proof = verify_supersingular_order(curve, p, seed=seed)
            proof.update(ell=ell, cofactor=12)
            return curve, ell, gen, proof
    raise NotSupersingular(f"no order-{ell} point with x != 0 found on p={p}")


def fixture_for(p: int, seed: int = 0) -> dict:
    curve, ell, gen, proof = supersingular_curve(p, seed)
    return dict(p=p, a=0, b=curve.b, order=ell, cofactor=proof["cofactor"],
                generator=list(gen), order_proof=proof)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--at-least", type=int, nargs="+", required=True,
                        help="lower bounds; each yields the first usable supersingular prime at or above it")
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    for lower in args.at_least:
        p = supersingular_prime_at_least(lower)
        while True:
            try:
                print(json.dumps(fixture_for(p, args.seed)))
                break
            except NotSupersingular:
                p = supersingular_prime_at_least(p + 1)


if __name__ == "__main__":
    main()
