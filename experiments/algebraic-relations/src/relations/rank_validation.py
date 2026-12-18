"""Modular rank-growth validation for two-point factor-base relations."""
from dataclasses import dataclass
import random

from src.curve.tiny import Curve, Point
from src.relations.two_point import addition_relations, negate
from src.solvers.incremental_rank import IncrementalModularMatrix, is_prime
from src.solvers.modular_rank import scalar_mul


def fast_affine_points(curve: Curve) -> list[tuple[int, int]]:
    """Return sorted affine points on curve in O(p) time."""
    p = curve.p
    squares: dict[int, list[int]] = {}
    for y in range(p):
        squares.setdefault((y * y) % p, []).append(y)
    points: list[tuple[int, int]] = []
    for x in range(p):
        for y in squares.get(curve.rhs(x), ()):
            points.append((x, y))
    return points


@dataclass(frozen=True)
class CurveData:
    """Verified prime-order curve with canonical x-representatives and discrete logs."""

    curve: Curve
    order: int
    generator: tuple[int, int]
    points: list[tuple[int, int]]
    reps: dict[int, tuple[int, int]]
    dlogs: dict[tuple[int, int], int]
    orbit_points: list[tuple[int, int]]


def verified_curve_data(curve: Curve, order: int, generator: tuple[int, int]) -> CurveData:
    """Verify prime group order, absence of 2-torsion, and full generator orbit."""
    if order <= 2 or not is_prime(order):
        raise ValueError(f"expected an odd prime group order, got {order}")
    points = fast_affine_points(curve)
    point_set = set(points)
    if len(points) + 1 != order or generator not in point_set:
        raise ValueError(f"invalid order or generator for {curve}")
    if any(y == 0 for _, y in points):
        raise ValueError("expected a group without affine 2-torsion")

    dlogs: dict[tuple[int, int], int] = {}
    orbit_points: list[tuple[int, int]] = []
    current: Point = generator
    for k in range(1, order):
        if current is None or current in dlogs:
            raise ValueError(f"generator orbit mismatch for {curve}")
        dlogs[current] = k
        orbit_points.append(current)
        current = curve.add(current, generator)
    if current is not None or set(orbit_points) != point_set:
        raise ValueError(f"generator orbit mismatch for {curve}")

    reps = {x: (x, y) for x, y in points if y < curve.p - y}
    return CurveData(
        curve=curve,
        order=order,
        generator=generator,
        points=points,
        reps=reps,
        dlogs=dlogs,
        orbit_points=orbit_points,
    )


def select_bases(curve_data: CurveData, size: int, seed: int) -> dict[str, tuple[int, ...]]:
    """Construct deterministic factor-base selections of a given x-coordinate size."""
    coord_xs = sorted(curve_data.reps)
    if not 1 <= size <= len(coord_xs):
        raise ValueError(f"invalid base size {size} for {len(coord_xs)} x-coordinates")
    gx = curve_data.generator[0]

    orbit_xs: list[int] = []
    seen_xs: set[int] = set()
    for pt in curve_data.orbit_points:
        if pt[0] not in seen_xs:
            seen_xs.add(pt[0])
            orbit_xs.append(pt[0])
            if len(orbit_xs) == size:
                break

    rng = random.Random(seed)
    pool_no_g = [x for x in coord_xs if x != gx]
    bases: dict[str, tuple[int, ...]] = {
        "x_prefix": tuple(coord_xs[:size]),
        "orbit_prefix": tuple(sorted(orbit_xs)),
        "random_with_g": tuple(sorted([gx] + rng.sample(pool_no_g, size - 1))),
    }
    if size <= len(pool_no_g):
        bases["random_no_g"] = tuple(sorted(rng.sample(pool_no_g, size)))
    return bases


def build_target_orders(curve_data: CurveData, seed: int) -> dict[str, list[tuple[int, int]]]:
    """Build deterministic target sampling sequences for rank-growth comparisons."""
    coord_all = list(curve_data.points)
    canon_coord = [curve_data.reps[x] for x in sorted(curve_data.reps)]
    orbit_all = list(curve_data.orbit_points)
    canon_orbit = orbit_all[: (curve_data.order - 1) // 2]

    rng = random.Random(seed)
    random_all = list(coord_all)
    rng.shuffle(random_all)
    random_canon = list(canon_coord)
    rng.shuffle(random_canon)
    random_iid = [coord_all[rng.randrange(len(coord_all))] for _ in range(len(coord_all))]

    return {
        "coordinate": coord_all,
        "canonical_coordinate": canon_coord,
        "orbit": orbit_all,
        "canonical_orbit": canon_orbit,
        "random_all": random_all,
        "random_canonical": random_canon,
        "random_iid": random_iid,
    }


def collect_target_coefficient_rows(
    curve_data: CurveData,
    base_xs: tuple[int, ...] | list[int],
) -> dict[tuple[int, int], list[dict[int, int]]]:
    """Collect normalized coefficient maps for every nonidentity target using direct addition."""
    base = {x: curve_data.reps[x] for x in base_xs}
    canonical_targets = [curve_data.reps[x] for x in sorted(curve_data.reps)]
    canon_rows, _ = addition_relations(curve_data.curve, base, canonical_targets)

    p = curve_data.curve.p
    full_pairs = dict(canon_rows)
    for target, pairs in canon_rows.items():
        full_pairs[negate(p, target)] = {
            tuple(sorted(negate(p, pt) for pt in pair)) for pair in pairs
        }

    coeff_rows: dict[tuple[int, int], list[dict[int, int]]] = {}
    for target in curve_data.points:
        row_list: list[dict[int, int]] = []
        for pair in sorted(full_pairs[target]):
            coeffs: dict[int, int] = {}
            for x, y in pair:
                delta = 1 if (x, y) == base[x] else -1
                coeffs[x] = coeffs.get(x, 0) + delta
            row_list.append({x: c for x, c in coeffs.items() if c})
        coeff_rows[target] = row_list
    return coeff_rows


def _dense_vector(coeffs: dict[int, int], idx: dict[int, int], ncols: int, mod: int) -> list[int]:
    vec = [0] * ncols
    for x, value in coeffs.items():
        vec[idx[x]] = value % mod
    return vec


def _rows_for_target(
    system: str,
    target: tuple[int, int],
    target_coeffs: list[dict[int, int]],
    idx: dict[int, int],
    g_col: int,
    g_sign: int,
    reps: dict[int, tuple[int, int]],
    alpha: int,
    ncols: int,
    mod: int,
) -> list[list[int]]:
    """Build homogeneous relation rows modulo mod over cols (with known generator at g_col)."""
    if not target_coeffs:
        return []
    vecs = [_dense_vector(coeffs, idx, ncols, mod) for coeffs in target_coeffs]
    if system == "known_log":
        rows = []
        shift = (g_sign * alpha) % mod
        for vec in vecs:
            row = list(vec)
            row[g_col] = (row[g_col] - shift) % mod
            rows.append(row)
        return rows
    if system == "collision_homogeneous":
        tx = target[0]
        if tx in idx:
            t_col = idx[tx]
            t_sign = 1 if target == reps[tx] else -1
            rows = []
            for vec in vecs:
                row = list(vec)
                row[t_col] = (row[t_col] - t_sign) % mod
                rows.append(row)
            return rows
        if len(vecs) >= 2:
            base_vec = vecs[0]
            return [[(vec[j] - base_vec[j]) % mod for j in range(ncols)] for vec in vecs[1:]]
        return []
    raise ValueError(f"unknown relation system: {system}")


def trace_rank_growth(
    curve_data: CurveData,
    base_xs: tuple[int, ...] | list[int],
    target_sequence: list[tuple[int, int]],
    target_coeff_rows: dict[tuple[int, int], list[dict[int, int]]],
    system: str,
) -> dict:
    """Trace incremental modular rank, duplicates, zero rows, and generator-adjusted gap."""
    n = curve_data.order
    gx = curve_data.generator[0]
    has_g = gx in base_xs
    cols = list(base_xs) if has_g else list(base_xs) + [gx]
    ncols = len(cols)
    idx = {x: i for i, x in enumerate(cols)}
    g_col = idx[gx]
    g_sign = 1 if curve_data.generator == curve_data.reps[gx] else -1

    true_d = [curve_data.dlogs[curve_data.reps[x]] for x in cols]
    mat_before_g = IncrementalModularMatrix(ncols, n)
    mat_after_g = IncrementalModularMatrix(ncols, n)
    gen_row = [0] * ncols
    gen_row[g_col] = 1
    mat_after_g.add_row(gen_row, rhs=g_sign % n)

    raw_rows = 0
    zero_rows = 0
    exact_dups = 0
    sign_dups = 0
    dependent_rows = 0
    covered_visited = 0
    steps_to_full_rank = 0 if mat_after_g.rank == ncols else None
    rows_to_full_rank = 0 if mat_after_g.rank == ncols else None
    rank_curve: list[int] = []

    for step, target in enumerate(target_sequence, 1):
        t_coeffs = target_coeff_rows[target]
        if t_coeffs:
            covered_visited += 1
        rows = _rows_for_target(
            system=system,
            target=target,
            target_coeffs=t_coeffs,
            idx=idx,
            g_col=g_col,
            g_sign=g_sign,
            reps=curve_data.reps,
            alpha=curve_data.dlogs[target],
            ncols=ncols,
            mod=n,
        )
        for row in rows:
            if sum(row[j] * true_d[j] for j in range(ncols)) % n != 0:
                raise ValueError(f"invalid relation row for {target=}, {base_xs=}")
            raw_rows += 1
            mat_before_g.add_row(row, rhs=0)
            outcome = mat_after_g.add_row(row, rhs=0)
            zero_rows += int(outcome.is_zero)
            exact_dups += int(outcome.is_exact_duplicate)
            sign_dups += int(outcome.is_sign_duplicate)
            dependent_rows += int(outcome.is_dependent)
            if steps_to_full_rank is None and mat_after_g.rank == ncols:
                steps_to_full_rank = step
                rows_to_full_rank = raw_rows
        rank_curve.append(mat_after_g.rank)

    gap = ncols - mat_after_g.rank
    verified_solve = False
    if gap == 0:
        recovered = mat_after_g.solve()
        if recovered != true_d:
            raise ValueError(f"solved discrete logs mismatch: {recovered} != {true_d}")
        for col_x, k in zip(cols, recovered):
            if scalar_mul(curve_data.curve, k, curve_data.generator) != curve_data.reps[col_x]:
                raise ValueError(f"scalar multiplication check failed for x={col_x}")
        verified_solve = True

    return dict(
        base=list(base_xs),
        base_size=len(base_xs),
        g_in_base=has_g,
        ncols=ncols,
        system=system,
        targets_visited=len(target_sequence),
        covered_targets_visited=covered_visited,
        raw_rows=raw_rows,
        zero_rows=zero_rows,
        exact_duplicate_rows=exact_dups,
        sign_duplicate_rows=sign_dups,
        dependent_rows=dependent_rows,
        dependent_non_duplicate_rows=dependent_rows - sign_dups,
        rank_before_generator=mat_before_g.rank,
        rank_after_generator=mat_after_g.rank,
        gap_from_full_rank=gap,
        steps_to_full_rank=steps_to_full_rank,
        rows_to_full_rank=rows_to_full_rank,
        verified_solve=verified_solve,
        rank_curve=rank_curve,
    )
