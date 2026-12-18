"""Las Vegas zero-minor formulation of prime-field ECDLP (Mahalanobis and Abdullah) for AR-016.

For ``3d`` distinct affine points on ``E / F_p`` the sum is ``O`` iff the ``3d x 3d`` matrix of the
Riemann-Roch basis ``{x^i y^j : j in {0, 1}, 2i + 3j <= 3d}`` evaluated at the points is singular.
This module provides the basis, op-counted modular elimination, an exhaustive equivalence audit,
three searches for zero minors of a pool evaluation matrix, and a baby-step giant-step control.
"""
from dataclasses import dataclass, field
from itertools import combinations
from math import isqrt
import random

from src.curve.ops import InstrumentedCurve, OpCounters
from src.curve.tiny import Curve, Point
from src.relations.rank_validation import fast_affine_points
from src.solvers.modular_rank import scalar_mul


def riemann_roch_exponents(degree: int) -> list[tuple[int, int]]:
    """Exponents ``(i, j)`` of ``x^i y^j`` with pole order ``2i + 3j <= 3 * degree`` at ``O``.

    There are exactly ``3 * degree`` of them (every pole order from ``0`` to ``3d`` except ``1``).
    """
    if degree < 1:
        raise ValueError(f"expected degree >= 1, got {degree}")
    bound = 3 * degree
    exps = [(i, 0) for i in range(bound // 2 + 1)]
    exps += [(i, 1) for i in range((bound - 3) // 2 + 1)]
    exps.sort(key=lambda e: 2 * e[0] + 3 * e[1])
    if len(exps) != bound:
        raise AssertionError(f"Riemann-Roch basis size {len(exps)} != {bound}")
    return exps


def evaluate_basis(point: tuple[int, int], exps: list[tuple[int, int]], p: int, counts: OpCounters) -> list[int]:
    """Row of basis values at ``point``; charges the multiplications for powers of ``x`` and products with ``y``."""
    x, y = point
    imax = max(i for i, _ in exps)
    powers = [1, x % p]
    for _ in range(imax - 1):
        powers.append(powers[-1] * x % p)
        counts.field_mul += 1
    row = []
    for i, j in exps:
        if j == 0:
            row.append(powers[i])
        elif i == 0:
            row.append(y % p)
        else:
            row.append(powers[i] * y % p)
            counts.field_mul += 1
    return row


def _eliminate(rows: list[list[int]], p: int, counts: OpCounters, full: bool) -> tuple[list[list[int]], list[int]]:
    """Gaussian elimination mod ``p``. ``full`` gives reduced row echelon form with unit pivots.

    Charges ``1`` inversion per pivot, ``1`` multiplication per eliminated row for the factor, and
    ``1`` multiplication plus ``1`` addition per updated entry.
    """
    m = [r[:] for r in rows]
    nrows = len(m)
    ncols = len(m[0]) if m else 0
    pivots: list[int] = []
    rank = 0
    for col in range(ncols):
        if rank == nrows:
            break
        pivot = next((r for r in range(rank, nrows) if m[r][col]), None)
        if pivot is None:
            continue
        m[rank], m[pivot] = m[pivot], m[rank]
        inv = pow(m[rank][col], -1, p)
        counts.field_inv += 1
        if full:
            prow = m[rank]
            for c in range(col, ncols):
                if prow[c]:
                    prow[c] = prow[c] * inv % p
                    counts.field_mul += 1
            inv = 1
        prow = m[rank]
        targets = range(nrows) if full else range(rank + 1, nrows)
        for r in targets:
            if r == rank or m[r][col] == 0:
                continue
            factor = m[r][col] * inv % p
            counts.field_mul += 1
            row = m[r]
            for c in range(col, ncols):
                if prow[c]:
                    row[c] = (row[c] - factor * prow[c]) % p
                    counts.field_mul += 1
                    counts.field_add += 1
        pivots.append(col)
        rank += 1
    return m, pivots


def rank_mod_p(rows: list[list[int]], p: int, counts: OpCounters) -> int:
    """Rank over ``F_p`` by forward elimination."""
    _, pivots = _eliminate(rows, p, counts, full=False)
    return len(pivots)


def is_singular_square(rows: list[list[int]], p: int, counts: OpCounters) -> bool:
    if len(rows) != len(rows[0]):
        raise ValueError("expected a square matrix")
    return rank_mod_p(rows, p, counts) < len(rows)


def right_kernel_mod_p(rows: list[list[int]], p: int, counts: OpCounters) -> list[list[int]]:
    """Basis of ``{v : rows . v = 0}`` over ``F_p``."""
    m, pivots = _eliminate(rows, p, counts, full=True)
    ncols = len(rows[0])
    free = [c for c in range(ncols) if c not in pivots]
    kernel = []
    for f in free:
        v = [0] * ncols
        v[f] = 1
        for r, pc in enumerate(pivots):
            v[pc] = (-m[r][f]) % p
        kernel.append(v)
    return kernel


def evaluate_form(coeffs: list[int], row: list[int], p: int, counts: OpCounters) -> int:
    """``sum coeffs[c] * row[c] mod p``; charges one multiplication and addition per nonzero coefficient."""
    total = 0
    for c, r in zip(coeffs, row):
        if c:
            total += c * r
            counts.field_mul += 1
            counts.field_add += 1
    return total % p


def audit_equivalence(curve: Curve, degree: int, sample: int | None = None, seed: int = 0) -> dict:
    """Compare ``det == 0`` with ``sum == O`` over ``3d``-subsets of distinct affine points.

    ``sample=None`` enumerates every subset; otherwise ``sample`` random subsets are drawn.
    """
    points = fast_affine_points(curve)
    size = 3 * degree
    if len(points) < size:
        raise ValueError(f"only {len(points)} affine points for subsets of size {size}")
    exps = riemann_roch_exponents(degree)
    counts = OpCounters()
    rows = {pt: evaluate_basis(pt, exps, curve.p, counts) for pt in points}
    if sample is None:
        subsets = combinations(points, size)
    else:
        rng = random.Random(seed)
        subsets = (tuple(rng.sample(points, size)) for _ in range(sample))
    tally = dict(
        p=curve.p, a=curve.a, b=curve.b, degree=degree, subset_size=size,
        affine_points=len(points), subsets=0, singular=0, zero_sum=0,
        singular_and_zero_sum=0, mismatches=0, mode="exhaustive" if sample is None else "sampled",
    )
    for subset in subsets:
        singular = is_singular_square([rows[pt] for pt in subset], curve.p, counts)
        total: Point = None
        for pt in subset:
            total = curve.add(total, pt)
        zero_sum = total is None
        tally["subsets"] += 1
        tally["singular"] += singular
        tally["zero_sum"] += zero_sum
        tally["singular_and_zero_sum"] += singular and zero_sum
        tally["mismatches"] += singular != zero_sum
    return tally


@dataclass
class PoolPoint:
    point: tuple[int, int]
    a: int
    b: int
    row: list[int] = field(default_factory=list)


class ZeroMinorSolver:
    """Shared setup (adding-walk step table) and relation recovery for the three zero-minor searches."""

    def __init__(self, curve: Curve, order: int, generator: tuple[int, int], target: tuple[int, int],
                 degree: int, seed: int, branches: int = 16):
        if order <= 2 or any(order % d == 0 for d in range(2, isqrt(order) + 1)):
            raise ValueError(f"expected an odd prime order, got {order}")
        if target is None:
            raise ValueError("expected nonidentity target point")
        self.curve = curve
        self.order = order
        self.generator = generator
        self.target = target
        self.degree = degree
        self.size = 3 * degree
        self.exps = riemann_roch_exponents(degree)
        self.branches = branches
        self.ic = InstrumentedCurve(curve)
        self.rng = random.Random(seed)
        self.degenerate = 0
        self.verify_counts = OpCounters()

        setup_start = self.ic.counts.copy()
        self.step_a: list[int] = []
        self.step_b: list[int] = []
        self.step_points: list[Point] = []
        for _ in range(branches):
            aj = self.rng.randrange(order)
            bj = self.rng.randrange(order)
            if aj == 0 and bj == 0:
                aj = 1
            self.step_a.append(aj)
            self.step_b.append(bj)
            self.step_points.append(self.ic.add(self.ic.scalar_mul(aj, generator), self.ic.scalar_mul(bj, target)))
        self.setup_counts = self.ic.counts.delta_since(setup_start)

    # -- pools -------------------------------------------------------------------------------

    def _random_combination(self) -> PoolPoint:
        while True:
            a = self.rng.randrange(self.order)
            b = self.rng.randrange(self.order)
            pt = self.ic.add(self.ic.scalar_mul(a, self.generator), self.ic.scalar_mul(b, self.target))
            if pt is not None:
                return PoolPoint(pt, a, b)

    def walk_pool(self, size: int, exclude: set[tuple[int, int]] = frozenset()) -> list[PoolPoint]:
        """``size`` distinct affine points from a ``branches``-adding walk, with known coefficients."""
        pool: list[PoolPoint] = []
        seen = set(exclude)
        current = self._random_combination()
        guard = 0
        while len(pool) < size:
            if current.point is not None and current.point not in seen:
                seen.add(current.point)
                current.row = evaluate_basis(current.point, self.exps, self.curve.p, self.ic.counts)
                pool.append(current)
            branch = 0 if current.point is None else current.point[0] % self.branches
            nxt = self.ic.add(current.point, self.step_points[branch])
            current = PoolPoint(nxt, (current.a + self.step_a[branch]) % self.order,
                                (current.b + self.step_b[branch]) % self.order)
            guard += 1
            if guard > 64 * size + 1024:
                current = self._random_combination()
                guard = 0
        return pool

    # -- relation recovery -------------------------------------------------------------------

    def relation_from_subset(self, subset: list[PoolPoint]) -> int | None:
        """Verify ``sum == O`` by the group law (charged) and return the recovered log, or ``None`` if degenerate."""
        start = self.ic.counts.copy()
        total: Point = None
        for pp in subset:
            total = self.ic.add(total, pp.point)
        self.verify_counts = self.ic.counts.delta_since(start)
        if total is not None:
            raise AssertionError("singular minor whose points do not sum to O")
        sa = sum(pp.a for pp in subset) % self.order
        sb = sum(pp.b for pp in subset) % self.order
        if sb == 0:
            self.degenerate += 1
            return None
        recovered = (-sa * pow(sb, -1, self.order)) % self.order
        if scalar_mul(self.curve, recovered, self.generator) != self.target:
            raise ValueError("zero-minor verification failed")
        return recovered

    def _result(self, recovered: int | None, work_units: int, search_start: OpCounters, **extra) -> dict:
        search_counts = self.ic.counts.delta_since(search_start)
        return dict(
            recovered_scalar=recovered,
            verified=recovered is not None,
            degree=self.degree,
            degenerate_relations=self.degenerate,
            work_units=work_units,
            setup_counts=self.setup_counts.to_dict(),
            search_counts=search_counts.to_dict(),
            total_counts=self.ic.counts.to_dict(),
            **extra,
        )

    # -- search (i): Las Vegas random minors -------------------------------------------------

    @staticmethod
    def random_pool_size(order: int, size: int) -> int:
        """Smallest ``k`` with ``C(k, size) >= 4 * order`` and ``k >= size + 2``."""
        from math import comb
        k = size + 2
        while comb(k, size) < 4 * order:
            k += 1
        return k

    def solve_random(self, pool_size: int | None = None, trial_cap_multiplier: int = 8) -> dict:
        k = pool_size or self.random_pool_size(self.order, self.size)
        search_start = self.ic.counts.copy()
        pool = self.walk_pool(k)
        pool_rank = rank_mod_p([pp.row for pp in pool], self.curve.p, self.ic.counts)
        cap = trial_cap_multiplier * self.order
        trials = 0
        singular_found = 0
        while trials < cap:
            idx = self.rng.sample(range(k), self.size)
            trials += 1
            subset = [pool[i] for i in idx]
            if is_singular_square([pp.row for pp in subset], self.curve.p, self.ic.counts):
                singular_found += 1
                recovered = self.relation_from_subset(subset)
                if recovered is not None:
                    return self._result(recovered, trials, search_start, pool_size=k, pool_rank=pool_rank,
                                        singular_minors=singular_found, retries=0)
        return self._result(None, trials, search_start, pool_size=k, pool_rank=pool_rank,
                            singular_minors=singular_found, retries=0)

    # -- search (ii): kernel completion (guess 3d - 1 rows, determine the last) ---------------

    def solve_completion(self, pool_size: int | None = None, guess_cap_multiplier: int = 8) -> dict:
        k = pool_size or max(self.random_pool_size(self.order, self.size), isqrt(self.order))
        search_start = self.ic.counts.copy()
        pool = self.walk_pool(k)
        pool_rank = rank_mod_p([pp.row for pp in pool], self.curve.p, self.ic.counts)
        cap = guess_cap_multiplier * self.order
        # Redraw the pool after enough guesses that a pool without any zero-sum subset is unlikely to recur.
        guesses_per_pool = max(1, 4 * self.order // (k - self.size + 1))
        guesses = 0
        evaluations = 0
        rank_deficient_guesses = 0
        retries = 0
        while guesses < cap:
            if guesses and guesses % guesses_per_pool == 0:
                pool = self.walk_pool(k)
                retries += 1
            idx = self.rng.sample(range(k), self.size - 1)
            guesses += 1
            kernel = right_kernel_mod_p([pool[i].row for i in idx], self.curve.p, self.ic.counts)
            if len(kernel) != 1:
                rank_deficient_guesses += 1
                continue
            form = kernel[0]
            chosen = set(idx)
            for j in range(k):
                if j in chosen:
                    continue
                evaluations += 1
                if evaluate_form(form, pool[j].row, self.curve.p, self.ic.counts) == 0:
                    subset = [pool[i] for i in idx] + [pool[j]]
                    recovered = self.relation_from_subset(subset)
                    if recovered is not None:
                        return self._result(recovered, guesses, search_start, pool_size=k, pool_rank=pool_rank,
                                            form_evaluations=evaluations,
                                            rank_deficient_guesses=rank_deficient_guesses, retries=retries)
        return self._result(None, guesses, search_start, pool_size=k, pool_rank=pool_rank,
                            form_evaluations=evaluations, rank_deficient_guesses=rank_deficient_guesses,
                            retries=retries)

    # -- search (iii): kernel-ratio collision over two additive walks -------------------------

    def _ratio_key(self, f1: list[int], f2: list[int], row: list[int]) -> int | str:
        v1 = evaluate_form(f1, row, self.curve.p, self.ic.counts)
        v2 = evaluate_form(f2, row, self.curve.p, self.ic.counts)
        if v2 == 0:
            return "inf"
        self.ic.counts.field_inv += 1
        self.ic.counts.field_mul += 1
        return v1 * pow(v2, -1, self.curve.p) % self.curve.p

    def solve_ratio(self, max_attempts: int = 8) -> dict:
        p = self.curve.p
        n = self.order
        k_a = isqrt(n - 1) + 1
        k_b = (n + k_a - 1) // k_a
        search_start = self.ic.counts.copy()
        retries = 0
        evaluations = 0
        for _ in range(max_attempts):
            fixed = self.walk_pool(self.size - 2)
            fixed_points = {pp.point for pp in fixed}
            kernel = right_kernel_mod_p([pp.row for pp in fixed], p, self.ic.counts)
            if len(kernel) != 2:
                retries += 1
                continue
            f1, f2 = kernel
            # Baby walk A_j = A_0 + j G, giant walk B_i = B_0 + i (k_a G); the 3d-subset sums
            # fixed + A_j + B_i = const + (j + i k_a) G are pairwise distinct over j < k_a.
            a_start = self._random_combination()
            b_start = self._random_combination()
            if (sum(pp.b for pp in fixed) + a_start.b + b_start.b) % n == 0:
                retries += 1
                continue
            giant_step = self.ic.scalar_mul(k_a, self.generator)
            baby: dict[int | str, list[int]] = {}
            baby_points: list[PoolPoint] = []
            current = a_start
            for j in range(k_a):
                if current.point is not None and current.point not in fixed_points:
                    row = evaluate_basis(current.point, self.exps, p, self.ic.counts)
                    evaluations += 1
                    key = self._ratio_key(f1, f2, row)
                    baby.setdefault(key, []).append(len(baby_points))
                baby_points.append(current)
                current = PoolPoint(self.ic.add(current.point, self.generator), (current.a + 1) % n, current.b)
            current = b_start
            found = None
            for i in range(k_b):
                if current.point is not None and current.point not in fixed_points:
                    row = evaluate_basis(current.point, self.exps, p, self.ic.counts)
                    evaluations += 1
                    key = self._ratio_key(f1, f2, row)
                    for j in baby.get(key, ()):
                        cand = baby_points[j]
                        if cand.point is not None and cand.point != current.point:
                            subset = fixed + [cand, current]
                            recovered = self.relation_from_subset(subset)
                            if recovered is not None:
                                found = recovered
                                break
                    if found is not None:
                        break
                current = PoolPoint(self.ic.add(current.point, giant_step), (current.a + k_a) % n, current.b)
            if found is not None:
                return self._result(found, evaluations, search_start, baby_steps=k_a, giant_steps=k_b,
                                    retries=retries)
            retries += 1
        return self._result(None, evaluations, search_start, baby_steps=k_a, giant_steps=k_b, retries=retries)


def bsgs_solve(curve: Curve, order: int, generator: tuple[int, int], target: tuple[int, int], seed: int = 0) -> dict:
    """Deterministic baby-step giant-step control with the same step counts as ``solve_ratio``."""
    if target is None:
        raise ValueError("expected nonidentity target point")
    ic = InstrumentedCurve(curve)
    n = order
    k_a = isqrt(n - 1) + 1
    k_b = (n + k_a - 1) // k_a
    setup_start = ic.counts.copy()
    giant_step = ic.scalar_mul(k_a, generator)
    neg_giant = (giant_step[0], (-giant_step[1]) % curve.p)
    setup_counts = ic.counts.delta_since(setup_start)
    search_start = ic.counts.copy()
    baby: dict[tuple[int, int] | None, int] = {None: 0}
    current: Point = None
    steps = 0
    for j in range(1, k_a):
        current = ic.add(current, generator)
        steps += 1
        baby.setdefault(current, j)
    current = target
    recovered = None
    for i in range(k_b):
        if current in baby:
            recovered = (baby[current] + i * k_a) % n
            break
        current = ic.add(current, neg_giant)
        steps += 1
    if recovered is None or scalar_mul(curve, recovered, generator) != target:
        raise ValueError("BSGS verification failed")
    return dict(
        recovered_scalar=recovered, verified=True, retries=0, work_units=steps,
        baby_steps=k_a, giant_steps=k_b,
        setup_counts=setup_counts.to_dict(),
        search_counts=ic.counts.delta_since(search_start).to_dict(),
        total_counts=ic.counts.to_dict(),
    )
