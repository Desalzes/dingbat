"""End-to-end two-point index-calculus ECDLP solver over prime-order curves."""
from itertools import combinations_with_replacement
from math import isqrt
import random

from src.curve.ops import InstrumentedCurve, OpCounters
from src.curve.tiny import Curve, Point
from src.relations.two_point import negate
from src.solvers.incremental_rank import IncrementalModularMatrix
from src.solvers.modular_rank import scalar_mul
from src.solvers.sparse_linalg import (
    SparseSystem,
    sge_dense_solve,
    sge_wiedemann_solve,
)


def _pair_to_coeffs(pair, base_reps: dict[int, tuple[int, int]]) -> dict[int, int]:
    coeffs: dict[int, int] = {}
    for x, y in pair:
        delta = 1 if (x, y) == base_reps[x] else -1
        coeffs[x] = coeffs.get(x, 0) + delta
    return {x: c for x, c in coeffs.items() if c}


def _s3_roots_for_base_point(
    ic: InstrumentedCurve,
    p1: tuple[int, int],
    target: tuple[int, int],
) -> tuple[int, ...]:
    """Solve S3(x1, X, x_target) = 0 in F_p using known affine y-coordinates."""
    p = ic.curve.p
    a, b = ic.curve.a, ic.curve.b
    x1, y1 = p1
    x3, y3 = target
    counts = ic.counts
    if x1 == x3:
        # Degenerate linear slice when x1 == x3: B*X + C = 0 gives x(2*target).
        counts.field_sq += 2
        counts.field_const_mul += 4
        counts.field_add += 4
        counts.field_mul += 1
        counts.field_inv += 1
        u = (x1 + x3) % p
        v = (x1 * x1) % p
        b_coef = (-2 * u * (v + a) - 4 * b) % p
        c_coef = ((v - a) ** 2 - 4 * b * u) % p
        return ((-c_coef * pow(b_coef, -1, p)) % p,)

    # Quadratic A*X^2 + B*X + C = 0 has A = (x1 - x3)^2 and sqrt(disc) = 4*y1*y3.
    counts.field_add += 7
    counts.field_sq += 1
    counts.field_mul += 5
    counts.field_const_mul += 4
    counts.field_inv += 1
    dx = (x1 - x3) % p
    a_coef = (dx * dx) % p
    u = (x1 + x3) % p
    v = (x1 * x3) % p
    b_coef = (-2 * u * (v + a) - 4 * b) % p
    root_delta = (4 * y1 * y3) % p
    inv_2a = pow((2 * a_coef) % p, -1, p)
    r1 = ((-b_coef + root_delta) * inv_2a) % p
    r2 = ((-b_coef - root_delta) * inv_2a) % p
    return (r1,) if r1 == r2 else (r1, r2)


def _instrumented_lift_pair(
    ic: InstrumentedCurve,
    target: tuple[int, int],
    x1: int,
    x2: int,
    base_reps: dict[int, tuple[int, int]],
) -> tuple[tuple[int, int], tuple[int, int]]:
    """Recover signed points (P, Q) with P + Q == target via cubic line intersection."""
    p = ic.curve.p
    counts = ic.counts
    x3, y3 = negate(p, target)
    x_sum = (x1 + x2 + x3) % p
    counts.field_add += 2
    anchor = x1 if x1 != x3 else x2
    if anchor == x3:
        counts.field_sq += 2
        counts.field_const_mul += 2
        counts.field_add += 1
        counts.field_mul += 1
        counts.field_inv += 1
        slope = (3 * x3 * x3 + ic.curve.a) * pow(2 * y3, -1, p) % p
        if slope * slope % p == x_sum:
            point = (x3, y3)
            return point, point
    else:
        counts.field_add += 1
        counts.field_inv += 1
        inverse_dx = pow(anchor - x3, -1, p)
        anchor_y = base_reps[anchor][1]
        for y in (anchor_y, -anchor_y % p):
            counts.field_add += 1
            counts.field_mul += 1
            counts.field_sq += 1
            slope = (y - y3) * inverse_dx % p
            if slope * slope % p == x_sum:
                other_x = x2 if anchor == x1 else x1
                counts.field_add += 2
                counts.field_mul += 1
                at_anchor = (anchor, y)
                other = (other_x, (y3 + slope * (other_x - x3)) % p)
                return (at_anchor, other) if anchor == x1 else (other, at_anchor)
    raise ValueError(f"unliftable S3 root for {target=}, {x1=}, {x2=}")


def _semaev_decompositions(
    ic: InstrumentedCurve,
    target: tuple[int, int],
    base_reps: dict[int, tuple[int, int]],
    first_only: bool,
) -> list[dict[int, int]]:
    """Find two-point base decompositions of target using S3 quadratic roots + line lifting."""
    results: list[dict[int, int]] = []
    seen_pairs: set[tuple[tuple[int, int], tuple[int, int]]] = set()
    for x1, p1 in base_reps.items():
        for x2 in _s3_roots_for_base_point(ic, p1, target):
            if x2 not in base_reps:
                continue
            if not first_only and x2 < x1:
                continue
            pair = tuple(sorted(_instrumented_lift_pair(ic, target, x1, x2, base_reps)))
            if pair in seen_pairs:
                continue
            seen_pairs.add(pair)
            results.append(_pair_to_coeffs(pair, base_reps))
            if first_only:
                return results
    return results


def _build_pair_table(
    ic: InstrumentedCurve,
    base_reps: dict[int, tuple[int, int]],
) -> dict[int, tuple[tuple[int, int], list[dict[int, int]]]]:
    """Precompute canonical x-indexed two-point sums over base_reps."""
    p = ic.curve.p
    table: dict[int, tuple[tuple[int, int], list[dict[int, int]]]] = {}
    seen_pairs: set[tuple[tuple[int, int], tuple[int, int]]] = set()
    for first, second in combinations_with_replacement(base_reps.values(), 2):
        choices = (second,) if first == second else (second, negate(p, second))
        for signed_second in choices:
            result = ic.add(first, signed_second)
            if result is None:
                continue
            rx, ry = result
            canon_y = min(ry, p - ry)
            canon_pt = (rx, canon_y)
            pair = (first, signed_second) if ry == canon_y else (
                negate(p, first),
                negate(p, signed_second),
            )
            norm_pair = tuple(sorted(pair))
            if norm_pair in seen_pairs:
                continue
            seen_pairs.add(norm_pair)
            entry = table.setdefault(rx, (canon_pt, []))
            entry[1].append(_pair_to_coeffs(norm_pair, base_reps))
    return table


def _lookup_pair_table(
    table: dict[int, tuple[tuple[int, int], list[dict[int, int]]]],
    target: tuple[int, int],
) -> list[dict[int, int]]:
    entry = table.get(target[0])
    if entry is None:
        return []
    canon_pt, coeff_list = entry
    if target == canon_pt:
        return coeff_list
    return [{x: -c for x, c in coeffs.items()} for coeffs in coeff_list]


class IndexCalculusSolver:
    """Two-point factor-base index-calculus solver supporting two collection modes."""

    def __init__(
        self,
        curve: Curve,
        order: int,
        generator: tuple[int, int],
        base_reps: dict[int, tuple[int, int]],
        mode: str,
        linalg_mode: str = "dense_rref",
    ):
        if order <= 2 or any(order % d == 0 for d in range(2, isqrt(order) + 1)):
            raise ValueError(f"expected an odd prime order, got {order}")
        if mode not in ("semaev_quadratic", "pair_table"):
            raise ValueError(f"unsupported index-calculus mode: {mode}")
        if linalg_mode not in ("dense_rref", "sge_dense", "sge_wiedemann"):
            raise ValueError(f"unsupported linalg_mode: {linalg_mode}")
        if not base_reps:
            raise ValueError("expected nonempty factor base")
        self.curve = curve
        self.order = order
        self.generator = generator
        self.base_reps = dict(base_reps)
        self.base_xs = list(self.base_reps)
        self.base_idx = {x: i for i, x in enumerate(self.base_xs)}
        self.mode = mode
        self.linalg_mode = linalg_mode
        self.base_dlogs: dict[int, int] | None = None
        self.pair_table: dict[int, tuple[tuple[int, int], list[dict[int, int]]]] | None = None

    def precompute(self, seed: int, max_attempts: int = 8) -> dict:
        """Build optional pair table and recover factor-base discrete logs modulo order."""
        ic = InstrumentedCurve(self.curve)
        m = len(self.base_xs)
        rng = random.Random(seed)

        setup_start = ic.counts.copy()
        if self.mode == "pair_table":
            self.pair_table = _build_pair_table(ic, self.base_reps)
        table_counts = ic.counts.delta_since(setup_start)

        relation_start = ic.counts.copy()
        probes = 0
        hits = 0
        rows_collected = 0
        zero_rows = 0
        duplicate_rows = 0
        retries = 0
        probe_cap = max(128, 25 * self.order // max(1, m))
        linalg_stats: dict | None = None
        recovered: list[int] | None = None

        if self.linalg_mode == "dense_rref":
            matrix = IncrementalModularMatrix(m, self.order)
            for _ in range(max_attempts):
                alpha = rng.randrange(1, self.order)
                delta = rng.randrange(1, self.order)
                target = ic.scalar_mul(alpha, self.generator)
                step_pt = ic.scalar_mul(delta, self.generator)
                attempt_probes = 0

                while matrix.rank < m and attempt_probes < probe_cap:
                    probes += 1
                    attempt_probes += 1
                    if target is not None:
                        if self.mode == "pair_table":
                            decomps = _lookup_pair_table(self.pair_table, target)
                        else:
                            decomps = _semaev_decompositions(
                                ic, target, self.base_reps, first_only=False
                            )
                        if decomps:
                            hits += 1
                        for coeffs in decomps:
                            row = [0] * m
                            for x, c in coeffs.items():
                                row[self.base_idx[x]] = c % self.order
                            outcome = matrix.add_row(row, rhs=alpha)
                            rows_collected += 1
                            zero_rows += int(outcome.is_zero)
                            duplicate_rows += int(outcome.is_sign_duplicate)
                            if matrix.rank == m:
                                break
                    if matrix.rank == m:
                        break
                    target = ic.add(target, step_pt)
                    alpha = (alpha + delta) % self.order

                if matrix.rank == m:
                    break
                retries += 1

            if matrix.rank != m:
                raise RuntimeError(f"precomputation failed to reach rank {m} (got {matrix.rank})")

            recovered = matrix.solve()
            ic.counts.linalg_ops += matrix.ops
        else:
            oversample = max(4, m // 4)
            target_unique = m + oversample
            unique_rows: list[tuple[dict[int, int], int]] = []
            seen_canon: set[tuple[tuple[int, int], ...]] = set()
            covered_cols: set[int] = set()

            for _ in range(max_attempts):
                alpha = rng.randrange(1, self.order)
                delta = rng.randrange(1, self.order)
                target = ic.scalar_mul(alpha, self.generator)
                step_pt = ic.scalar_mul(delta, self.generator)
                attempt_probes = 0

                while attempt_probes < probe_cap:
                    probes += 1
                    attempt_probes += 1
                    if target is not None:
                        if self.mode == "pair_table":
                            decomps = _lookup_pair_table(self.pair_table, target)
                        else:
                            decomps = _semaev_decompositions(
                                ic, target, self.base_reps, first_only=False
                            )
                        if decomps:
                            hits += 1
                        for coeffs in decomps:
                            row_dict = {
                                self.base_idx[x]: c % self.order
                                for x, c in coeffs.items()
                                if c % self.order != 0
                            }
                            rows_collected += 1
                            if not row_dict:
                                zero_rows += 1
                                continue
                            items = sorted(row_dict.items())
                            neg_items = [(col, (-val) % self.order) for col, val in items]
                            canon = tuple(min(items, neg_items))
                            if canon in seen_canon:
                                duplicate_rows += 1
                                continue
                            seen_canon.add(canon)
                            unique_rows.append((row_dict, alpha))
                            covered_cols.update(row_dict)
                            if len(covered_cols) == m and len(unique_rows) >= target_unique:
                                try:
                                    system = SparseSystem.from_rows(m, self.order, unique_rows)
                                    if self.linalg_mode == "sge_dense":
                                        recovered, linalg_stats = sge_dense_solve(system)
                                    else:
                                        recovered, linalg_stats = sge_wiedemann_solve(
                                            system, seed=seed + len(unique_rows)
                                        )
                                    break
                                except ValueError:
                                    target_unique += max(4, m // 4)
                    if recovered is not None:
                        break
                    target = ic.add(target, step_pt)
                    alpha = (alpha + delta) % self.order

                if recovered is not None:
                    break
                retries += 1

            if recovered is None or linalg_stats is None:
                raise RuntimeError("precomputation failed to solve sparse system")
            ic.counts.linalg_ops += linalg_stats["total_mod_ops"]

        self.base_dlogs = {x: d for x, d in zip(self.base_xs, recovered)}
        for x, d in self.base_dlogs.items():
            if scalar_mul(self.curve, d, self.generator) != self.base_reps[x]:
                raise ValueError(f"precomputation scalar_mul verification failed at x={x}")

        relation_counts = ic.counts.delta_since(relation_start)
        result = dict(
            mode=self.mode,
            linalg_mode=self.linalg_mode,
            base_size=m,
            probes=probes,
            hits=hits,
            rows_collected=rows_collected,
            zero_rows=zero_rows,
            duplicate_rows=duplicate_rows,
            retries=retries,
            verified_base_logs=True,
            table_counts=table_counts.to_dict(),
            relation_counts=relation_counts.to_dict(),
            total_counts=ic.counts.to_dict(),
        )
        if linalg_stats is not None:
            result["linalg_stats"] = linalg_stats
        return result

    def solve_target(
        self,
        target: tuple[int, int],
        seed: int,
        max_attempts: int = 16,
    ) -> dict:
        """Recover log_generator(target) mod order using precomputed factor-base logs."""
        if self.base_dlogs is None:
            raise RuntimeError("precompute() must be called before solve_target()")
        if target is None:
            raise ValueError("expected nonidentity target point")

        ic = InstrumentedCurve(self.curve)
        rng = random.Random(seed)
        probes = 0
        retries = 0
        probe_cap = max(128, 25 * self.order // max(1, len(self.base_xs)))

        for _ in range(max_attempts):
            alpha = rng.randrange(self.order)
            beta = rng.randrange(1, self.order)
            delta = rng.randrange(1, self.order)
            cur = ic.add(ic.scalar_mul(alpha, self.generator), ic.scalar_mul(beta, target))
            step_pt = ic.scalar_mul(delta, self.generator)
            attempt_probes = 0

            while attempt_probes < probe_cap:
                probes += 1
                attempt_probes += 1
                if cur is None:
                    recovered = (-alpha * pow(beta, -1, self.order)) % self.order
                    if scalar_mul(self.curve, recovered, self.generator) != target:
                        raise ValueError("index-calculus direct identity verification failed")
                    return dict(
                        recovered_scalar=recovered,
                        verified=True,
                        probes=probes,
                        retries=retries,
                        counts=ic.counts.to_dict(),
                    )

                if self.mode == "pair_table":
                    decomps = _lookup_pair_table(self.pair_table, cur)
                else:
                    decomps = _semaev_decompositions(ic, cur, self.base_reps, first_only=True)

                if decomps:
                    coeffs = decomps[0]
                    rhs = sum(c * self.base_dlogs[x] for x, c in coeffs.items()) % self.order
                    recovered = ((rhs - alpha) * pow(beta, -1, self.order)) % self.order
                    if scalar_mul(self.curve, recovered, self.generator) != target:
                        raise ValueError("index-calculus target verification failed")
                    return dict(
                        recovered_scalar=recovered,
                        verified=True,
                        probes=probes,
                        retries=retries,
                        counts=ic.counts.to_dict(),
                    )

                cur = ic.add(cur, step_pt)
                alpha = (alpha + delta) % self.order

            retries += 1

        raise RuntimeError(f"index-calculus query failed after {max_attempts} attempts")
