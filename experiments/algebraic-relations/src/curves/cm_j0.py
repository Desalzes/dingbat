"""Prime-order j = 0 curves (y^2 = x^3 + b, p == 1 mod 3) via CM norm form 4p = u^2 + 3v^2."""
from __future__ import annotations

import random
from math import isqrt

from src.curve.tiny import Curve
from src.curves.cm_anomalous import first_point, is_prime, random_point
from src.solvers.modular_rank import scalar_mul


class NotPrimeOrderJ0(ValueError):
    """Raised when a curve is not a verified prime-order j = 0 curve with p == 1 (mod 3)."""


def verify_j0_prime_order(
    curve: Curve,
    order: int,
    generator: tuple[int, int] | None = None,
    samples: int = 4,
    seed: int = 0,
    count_below: int = 5000,
) -> dict:
    """Prove #E(F_p) = order (prime) on a j = 0 curve (a = 0, p == 1 mod 3) via Hasse uniqueness."""
    p = curve.p
    if curve.a != 0 or p % 3 != 1 or not is_prime(p):
        raise NotPrimeOrderJ0(f"expected j=0 curve with prime p == 1 (mod 3), got {curve}")
    if order <= 3 or not is_prime(order) or order % 3 != 1:
        raise NotPrimeOrderJ0(f"expected prime order == 1 (mod 3), got {order}")
    hasse_bound = isqrt(4 * p)
    if abs(p + 1 - order) > hasse_bound:
        raise NotPrimeOrderJ0(f"order {order} lies outside Hasse interval for p={p}")
    if order <= 2 * hasse_bound:
        raise NotPrimeOrderJ0(
            f"Hasse uniqueness requires order > 2*floor(2*sqrt(p)) (got {order} <= {2 * hasse_bound})"
        )

    if generator is not None:
        if curve.rhs(generator[0]) != (generator[1] * generator[1]) % p:
            raise NotPrimeOrderJ0(f"generator {generator} is not on {curve}")
        if scalar_mul(curve, order, generator) is not None:
            raise NotPrimeOrderJ0(f"order * G != O on {curve}")

    rng = random.Random(seed ^ p ^ order)
    checked = []
    for _ in range(samples):
        pt = random_point(curve, rng)
        if scalar_mul(curve, order, pt) is not None:
            raise NotPrimeOrderJ0(f"{order} * {pt} != O on {curve}")
        checked.append(pt)

    result = dict(
        p=p,
        order=order,
        random_points_checked=len(checked),
        hasse_bound=hasse_bound,
    )
    if p < count_below:
        affine = len(curve.affine_points())
        if affine + 1 != order:
            raise NotPrimeOrderJ0(f"explicit count {affine + 1} != order {order} on {curve}")
        result["explicit_count"] = affine + 1
    return result


def find_j0_prime_order_curve(min_order: int, seed: int = 0) -> tuple[Curve, int, tuple[int, int], dict]:
    """Deterministically find a prime-order j = 0 curve with order >= min_order and p == 1 (mod 3)."""
    if min_order < 19:
        raise ValueError("min_order must be at least 19 for Hasse uniqueness")
    # Search 4p = u^2 + 3v^2 with p near min_order.
    base_u = max(1, isqrt(4 * min_order))
    for du in range(0, 10000):
        u = base_u + du
        for v in range(1, max(4, isqrt(u) + 8)):
            if (u ^ v) & 1:
                continue
            num = u * u + 3 * v * v
            if num % 4 != 0:
                continue
            p = num // 4
            if p < max(19, min_order - 2 * isqrt(min_order)) or p % 3 != 1 or not is_prime(p):
                continue
            traces = (u, -u, (u + 3 * v) // 2, -(u + 3 * v) // 2, (u - 3 * v) // 2, -(u - 3 * v) // 2)
            for t in sorted(set(traces)):
                n = p + 1 - t
                if n >= min_order and n % 3 == 1 and n > 4 * isqrt(p) and is_prime(n):
                    # Find twist b with n * P == O.
                    rng = random.Random(seed ^ p)
                    for b in range(1, min(p, 200)):
                        curve = Curve(p, 0, b)
                        pt = random_point(curve, rng)
                        if scalar_mul(curve, n, pt) is None:
                            gen = first_point(curve)
                            proof = verify_j0_prime_order(curve, n, gen, seed=seed)
                            return curve, n, gen, proof
    raise RuntimeError(f"no prime-order j = 0 curve found near {min_order}")
