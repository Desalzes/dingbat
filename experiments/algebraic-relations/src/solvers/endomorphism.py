"""F_p endomorphism parameters, equivalence-class maps, and aut4/aut6 index calculus."""
from dataclasses import dataclass
from itertools import combinations_with_replacement
from math import isqrt
import random

from src.curve.ops import InstrumentedCurve
from src.curve.tiny import Curve, Point
from src.relations.two_point import negate
from src.solvers.incremental_rank import IncrementalModularMatrix, is_prime
from src.solvers.modular_rank import scalar_mul


def tonelli_shanks(value: int, mod: int) -> int:
    """Compute a modular square root of value mod odd prime mod."""
    if not is_prime(mod) or mod <= 2:
        raise ValueError(f"expected odd prime modulus, got {mod}")
    a = value % mod
    if a == 0:
        return 0
    if pow(a, (mod - 1) // 2, mod) != 1:
        raise ValueError(f"{value} is not a quadratic residue mod {mod}")
    if mod % 4 == 3:
        return pow(a, (mod + 1) // 4, mod)

    q = mod - 1
    s = 0
    while q % 2 == 0:
        q //= 2
        s += 1
    z = 2
    while pow(z, (mod - 1) // 2, mod) != mod - 1:
        z += 1
    m = s
    c = pow(z, q, mod)
    t = pow(a, q, mod)
    r = pow(a, (q + 1) // 2, mod)
    while t != 1:
        i = 1
        t2 = (t * t) % mod
        while t2 != 1:
            t2 = (t2 * t2) % mod
            i += 1
        b = pow(c, 1 << (m - i - 1), mod)
        m = i
        c = (b * b) % mod
        t = (t * c) % mod
        r = (r * b) % mod
    return r


@dataclass(frozen=True)
class EndomorphismParams:
    """Precomputed j=0 curve automorphism psi(x, y) = (omega*x, y) = lam*P."""

    omega: int
    lam: int
    lams: tuple[int, int, int]


@dataclass(frozen=True)
class J1728Params:
    """Precomputed j=1728 curve automorphism iota(x, y) = (-x, imag_unit*y) = lam*P."""

    imag_unit: int
    lam: int

    @property
    def i_fp(self) -> int:
        return self.imag_unit


Aut4Params = J1728Params
def j0_endomorphism_params(
    curve: Curve,
    order: int,
    generator: tuple[int, int],
) -> tuple[EndomorphismParams, dict[str, int]]:
    """Derive (omega, lam) for y^2 = x^3 + b over F_p with p == 1 (mod 3)."""
    if curve.a != 0 or curve.p % 3 != 1:
        raise ValueError("j=0 automorphism requires a == 0 and p == 1 (mod 3)")
    if order <= 3 or not is_prime(order) or order % 3 != 1:
        raise ValueError(f"expected prime subgroup order == 1 (mod 3), got {order}")

    ic = InstrumentedCurve(curve)
    p = curve.p

    # Find primitive cube root of unity omega in F_p*.
    exp = (p - 1) // 3
    omega = 1
    base = 2
    while omega == 1:
        omega = pow(base, exp, p)
        ic.counts.field_mul += exp.bit_length()
        base += 1

    # Solve lam^2 + lam + 1 == 0 (mod order) via sqrt(-3) mod order.
    sqrt_neg3 = tonelli_shanks(-3, order)
    inv2 = pow(2, -1, order)
    lam1 = ((-1 + sqrt_neg3) * inv2) % order
    ic.counts.linalg_ops += order.bit_length() + 3

    # Map G -> (omega * G_x, G_y) and match against lam1 * G using 1 scalar_mul.
    psi_g = ((omega * generator[0]) % p, generator[1])
    ic.counts.field_mul += 1
    if ic.scalar_mul(lam1, generator) == psi_g:
        lam = lam1
    else:
        lam = (-1 - lam1) % order
        if scalar_mul(curve, lam, generator) != psi_g:
            raise ValueError("failed to verify j=0 endomorphism eigenvalue on generator")

    params = EndomorphismParams(omega=omega, lam=lam, lams=(1, lam, (lam * lam) % order))
    return params, ic.counts.to_dict()


def j1728_endomorphism_params(
    curve: Curve,
    order: int,
    generator: tuple[int, int],
) -> tuple[J1728Params, dict[str, int]]:
    """Derive (imag_unit, lam) for y^2 = x^3 + ax over F_p with p == 1 (mod 4)."""
    if curve.b != 0 or curve.a == 0 or curve.p % 4 != 1:
        raise ValueError("j=1728 automorphism requires a != 0, b == 0, and p == 1 (mod 4)")
    if order <= 4 or not is_prime(order) or order % 4 != 1:
        raise ValueError(f"expected prime subgroup order == 1 (mod 4), got {order}")
    if generator is None or scalar_mul(curve, order, generator) is not None:
        raise ValueError("generator does not have exact prime subgroup order")

    ic = InstrumentedCurve(curve)
    p = curve.p

    imag_unit = tonelli_shanks(-1, p)
    ic.counts.field_mul += p.bit_length()

    lam1 = tonelli_shanks(-1, order)
    ic.counts.linalg_ops += order.bit_length() + 2

    iota_g = ((-generator[0]) % p, (imag_unit * generator[1]) % p)
    ic.counts.field_add += 1
    ic.counts.field_mul += 1
    if ic.scalar_mul(lam1, generator) == iota_g:
        lam = lam1
    else:
        lam = (-lam1) % order
        if scalar_mul(curve, lam, generator) != iota_g:
            raise ValueError("failed to verify j=1728 endomorphism eigenvalue on generator")

    return J1728Params(imag_unit=imag_unit, lam=lam), ic.counts.to_dict()


def canonicalize_point(
    point: Point,
    p: int,
    order: int,
    mode: str,
    endo: EndomorphismParams | J1728Params | None = None,
    counts=None,
) -> tuple[Point, int]:
    """Return (canonical_rep, u) such that canonical_rep == u * point."""
    if point is None:
        return None, 1
    x, y = point
    if mode == "vanilla":
        return point, 1
    if mode == "neg":
        if counts is not None:
            counts.field_add += 1
        neg_y = p - y
        if y <= neg_y:
            return point, 1
        return (x, neg_y), order - 1
    if mode == "aut4":
        if isinstance(endo, J1728Params):
            imag_unit = endo.imag_unit
        elif isinstance(endo, Aut4Params):
            imag_unit = endo.i_fp
        else:
            raise ValueError("aut4 mode requires J1728Params or Aut4Params")
        if counts is not None:
            counts.field_add += 2
        neg_x = (p - x) % p
        if x <= neg_x:
            neg_y = (p - y) % p
            if y <= neg_y:
                return (x, y), 1
            return (x, neg_y), order - 1
        if counts is not None:
            counts.field_mul += 1
        iy = (imag_unit * y) % p
        neg_iy = (p - iy) % p
        if iy <= neg_iy:
            return (neg_x, iy), endo.lam
        return (neg_x, neg_iy), (-endo.lam) % order
    if mode == "aut6":
        if not isinstance(endo, EndomorphismParams):
            raise ValueError("aut6 mode requires EndomorphismParams")
        if counts is not None:
            counts.field_mul += 2
            counts.field_add += 1
        x1 = (endo.omega * x) % p
        x2 = (endo.omega * x1) % p
        xs = (x, x1, x2)
        best_i = 0
        if xs[1] < xs[best_i]:
            best_i = 1
        if xs[2] < xs[best_i]:
            best_i = 2
        neg_y = p - y
        if y <= neg_y:
            return (xs[best_i], y), endo.lams[best_i]
        return (xs[best_i], neg_y), (-endo.lams[best_i]) % order
    raise ValueError(f"unknown equivalence mode: {mode}")


class _EquivalenceIndexCalculusSolver:
    """Shared two-point index-calculus solver over an F_p automorphism class."""

    mode: str = ""

    def __init__(
        self,
        curve: Curve,
        order: int,
        generator: tuple[int, int],
        base_reps: dict[int, tuple[int, int]],
        endo: EndomorphismParams | J1728Params,
    ):
        if not base_reps:
            raise ValueError("expected nonempty factor base")
        self.curve = curve
        self.order = order
        self.generator = generator
        self.endo = endo
        self.base_reps = dict(base_reps)
        self.base_xs = list(self.base_reps)
        self.base_idx = {x: i for i, x in enumerate(self.base_xs)}
        self.base_dlogs: dict[int, int] | None = None
        self.class_table: dict[tuple[int, int], list[dict[int, int]]] | None = None

    def _orbit_reps(
        self,
        ic: InstrumentedCurve,
    ) -> list[tuple[int, list[tuple[tuple[int, int], int]]]]:
        raise NotImplementedError

    def _build_class_table(self, ic: InstrumentedCurve) -> dict[tuple[int, int], list[dict[int, int]]]:
        """Precompute automorphism-canonical two-point sums of base classes."""
        p = self.curve.p
        n = self.order
        orbits = self._orbit_reps(ic)

        table: dict[tuple[int, int], list[dict[int, int]]] = {}
        seen_canon_pairs: set[tuple] = set()

        for i in range(len(orbits)):
            bx1, reps1 = orbits[i]
            p1_pt = reps1[0][0]
            for j in range(i, len(orbits)):
                bx2, reps2 = orbits[j]
                for p2_pt, u2 in reps2:
                    for sign2, signed_p2 in ((1, p2_pt), (-1, negate(p, p2_pt))):
                        if i == j and u2 == 1 and sign2 == -1:
                            continue
                        total = ic.add(p1_pt, signed_p2)
                        if total is None:
                            continue
                        ctot, u_tot = canonicalize_point(
                            total, p, n, self.mode, self.endo, ic.counts
                        )
                        c_map: dict[int, int] = {}
                        c_map[bx1] = u_tot % n
                        c_map[bx2] = (c_map.get(bx2, 0) + u_tot * sign2 * u2) % n
                        norm_key = (ctot, tuple(sorted((k, v) for k, v in c_map.items() if v)))
                        if norm_key in seen_canon_pairs:
                            continue
                        seen_canon_pairs.add(norm_key)
                        table.setdefault(ctot, []).append(
                            {k: v for k, v in c_map.items() if v}
                        )
        return table

    def precompute(self, seed: int, max_attempts: int = 8) -> dict:
        """Build class pair table and solve factor-base discrete logs mod order."""
        ic = InstrumentedCurve(self.curve)
        m = len(self.base_xs)
        rng = random.Random(seed)

        setup_start = ic.counts.copy()
        self.class_table = self._build_class_table(ic)
        table_counts = ic.counts.delta_since(setup_start)

        relation_start = ic.counts.copy()
        matrix = IncrementalModularMatrix(m, self.order)
        probes = hits = rows_collected = zero_rows = duplicate_rows = retries = 0
        probe_cap = max(128, 25 * self.order // max(1, m))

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
                        target, self.curve.p, self.order, self.mode, self.endo, ic.counts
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
            raise RuntimeError(f"{self.mode} precomputation failed to reach rank {m}")

        recovered = matrix.solve()
        ic.counts.linalg_ops += matrix.ops
        self.base_dlogs = {x: d for x, d in zip(self.base_xs, recovered)}
        for x, d in self.base_dlogs.items():
            if scalar_mul(self.curve, d, self.generator) != self.base_reps[x]:
                raise ValueError(f"{self.mode} scalar_mul verification failed at x={x}")

        relation_counts = ic.counts.delta_since(relation_start)
        return dict(
            mode=f"pair_table_{self.mode}",
            base_size=m,
            table_classes=len(self.class_table),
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

    def solve_target(self, target: tuple[int, int], seed: int, max_attempts: int = 16) -> dict:
        """Recover log_generator(target) mod order via class table lookup."""
        if self.base_dlogs is None or self.class_table is None:
            raise RuntimeError("precompute() must be called before solve_target()")
        if target is None:
            raise ValueError("expected nonidentity target point")

        ic = InstrumentedCurve(self.curve)
        rng = random.Random(seed)
        probes = retries = 0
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
                        raise ValueError(f"{self.mode} direct identity verification failed")
                    return dict(
                        recovered_scalar=recovered,
                        verified=True,
                        probes=probes,
                        retries=retries,
                        counts=ic.counts.to_dict(),
                    )

                ccur, u_t = canonicalize_point(
                    cur, self.curve.p, self.order, self.mode, self.endo, ic.counts
                )
                decomps = self.class_table.get(ccur)
                if decomps:
                    coeffs = decomps[0]
                    rhs = sum(c * self.base_dlogs[x] for x, c in coeffs.items()) % self.order
                    denom = (u_t * beta) % self.order
                    recovered = ((rhs - u_t * alpha) * pow(denom, -1, self.order)) % self.order
                    if scalar_mul(self.curve, recovered, self.generator) != target:
                        raise ValueError(f"{self.mode} target verification failed")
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

        raise RuntimeError(f"{self.mode} query failed after {max_attempts} attempts")


class IndexCalculusAut6Solver(_EquivalenceIndexCalculusSolver):
    """Two-point index-calculus solver exploiting order-6 equivalence classes on j=0 curves."""

    mode = "aut6"

    def _orbit_reps(
        self,
        ic: InstrumentedCurve,
    ) -> list[tuple[int, list[tuple[tuple[int, int], int]]]]:
        p = self.curve.p
        omega = self.endo.omega
        lams = self.endo.lams
        orbits = []
        for bx, pt in self.base_reps.items():
            px, py = pt
            p1 = ((omega * px) % p, py)
            p2 = ((omega * p1[0]) % p, py)
            ic.counts.field_mul += 2
            orbits.append((bx, [(pt, 1), (p1, lams[1]), (p2, lams[2])]))
        return orbits


class IndexCalculusAut4Solver(_EquivalenceIndexCalculusSolver):
    """Two-point index-calculus solver exploiting order-4 equivalence classes on j=1728 curves."""

    mode = "aut4"

    def _orbit_reps(
        self,
        ic: InstrumentedCurve,
    ) -> list[tuple[int, list[tuple[tuple[int, int], int]]]]:
        p = self.curve.p
        imag_unit = self.endo.imag_unit
        lam = self.endo.lam
        orbits = []
        for bx, pt in self.base_reps.items():
            px, py = pt
            p1 = ((-px) % p, (imag_unit * py) % p)
            ic.counts.field_add += 1
            ic.counts.field_mul += 1
            orbits.append((bx, [(pt, 1), (p1, lam)]))
        return orbits
