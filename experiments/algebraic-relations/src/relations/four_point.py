"""Four-point S4 oracle over E(F_{p^2}) and three-point decomposition collectors."""
import itertools
import time

from benchmarks.ar003_proof_audit import Fp2, fp_x_lifts
from src.algebra.semaev import s4
from src.curve.ops import InstrumentedCurve
from src.curve.tiny import Curve, Point
from src.relations.two_point import negate
from src.solvers.groebner import (
    cubic_roots_fp,
    fglm_grevlex_to_lex,
    groebner_basis,
    s4_sym_target_poly,
    s4_target_poly,
    solve_lex_variety,
    sym_factor_base_polys,
    univariate_vanishing_poly,
)
from src.solvers.index_calculus import _instrumented_lift_pair, _s3_roots_for_base_point
from src.solvers.macaulay import f4_grevlex_basis, macaulay_xl_grevlex_basis
from src.solvers.tensor_contraction import s4_sylvester_resultant


def fp2_add(curve: Curve, d: int, left, right):
    """Full affine group law on E(F_{p^2}) without restricting the sum's x-coordinate."""
    if left is None or right is None:
        return right if left is None else left
    p = curve.p
    x1, y1 = left
    x2, y2 = right
    if x1 == x2:
        if (y1 + y2).is_zero():
            return None
        three_x1_sq = Fp2(p, d, 3, 0) * x1 * x1 + Fp2(p, d, curve.a, 0)
        slope = three_x1_sq * (y1 + y1).inv()
    else:
        slope = (y2 - y1) * (x2 - x1).inv()
    x3 = slope * slope - x1 - x2
    y3 = slope * (x1 - x3) - y1
    return x3, y3


def s4_fp2_audit(curve: Curve) -> dict:
    """Compare every S4 zero over F_p^4 against E(F_{p^2}) 4-point zero sums."""
    p = curve.p
    d, lifts = fp_x_lifts(curve)
    lifts_fp2 = [(Fp2(p, d, x, 0), y) for x, y in lifts]

    pair_sums: dict = {}
    for p1 in lifts_fp2:
        for p2 in lifts_fp2:
            total = fp2_add(curve, d, p1, p2)
            pair_sums.setdefault(total, []).append((p1, p2))

    oracle_quads: set[tuple[int, int, int, int]] = set()
    rational_quads: set[tuple[int, int, int, int]] = set()
    twist_quads: set[tuple[int, int, int, int]] = set()
    mixed_quads: set[tuple[int, int, int, int]] = set()

    for s, pairs1 in pair_sums.items():
        neg_s = None if s is None else (s[0], -s[1])
        for p3, p4 in pair_sums.get(neg_s, ()):
            for p1, p2 in pairs1:
                quad = (p1[0].c0, p2[0].c0, p3[0].c0, p4[0].c0)
                oracle_quads.add(quad)
                if all(pt[1].c1 == 0 for pt in (p1, p2, p3, p4)):
                    rational_quads.add(quad)
                elif all(pt[1].c0 == 0 for pt in (p1, p2, p3, p4)):
                    twist_quads.add(quad)
                else:
                    mixed_quads.add(quad)

    s4_zeros = {
        quad
        for quad in itertools.product(range(p), repeat=4)
        if s4(p, curve.a, curve.b, *quad) == 0
    }
    if s4_zeros != oracle_quads:
        raise ValueError(f"S4 vs E(F_{{p^2}}) mismatch on {curve}")

    points = curve.affine_points()
    y_nz_xs = {x for x, y in points if y != 0}
    cond_zeros = {quad for quad in s4_zeros if quad[3] in y_nz_xs}
    cond_spurious = cond_zeros - rational_quads
    two_torsion = 1 + sum(y == 0 for _, y in points)

    return dict(
        p=p,
        a=curve.a,
        b=curve.b,
        order=1 + len(points),
        two_torsion_order=two_torsion,
        total_quads=p**4,
        s4_zeros=len(s4_zeros),
        rational_quads=len(rational_quads),
        twist_only_quads=len(twist_quads - rational_quads),
        mixed_only_quads=len(mixed_quads - rational_quads - twist_quads),
        target_y_nz_zeros=len(cond_zeros),
        target_y_nz_nonrational=len(cond_spurious),
    )


def _norm_triple_key(
    curve: Curve,
    points: tuple[tuple[int, int], tuple[int, int], tuple[int, int]],
    target: tuple[int, int],
) -> tuple[tuple[int, int], tuple[int, int], tuple[int, int]] | None:
    """Return canonical sorted triple summing to target, or None."""
    p = curve.p
    total = curve.add(curve.add(points[0], points[1]), points[2])
    if total == target:
        return tuple(sorted(points))
    if total == negate(p, target):
        return tuple(sorted(negate(p, pt) for pt in points))
    return None


def lift_s4_triple(
    curve: Curve,
    x_triple: tuple[int, int, int],
    base_reps: dict[int, tuple[int, int]],
    target: tuple[int, int],
) -> set[tuple[tuple[int, int], tuple[int, int], tuple[int, int]]]:
    """Check all sign choices over x_triple in B^3 for P1 + P2 + P3 == target."""
    p = curve.p
    reps = [base_reps[x] for x in x_triple]
    results: set[tuple[tuple[int, int], tuple[int, int], tuple[int, int]]] = set()
    for s1 in (1, -1):
        p1 = reps[0] if s1 == 1 else negate(p, reps[0])
        for s2 in (1, -1):
            p2 = reps[1] if s2 == 1 else negate(p, reps[1])
            p3 = reps[2]
            key = _norm_triple_key(curve, (p1, p2, p3), target)
            if key is not None:
                results.add(key)
    return results


def three_point_oracle_decompositions(
    curve: Curve,
    base_reps: dict[int, tuple[int, int]],
    target: tuple[int, int],
) -> set[tuple[tuple[int, int], tuple[int, int], tuple[int, int]]]:
    """Exhaustive signed 3-point curve decompositions over base_reps summing to target."""
    p = curve.p
    signed_points = [pt for rep in base_reps.values() for pt in (rep, negate(p, rep))]
    results: set[tuple[tuple[int, int], tuple[int, int], tuple[int, int]]] = set()
    for p1, p2, p3 in itertools.combinations_with_replacement(signed_points, 3):
        if curve.add(curve.add(p1, p2), p3) == target:
            results.add(tuple(sorted((p1, p2, p3))))
    return results


def collect_three_point_s4_enum(
    curve: Curve,
    base_reps: dict[int, tuple[int, int]],
    target: tuple[int, int],
) -> tuple[set, dict]:
    """Find 3-point decompositions by evaluating S4 on every unordered base triple."""
    p = curve.p
    tx = target[0]
    s4_evals = 0
    hits = 0
    results: set = set()
    for x1, x2, x3 in itertools.combinations_with_replacement(sorted(base_reps), 3):
        s4_evals += 1
        if s4(p, curve.a, curve.b, x1, x2, x3, tx) == 0:
            hits += 1
            results.update(lift_s4_triple(curve, (x1, x2, x3), base_reps, target))
    return results, dict(s4_evaluations=s4_evals, s4_zero_triples=hits)


def collect_three_point_mitm_s3(
    curve: Curve,
    base_reps: dict[int, tuple[int, int]],
    target: tuple[int, int],
) -> tuple[set, dict]:
    """Find 3-point decompositions via O(m^2) S3 quadratic-root meet-in-the-middle."""
    p = curve.p
    ic = InstrumentedCurve(curve)
    results: set = set()
    s3_solves = 0
    lifts = 0
    for x1, p1 in sorted(base_reps.items()):
        for sign, signed_p1 in ((1, p1), (-1, negate(p, p1))):
            shifted = ic.add(target, negate(p, signed_p1))
            if shifted is None:
                for p2 in base_reps.values():
                    results.add(tuple(sorted((signed_p1, p2, negate(p, p2)))))
                continue
            for x2, p2 in sorted(base_reps.items()):
                s3_solves += 1
                for x3 in _s3_roots_for_base_point(ic, p2, shifted):
                    if x3 in base_reps and x3 >= x2:
                        lifts += 1
                        pair = _instrumented_lift_pair(ic, shifted, x2, x3, base_reps)
                        results.add(tuple(sorted((signed_p1, pair[0], pair[1]))))
    return results, dict(
        s3_quadratic_solves=s3_solves,
        lift_calls=lifts,
        field_ops=ic.counts.total_field_ops,
        group_ops=ic.counts.total_group_ops,
    )


def collect_three_point_groebner(
    curve: Curve,
    base_reps: dict[int, tuple[int, int]],
    target: tuple[int, int],
    order_name: str = "lex",
    timeout_s: float = 2.0,
) -> tuple[set | None, dict]:
    """Find 3-point decompositions by solving <S4(x0,x1,x2,x_T), F_B(x0..2)> via Buchberger."""
    p = curve.p
    xs = sorted(base_reps)
    s4_poly = s4_target_poly(p, curve.a, curve.b, target[0])
    fb_polys = [univariate_vanishing_poly(i, xs, p, 3) for i in range(3)]
    gb = groebner_basis([s4_poly] + fb_polys, order_name, p, timeout_s=timeout_s)
    stats = dict(
        monomial_order=order_name,
        timed_out=gb.timed_out,
        solving_degree=gb.solving_degree,
        s_polynomials=gb.s_polynomials,
        discarded_pairs=gb.discarded_pairs,
        basis_size=gb.basis_size,
        peak_terms=gb.peak_terms,
        elapsed_ns=gb.elapsed_ns,
    )
    if gb.timed_out or order_name != "lex":
        return None, stats
    variety = solve_lex_variety(gb.basis, p, 3)
    results: set = set()
    for triple in variety:
        results.update(lift_s4_triple(curve, triple, base_reps, target))
    stats["ordered_zeros"] = len(variety)
    return results, stats


def collect_three_point_sym_groebner(
    curve: Curve,
    base_reps: dict[int, tuple[int, int]],
    target: tuple[int, int],
    order_name: str = "grevlex_fglm",
    timeout_s: float = 2.0,
) -> tuple[set | None, dict]:
    """Find 3-point decompositions via symmetrized S4(e1,e2,e3,x_T) + F_B(X) mod C(X) + O(m^2) diagonal check."""
    if order_name not in ("grevlex", "lex", "grevlex_fglm"):
        raise ValueError(f"unsupported symmetrized solver mode: {order_name}")
    p = curve.p
    xs = sorted(base_reps)
    s4_sym = s4_sym_target_poly(p, curve.a, curve.b, target[0])
    fb_sym = sym_factor_base_polys(xs, p)
    gb_order = "grevlex" if order_name == "grevlex_fglm" else order_name
    gb = groebner_basis([s4_sym] + fb_sym, gb_order, p, timeout_s=timeout_s)

    stats: dict = dict(
        solver_mode=order_name,
        monomial_order=gb_order,
        sym_poly_terms=len(s4_sym),
        sym_poly_degree=max((sum(e) for e in s4_sym), default=0),
        fb_poly_degree=max((sum(e) for g in fb_sym for e in g), default=0),
        timed_out=gb.timed_out,
        solving_degree=gb.solving_degree,
        s_polynomials=gb.s_polynomials,
        discarded_pairs=gb.discarded_pairs,
        basis_size=gb.basis_size,
        peak_terms=gb.peak_terms,
        elapsed_ns=gb.elapsed_ns,
    )
    if gb.timed_out or order_name == "grevlex":
        return None, stats

    if order_name == "grevlex_fglm":
        fglm_start = time.perf_counter_ns()
        lex_basis = fglm_grevlex_to_lex(gb.basis, p, 3)
        stats["fglm_elapsed_ns"] = time.perf_counter_ns() - fglm_start
        stats["lex_basis_size"] = len(lex_basis)
    else:
        lex_basis = gb.basis

    variety = solve_lex_variety(lex_basis, p, 3)
    results: set = set()
    for e1, e2, e3 in variety:
        roots = cubic_roots_fp(e1, e2, e3, p)
        if len(roots) != 3 or any(r not in base_reps for r in roots):
            raise ValueError(f"invalid distinct factor-base cubic roots {roots} for {(e1, e2, e3)}")
        results.update(lift_s4_triple(curve, (roots[0], roots[1], roots[2]), base_reps, target))

    # Cover repeated-coordinate triples (x1, x1, x3) in O(m^2) evaluations.
    diag_evals = 0
    diag_hits = 0
    tx = target[0]
    for x1 in xs:
        for x3 in xs:
            diag_evals += 1
            if s4(p, curve.a, curve.b, x1, x1, x3, tx) == 0:
                diag_hits += 1
                results.update(lift_s4_triple(curve, (x1, x1, x3), base_reps, target))

    stats["sym_zeros"] = len(variety)
    stats["diagonal_evals"] = diag_evals
    stats["diagonal_hits"] = diag_hits
    return results, stats


def collect_three_point_sym_macaulay(
    curve: Curve,
    base_reps: dict[int, tuple[int, int]],
    target: tuple[int, int],
    solver_mode: str = "f4_grevlex",
    timeout_s: float = 5.0,
) -> tuple[set | None, dict]:
    """Find 3-point decompositions via symmetrized S4 + Macaulay/F4 matrix reduction + FGLM."""
    if solver_mode not in ("macaulay_xl", "f4_grevlex"):
        raise ValueError(f"unsupported symmetrized Macaulay mode: {solver_mode}")
    p = curve.p
    xs = sorted(base_reps)
    s4_sym = s4_sym_target_poly(p, curve.a, curve.b, target[0])
    fb_sym = sym_factor_base_polys(xs, p)

    solver_fn = f4_grevlex_basis if solver_mode == "f4_grevlex" else macaulay_xl_grevlex_basis
    mac = solver_fn([s4_sym] + fb_sym, p, 3, timeout_s=timeout_s)

    stats: dict = dict(
        solver_mode=solver_mode,
        sym_poly_terms=len(s4_sym),
        sym_poly_degree=max((sum(e) for e in s4_sym), default=0),
        fb_poly_degree=max((sum(e) for g in fb_sym for e in g), default=0),
        timed_out=mac.timed_out,
        solving_degree=mac.solving_degree,
        steps=mac.steps,
        s_polynomials=mac.s_polynomials,
        discarded_pairs=mac.discarded_pairs,
        basis_size=mac.basis_size,
        peak_matrix_rows=mac.peak_matrix_rows,
        peak_matrix_cols=mac.peak_matrix_cols,
        peak_matrix_nnz=mac.peak_matrix_nnz,
        final_matrix_rows=mac.final_matrix_rows,
        final_matrix_cols=mac.final_matrix_cols,
        final_matrix_nnz=mac.final_matrix_nnz,
        gb_field_ops=mac.op_counts.total_field_ops,
        gb_field_inv=mac.op_counts.field_inv,
        elapsed_ns=mac.elapsed_ns,
    )
    if mac.timed_out:
        return None, stats

    fglm_counts = InstrumentedCurve(curve).counts
    fglm_start = time.perf_counter_ns()
    lex_basis = fglm_grevlex_to_lex(mac.basis, p, 3, counts=fglm_counts)
    fglm_ns = time.perf_counter_ns() - fglm_start

    variety = solve_lex_variety(lex_basis, p, 3)
    results: set = set()
    for e1, e2, e3 in variety:
        roots = cubic_roots_fp(e1, e2, e3, p)
        if len(roots) != 3 or any(r not in base_reps for r in roots):
            raise ValueError(f"invalid distinct factor-base cubic roots {roots} for {(e1, e2, e3)}")
        results.update(lift_s4_triple(curve, (roots[0], roots[1], roots[2]), base_reps, target))

    diag_ic = InstrumentedCurve(curve)
    diag_evals = 0
    diag_hits = 0
    tx = target[0]
    for x1 in xs:
        for x3 in xs:
            diag_evals += 1
            if x3 == tx or s4_sylvester_resultant(p, curve.a, curve.b, x1, x1, x3, tx, counts=diag_ic.counts) == 0:
                diag_hits += 1
                results.update(lift_s4_triple(curve, (x1, x1, x3), base_reps, target))

    stats.update(
        fglm_elapsed_ns=fglm_ns,
        fglm_field_ops=fglm_counts.total_field_ops,
        fglm_field_inv=fglm_counts.field_inv,
        lex_basis_size=len(lex_basis),
        sym_zeros=len(variety),
        diagonal_evals=diag_evals,
        diagonal_hits=diag_hits,
        diagonal_field_ops=diag_ic.counts.total_field_ops,
        total_field_ops=(
            mac.op_counts.total_field_ops
            + fglm_counts.total_field_ops
            + diag_ic.counts.total_field_ops
        ),
    )
    return results, stats
