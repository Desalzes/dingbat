"""Subgroup validation and aut4 index-calculus solver for j=1728 curves."""
import math
import random

from src.curve.ops import InstrumentedCurve
from src.curve.tiny import Curve
from src.relations.two_point import negate
from src.solvers.endomorphism import Aut4Params, canonicalize_point
from src.solvers.incremental_rank import IncrementalModularMatrix, is_prime
from src.solvers.modular_rank import scalar_mul


def verified_subgroup_data(
    curve: Curve,
    full_order: int,
    cofactor: int,
    subgroup_order: int,
    generator: tuple[int, int],
) -> dict:
    """Verify full curve order (via Tonelli/Legendre sum) and prime subgroup orbit."""
    if curve.b != 0 or curve.p % 4 != 1:
        raise ValueError(f"expected j=1728 curve with p == 1 (mod 4), got {curve}")
    if full_order != cofactor * subgroup_order or cofactor < 2 or cofactor % 2 != 0:
        raise ValueError("expected even cofactor * subgroup_order == full_order")
    if subgroup_order <= 4 or not is_prime(subgroup_order):
        raise ValueError(f"expected prime subgroup_order > 4, got {subgroup_order}")

    p = curve.p
    # Count exact rational points on E(F_p) via quadratic character without building p^2 loops.
    half = (p - 1) // 2
    counted = 1
    for x in range(p):
        rhs = curve.rhs(x)
        if rhs == 0:
            counted += 1
        elif pow(rhs, half, p) == 1:
            counted += 2
    if counted != full_order:
        raise ValueError(f"full curve order mismatch: {counted} != {full_order}")

    orbit: set[tuple[int, int] | None] = {None}
    cur: tuple[int, int] | None = generator
    while cur is not None and cur not in orbit:
        orbit.add(cur)
        cur = curve.add(cur, generator)
    if cur is not None or len(orbit) != subgroup_order:
        raise ValueError(f"generator orbit mismatch: {len(orbit)} != {subgroup_order}")

    points = sorted(pt for pt in orbit if pt is not None)
    return dict(points=points, subgroup_order=subgroup_order, full_order=full_order)


def select_aut4_subgroup_base(
    subgroup_points: list[tuple[int, int]],
    p: int,
    subgroup_order: int,
    endo: Aut4Params,
    base_size: int,
    seed: int,
) -> dict[int, tuple[int, int]]:
    """Select distinct aut4-canonical subgroup representatives avoiding G's orbit."""
    canon_set: set[tuple[int, int]] = set()
    for pt in subgroup_points:
        cp, _ = canonicalize_point(pt, p, subgroup_order, "aut4", endo)
        if cp is not None:
            canon_set.add(cp)
    # Exclude identity and ensure deterministic sampling from canonical orbit reps.
    rng = random.Random(seed)
    chosen = rng.sample(sorted(canon_set), base_size)
    return {pt[0]: pt for pt in sorted(chosen)}


class IndexCalculusAut4Solver:
    """Two-point index-calculus solver using aut4 equivalence on j=1728 subgroups."""

    def __init__(
        self,
        curve: Curve,
        subgroup_order: int,
        generator: tuple[int, int],
        base_reps: dict[int, tuple[int, int]],
        endo: Aut4Params,
    ):
        if not base_reps:
            raise ValueError("expected nonempty factor base")
        self.curve = curve
        self.order = subgroup_order
        self.generator = generator
        self.endo = endo
        self.base_reps = dict(base_reps)
        self.base_xs = list(self.base_reps)
        self.base_idx = {x: i for i, x in enumerate(self.base_xs)}
        self.base_dlogs: dict[int, int] | None = None
        self.class_table: dict[tuple[int, int], list[dict[int, int]]] | None = None

    def _build_class_table(
        self, ic: InstrumentedCurve
    ) -> dict[tuple[int, int], list[dict[int, int]]]:
        """Precompute aut4-canonical two-point sums over subgroup base orbits."""
        p = self.curve.p
        q = self.order
        i_fp = self.endo.i_fp
        lam = self.endo.lam

        orbits = []
        for bx, pt in self.base_reps.items():
            px, py = pt
            psi_pt = ((-px) % p, (i_fp * py) % p)
            ic.counts.field_add += 1
            ic.counts.field_mul += 1
            orbits.append((bx, (pt, 1), (psi_pt, lam)))

        table: dict[tuple[int, int], list[dict[int, int]]] = {}
        seen: set[tuple] = set()
        for i in range(len(orbits)):
            bx1, p1_0, _ = orbits[i]
            p1_pt = p1_0[0]
            for j in range(i, len(orbits)):
                bx2 = orbits[j][0]
                for p2_pt, u2 in orbits[j][1:]:
                    for sign2, signed_p2 in ((1, p2_pt), (-1, negate(p, p2_pt))):
                        if i == j and u2 == 1 and sign2 == -1:
                            continue
                        total = ic.add(p1_pt, signed_p2)
                        if total is None:
                            continue
                        ctot, u_tot = canonicalize_point(
                            total, p, q, "aut4", self.endo, ic.counts
                        )
                        c_map: dict[int, int] = {bx1: u_tot % q}
                        c_map[bx2] = (c_map.get(bx2, 0) + u_tot * sign2 * u2) % q
                        key = (ctot, tuple(sorted((k, v) for k, v in c_map.items() if v)))
                        if key in seen:
                            continue
                        seen.add(key)
                        table.setdefault(ctot, []).append({k: v for k, v in c_map.items() if v})
        return table

    def precompute(self, seed: int, max_attempts: int = 8) -> dict:
        ic = InstrumentedCurve(self.curve)
        m = len(self.base_xs)
        rng = random.Random(seed)

        setup_start = ic.counts.copy()
        self.class_table = self._build_class_table(ic)
        table_counts = ic.counts.delta_since(setup_start)

        rel_start = ic.counts.copy()
        matrix = IncrementalModularMatrix(m, self.order)
        probes = hits = rows_collected = zero_rows = duplicate_rows = retries = 0
        probe_cap = max(128, 30 * self.order // max(1, m))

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
                    ctarget, u_t = canonicalize_point(
                        target, self.curve.p, self.order, "aut4", self.endo, ic.counts
                    )
                    decomps = self.class_table.get(ctarget, [])
                    if decomps:
                        hits += 1
                    rhs = (u_t * alpha) % self.order
                    for coeffs in decomps:
                        row = [0] * m
                        for x, c in coeffs.items():
                            row[self.base_idx[x]] = c % self.order
                        outcome = matrix.add_row(row, rhs=rhs)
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
            raise RuntimeError(f"aut4 precompute failed at rank {matrix.rank}/{m}")

        recovered = matrix.solve()
        ic.counts.linalg_ops += matrix.ops
        self.base_dlogs = {x: d for x, d in zip(self.base_xs, recovered)}
        for x, d in self.base_dlogs.items():
            if scalar_mul(self.curve, d, self.generator) != self.base_reps[x]:
                raise ValueError(f"aut4 base log verification failed at x={x}")

        relation_counts = ic.counts.delta_since(rel_start)
        return dict(
            mode="pair_table_aut4",
            base_size=m,
            table_classes=len(self.class_table),
            probes=probes,
            hits=hits,
            rows_collected=rows_collected,
            zero_rows=zero_rows,
            duplicate_rows=duplicate_rows,
            retries=retries,
            table_counts=table_counts.to_dict(),
            relation_counts=relation_counts.to_dict(),
            total_counts=ic.counts.to_dict(),
        )

    def solve_target(self, target: tuple[int, int], seed: int, max_attempts: int = 16) -> dict:
        if self.base_dlogs is None or self.class_table is None:
            raise RuntimeError("precompute() must be called first")
        if target is None or scalar_mul(self.curve, self.order, target) is not None:
            raise ValueError("target must be a nonidentity element of the prime subgroup")

        ic = InstrumentedCurve(self.curve)
        rng = random.Random(seed)
        probes = retries = 0
        probe_cap = max(128, 30 * self.order // max(1, len(self.base_xs)))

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
                        raise ValueError("aut4 identity verification failed")
                    return dict(
                        recovered_scalar=recovered,
                        verified=True,
                        probes=probes,
                        retries=retries,
                        counts=ic.counts.to_dict(),
                    )
                ccur, u_t = canonicalize_point(
                    cur, self.curve.p, self.order, "aut4", self.endo, ic.counts
                )
                decomps = self.class_table.get(ccur)
                if decomps:
                    coeffs = decomps[0]
                    rhs = sum(c * self.base_dlogs[x] for x, c in coeffs.items()) % self.order
                    denom = (u_t * beta) % self.order
                    recovered = ((rhs - u_t * alpha) * pow(denom, -1, self.order)) % self.order
                    if scalar_mul(self.curve, recovered, self.generator) != target:
                        raise ValueError("aut4 target verification failed")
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

        raise RuntimeError(f"aut4 query failed after {max_attempts} attempts")
