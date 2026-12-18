"""Fast prime-order curve verification and sparse S3 factor-base relation collectors."""
from itertools import combinations_with_replacement
from math import isqrt
import random

from src.algebra.semaev import s3
from src.curve.tiny import Curve
from src.relations.rank_validation import verified_curve_data
from src.relations.two_point import negate
from src.solvers.incremental_rank import is_prime
from src.solvers.modular_rank import scalar_mul
from src.solvers.sparse_linalg import SparseSystem


def verify_prime_order_curve(
    curve: Curve,
    order: int,
    generator: tuple[int, int],
) -> None:
    """Verify prime group order, generator order, and absence of 2-torsion."""
    if order <= 2 or not is_prime(order):
        raise ValueError(f"expected an odd prime group order, got {order}")
    if generator is None:
        raise ValueError("generator cannot be identity")
    gx, gy = generator
    if (gy * gy) % curve.p != curve.rhs(gx) or gy == 0:
        raise ValueError(f"invalid or 2-torsion generator {generator} on {curve}")
    if curve.p < 37:
        verified_curve_data(curve, order, generator)
        return
    bound = 2 * isqrt(curve.p)
    if abs(curve.p + 1 - order) > bound or 2 * order <= curve.p + 1 + bound:
        raise ValueError(
            f"order {order} does not uniquely determine #E(F_{curve.p}) via Hasse bound"
        )
    if scalar_mul(curve, order, generator) is not None:
        raise ValueError(f"generator {generator} does not have order {order}")


def sample_factor_base(
    curve: Curve,
    order: int,
    generator: tuple[int, int],
    size: int,
    seed: int,
) -> dict[int, tuple[int, int]]:
    """Sample distinct canonical factor-base x-representatives excluding generator."""
    max_x = (order - 1) // 2 - 1
    if not 1 <= size <= max_x:
        raise ValueError(f"invalid factor-base size {size} for order {order}")
    p = curve.p
    gx = generator[0]
    rng = random.Random(seed)
    base_reps: dict[int, tuple[int, int]] = {}
    used_scalars: set[int] = set()
    while len(base_reps) < size:
        k = rng.randrange(2, order - 1)
        if k in used_scalars or (order - k) in used_scalars:
            continue
        used_scalars.add(k)
        pt = scalar_mul(curve, k, generator)
        if pt is None:
            continue
        x, y = pt
        if x == gx or x in base_reps:
            continue
        canon_y = min(y, p - y)
        base_reps[x] = (x, canon_y)
    return {x: base_reps[x] for x in sorted(base_reps)}


def _canonical_row_key(row_dict: dict[int, int], modulus: int) -> tuple[tuple[int, int], ...]:
    items = sorted(row_dict.items())
    neg_items = [(col, (-val) % modulus) for col, val in items]
    return tuple(min(items, neg_items))


def _build_canonical_pair_table(
    curve: Curve,
    base_reps: dict[int, tuple[int, int]],
) -> dict[int, tuple[tuple[int, int], dict[int, int]]]:
    """Map x(P_i +/- P_j) to one canonical point and signed base coefficient map."""
    p = curve.p
    base_idx = {x: idx for idx, x in enumerate(base_reps)}
    table: dict[int, tuple[tuple[int, int], dict[int, int]]] = {}
    for first, second in combinations_with_replacement(base_reps.values(), 2):
        choices = (second,) if first == second else (second, negate(p, second))
        for signed_second in choices:
            pt = curve.add(first, signed_second)
            if pt is None:
                continue
            rx, ry = pt
            if rx in table:
                continue
            canon_y = min(ry, p - ry)
            canon_pt = (rx, canon_y)
            sign_flip = 1 if ry == canon_y else -1
            coeffs: dict[int, int] = {}
            for px, py in (first, signed_second):
                delta = 1 if (px, py) == base_reps[px] else -1
                col = base_idx[px]
                coeffs[col] = coeffs.get(col, 0) + sign_flip * delta
            clean = {c: v for c, v in coeffs.items() if v != 0}
            if clean:
                table[rx] = (canon_pt, clean)
    return table


def collect_s3_three_point_relations(
    curve: Curve,
    order: int,
    generator: tuple[int, int],
    base_reps: dict[int, tuple[int, int]],
    target_rows: int,
    seed: int,
    verify_s3: bool = True,
) -> tuple[SparseSystem, dict]:
    """Collect weight <= 3 S3-verified factor-base relations via pair-table MITM."""
    p = curve.p
    m = len(base_reps)
    if target_rows < m:
        raise ValueError(f"target_rows ({target_rows}) must be >= base size ({m})")
    base_items = [(idx, pt) for idx, pt in enumerate(base_reps.values())]
    x_list = list(base_reps)
    pair_table = _build_canonical_pair_table(curve, base_reps)

    rng = random.Random(seed)
    unique_rows: list[tuple[dict[int, int], int]] = []
    seen_canon: set[tuple[tuple[int, int], ...]] = set()
    covered_cols: set[int] = set()
    probes = 0
    s3_verified = 0
    max_probes = max(512, 40 * order)

    alpha = rng.randrange(1, order)
    delta = rng.randrange(1, order)
    target = scalar_mul(curve, alpha, generator)
    step_pt = scalar_mul(curve, delta, generator)

    while (len(unique_rows) < target_rows or len(covered_cols) < m) and probes < max_probes:
        probes += 1
        if target is not None:
            start_k = rng.randrange(m)
            found_for_target = False
            for offset in range(m):
                col_k, pk = base_items[(start_k + offset) % m]
                for sign_k, signed_pk in ((1, pk), (-1, negate(p, pk))):
                    rem = curve.add(target, negate(p, signed_pk))
                    if rem is None:
                        continue
                    entry = pair_table.get(rem[0])
                    if entry is None:
                        continue
                    canon_pt, pair_coeffs = entry
                    flip = 1 if rem == canon_pt else -1
                    if verify_s3:
                        # Check S_3(x_i, x_j, x_rem) == 0 for the matched base pair.
                        cols = list(pair_coeffs)
                        x1 = x_list[cols[0]]
                        x2 = x_list[cols[1]] if len(cols) == 2 else x1
                        if s3(p, curve.a, curve.b, x1, x2, rem[0]) != 0:
                            raise ValueError("S_3 verification failed on 3-point relation")
                        s3_verified += 1

                    row = {c: (flip * v) % order for c, v in pair_coeffs.items()}
                    row[col_k] = (row.get(col_k, 0) + sign_k) % order
                    clean = {c: v for c, v in row.items() if v != 0}
                    if not clean:
                        continue
                    key = _canonical_row_key(clean, order)
                    if key in seen_canon:
                        continue
                    seen_canon.add(key)
                    unique_rows.append((clean, alpha))
                    covered_cols.update(clean)
                    found_for_target = True
                    break
                if found_for_target:
                    break
        target = curve.add(target, step_pt)
        alpha = (alpha + delta) % order

    if len(unique_rows) < target_rows or len(covered_cols) < m:
        raise RuntimeError(
            f"collected only {len(unique_rows)}/{target_rows} 3-point relations "
            f"(covered {len(covered_cols)}/{m} columns)"
        )

    system = SparseSystem.from_rows(m, order, unique_rows)
    return system, {
        "relation_type": "three_point_s3",
        "probes": probes,
        "pair_table_entries": len(pair_table),
        "s3_verified": s3_verified,
        "nrows": system.nrows,
        "ncols": system.ncols,
        "nnz": system.nnz,
    }


def collect_two_point_relations(
    curve: Curve,
    order: int,
    generator: tuple[int, int],
    base_reps: dict[int, tuple[int, int]],
    target_rows: int,
    seed: int,
) -> tuple[SparseSystem, dict]:
    """Collect weight <= 2 factor-base relations via canonical pair-table lookup."""
    m = len(base_reps)
    if target_rows < m:
        raise ValueError(f"target_rows ({target_rows}) must be >= base size ({m})")
    pair_table = _build_canonical_pair_table(curve, base_reps)
    rng = random.Random(seed)
    unique_rows: list[tuple[dict[int, int], int]] = []
    seen_canon: set[tuple[tuple[int, int], ...]] = set()
    covered_cols: set[int] = set()
    probes = 0
    max_probes = max(512, 20 * order)

    alpha = rng.randrange(1, order)
    delta = rng.randrange(1, order)
    target = scalar_mul(curve, alpha, generator)
    step_pt = scalar_mul(curve, delta, generator)

    while (len(unique_rows) < target_rows or len(covered_cols) < m) and probes < max_probes:
        probes += 1
        if target is not None:
            entry = pair_table.get(target[0])
            if entry is not None:
                canon_pt, pair_coeffs = entry
                flip = 1 if target == canon_pt else -1
                clean = {c: (flip * v) % order for c, v in pair_coeffs.items() if (flip * v) % order}
                if clean:
                    key = _canonical_row_key(clean, order)
                    if key not in seen_canon:
                        seen_canon.add(key)
                        unique_rows.append((clean, alpha))
                        covered_cols.update(clean)
        target = curve.add(target, step_pt)
        alpha = (alpha + delta) % order

    if len(unique_rows) < target_rows or len(covered_cols) < m:
        raise RuntimeError(
            f"collected only {len(unique_rows)}/{target_rows} 2-point relations "
            f"(covered {len(covered_cols)}/{m} columns)"
        )

    system = SparseSystem.from_rows(m, order, unique_rows)
    return system, {
        "relation_type": "two_point_pair_table",
        "probes": probes,
        "pair_table_entries": len(pair_table),
        "nrows": system.nrows,
        "ncols": system.ncols,
        "nnz": system.nnz,
    }
