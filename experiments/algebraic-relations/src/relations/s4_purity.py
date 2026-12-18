"""Exhaustive S_4 Frobenius-purity and resultant degree-drop audit over E(F_{p^2})."""
import itertools

from benchmarks.ar003_proof_audit import Fp2, fp_x_lifts
from src.algebra.semaev import s4
from src.curve.tiny import Curve
from src.relations.four_point import fp2_add
from src.solvers.tensor_contraction import s4_sylvester_resultant


def _classify_nonrational_quad(
    quad: tuple[int, int, int, int],
    lifts_by_quad: list[tuple[tuple[int, Fp2], tuple[int, Fp2], tuple[int, Fp2], tuple[int, Fp2]]],
    two_torsion_affine_xs: set[int],
) -> tuple[str, bool]:
    """Classify a non-rational y_T != 0 S_4 zero and check the 2-torsion invariant."""
    distinct = len(set(quad))
    if distinct == 2:
        # Pair cancellation: (x_T, x_T, x_tw, x_tw) in some permutation.
        x_t = quad[3]
        if quad.count(x_t) == 2:
            return "trivial_pair_cancellation", True
        return "nonrational_2coords_other", False

    # Check whether every lift splits as two pairs summing to a nontrivial affine R_2 in E[2](F_p).
    splits_via_affine_2torsion = False
    for p1, p2, p3, p4 in lifts_by_quad:
        # Partition into the rational pair (including p4 = T) and the twist pair.
        signs = [0 if pt[1].is_zero() else (1 if pt[1].c1 == 0 else -1) for pt in (p1, p2, p3, p4)]
        if signs.count(1) == 2 and signs.count(-1) == 2:
            # Verify the rational pair sum has y == 0 (affine 2-torsion).
            rat_pts = [pt for pt, sgn in zip((p1, p2, p3, p4), signs) if sgn == 1]
            # Use F_p coordinates of the two rational points.
            x_a, y_a = rat_pts[0][0], rat_pts[0][1].c0
            x_b, y_b = rat_pts[1][0], rat_pts[1][1].c0
            if x_a != x_b or (y_a + y_b) != 0:
                splits_via_affine_2torsion = True
                break

    if distinct == 3:
        return "nonrational_3coords", splits_via_affine_2torsion
    return "nonrational_4distinct", splits_via_affine_2torsion


def s4_purity_audit_curve(curve: Curve, verify_full_grid: bool = True) -> dict:
    """Audit all S_4 zeros on curve against E(F_{p^2}) and s4_sylvester_resultant."""
    p = curve.p
    d, lifts = fp_x_lifts(curve)
    lifts_fp2 = [(Fp2(p, d, x, 0), y) for x, y in lifts]

    pair_sums: dict = {}
    for p1 in lifts_fp2:
        for p2 in lifts_fp2:
            total = fp2_add(curve, d, p1, p2)
            pair_sums.setdefault(total, []).append((p1, p2))

    # Map each zero-sum coordinate quadruple to its E(F_{p^2}) lift tuples and properties.
    lifts_map: dict[
        tuple[int, int, int, int],
        list[tuple[tuple[int, Fp2], tuple[int, Fp2], tuple[int, Fp2], tuple[int, Fp2]]],
    ] = {}
    rational_quads: set[tuple[int, int, int, int]] = set()
    finite_x_quads: set[tuple[int, int, int, int]] = set()

    for s, pairs1 in pair_sums.items():
        neg_s = None if s is None else (s[0], -s[1])
        for p3, p4 in pair_sums.get(neg_s, ()):
            for p1, p2 in pairs1:
                quad = (p1[0].c0, p2[0].c0, p3[0].c0, p4[0].c0)
                key = (
                    (p1[0].c0, p1[1]),
                    (p2[0].c0, p2[1]),
                    (p3[0].c0, p3[1]),
                    (p4[0].c0, p4[1]),
                )
                lifts_map.setdefault(quad, []).append(key)
                if all(pt[1].c1 == 0 for pt in (p1, p2, p3, p4)):
                    rational_quads.add(quad)
                if s is not None:
                    finite_x_quads.add(quad)

    oracle_quads = set(lifts_map)
    infinite_only_quads = oracle_quads - finite_x_quads

    # Check exact agreement with formal s4 and degree-drop-aware s4_sylvester_resultant.
    if verify_full_grid:
        s4_zeros = {
            quad
            for quad in itertools.product(range(p), repeat=4)
            if s4(p, curve.a, curve.b, *quad) == 0
        }
        if s4_zeros != oracle_quads:
            raise AssertionError(f"formal s4 vs E(F_{{p^2}}) mismatch on {curve}")
        sylvester_zeros = {
            quad
            for quad in itertools.product(range(p), repeat=4)
            if s4_sylvester_resultant(p, curve.a, curve.b, *quad) == 0
        }
        if sylvester_zeros != finite_x_quads:
            raise AssertionError(f"s4_sylvester_resultant vs finite-X oracle mismatch on {curve}")
    else:
        for quad in oracle_quads:
            if s4(p, curve.a, curve.b, *quad) != 0:
                raise AssertionError(f"oracle quad {quad} failed s4 == 0 on {curve}")
            is_finite = quad in finite_x_quads
            res_zero = s4_sylvester_resultant(p, curve.a, curve.b, *quad) == 0
            if res_zero != is_finite:
                raise AssertionError(
                    f"s4_sylvester_resultant mismatch at {quad} on {curve}: {res_zero} vs {is_finite}"
                )

    for quad in infinite_only_quads:
        if not (quad[0] == quad[1] and quad[2] == quad[3]):
            raise AssertionError(f"infinite-only quad {quad} is not x1=x2, x3=x4 on {curve}")

    pts = curve.affine_points()
    two_torsion_affine_xs = {x for x, y in pts if y == 0}
    t = 1 + len(two_torsion_affine_xs)
    n = 1 + len(pts)
    y_nz_xs = {x for x, y in pts if y != 0}

    counts_s4 = {
        "pure_rational": 0,
        "trivial_pair_cancellation": 0,
        "nonrational_2coords_other": 0,
        "nonrational_3coords": 0,
        "nonrational_4distinct": 0,
    }
    counts_sylvester = dict(counts_s4)
    affine_2torsion_witnessed = 0
    affine_2torsion_unwitnessed = 0

    for quad in oracle_quads:
        if quad[3] not in y_nz_xs:
            continue
        in_sylvester = quad in finite_x_quads
        if quad in rational_quads:
            counts_s4["pure_rational"] += 1
            if in_sylvester:
                counts_sylvester["pure_rational"] += 1
            continue

        cat, witnessed = _classify_nonrational_quad(quad, lifts_map[quad], two_torsion_affine_xs)
        counts_s4[cat] += 1
        if in_sylvester:
            counts_sylvester[cat] += 1
        if cat in ("nonrational_3coords", "nonrational_4distinct"):
            if witnessed:
                affine_2torsion_witnessed += 1
            else:
                affine_2torsion_unwitnessed += 1

    if t == 1 and (
        counts_s4["nonrational_3coords"] != 0
        or counts_s4["nonrational_4distinct"] != 0
        or counts_s4["nonrational_2coords_other"] != 0
    ):
        raise AssertionError(f"t == 1 curve {curve} had non-pair-cancellation nonrational y_T != 0 zero")
    if affine_2torsion_unwitnessed != 0:
        raise AssertionError(
            f"nonrational 3/4-coord y_T != 0 zero lacked affine 2-torsion split on {curve}"
        )

    return dict(
        p=p,
        a=curve.a,
        b=curve.b,
        order=n,
        two_torsion_order=t,
        full_grid_verified=verify_full_grid,
        s4_zeros=len(oracle_quads),
        sylvester_zeros=len(finite_x_quads),
        infinite_only_degdrop_zeros=len(infinite_only_quads),
        y_nz_s4_total=sum(counts_s4.values()),
        y_nz_sylvester_total=sum(counts_sylvester.values()),
        s4_pure_rational=counts_s4["pure_rational"],
        s4_pair_cancel=counts_s4["trivial_pair_cancellation"],
        s4_nonrat_2other=counts_s4["nonrational_2coords_other"],
        s4_nonrat_3coords=counts_s4["nonrational_3coords"],
        s4_nonrat_4distinct=counts_s4["nonrational_4distinct"],
        sylv_pure_rational=counts_sylvester["pure_rational"],
        sylv_pair_cancel=counts_sylvester["trivial_pair_cancellation"],
        sylv_nonrat_2other=counts_sylvester["nonrational_2coords_other"],
        sylv_nonrat_3coords=counts_sylvester["nonrational_3coords"],
        sylv_nonrat_4distinct=counts_sylvester["nonrational_4distinct"],
        affine_2torsion_witnessed=affine_2torsion_witnessed,
        affine_2torsion_unwitnessed=affine_2torsion_unwitnessed,
    )


def s4_purity_audit_primes(
    primes: tuple[int, ...] = (5, 7, 11, 13),
    full_grid_max_p: int = 11,
) -> tuple[list[dict], list[dict]]:
    """Audit all nonsingular short Weierstrass curves over primes, returning curve and summary rows."""
    curve_rows: list[dict] = []
    grouped: dict[tuple[int, int], dict] = {}

    for p in primes:
        for a, b in itertools.product(range(p), repeat=2):
            if (4 * a**3 + 27 * b**2) % p == 0:
                continue
            row = s4_purity_audit_curve(Curve(p, a, b), verify_full_grid=(p <= full_grid_max_p))
            curve_rows.append(row)
            key = (p, row["two_torsion_order"])
            agg = grouped.setdefault(
                key,
                dict(
                    p=p,
                    two_torsion_order=row["two_torsion_order"],
                    curves=0,
                    full_grid_verified_curves=0,
                    s4_zeros=0,
                    sylvester_zeros=0,
                    infinite_only_degdrop_zeros=0,
                    y_nz_s4_total=0,
                    y_nz_sylvester_total=0,
                    s4_pure_rational=0,
                    s4_pair_cancel=0,
                    s4_nonrat_3coords=0,
                    s4_nonrat_4distinct=0,
                    sylv_pure_rational=0,
                    sylv_pair_cancel=0,
                    sylv_nonrat_3coords=0,
                    sylv_nonrat_4distinct=0,
                    affine_2torsion_witnessed=0,
                ),
            )
            agg["curves"] += 1
            agg["full_grid_verified_curves"] += int(row["full_grid_verified"])
            for field in (
                "s4_zeros",
                "sylvester_zeros",
                "infinite_only_degdrop_zeros",
                "y_nz_s4_total",
                "y_nz_sylvester_total",
                "s4_pure_rational",
                "s4_pair_cancel",
                "s4_nonrat_3coords",
                "s4_nonrat_4distinct",
                "sylv_pure_rational",
                "sylv_pair_cancel",
                "sylv_nonrat_3coords",
                "sylv_nonrat_4distinct",
                "affine_2torsion_witnessed",
            ):
                agg[field] += row[field]

    summary_rows = [grouped[k] for k in sorted(grouped)]
    return curve_rows, summary_rows
