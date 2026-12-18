"""Explicit Velu 2- and 3-isogenies, subgroup verification, and isogeny-transfer ECDLP solvers."""
from dataclasses import dataclass
from math import isqrt

from src.baselines.pollard_rho import pollard_rho_solve
from src.baselines.pollard_rho_equiv import pollard_rho_dp_solve
from src.curve.ops import InstrumentedCurve
from src.curve.tiny import Curve, Point
from src.relations.rank_validation import (
    fast_affine_points,
    verified_curve_data,
)
from src.relations.two_point import addition_relations
from src.solvers.endomorphism import j0_endomorphism_params
from src.solvers.groebner import _uni_roots
from src.solvers.incremental_rank import is_prime
from src.solvers.index_calculus import IndexCalculusSolver
from src.solvers.modular_rank import (
    collision_matrix,
    pure_three_point_matrix,
    rref_mod,
    scalar_mul,
)


@dataclass(frozen=True)
class SubgroupData:
    """Verified prime-order subgroup of E(F_p) with optional cofactor."""

    curve: Curve
    curve_order: int
    cofactor: int
    order: int
    generator: tuple[int, int]
    points: list[tuple[int, int]]
    reps: dict[int, tuple[int, int]]
    dlogs: dict[tuple[int, int], int]
    orbit_points: list[tuple[int, int]]


def verified_subgroup_data(
    curve: Curve,
    order: int,
    generator: tuple[int, int],
    expected_cofactor: int | None = None,
) -> SubgroupData:
    """Verify #E(F_p) = cofactor * order (odd prime) and full generator subgroup orbit."""
    if order <= 2 or not is_prime(order):
        raise ValueError(f"expected an odd prime subgroup order, got {order}")
    all_points = fast_affine_points(curve)
    curve_order = len(all_points) + 1
    if curve_order % order != 0:
        raise ValueError(f"subgroup order {order} does not divide #E={curve_order}")
    cofactor = curve_order // order
    if expected_cofactor is not None and cofactor != expected_cofactor:
        raise ValueError(f"expected cofactor {expected_cofactor}, got {cofactor}")
    if generator not in set(all_points):
        raise ValueError(f"generator {generator} not on {curve}")

    dlogs: dict[tuple[int, int], int] = {}
    orbit_points: list[tuple[int, int]] = []
    current: Point = generator
    for k in range(1, order):
        if current is None or current in dlogs:
            raise ValueError(f"generator orbit mismatch for {curve} at k={k}")
        dlogs[current] = k
        orbit_points.append(current)
        current = curve.add(current, generator)
    if current is not None:
        raise ValueError(f"generator does not have exact order {order} on {curve}")

    points = sorted(orbit_points)
    reps = {x: (x, y) for x, y in points if y < curve.p - y}
    if any(y == 0 for _, y in points):
        raise ValueError("odd prime-order subgroup cannot contain affine 2-torsion")
    return SubgroupData(
        curve=curve,
        curve_order=curve_order,
        cofactor=cofactor,
        order=order,
        generator=generator,
        points=points,
        reps=reps,
        dlogs=dlogs,
        orbit_points=orbit_points,
    )


def j_invariant(curve: Curve) -> int:
    """Compute the j-invariant 1728 * 4a^3 / (4a^3 + 27b^2) mod p."""
    p = curve.p
    a3_4 = (4 * pow(curve.a, 3, p)) % p
    disc = (a3_4 + 27 * curve.b * curve.b) % p
    return (1728 * a3_4 * pow(disc, -1, p)) % p


def psi3_eval(curve: Curve, x: int) -> int:
    """Evaluate the 3-division polynomial 3x^4 + 6ax^2 + 12bx - a^2 mod p."""
    p, a, b = curve.p, curve.a, curve.b
    x2 = (x * x) % p
    return (3 * x2 * x2 + 6 * a * x2 + 12 * b * x - a * a) % p


def find_rational_3_isogeny_roots(
    curve: Curve,
    ic: InstrumentedCurve | None = None,
) -> list[int]:
    """Return sorted x_0 in F_p with psi_3(x_0) == 0 mod p."""
    p, a, b = curve.p, curve.a, curve.b
    coeffs = [(-a * a) % p, (12 * b) % p, (6 * a) % p, 0, 3 % p]
    roots = _uni_roots(coeffs, p)
    if ic is not None:
        ic.counts.field_sq += 1
        ic.counts.field_const_mul += 3
        ic.counts.field_mul += 4 * p.bit_length()
        ic.counts.field_add += 2 * p.bit_length()
    return roots


def find_rational_2_isogeny_roots(curve: Curve) -> list[int]:
    """Return sorted x_0 in F_p with x_0^3 + a*x_0 + b == 0 mod p."""
    p, a, b = curve.p, curve.a, curve.b
    return _uni_roots([b % p, a % p, 0, 1], p)


@dataclass(frozen=True)
class RationalIsogeny:
    """Explicit Velu degree-2 or degree-3 rational isogeny phi: domain -> codomain."""

    domain: Curve
    codomain: Curve
    degree: int
    kernel_x: int
    v: int
    u: int

    def eval_point(self, point: Point, ic: InstrumentedCurve | None = None) -> Point:
        """Evaluate phi(point) with optional InstrumentedCurve operation accounting."""
        if point is None:
            return None
        x, y = point
        p = self.domain.p
        if x == self.kernel_x:
            if self.degree == 2:
                return None
            if y != 0:
                return None
        dx = (x - self.kernel_x) % p
        if dx == 0:
            return None
        inv1 = pow(dx, -1, p)
        inv2 = (inv1 * inv1) % p
        if self.degree == 2:
            if ic is not None:
                ic.counts.field_add += 4
                ic.counts.field_inv += 1
                ic.counts.field_sq += 1
                ic.counts.field_mul += 3
            nx = (x + self.v * inv1) % p
            ny = (y * (1 - self.v * inv2)) % p
            return (nx, ny)
        inv3 = (inv2 * inv1) % p
        if ic is not None:
            ic.counts.field_add += 5
            ic.counts.field_inv += 1
            ic.counts.field_sq += 1
            ic.counts.field_mul += 6
            ic.counts.field_const_mul += 1
        nx = (x + self.v * inv1 + self.u * inv2) % p
        ny = (y * (1 - self.v * inv2 - 2 * self.u * inv3)) % p
        return (nx, ny)


@dataclass(frozen=True)
class CompositeIsogeny:
    """Sequence of explicit rational isogenies E_0 -> E_1 -> ... -> E_k."""

    steps: tuple[RationalIsogeny, ...]

    @property
    def domain(self) -> Curve:
        return self.steps[0].domain

    @property
    def codomain(self) -> Curve:
        return self.steps[-1].codomain

    @property
    def degree(self) -> int:
        deg = 1
        for step in self.steps:
            deg *= step.degree
        return deg

    def eval_point(self, point: Point, ic: InstrumentedCurve | None = None) -> Point:
        cur = point
        for step in self.steps:
            cur = step.eval_point(cur, ic)
        return cur


def velu_2_isogeny(
    curve: Curve,
    x0: int,
    ic: InstrumentedCurve | None = None,
) -> tuple[Curve, RationalIsogeny]:
    """Construct Velu 2-isogeny from a rational 2-torsion point (x0, 0)."""
    p, a, b = curve.p, curve.a, curve.b
    if curve.rhs(x0) != 0:
        raise ValueError(f"x0={x0} is not a 2-torsion root on {curve}")
    v = (3 * x0 * x0 + a) % p
    w = (x0 * v) % p
    a2 = (a - 5 * v) % p
    b2 = (b - 7 * w) % p
    if ic is not None:
        ic.counts.field_sq += 1
        ic.counts.field_const_mul += 3
        ic.counts.field_mul += 1
        ic.counts.field_add += 3
    codomain = Curve(p, a2, b2)
    return codomain, RationalIsogeny(curve, codomain, 2, x0 % p, v, 0)


def velu_3_isogeny(
    curve: Curve,
    x0: int,
    ic: InstrumentedCurve | None = None,
) -> tuple[Curve, RationalIsogeny]:
    """Construct Velu 3-isogeny from a rational root x0 of psi_3(x) == 0 mod p."""
    p, a, b = curve.p, curve.a, curve.b
    x0 = x0 % p
    if psi3_eval(curve, x0) != 0:
        raise ValueError(f"x0={x0} is not a psi_3 root on {curve}")
    x0_sq = (x0 * x0) % p
    x0_cu = (x0_sq * x0) % p
    gx = (3 * x0_sq + a) % p
    v = (2 * gx) % p
    u = (4 * (x0_cu + a * x0 + b)) % p
    w = (u + x0 * v) % p
    a2 = (a - 5 * v) % p
    b2 = (b - 7 * w) % p
    if ic is not None:
        ic.counts.field_sq += 1
        ic.counts.field_mul += 3
        ic.counts.field_const_mul += 5
        ic.counts.field_add += 6
    codomain = Curve(p, a2, b2)
    return codomain, RationalIsogeny(curve, codomain, 3, x0, v, u)


def isogeny_walk_3(
    curve: Curve,
    steps: int,
    first_x0: int | None = None,
    ic: InstrumentedCurve | None = None,
) -> CompositeIsogeny:
    """Build a non-backtracking chain of `steps` rational 3-isogenies from `curve`."""
    if steps < 1:
        raise ValueError(f"expected steps >= 1, got {steps}")
    chain: list[RationalIsogeny] = []
    cur = curve
    prev_curve: Curve | None = None
    for idx in range(steps):
        roots = find_rational_3_isogeny_roots(cur, ic)
        if not roots:
            raise ValueError(f"no rational 3-isogeny root at step {idx} from {cur}")
        if idx == 0 and first_x0 is not None:
            if first_x0 % cur.p not in roots:
                raise ValueError(f"first_x0={first_x0} is not a psi_3 root on {cur}")
            chosen = first_x0 % cur.p
            codomain, step_iso = velu_3_isogeny(cur, chosen, ic)
        else:
            chosen_pair = None
            for root in roots:
                cand_curve, cand_iso = velu_3_isogeny(cur, root, ic)
                if prev_curve is None or (j_invariant(cand_curve) != j_invariant(prev_curve)):
                    chosen_pair = (cand_curve, cand_iso)
                    break
            if chosen_pair is None:
                chosen_pair = velu_3_isogeny(cur, roots[0], ic)
            codomain, step_iso = chosen_pair
        chain.append(step_iso)
        prev_curve = cur
        cur = codomain
    return CompositeIsogeny(tuple(chain))


def verify_isogeny_homomorphism(iso: RationalIsogeny | CompositeIsogeny, points: list[Point]) -> None:
    """Exhaustively check phi(P + Q) == phi(P) + phi(Q) across all pairs in `points`."""
    for pt in points:
        img = iso.eval_point(pt)
        if img is not None and (img[1] * img[1]) % iso.codomain.p != iso.codomain.rhs(img[0]):
            raise ValueError(f"isogeny image {img} not on {iso.codomain}")
    for p1 in points:
        ip1 = iso.eval_point(p1)
        for p2 in points:
            lhs = iso.eval_point(iso.domain.add(p1, p2))
            rhs = iso.codomain.add(ip1, iso.eval_point(p2))
            if lhs != rhs:
                raise ValueError(f"homomorphism failure at {p1}, {p2}: {lhs} != {rhs}")


def verify_dual_3_isogeny(curve: Curve, x0: int, sample_point: tuple[int, int]) -> tuple[int, int]:
    """Verify existence of dual Velu 3-isogeny phi_hat with u-isomorphism to [3]P."""
    p = curve.p
    codomain, phi = velu_3_isogeny(curve, x0)
    roots2 = find_rational_3_isogeny_roots(codomain)
    target_3p = scalar_mul(curve, 3, sample_point)
    inv3 = pow(3, -1, p)
    for r2 in roots2:
        c2, phi_hat = velu_3_isogeny(codomain, r2)
        q = phi_hat.eval_point(phi.eval_point(sample_point))
        if q is None:
            continue
        for u in (inv3, (-inv3) % p):
            if (pow(u, 4, p) * c2.a - curve.a) % p == 0 and (pow(u, 6, p) * c2.b - curve.b) % p == 0:
                q_iso = ((pow(u, 2, p) * q[0]) % p, (pow(u, 3, p) * q[1]) % p)
                if q_iso == target_3p:
                    return r2, u
    raise ValueError(f"failed to find matching dual 3-isogeny for {curve}, x0={x0}")


def _rank_summary_for_base(curve_data, base_xs: tuple[int, ...]) -> dict[str, int]:
    """Compute AR-002/AR-005 coverage, row count, and modular ranks for a base on curve_data."""
    n = curve_data.order
    base_reps = {x: curve_data.reps[x] for x in base_xs}
    m = len(base_xs)
    canon_targets = [curve_data.reps[x] for x in sorted(curve_data.reps)]
    canon_rows, _ = addition_relations(curve_data.curve, base_reps, canon_targets)
    covered_targets = sum(2 for pairs in canon_rows.values() if pairs)
    unique_norm_rows = sum(len(pairs) for pairs in canon_rows.values())

    _, pure_rows = pure_three_point_matrix(curve_data.curve, base_reps)
    _, coll_rows, _ = collision_matrix(curve_data.curve, base_reps, canon_targets)
    _, pure_pivots = rref_mod(pure_rows, n, m)
    _, coll_pivots = rref_mod(coll_rows, n, m)

    return {
        "covered_targets": covered_targets,
        "unique_norm_rows": unique_norm_rows,
        "pure_3pt_rank": len(pure_pivots),
        "collision_2pt_rank": len(coll_pivots),
    }


def audit_isogeny_factor_base_transfer(
    curve: Curve,
    order: int,
    generator: tuple[int, int],
    x0: int,
    max_base_size: int = 4,
) -> dict:
    """Audit S3 factor-base invariance under mapped bases phi(B) vs independent x_prefix bases."""
    data_src = verified_curve_data(curve, order, generator)
    codomain, phi = velu_3_isogeny(curve, x0)
    g_dst = phi.eval_point(generator)
    if g_dst is None:
        raise ValueError("generator mapped to infinity under 3-isogeny")
    data_dst = verified_curve_data(codomain, order, g_dst)

    src_xs = sorted(data_src.reps)
    dst_xs = sorted(data_dst.reps)
    invariance_checks = 0
    x_prefix_rows = []
    for m in range(1, max_base_size + 1):
        src_base = tuple(src_xs[:m])
        mapped_base = tuple(sorted(phi.eval_point(data_src.reps[x])[0] for x in src_base))
        src_stat = _rank_summary_for_base(data_src, src_base)
        mapped_stat = _rank_summary_for_base(data_dst, mapped_base)
        if src_stat != mapped_stat:
            raise ValueError(f"factor-base invariance failed at m={m}: {src_stat} != {mapped_stat}")
        invariance_checks += 1

        dst_xprefix = tuple(dst_xs[:m])
        dst_stat = _rank_summary_for_base(data_dst, dst_xprefix)
        x_prefix_rows.append(dict(base_size=m, source_xprefix=src_stat, codomain_xprefix=dst_stat))

    return dict(
        p=curve.p,
        order=order,
        source_a=curve.a,
        source_b=curve.b,
        codomain_a=codomain.a,
        codomain_b=codomain.b,
        codomain_j=j_invariant(codomain),
        kernel_x=x0,
        invariance_checks_passed=invariance_checks,
        x_prefix_comparison=x_prefix_rows,
    )


def _build_iso3_with_generator(
    curve: Curve,
    generator: tuple[int, int],
    x0: int | None,
) -> tuple[InstrumentedCurve, Curve, RationalIsogeny, tuple[int, int]]:
    """Construct rational 3-isogeny and push generator onto codomain with exact op counts."""
    ic = InstrumentedCurve(curve)
    if x0 is None:
        roots = find_rational_3_isogeny_roots(curve, ic)
        if not roots:
            raise ValueError(f"no rational 3-isogeny root on {curve}")
        chosen = roots[0]
    else:
        chosen = x0 % curve.p
        if psi3_eval(curve, chosen) != 0:
            raise ValueError(f"x0={x0} is not a psi_3 root on {curve}")
        ic.counts.field_sq += 2
        ic.counts.field_mul += 2
        ic.counts.field_const_mul += 3
        ic.counts.field_add += 3
    codomain, phi = velu_3_isogeny(curve, chosen, ic)
    g_dst = phi.eval_point(generator, ic)
    if g_dst is None:
        raise ValueError("3-isogeny mapped generator to infinity")
    return ic, codomain, phi, g_dst


def _setup_iso3(
    curve: Curve,
    generator: tuple[int, int],
    target: tuple[int, int],
    x0: int | None,
) -> tuple[Curve, tuple[int, int], tuple[int, int], dict[str, int]]:
    """Construct rational 3-isogeny and push (generator, target) to codomain with exact op counts."""
    ic, codomain, phi, g_dst = _build_iso3_with_generator(curve, generator, x0)
    t_dst = phi.eval_point(target, ic)
    if t_dst is None:
        raise ValueError("3-isogeny mapped target to infinity")
    return codomain, g_dst, t_dst, ic.counts.to_dict()


def _merge_counts(base: dict[str, int], extra: dict[str, int]) -> dict[str, int]:
    keys = (
        "field_add",
        "field_mul",
        "field_const_mul",
        "field_sq",
        "field_inv",
        "group_add",
        "group_dbl",
        "linalg_ops",
        "total_field_ops",
        "total_group_ops",
    )
    return {k: base.get(k, 0) + extra.get(k, 0) for k in keys}


def iso3_pollard_rho_solve(
    curve: Curve,
    order: int,
    generator: tuple[int, int],
    target: tuple[int, int],
    seed: int,
    x0: int | None = None,
    branches: int = 16,
) -> dict:
    """Push (G, target) across a rational 3-isogeny and solve via Pollard rho on codomain."""
    codomain, g_dst, t_dst, iso_counts = _setup_iso3(curve, generator, target, x0)
    res = pollard_rho_solve(codomain, order, g_dst, t_dst, seed=seed, branches=branches)
    if scalar_mul(curve, res["recovered_scalar"], generator) != target:
        raise ValueError("iso3 Pollard rho domain verification failed")
    res["iso_counts"] = iso_counts
    res["codomain"] = (codomain.a, codomain.b)
    res["total_with_iso_counts"] = _merge_counts(res["total_counts"], iso_counts)
    return res


def iso3_to_j0_dp_aut6_solve(
    curve: Curve,
    order: int,
    generator: tuple[int, int],
    target: tuple[int, int],
    seed: int,
    x0: int | None = None,
    branches: int = 16,
) -> dict:
    """Push a non-j0 curve across a rational 3-isogeny onto j=0 and solve with dp_aut6."""
    codomain, g_dst, t_dst, iso_counts = _setup_iso3(curve, generator, target, x0)
    if codomain.a != 0 or codomain.p % 3 != 1:
        raise ValueError(f"3-isogenous codomain {codomain} is not a p==1(mod 3) j=0 curve")
    endo, endo_pre = j0_endomorphism_params(codomain, order, g_dst)
    res = pollard_rho_dp_solve(
        codomain, order, g_dst, t_dst, mode="aut6", seed=seed, endo=endo, branches=branches
    )
    if scalar_mul(curve, res["recovered_scalar"], generator) != target:
        raise ValueError("iso3 -> j0 dp_aut6 domain verification failed")
    res["iso_counts"] = iso_counts
    res["endo_precompute"] = endo_pre
    res["codomain"] = (codomain.a, codomain.b)
    res["total_with_iso_counts"] = _merge_counts(res["total_counts"], iso_counts)
    return res


class Iso3IndexCalculusSolver:
    """Two-point index-calculus solver operating on a 3-isogenous curve E'."""

    def __init__(
        self,
        curve: Curve,
        order: int,
        generator: tuple[int, int],
        base_size: int,
        mode: str,
        seed: int,
        x0: int | None = None,
    ):
        self.domain_curve = curve
        self.order = order
        self.domain_generator = generator
        self.base_size = base_size
        self.mode = mode
        self.seed = seed

        ic, self.codomain, self.iso, self.codomain_generator = _build_iso3_with_generator(
            curve, generator, x0
        )
        self.setup_counts = ic.counts.to_dict()

        codomain_data = verified_curve_data(self.codomain, order, self.codomain_generator)
        from src.relations.rank_validation import select_bases
        base_xs = select_bases(codomain_data, base_size, seed + order + base_size)["random_no_g"]
        base_reps = {x: codomain_data.reps[x] for x in base_xs}
        self.inner = IndexCalculusSolver(
            self.codomain, order, self.codomain_generator, base_reps, mode=mode
        )

    def precompute(self, seed: int) -> dict:
        pre = self.inner.precompute(seed=seed)
        pre["iso_setup_counts"] = self.setup_counts
        pre["codomain"] = (self.codomain.a, self.codomain.b)
        pre["total_with_iso_counts"] = _merge_counts(pre["total_counts"], self.setup_counts)
        return pre

    def solve_target(self, target: tuple[int, int], seed: int) -> dict:
        ic = InstrumentedCurve(self.domain_curve)
        t_dst = self.iso.eval_point(target, ic)
        if t_dst is None:
            raise ValueError("target mapped to infinity")
        res = self.inner.solve_target(t_dst, seed=seed)
        if scalar_mul(self.domain_curve, res["recovered_scalar"], self.domain_generator) != target:
            raise ValueError("iso3 index-calculus domain verification failed")
        map_counts = ic.counts.to_dict()
        res["iso_map_counts"] = map_counts
        res["total_with_iso_counts"] = _merge_counts(res["counts"], map_counts)
        return res
