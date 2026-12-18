"""Boolean tensor contraction, ANF degree analysis, and S4 resultant elimination (AR-008)."""
from dataclasses import dataclass
from itertools import combinations_with_replacement
from math import isqrt
import random

from src.curve.ops import InstrumentedCurve, OpCounters
from src.curve.tiny import Curve, Point
from src.relations.two_point import negate
from src.solvers.endomorphism import EndomorphismParams, canonicalize_point, tonelli_shanks
from src.solvers.incremental_rank import IncrementalModularMatrix
from src.solvers.index_calculus import _pair_to_coeffs, _s3_roots_for_base_point
from src.solvers.isogeny import velu_2_isogeny
from src.solvers.modular_rank import scalar_mul


def _s3_poly_coeffs(
    p: int,
    a: int,
    b: int,
    x: int,
    y: int,
    counts: OpCounters | None = None,
) -> tuple[int, int, int]:
    """Return (A, B, C) mod p such that S3(x, y, X) = A*X^2 + B*X + C."""
    if counts is not None:
        counts.field_add += 7
        counts.field_sq += 2
        counts.field_mul += 2
        counts.field_const_mul += 3
    dx = (x - y) % p
    a_coef = (dx * dx) % p
    u = (x + y) % p
    v = (x * y) % p
    b_coef = (-2 * u * (v + a) - 4 * b) % p
    va = (v - a) % p
    c_coef = (va * va - 4 * b * u) % p
    return a_coef, b_coef, c_coef


def s4_sylvester_resultant(
    p: int,
    a: int,
    b: int,
    x1: int,
    x2: int,
    x3: int,
    x4: int,
    counts: OpCounters | None = None,
) -> int:
    """Resultant Res_X(S3(x1, x2, X), S3(x3, x4, X)) mod p, handling degree drops.

    Vanishes mod p if and only if there exists a finite affine linking
    x-coordinate X over the algebraic closure with S3(x1, x2, X) = 0 and
    S3(x3, x4, X) = 0.
    """
    a1, b1, c1 = _s3_poly_coeffs(p, a, b, x1, x2, counts)
    a2, b2, c2 = _s3_poly_coeffs(p, a, b, x3, x4, counts)

    if a1 != 0 and a2 != 0:
        if counts is not None:
            counts.field_mul += 7
            counts.field_sq += 1
            counts.field_add += 4
        t1 = (a1 * c2 - a2 * c1) % p
        t2 = (a1 * b2 - a2 * b1) % p
        t3 = (b1 * c2 - b2 * c1) % p
        return (t1 * t1 - t2 * t3) % p

    if a1 == 0 and a2 == 0:
        if b1 == 0:
            return c1 % p
        if b2 == 0:
            return c2 % p
        if counts is not None:
            counts.field_mul += 2
            counts.field_add += 1
        return (b1 * c2 - b2 * c1) % p

    if a1 == 0:
        if b1 == 0:
            return c1 % p
        if counts is not None:
            counts.field_sq += 2
            counts.field_mul += 4
            counts.field_add += 2
        # B1^2 * (A2*(-C1/B1)^2 + B2*(-C1/B1) + C2)
        return (a2 * c1 * c1 - b1 * b2 * c1 + b1 * b1 * c2) % p

    # a2 == 0 and a1 != 0
    if b2 == 0:
        return c2 % p
    if counts is not None:
        counts.field_sq += 2
        counts.field_mul += 4
        counts.field_add += 2
    return (a1 * c2 * c2 - b1 * b2 * c2 + b2 * b2 * c1) % p


def _roots_from_poly_coeffs(
    p: int,
    a_coef: int,
    b_coef: int,
    c_coef: int,
    sqrt_table: dict[int, int],
) -> tuple[int, ...]:
    """Return all distinct X in F_p satisfying a_coef*X^2 + b_coef*X + c_coef == 0 (mod p)."""
    if a_coef == 0:
        if b_coef == 0:
            return tuple(range(p)) if c_coef == 0 else ()
        return ((-c_coef * pow(b_coef, -1, p)) % p,)
    disc = (b_coef * b_coef - 4 * a_coef * c_coef) % p
    root_d = sqrt_table.get(disc)
    if root_d is None:
        return ()
    inv_2a = pow((2 * a_coef) % p, -1, p)
    r1 = ((-b_coef + root_d) * inv_2a) % p
    r2 = ((-b_coef - root_d) * inv_2a) % p
    return (r1,) if r1 == r2 else (r1, r2)


def _roots_in_fp(
    p: int,
    a: int,
    b: int,
    x1: int,
    x2: int,
    sqrt_table: dict[int, int],
) -> tuple[int, ...]:
    """Return all distinct X in F_p satisfying S3(x1, x2, X) == 0 (mod p)."""
    a_coef, b_coef, c_coef = _s3_poly_coeffs(p, a, b, x1, x2)
    return _roots_from_poly_coeffs(p, a_coef, b_coef, c_coef, sqrt_table)


def montgomery_params(curve: Curve, x0: int) -> tuple[int, int, int]:
    """Return (A, alpha, inv_alpha) for Montgomery form B*v^2 = u^3 + A*u^2 + u from 2-torsion (x0, 0)."""
    p = curve.p
    if curve.rhs(x0) != 0:
        raise ValueError(f"x0={x0} is not a 2-torsion root on {curve}")
    slope = (3 * x0 * x0 + curve.a) % p
    alpha = tonelli_shanks(slope, p)
    inv_alpha = pow(alpha, -1, p)
    mont_a = (3 * x0 * inv_alpha) % p
    return mont_a, alpha, inv_alpha


def _s3_montgomery_poly_coeffs(p: int, mont_a: int, u1: int, u2: int) -> tuple[int, int, int]:
    """Return (A, B, C) mod p for Montgomery 3-point summation polynomial in u3."""
    du = (u1 - u2) % p
    a_coef = (du * du) % p
    s = (u1 + u2) % p
    pr = (u1 * u2) % p
    b_coef = (-2 * (s * (pr + 1) + 2 * mont_a * pr)) % p
    c_coef = pow((pr - 1) % p, 2, p)
    return a_coef, b_coef, c_coef


def _s3_edwards_poly_coeffs(p: int, mont_a: int, v1: int, v2: int) -> tuple[int, int, int]:
    """Return (A, B, C) mod p for twisted Edwards V-coordinate 3-point summation polynomial in V3."""
    u1 = ((1 + v1) * pow((1 - v1) % p, -1, p)) % p
    u2 = ((1 + v2) * pow((1 - v2) % p, -1, p)) % p
    am, bm, cm = _s3_montgomery_poly_coeffs(p, mont_a, u1, u2)
    return (am - bm + cm) % p, (2 * (am - cm)) % p, (am + bm + cm) % p


def gf2_rank_from_masks(row_masks: list[int]) -> int:
    """Compute exact rank over F_2 of rows encoded as integer bitmasks."""
    pivots: dict[int, int] = {}
    for row in row_masks:
        cur = row
        while cur:
            pivot_bit = cur.bit_length() - 1
            pivot = pivots.get(pivot_bit)
            if pivot is not None:
                cur ^= pivot
            else:
                pivots[pivot_bit] = cur
                break
    return len(pivots)


def boolean_anf_stats(truth_table: list[int], num_bits: int) -> tuple[int, int]:
    """Return (max_algebraic_degree, monomial_count) via fast Mobius transform over F_2^b."""
    size = 1 << num_bits
    if len(truth_table) != size:
        raise ValueError(f"expected truth table of length {size}, got {len(truth_table)}")
    anf = [v & 1 for v in truth_table]
    for bit in range(num_bits):
        step = 1 << bit
        for mask in range(size):
            if mask & step:
                anf[mask] ^= anf[mask ^ step]
    max_deg = 0
    monomials = 0
    for mask, coef in enumerate(anf):
        if coef:
            monomials += 1
            deg = mask.bit_count()
            if deg > max_deg:
                max_deg = deg
    return max_deg, monomials


def _tensor_stats_from_root_fn(
    p: int,
    coords: list[int] | tuple[int, ...],
    root_fn,
) -> dict[str, int]:
    """Compute unfolded F_2 rank and Boolean ANF stats for an arbitrary S3 root solver."""
    m = len(coords)
    row_masks: list[int] = []
    active_union = 0
    unordered_ones = 0
    ordered_ones = 0

    for i in range(m):
        ci = coords[i]
        for j in range(i, m):
            roots = root_fn(ci, coords[j])
            mask = 0
            for root in roots:
                mask |= 1 << root
            row_masks.append(mask)
            active_union |= mask
            cnt = len(roots)
            unordered_ones += cnt
            ordered_ones += cnt if i == j else 2 * cnt

    anf_bits = (p - 1).bit_length()
    truth = [(active_union >> x) & 1 if x < p else 0 for x in range(1 << anf_bits)]
    anf_max_deg, anf_monomials = boolean_anf_stats(truth, anf_bits)

    return dict(
        base_size=m,
        pair_count=m * (m + 1) // 2,
        tensor_ones=unordered_ones,
        full_tensor_ones=ordered_ones,
        active_linking_coords=active_union.bit_count(),
        gf2_rank=gf2_rank_from_masks(row_masks),
        anf_bits=anf_bits,
        anf_max_degree=anf_max_deg,
        anf_monomials=anf_monomials,
        anf_full_monomial_space=1 << anf_bits,
    )


def boolean_s3_matrix_stats(curve: Curve, xs: list[int] | tuple[int, ...]) -> dict[str, int]:
    """Audit the 3-way Boolean linking tensor L[i, j, X] = 1[S3(xs[i], xs[j], X) == 0]."""
    p = curve.p
    a, b = curve.a, curve.b
    sqrt_table = {(y * y) % p: y for y in range(p)}
    return _tensor_stats_from_root_fn(
        p, xs, lambda x1, x2: _roots_in_fp(p, a, b, x1, x2, sqrt_table)
    )


def s3_coordinate_matrix_stats(
    curve: Curve,
    base_points: list[tuple[int, int]] | tuple[tuple[int, int], ...],
    coord_mode: str = "weierstrass",
    x0: int | None = None,
) -> dict[str, int]:
    """Audit S3 Boolean linking-tensor rank & ANF degree under coordinate or 2-isogeny transforms."""
    p = curve.p
    sqrt_table = {(y * y) % p: y for y in range(p)}
    if coord_mode == "weierstrass":
        xs = [pt[0] for pt in base_points]
        return _tensor_stats_from_root_fn(
            p, xs, lambda x1, x2: _roots_in_fp(p, curve.a, curve.b, x1, x2, sqrt_table)
        )
    if coord_mode == "two_isogeny":
        if x0 is None:
            raise ValueError("two_isogeny mode requires 2-torsion kernel x0")
        codomain, iso = velu_2_isogeny(curve, x0)
        img_xs = []
        seen = set()
        for pt in base_points:
            mapped = iso.eval_point(pt)
            if mapped is not None and mapped[0] not in seen:
                seen.add(mapped[0])
                img_xs.append(mapped[0])
        return _tensor_stats_from_root_fn(
            p,
            img_xs,
            lambda x1, x2: _roots_in_fp(p, codomain.a, codomain.b, x1, x2, sqrt_table),
        )
    if coord_mode == "montgomery":
        if x0 is None:
            raise ValueError("montgomery mode requires 2-torsion x0")
        mont_a, _, inv_alpha = montgomery_params(curve, x0)
        us = [((pt[0] - x0) * inv_alpha) % p for pt in base_points]
        return _tensor_stats_from_root_fn(
            p,
            us,
            lambda u1, u2: _roots_from_poly_coeffs(
                p, *_s3_montgomery_poly_coeffs(p, mont_a, u1, u2), sqrt_table
            ),
        )
    if coord_mode == "edwards":
        if x0 is None:
            raise ValueError("edwards mode requires 2-torsion x0")
        mont_a, _, inv_alpha = montgomery_params(curve, x0)
        vs = []
        for pt in base_points:
            u = ((pt[0] - x0) * inv_alpha) % p
            if (u + 1) % p == 0:
                raise ValueError("point maps to Edwards infinity (u == -1)")
            vs.append(((u - 1) * pow((u + 1) % p, -1, p)) % p)
        return _tensor_stats_from_root_fn(
            p,
            vs,
            lambda v1, v2: tuple(
                r
                for r in _roots_from_poly_coeffs(
                    p, *_s3_edwards_poly_coeffs(p, mont_a, v1, v2), sqrt_table
                )
                if r != 1
            ),
        )
    raise ValueError(f"unknown coordinate mode: {coord_mode}")


def _collinear_distinct(
    p: int,
    p1: tuple[int, int],
    p2: tuple[int, int],
    p3: tuple[int, int],
    counts: OpCounters,
) -> bool:
    """Check collinearity of three points with distinct x-coordinates without inversion."""
    counts.field_add += 4
    counts.field_mul += 2
    x1, y1 = p1
    x2, y2 = p2
    x3, y3 = p3
    return ((y2 - y1) * (x3 - x1) - (y3 - y1) * (x2 - x1)) % p == 0


def _lift_linking_triple(
    ic: InstrumentedCurve,
    canon_link: tuple[int, int],
    pk: tuple[int, int],
    target: tuple[int, int],
) -> tuple[int, int]:
    """Find unique (s_L, s_k) in {+1, -1}^2 such that s_L * canon_link + s_k * pk == target."""
    p = ic.curve.p
    lx, ly = canon_link
    xk, yk = pk
    xt, yt = target
    if lx != xk and lx != xt and xk != xt:
        neg_target = (xt, (-yt) % p)
        for sk_rel in (1, -1):
            pk_signed = pk if sk_rel == 1 else (xk, (-yk) % p)
            if _collinear_distinct(p, canon_link, pk_signed, neg_target, ic.counts):
                return 1, sk_rel
            if _collinear_distinct(p, canon_link, pk_signed, target, ic.counts):
                return -1, -sk_rel
        raise ValueError(f"failed to lift distinct linking triple {canon_link=}, {pk=}, {target=}")

    for s_l in (1, -1):
        l_pt = canon_link if s_l == 1 else negate(p, canon_link)
        for s_k in (1, -1):
            k_pt = pk if s_k == 1 else negate(p, pk)
            if ic.add(l_pt, k_pt) == target:
                return s_l, s_k
    raise ValueError(f"failed to lift degenerate linking triple {canon_link=}, {pk=}, {target=}")


def _build_linking_tensor(
    ic: InstrumentedCurve,
    base_reps: dict[int, tuple[int, int]],
) -> dict[int, tuple[tuple[int, int], list[dict[int, int]]]]:
    """Precompute sparse linking tensor X -> (canon_L, [pair_coeff_maps])."""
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


def _contract_3pt_decompositions(
    ic: InstrumentedCurve,
    target: tuple[int, int],
    base_reps: dict[int, tuple[int, int]],
    link_table: dict[int, tuple[tuple[int, int], list[dict[int, int]]]],
    first_only: bool,
) -> list[dict[int, int]]:
    """Contract target probe S3(x_k, X, x_T) == 0 against sparse linking tensor L[X]."""
    results: list[dict[int, int]] = []
    seen_coeffs: set[tuple[tuple[int, int], ...]] = set()
    for xk, pk in base_reps.items():
        roots = _s3_roots_for_base_point(ic, pk, target)
        for lx in roots:
            entry = link_table.get(lx)
            if entry is None:
                continue
            canon_link, pair_coeffs_list = entry
            s_l, s_k = _lift_linking_triple(ic, canon_link, pk, target)
            for pair_coeffs in pair_coeffs_list:
                combined = {x: s_l * c for x, c in pair_coeffs.items()}
                combined[xk] = combined.get(xk, 0) + s_k
                cleaned = {x: c for x, c in combined.items() if c}
                key = tuple(sorted(cleaned.items()))
                if not cleaned or key in seen_coeffs:
                    continue
                seen_coeffs.add(key)
                results.append(cleaned)
                if first_only:
                    return results
    return results


class TensorContraction3PtSolver:
    """Three-point factor-base ECDLP solver using sparse linking-tensor contraction."""

    def __init__(
        self,
        curve: Curve,
        order: int,
        generator: tuple[int, int],
        base_reps: dict[int, tuple[int, int]],
    ):
        if order <= 2 or any(order % d == 0 for d in range(2, isqrt(order) + 1)):
            raise ValueError(f"expected an odd prime order, got {order}")
        if not base_reps:
            raise ValueError("expected nonempty factor base")
        self.curve = curve
        self.order = order
        self.generator = generator
        self.base_reps = dict(base_reps)
        self.base_xs = list(self.base_reps)
        self.base_idx = {x: i for i, x in enumerate(self.base_xs)}
        self.base_dlogs: dict[int, int] | None = None
        self.link_table: dict[int, tuple[tuple[int, int], list[dict[int, int]]]] | None = None

    def precompute(self, seed: int, max_attempts: int = 8) -> dict:
        """Construct left linking tensor and solve 3-point relation system mod order."""
        ic = InstrumentedCurve(self.curve)
        m = len(self.base_xs)
        rng = random.Random(seed)

        tensor_start = ic.counts.copy()
        self.link_table = _build_linking_tensor(ic, self.base_reps)
        tensor_counts = ic.counts.delta_since(tensor_start)

        relation_start = ic.counts.copy()
        matrix = IncrementalModularMatrix(m, self.order)
        probes = hits = rows_collected = zero_rows = duplicate_rows = retries = 0
        probe_cap = max(256, 40 * self.order // max(1, m))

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
                    decomps = _contract_3pt_decompositions(
                        ic, target, self.base_reps, self.link_table, first_only=False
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
            raise RuntimeError(
                f"tensor_3pt precomputation failed to reach rank {m} (got {matrix.rank})"
            )

        recovered = matrix.solve()
        ic.counts.linalg_ops += matrix.ops
        self.base_dlogs = {x: d for x, d in zip(self.base_xs, recovered)}
        for x, d in self.base_dlogs.items():
            if scalar_mul(self.curve, d, self.generator) != self.base_reps[x]:
                raise ValueError(f"tensor_3pt scalar_mul verification failed at x={x}")

        relation_counts = ic.counts.delta_since(relation_start)
        return dict(
            mode="tensor_3pt",
            base_size=m,
            linking_coords=len(self.link_table),
            linking_pairs=sum(len(entry[1]) for entry in self.link_table.values()),
            probes=probes,
            hits=hits,
            rows_collected=rows_collected,
            zero_rows=zero_rows,
            duplicate_rows=duplicate_rows,
            retries=retries,
            verified_base_logs=True,
            tensor_counts=tensor_counts.to_dict(),
            relation_counts=relation_counts.to_dict(),
            total_counts=ic.counts.to_dict(),
        )

    def solve_target(self, target: tuple[int, int], seed: int, max_attempts: int = 16) -> dict:
        """Recover log_generator(target) mod order via 3-point tensor contraction."""
        if self.base_dlogs is None or self.link_table is None:
            raise RuntimeError("precompute() must be called before solve_target()")
        if target is None:
            raise ValueError("expected nonidentity target point")

        ic = InstrumentedCurve(self.curve)
        rng = random.Random(seed)
        probes = retries = 0
        probe_cap = max(256, 40 * self.order // max(1, len(self.base_xs)))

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
                        raise ValueError("tensor_3pt direct identity verification failed")
                    return dict(
                        recovered_scalar=recovered,
                        verified=True,
                        probes=probes,
                        retries=retries,
                        counts=ic.counts.to_dict(),
                    )

                decomps = _contract_3pt_decompositions(
                    ic, cur, self.base_reps, self.link_table, first_only=True
                )
                if decomps:
                    coeffs = decomps[0]
                    rhs = sum(c * self.base_dlogs[x] for x, c in coeffs.items()) % self.order
                    recovered = ((rhs - alpha) * pow(beta, -1, self.order)) % self.order
                    if scalar_mul(self.curve, recovered, self.generator) != target:
                        raise ValueError("tensor_3pt target verification failed")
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

        raise RuntimeError(f"tensor_3pt query failed after {max_attempts} attempts")


def _build_linking_tensor_aut6(
    ic: InstrumentedCurve,
    order: int,
    base_reps: dict[int, tuple[int, int]],
    endo: EndomorphismParams,
) -> dict[int, tuple[tuple[int, int], list[dict[int, int]]]]:
    """Precompute Aut6-canonicalized sparse linking tensor X_canon -> (canon_L, [pair_coeff_maps])."""
    p = ic.curve.p
    omega = endo.omega
    lams = endo.lams
    items = list(base_reps.items())
    table: dict[int, tuple[tuple[int, int], list[dict[int, int]]]] = {}
    seen_pairs: set[tuple[int, tuple[tuple[int, int], ...]]] = set()

    for i, (bx1, p1_pt) in enumerate(items):
        for j in range(i, len(items)):
            bx2, p2_pt = items[j]
            p2x, p2y = p2_pt
            p2_x1 = (omega * p2x) % p
            p2_x2 = (omega * p2_x1) % p
            ic.counts.field_mul += 2
            p2_orbits = ((p2_pt, 1), ((p2_x1, p2y), lams[1]), ((p2_x2, p2y), lams[2]))
            for p2_r, u2 in p2_orbits:
                for sign2, signed_p2 in ((1, p2_r), (-1, negate(p, p2_r))):
                    if i == j and u2 == 1 and sign2 == -1:
                        continue
                    total = ic.add(p1_pt, signed_p2)
                    if total is None:
                        continue
                    ctot, u_tot = canonicalize_point(total, p, order, "aut6", endo, ic.counts)
                    c_map: dict[int, int] = {bx1: u_tot % order}
                    c_map[bx2] = (c_map.get(bx2, 0) + u_tot * sign2 * u2) % order
                    cleaned = {k: v for k, v in c_map.items() if v}
                    if not cleaned:
                        continue
                    key = (ctot[0], tuple(sorted(cleaned.items())))
                    if key in seen_pairs:
                        continue
                    seen_pairs.add(key)
                    table.setdefault(ctot[0], (ctot, []))[1].append(cleaned)
    return table


def _contract_3pt_aut6_decompositions(
    ic: InstrumentedCurve,
    order: int,
    target: tuple[int, int],
    base_reps: dict[int, tuple[int, int]],
    link_table: dict[int, tuple[tuple[int, int], list[dict[int, int]]]],
    endo: EndomorphismParams,
    first_only: bool,
) -> list[dict[int, int]]:
    """Contract Aut6-orbit target probes S3(x_k, X, psi^r(x_T)) == 0 against Aut6 linking tensor."""
    p = ic.curve.p
    omega = endo.omega
    lams = endo.lams
    tx, ty = target
    tx1 = (omega * tx) % p
    tx2 = (omega * tx1) % p
    ic.counts.field_mul += 2
    target_orbits = ((0, target), (1, (tx1, ty)), (2, (tx2, ty)))

    results: list[dict[int, int]] = []
    seen_coeffs: set[tuple[tuple[int, int], ...]] = set()
    for r, cur_r in target_orbits:
        inv_lam_r = lams[(3 - r) % 3]
        for xk, pk in base_reps.items():
            roots = _s3_roots_for_base_point(ic, pk, cur_r)
            for lx in roots:
                lx1 = (omega * lx) % p
                lx2 = (omega * lx1) % p
                ic.counts.field_mul += 2
                canon_lx = min(lx, lx1, lx2)
                entry = link_table.get(canon_lx)
                if entry is None:
                    continue
                if lx == canon_lx:
                    t = 0
                elif lx2 == canon_lx:
                    t = 1
                else:
                    t = 2
                canon_link, pair_coeffs_list = entry
                if t == 0:
                    link_pt = canon_link
                else:
                    pow_omega = omega if t == 1 else (omega * omega) % p
                    link_pt = ((pow_omega * canon_link[0]) % p, canon_link[1])
                    ic.counts.field_mul += 1
                s_l, s_k = _lift_linking_triple(ic, link_pt, pk, cur_r)
                scale_l = (s_l * lams[(t - r) % 3]) % order
                scale_k = (s_k * inv_lam_r) % order
                for pair_coeffs in pair_coeffs_list:
                    combined = {bx: (scale_l * c) % order for bx, c in pair_coeffs.items()}
                    combined[xk] = (combined.get(xk, 0) + scale_k) % order
                    cleaned = {bx: c for bx, c in combined.items() if c}
                    key = tuple(sorted(cleaned.items()))
                    if not cleaned or key in seen_coeffs:
                        continue
                    seen_coeffs.add(key)
                    results.append(cleaned)
                    if first_only:
                        return results
    return results


class TensorContraction3PtAut6Solver:
    """Three-point j=0 Aut6 factor-base ECDLP solver via linking-tensor contraction."""

    def __init__(
        self,
        curve: Curve,
        order: int,
        generator: tuple[int, int],
        base_reps: dict[int, tuple[int, int]],
        endo: EndomorphismParams,
    ):
        if curve.a != 0 or curve.p % 3 != 1:
            raise ValueError("tensor_3pt_aut6 requires j=0 curve with p == 1 (mod 3)")
        if order <= 3 or order % 3 != 1 or any(order % d == 0 for d in range(2, isqrt(order) + 1)):
            raise ValueError(f"expected prime order == 1 (mod 3), got {order}")
        if not base_reps:
            raise ValueError("expected nonempty factor base")
        self.curve = curve
        self.order = order
        self.generator = generator
        self.base_reps = dict(base_reps)
        self.base_xs = list(self.base_reps)
        self.base_idx = {x: i for i, x in enumerate(self.base_xs)}
        self.endo = endo
        self.base_dlogs: dict[int, int] | None = None
        self.link_table: dict[int, tuple[tuple[int, int], list[dict[int, int]]]] | None = None

    def precompute(self, seed: int, max_attempts: int = 8) -> dict:
        """Construct Aut6 linking tensor and solve 3-point relation system mod order."""
        ic = InstrumentedCurve(self.curve)
        m = len(self.base_xs)
        rng = random.Random(seed)

        tensor_start = ic.counts.copy()
        self.link_table = _build_linking_tensor_aut6(ic, self.order, self.base_reps, self.endo)
        tensor_counts = ic.counts.delta_since(tensor_start)

        relation_start = ic.counts.copy()
        matrix = IncrementalModularMatrix(m, self.order)
        probes = hits = rows_collected = zero_rows = duplicate_rows = retries = 0
        probe_cap = max(256, 40 * self.order // max(1, m))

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
                    decomps = _contract_3pt_aut6_decompositions(
                        ic, self.order, target, self.base_reps, self.link_table, self.endo, first_only=False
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
            raise RuntimeError(
                f"tensor_3pt_aut6 precomputation failed to reach rank {m} (got {matrix.rank})"
            )

        recovered = matrix.solve()
        ic.counts.linalg_ops += matrix.ops
        self.base_dlogs = {x: d for x, d in zip(self.base_xs, recovered)}
        for x, d in self.base_dlogs.items():
            if scalar_mul(self.curve, d, self.generator) != self.base_reps[x]:
                raise ValueError(f"tensor_3pt_aut6 scalar_mul verification failed at x={x}")

        relation_counts = ic.counts.delta_since(relation_start)
        return dict(
            mode="tensor_3pt_aut6",
            base_size=m,
            linking_coords=len(self.link_table),
            linking_pairs=sum(len(entry[1]) for entry in self.link_table.values()),
            probes=probes,
            hits=hits,
            rows_collected=rows_collected,
            zero_rows=zero_rows,
            duplicate_rows=duplicate_rows,
            retries=retries,
            verified_base_logs=True,
            tensor_counts=tensor_counts.to_dict(),
            relation_counts=relation_counts.to_dict(),
            total_counts=ic.counts.to_dict(),
        )

    def solve_target(self, target: tuple[int, int], seed: int, max_attempts: int = 16) -> dict:
        """Recover log_generator(target) mod order via Aut6 3-point tensor contraction."""
        if self.base_dlogs is None or self.link_table is None:
            raise RuntimeError("precompute() must be called before solve_target()")
        if target is None:
            raise ValueError("expected nonidentity target point")

        ic = InstrumentedCurve(self.curve)
        rng = random.Random(seed)
        probes = retries = 0
        probe_cap = max(256, 40 * self.order // max(1, len(self.base_xs)))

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
                        raise ValueError("tensor_3pt_aut6 direct identity verification failed")
                    return dict(
                        recovered_scalar=recovered,
                        verified=True,
                        probes=probes,
                        retries=retries,
                        counts=ic.counts.to_dict(),
                    )

                decomps = _contract_3pt_aut6_decompositions(
                    ic, self.order, cur, self.base_reps, self.link_table, self.endo, first_only=True
                )
                if decomps:
                    coeffs = decomps[0]
                    rhs = sum(c * self.base_dlogs[x] for x, c in coeffs.items()) % self.order
                    recovered = ((rhs - alpha) * pow(beta, -1, self.order)) % self.order
                    if scalar_mul(self.curve, recovered, self.generator) != target:
                        raise ValueError("tensor_3pt_aut6 target verification failed")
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

        raise RuntimeError(f"tensor_3pt_aut6 query failed after {max_attempts} attempts")
