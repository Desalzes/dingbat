"""Independent F_{p^2} fiber and Frobenius-eigenspace audit for AR-003."""
import argparse
import itertools
import json
from dataclasses import dataclass

from src.algebra.semaev import s3
from src.curve.tiny import Curve


@dataclass(frozen=True)
class Fp2:
    """Element c0 + c1 * u of F_{p^2} = F_p[u] / (u^2 - nonsquare)."""

    p: int
    d: int
    c0: int
    c1: int

    def __add__(self, other):
        return Fp2(self.p, self.d, (self.c0 + other.c0) % self.p, (self.c1 + other.c1) % self.p)

    def __sub__(self, other):
        return Fp2(self.p, self.d, (self.c0 - other.c0) % self.p, (self.c1 - other.c1) % self.p)

    def __neg__(self):
        return Fp2(self.p, self.d, (-self.c0) % self.p, (-self.c1) % self.p)

    def __mul__(self, other):
        p, d = self.p, self.d
        return Fp2(
            p,
            d,
            (self.c0 * other.c0 + d * self.c1 * other.c1) % p,
            (self.c0 * other.c1 + self.c1 * other.c0) % p,
        )

    def inv(self):
        p, d = self.p, self.d
        norm = (self.c0 * self.c0 - d * self.c1 * self.c1) % p
        if norm == 0:
            raise ZeroDivisionError("zero in F_{p^2}")
        inv_norm = pow(norm, -1, p)
        return Fp2(p, d, (self.c0 * inv_norm) % p, (-self.c1 * inv_norm) % p)

    def is_zero(self):
        return self.c0 == 0 and self.c1 == 0

    def frobenius(self):
        """Return (c0 + c1*u)^p = c0 - c1*u over F_p."""
        return Fp2(self.p, self.d, self.c0, (-self.c1) % self.p)


def fp2_add_points(curve, d, left, right):
    """Group law on E(F_{p^2}) for points with F_p-rational x-coordinates."""
    if left is None or right is None:
        return right if left is None else left
    p = curve.p
    x1, y1 = left
    x2, y2 = right
    if x1 == x2:
        if (y1 + y2).is_zero():
            return None
        three_x1_sq = Fp2(p, d, (3 * x1 * x1 + curve.a) % p, 0)
        slope = three_x1_sq * (y1 + y1).inv()
    else:
        dx_inv = Fp2(p, d, pow((x2 - x1) % p, -1, p), 0)
        slope = (y2 - y1) * dx_inv
    x3_fp2 = slope * slope - Fp2(p, d, (x1 + x2) % p, 0)
    if x3_fp2.c1 != 0:
        return None  # Third x is not in F_p, so cannot form an F_p x-triple.
    x3 = x3_fp2.c0
    y3 = slope * Fp2(p, d, (x1 - x3) % p, 0) - y1
    return x3, y3


def fp_x_lifts(curve):
    """Return all points in E(F_{p^2}) whose x-coordinate lies in F_p."""
    p = curve.p
    d = next(k for k in range(2, p) if pow(k, (p - 1) // 2, p) == p - 1)
    d_inv = pow(d, -1, p)
    sqrt_table = {y * y % p: y for y in range(p)}
    points = []
    for x in range(p):
        rhs = curve.rhs(x)
        if rhs == 0:
            points.append((x, Fp2(p, d, 0, 0)))
        elif rhs in sqrt_table:
            y = sqrt_table[rhs]
            points.append((x, Fp2(p, d, y, 0)))
            points.append((x, Fp2(p, d, (-y) % p, 0)))
        else:
            # rhs / d is a quadratic residue in F_p, so y = +- c1 * u in F_{p^2}.
            c1 = sqrt_table[(rhs * d_inv) % p]
            points.append((x, Fp2(p, d, 0, c1)))
            points.append((x, Fp2(p, d, 0, (-c1) % p)))
    return d, points


def psi3(curve, x):
    """3-division polynomial psi_3(x) = 3x^4 + 6ax^2 + 12bx - a^2 mod p."""
    a, b, p = curve.a, curve.b, curve.p
    return (3 * pow(x, 4, p) + 6 * a * pow(x, 2, p) + 12 * b * x - a * a) % p


def audit_curve(curve):
    """Check every F_p x-triple fiber in E(F_{p^2})^3 against S3 and closed counts."""
    p = curve.p
    d, lifts = fp_x_lifts(curve)
    lift_set = set(lifts)
    fibers = {}
    for p1 in lifts:
        for p2 in lifts:
            total = fp2_add_points(curve, d, p1, p2)
            if total is None:
                continue
            p3 = (total[0], -total[1])
            if p3 in lift_set:
                key = (p1[0], p2[0], p3[0])
                fibers.setdefault(key, []).append((p1, p2, p3))

    two_torsion_pts = {pt for pt in lifts if pt[1].is_zero()}
    t = 1 + len(two_torsion_pts)
    n = 1 + sum(1 for _, y in lifts if y.c1 == 0)
    nt = 2 * (p + 1) - n

    fiber_counts = {
        "distinct_or_2torsion_size2": 0,
        "nonflex_tangent_size2": 0,
        "flex_size2": 0,
        "shared_2torsion_size1": 0,
    }
    mixed_eigenspace_triples = 0
    rational_count = 0
    twist_count = 0
    both_count = 0

    for key, triples in fibers.items():
        # Verify S3 vanishes on every fiber key.
        if s3(p, curve.a, curve.b, *key) != 0:
            raise AssertionError(f"fiber {key} failed S3 == 0 on {curve}")
        # Verify Frobenius eigenspace purity on every triple in the fiber.
        for p1, p2, p3 in triples:
            signs = []
            for pt in (p1, p2, p3):
                if pt[1].is_zero():
                    signs.append(0)
                elif pt[1].c1 == 0:
                    signs.append(1)
                else:
                    if pt[1].frobenius() != -pt[1]:
                        raise AssertionError(f"non-eigenspace lift {pt} on {curve}")
                    signs.append(-1)
            nonzero_signs = {s for s in signs if s != 0}
            if len(nonzero_signs) > 1:
                mixed_eigenspace_triples += 1

        all_rational = all(all(pt[1].c1 == 0 for pt in tr) for tr in triples)
        all_twist = all(all(pt[1].c0 == 0 for pt in tr) for tr in triples)
        if all_rational:
            rational_count += 1
        if all_twist:
            twist_count += 1
        if all_rational and all_twist:
            both_count += 1

        distinct_xs = len(set(key))
        if distinct_xs == 1:
            if len(triples) != 2:
                raise AssertionError(f"flex fiber size {len(triples)} != 2 at {key} on {curve}")
            if psi3(curve, key[0]) != 0:
                raise AssertionError(f"flex {key[0]} did not satisfy psi_3 == 0 on {curve}")
            fiber_counts["flex_size2"] += 1
        elif all(pt in two_torsion_pts for tr in triples for pt in tr):
            if len(triples) != 1:
                raise AssertionError(f"shared 2-torsion fiber size {len(triples)} != 1 at {key} on {curve}")
            fiber_counts["shared_2torsion_size1"] += 1
        elif distinct_xs == 2:
            if len(triples) != 2:
                raise AssertionError(f"tangent fiber size {len(triples)} != 2 at {key} on {curve}")
            fiber_counts["nonflex_tangent_size2"] += 1
        else:
            if len(triples) != 2:
                raise AssertionError(f"distinct fiber size {len(triples)} != 2 at {key} on {curve}")
            fiber_counts["distinct_or_2torsion_size2"] += 1

    # Verify no S3 zeros were missed by the F_{p^2} fiber enumeration.
    s3_zeros = {
        xyz for xyz in itertools.product(range(p), repeat=3)
        if s3(p, curve.a, curve.b, *xyz) == 0
    }
    if set(fibers) != s3_zeros:
        raise AssertionError(f"S3 vs F_{{p^2}} fiber mismatch on {curve}")

    # Verify flexes match psi_3 roots that lie on the curve or twist.
    for x in range(p):
        if (psi3(curve, x) == 0) != ((x, x, x) in fibers):
            raise AssertionError(f"psi_3 vs S3(x,x,x) mismatch at {x} on {curve}")

    h = (t - 1) * (t - 2)
    expected_rational = ((n - 1) * (n - 2) + h) // 2
    expected_twist = ((nt - 1) * (nt - 2) + h) // 2
    expected_total = p * (p - 1) + (p + 1 - n) ** 2
    if (
        mixed_eigenspace_triples != 0
        or rational_count != expected_rational
        or twist_count != expected_twist
        or both_count != h
        or len(fibers) != expected_total
    ):
        raise AssertionError(f"count mismatch on {curve}")

    return dict(
        p=p,
        a=curve.a,
        b=curve.b,
        n=n,
        nt=nt,
        t=t,
        h=h,
        total_zeros=len(fibers),
        rational=rational_count,
        twist=twist_count,
        both=both_count,
        **fiber_counts,
    )


def audit_primes(primes=(5, 7, 11, 13)):
    summary = []
    for p in primes:
        curves = 0
        t_counts = {1: 0, 2: 0, 4: 0}
        totals = dict(
            zeros=0,
            flexes=0,
            nonflex_tangents=0,
            shared_2torsion=0,
        )
        for a, b in itertools.product(range(p), repeat=2):
            if (4 * a**3 + 27 * b**2) % p == 0:
                continue
            row = audit_curve(Curve(p, a, b))
            curves += 1
            t_counts[row["t"]] += 1
            totals["zeros"] += row["total_zeros"]
            totals["flexes"] += row["flex_size2"]
            totals["nonflex_tangents"] += row["nonflex_tangent_size2"]
            totals["shared_2torsion"] += row["shared_2torsion_size1"]
        summary.append(dict(p=p, curves=curves, two_torsion_counts=t_counts, **totals))
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--primes", type=int, nargs="+", default=[5, 7, 11, 13])
    args = parser.parse_args()
    for row in audit_primes(tuple(args.primes)):
        print(json.dumps(row))


if __name__ == "__main__":
    main()
