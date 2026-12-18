"""Two-point relation checks for the fixed odd-prime-order fixtures."""
from itertools import combinations_with_replacement

from src.algebra.semaev import s3


def negate(p, point):
    return point[0], -point[1] % p


def lift_pair(curve, target, x1, x2, representatives, work):
    """Recover the signed pair by intersecting a line through minus target."""
    p = curve.p
    x3, y3 = negate(p, target)
    x_sum = (x1 + x2 + x3) % p
    anchor = x1 if x1 != x3 else x2
    if anchor == x3:
        # All three intersections have the same x. The line must be a flex.
        work["lift_tangents"] += 1
        slope = (3 * x3**2 + curve.a) * pow(2 * y3, -1, p) % p
        if slope**2 % p == x_sum:
            point = (x3, y3)
            return point, point
    else:
        work["lift_secants"] += 1
        inverse_dx = pow(anchor - x3, -1, p)
        anchor_y = representatives[anchor][1]
        for y in (anchor_y, -anchor_y % p):
            work["lift_slope_trials"] += 1
            slope = (y - y3) * inverse_dx % p
            # Two roots are known. The monic intersection cubic has x²
            # coefficient -slope², so the remaining root is determined.
            if slope**2 % p == x_sum:
                other_x = x2 if anchor == x1 else x1
                at_anchor = (anchor, y)
                other = (other_x, (y3 + slope * (other_x - x3)) % p)
                return (at_anchor, other) if anchor == x1 else (other, at_anchor)
    raise ValueError(f"unliftable S3 root for {target=}, {x1=}, {x2=}")


def polynomial_relations(curve, representatives, targets):
    work = dict(s3_evaluations=0, lift_secants=0, lift_tangents=0, lift_slope_trials=0)
    rows = {target: set() for target in targets}
    p = curve.p
    pairs = list(combinations_with_replacement(representatives, 2))
    for target in targets:
        target_x = target[0]
        for x1, x2 in pairs:
            work["s3_evaluations"] += 1
            if s3(p, curve.a, curve.b, x1, x2, target_x) == 0:
                pair = tuple(sorted(lift_pair(curve, target, x1, x2, representatives, work)))
                rows[target].add(pair)
    return rows, work


def addition_relations(curve, representatives, targets):
    work = dict(additions=0, doublings=0)
    rows = {target: set() for target in targets}
    p = curve.p
    for first, second in combinations_with_replacement(representatives.values(), 2):
        # Global negation supplies the other two sign choices. If both
        # coordinates coincide, the opposite-sign choice sums to infinity.
        if first == second:
            work["doublings"] += 1
            second_choices = (second,)
        else:
            work["additions"] += 2
            second_choices = (second, negate(p, second))
        for signed_second in second_choices:
            result = curve.add(first, signed_second)
            inverse = negate(p, result)
            pair = (first, signed_second)
            if result in rows:
                rows[result].add(tuple(sorted(pair)))
            if inverse in rows:
                rows[inverse].add(tuple(sorted(negate(p, point) for point in pair)))
    return rows, work
