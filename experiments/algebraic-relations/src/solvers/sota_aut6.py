"""SOTA-style batched-inversion and candidate-selection Pollard rho over j = 0 aut6 classes."""
from __future__ import annotations

from math import isqrt
import random

from src.curve.ops import InstrumentedCurve, OpCounters
from src.curve.tiny import Curve, Point
from src.curves.cm_anomalous import is_prime
from src.solvers.endomorphism import EndomorphismParams, canonicalize_point
from src.solvers.modular_rank import scalar_mul


def fermat_inv_mul_cost(p: int) -> int:
    """Exact square-and-multiply cost of a^(p - 2) mod p in multiplications/squarings."""
    if p < 5 or not is_prime(p):
        raise ValueError(f"expected prime p >= 5, got {p}")
    exp = p - 2
    return (exp.bit_length() - 1) + (exp.bit_count() - 1)


def mul_equiv_ops(counts: OpCounters | dict[str, int], p: int) -> int:
    """Multiplication-equivalent field ops charging Fermat inversion cost for field_inv."""
    if isinstance(counts, OpCounters):
        data = counts.to_dict()
    else:
        data = counts
    inv_cost = fermat_inv_mul_cost(p)
    return (
        data["field_mul"]
        + data["field_sq"]
        + data["field_const_mul"]
        + inv_cost * data["field_inv"]
    )


def _negate(p: int, pt: tuple[int, int]) -> tuple[int, int]:
    return pt[0], (-pt[1]) % p


def _build_incremental_basis(
    ic: InstrumentedCurve,
    order: int,
    generator: tuple[int, int],
    target: tuple[int, int],
    rng: random.Random,
    branches: int = 16,
) -> tuple[list[Point], list[int], list[int]]:
    """Build `branches` step points R_j = a_j*G + b_j*Q from two base scalar_muls."""
    if branches < 4:
        raise ValueError("expected at least 4 branches")
    p = ic.curve.p
    u_pts: list[tuple[int, int]] = []
    u_a: list[int] = []
    u_b: list[int] = []
    while len(u_pts) < 2:
        a = rng.randrange(order)
        b = rng.randrange(order)
        if a == 0 and b == 0:
            a = 1
        pt = ic.add(ic.scalar_mul(a, generator), ic.scalar_mul(b, target))
        if pt is not None:
            u_pts.append(pt)
            u_a.append(a)
            u_b.append(b)

    step_pts: list[Point] = [u_pts[0], u_pts[1]]
    step_a: list[int] = [u_a[0], u_a[1]]
    step_b: list[int] = [u_b[0], u_b[1]]

    # Doubling-and-cross recipe: avoids short 3/4-term additive relations while costing 1 add/dbl per branch.
    recipes = [
        (0, 0, 1),    # 2: 2*U0
        (1, 1, 1),    # 3: 2*U1
        (2, 2, 1),    # 4: 4*U0
        (3, 3, 1),    # 5: 4*U1
        (4, 4, 1),    # 6: 8*U0
        (5, 5, 1),    # 7: 8*U1
        (6, 6, 1),    # 8: 16*U0
        (7, 7, 1),    # 9: 16*U1
        (2, 1, 1),    # 10: 2*U0 + U1
        (3, 0, -1),   # 11: 2*U1 - U0
        (4, 3, 1),    # 12: 4*U0 + 2*U1
        (5, 2, -1),   # 13: 4*U1 - 2*U0
        (6, 5, 1),    # 14: 8*U0 + 4*U1
        (8, 7, -1),   # 15: 16*U0 - 8*U1
    ]
    idx = 0
    while len(step_pts) < branches:
        if idx < len(recipes):
            li, ri, sgn = recipes[idx]
        else:
            li = len(step_pts) - 1
            ri = idx % 2
            sgn = 1
        idx += 1
        left = step_pts[li]
        right = step_pts[ri]
        if right is None:
            continue
        rhs = right if sgn == 1 else _negate(p, right)
        pt = ic.add(left, rhs)
        a = (step_a[li] + sgn * step_a[ri]) % order
        b = (step_b[li] + sgn * step_b[ri]) % order
        if pt is None or (a == 0 and b == 0):
            # Fallback to adding U0 if an accidental cancellation hits O.
            pt = ic.add(left, u_pts[0])
            a = (step_a[li] + u_a[0]) % order
            b = (step_b[li] + u_b[0]) % order
        step_pts.append(pt)
        step_a.append(a)
        step_b.append(b)
    return step_pts, step_a, step_b


def _batch_montgomery_inv(ic: InstrumentedCurve, diffs: list[int]) -> list[int]:
    """Invert all nonzero `diffs` mod p with 1 field_inv and 3*(k - 1) field_mul."""
    k = len(diffs)
    if k == 0:
        return []
    p = ic.curve.p
    if k == 1:
        ic.counts.field_inv += 1
        return [pow(diffs[0], -1, p)]

    prods = [0] * k
    prods[0] = diffs[0] % p
    for i in range(1, k):
        prods[i] = (prods[i - 1] * diffs[i]) % p
    ic.counts.field_mul += k - 1

    ic.counts.field_inv += 1
    inv_all = pow(prods[k - 1], -1, p)

    invs = [0] * k
    for i in range(k - 1, 0, -1):
        invs[i] = (inv_all * prods[i - 1]) % p
        inv_all = (inv_all * diffs[i]) % p
    ic.counts.field_mul += 2 * (k - 1)
    invs[0] = inv_all
    return invs


def batch_affine_add(
    ic: InstrumentedCurve,
    pairs: list[tuple[Point, Point]],
) -> list[Point]:
    """Add `pairs` using Montgomery simultaneous inversion for distinct-x affine pairs."""
    p = ic.curve.p
    results: list[Point] = [None] * len(pairs)
    batch_indices: list[int] = []
    diffs: list[int] = []

    for idx, (left, right) in enumerate(pairs):
        if left is None or right is None or left[0] == right[0]:
            results[idx] = ic.add(left, right)
        else:
            batch_indices.append(idx)
            diffs.append((right[0] - left[0]) % p)

    invs = _batch_montgomery_inv(ic, diffs)
    for idx, inv_d in zip(batch_indices, invs):
        x1, y1 = pairs[idx][0]  # type: ignore[misc]
        x2, y2 = pairs[idx][1]  # type: ignore[misc]
        ic.counts.group_add += 1
        ic.counts.field_sq += 1
        ic.counts.field_add += 6
        ic.counts.field_mul += 2
        slope = ((y2 - y1) * inv_d) % p
        x3 = (slope * slope - x1 - x2) % p
        y3 = (slope * (x1 - x3) - y1) % p
        results[idx] = (x3, y3)
    return results


def _aut6_min_x(
    x: int,
    p: int,
    endo: EndomorphismParams,
    counts: OpCounters,
) -> tuple[int, int]:
    """Return (min(x, omega*x, omega^2*x), orbit_index) charging 2 field_mul."""
    counts.field_mul += 2
    x1 = (endo.omega * x) % p
    x2 = (endo.omega * x1) % p
    best_x = x
    best_i = 0
    if x1 < best_x:
        best_x = x1
        best_i = 1
    if x2 < best_x:
        best_x = x2
        best_i = 2
    return best_x, best_i


def batch_aut6_lookahead_step(
    ic: InstrumentedCurve,
    walkers: list[tuple[tuple[int, int], Point]],
    endo: EndomorphismParams,
    order: int,
) -> list[tuple[Point, int, int]]:
    """For each (cp, R_branch), evaluate {cp + R, cp - R} with shared denominator and pick min aut6-x.

    Returns list of `(canonical_point, u_canon_mult, chosen_sign)` for each walker.
    """
    p = ic.curve.p
    results: list[tuple[Point, int, int]] = [(None, 1, 1)] * len(walkers)
    batch_indices: list[int] = []
    diffs: list[int] = []

    for idx, (cp, step_pt) in enumerate(walkers):
        if step_pt is None or cp[0] == step_pt[0]:
            pt_plus = ic.add(cp, step_pt)
            pt_minus = ic.add(cp, _negate(p, step_pt)) if step_pt is not None else cp
            cp_plus, u_plus = canonicalize_point(pt_plus, p, order, "aut6", endo, ic.counts)
            cp_minus, u_minus = canonicalize_point(pt_minus, p, order, "aut6", endo, ic.counts)
            if cp_plus is None:
                results[idx] = (None, 1, 1)
            elif cp_minus is None or cp_plus[0] <= cp_minus[0]:
                results[idx] = (cp_plus, u_plus, 1)
            else:
                results[idx] = (cp_minus, u_minus, -1)
        else:
            batch_indices.append(idx)
            diffs.append((step_pt[0] - cp[0]) % p)

    invs = _batch_montgomery_inv(ic, diffs)
    for idx, inv_d in zip(batch_indices, invs):
        cp, step_pt = walkers[idx]
        x1, y1 = cp
        x2, y2 = step_pt  # type: ignore[misc]

        # Shared denominator for P + R and P - R: 2 mul, 2 sq, 7 add (1 for diffs already in distinct add).
        ic.counts.group_add += 1
        ic.counts.field_mul += 2
        ic.counts.field_sq += 2
        ic.counts.field_add += 7
        slope_p = ((y2 - y1) * inv_d) % p
        slope_m = ((-y2 - y1) * inv_d) % p
        x_sum = x1 + x2
        xp = (slope_p * slope_p - x_sum) % p
        xm = (slope_m * slope_m - x_sum) % p

        cx_p, idx_p = _aut6_min_x(xp, p, endo, ic.counts)
        cx_m, idx_m = _aut6_min_x(xm, p, endo, ic.counts)

        if cx_p <= cx_m:
            sign = 1
            x_win = xp
            cx_win = cx_p
            orb_idx = idx_p
            slope_win = slope_p
        else:
            sign = -1
            x_win = xm
            cx_win = cx_m
            orb_idx = idx_m
            slope_win = slope_m

        # Compute y only for the winning candidate and negate-canonicalize.
        ic.counts.field_mul += 1
        ic.counts.field_add += 3
        y_win = (slope_win * (x1 - x_win) - y1) % p
        neg_y = p - y_win
        if y_win <= neg_y:
            canon_pt = (cx_win, y_win)
            u_canon = endo.lams[orb_idx]
        else:
            canon_pt = (cx_win, neg_y)
            u_canon = (-endo.lams[orb_idx]) % order
        results[idx] = (canon_pt, u_canon, sign)
    return results


def sota_aut6_solve(
    curve: Curve,
    order: int,
    generator: tuple[int, int],
    target: tuple[int, int],
    endo: EndomorphismParams,
    seed: int,
    variant: str = "sota_dp_aut6",
    herd_size: int = 8,
    branches: int = 16,
    max_rounds: int | None = None,
) -> dict:
    """Solve ECDLP on a j = 0 curve via batched SOTA-style aut6 DP walk.

    Variants:
    - `sota_dp_aut6`: `herd_size` parallel walkers sharing Montgomery batched inversion,
      `2`-`scalar_mul` incremental `16`-branch basis, and `6`-step history doubling escapes.
    - `sota_plus_aut6`: same setup + batched inversion, plus `c = 2` shared-denominator
      `{cp + R, cp - R}` canonical-`x` lookahead.
    """
    if variant not in ("sota_dp_aut6", "sota_plus_aut6"):
        raise ValueError(f"unsupported variant: {variant}")
    if order <= 3 or not is_prime(order) or order % 3 != 1:
        raise ValueError(f"expected prime order == 1 (mod 3), got {order}")
    if curve.a != 0 or curve.p % 3 != 1:
        raise ValueError("aut6 requires j = 0 curve (a = 0, p == 1 mod 3)")
    if target is None:
        raise ValueError("expected nonidentity target point")
    if herd_size < 1:
        raise ValueError("herd_size must be >= 1")

    ic = InstrumentedCurve(curve)
    p = curve.p
    rng = random.Random(seed)

    setup_start = ic.counts.copy()
    step_pts, step_a, step_b = _build_incremental_basis(
        ic, order, generator, target, rng, branches=branches
    )
    setup_counts = ic.counts.delta_since(setup_start)

    search_start = ic.counts.copy()
    dp_mod = max(4, int((order / 6) ** 0.25) // max(1, isqrt(herd_size)))
    max_trail_len = max(64, 16 * dp_mod)
    dp_table: dict[Point, tuple[int, int]] = {}
    walk_steps = 0
    batch_rounds = 0
    escapes = 0
    retries = 0

    def spawn_walker() -> tuple[Point, int, int]:
        na = rng.randrange(order)
        nb = rng.randrange(order)
        npt = ic.add(ic.scalar_mul(na, generator), ic.scalar_mul(nb, target))
        ncp, nu = canonicalize_point(npt, p, order, "aut6", endo, ic.counts)
        return ncp, (nu * na) % order, (nu * nb) % order

    def spawn_herd() -> list[tuple[Point, int, int]]:
        a0 = rng.randrange(order)
        b0 = rng.randrange(order)
        p0 = ic.add(ic.scalar_mul(a0, generator), ic.scalar_mul(b0, target))
        herd: list[tuple[Point, int, int]] = []
        cur_p, cur_a, cur_b = p0, a0, b0
        for w in range(herd_size):
            if w > 0:
                bi = (w * 3) % branches
                cur_p = ic.add(cur_p, step_pts[bi])
                cur_a = (cur_a + step_a[bi]) % order
                cur_b = (cur_b + step_b[bi]) % order
            cp, u = canonicalize_point(cur_p, p, order, "aut6", endo, ic.counts)
            herd.append((cp, (u * cur_a) % order, (u * cur_b) % order))
        return herd

    herd = spawn_herd()
    recent_hist: list[list[Point]] = [[] for _ in range(herd_size)]
    trail_lens: list[int] = [0] * herd_size
    round_cap = max_rounds or max(256, (64 * isqrt(order)) // max(1, herd_size))

    for _ in range(round_cap):
        batch_rounds += 1
        # Check distinguished points and cycles across the herd.
        escape_indices: list[int] = []
        normal_indices: list[int] = []
        normal_pairs: list[tuple[Point, Point]] = []
        normal_branches: list[int] = []

        for w in range(herd_size):
            cp, a, b = herd[w]
            if cp is not None and cp[0] % dp_mod == 0:
                prev_entry = dp_table.get(cp)
                if prev_entry is not None:
                    pa, pb = prev_entry
                    db = (pb - b) % order
                    if db != 0:
                        recovered = ((a - pa) * pow(db, -1, order)) % order
                        search_counts = ic.counts.delta_since(search_start)
                        if scalar_mul(curve, recovered, generator) != target:
                            raise ValueError(f"{variant} scalar_mul verification failed")
                        return dict(
                            recovered_scalar=recovered,
                            verified=True,
                            variant=variant,
                            herd_size=herd_size,
                            dp_mod=dp_mod,
                            dp_stored=len(dp_table),
                            walk_steps=walk_steps,
                            batch_rounds=batch_rounds,
                            escapes=escapes,
                            retries=retries,
                            setup_counts=setup_counts.to_dict(),
                            search_counts=search_counts.to_dict(),
                            total_counts=ic.counts.to_dict(),
                            mul_equiv_setup=mul_equiv_ops(setup_counts, p),
                            mul_equiv_search=mul_equiv_ops(search_counts, p),
                            mul_equiv_total=mul_equiv_ops(ic.counts, p),
                        )
                    # Degenerate collision: respawn only this walker, keep dp_table.
                    retries += 1
                    herd[w] = spawn_walker()
                    recent_hist[w] = []
                    trail_lens[w] = 0
                    cp, a, b = herd[w]
                else:
                    dp_table[cp] = (a, b)

            if trail_lens[w] >= max_trail_len:
                retries += 1
                herd[w] = spawn_walker()
                recent_hist[w] = []
                trail_lens[w] = 0
                cp, a, b = herd[w]

            if cp in recent_hist[w]:
                escapes += 1
                escape_indices.append(w)
            else:
                recent_hist[w].append(cp)
                if len(recent_hist[w]) > 6:
                    recent_hist[w].pop(0)
                br = 0 if cp is None else cp[0] % branches
                normal_indices.append(w)
                normal_pairs.append((cp, step_pts[br]))
                normal_branches.append(br)

        # Advance escaping walkers individually (doubling 2*cp).
        for w in escape_indices:
            cp, a, b = herd[w]
            nxt = ic.add(cp, cp)
            ncp, nu = canonicalize_point(nxt, p, order, "aut6", endo, ic.counts)
            herd[w] = (ncp, (nu * 2 * a) % order, (nu * 2 * b) % order)
            trail_lens[w] += 1
            walk_steps += 1

        # Advance normal walkers in one batched inversion pass.
        if normal_indices:
            if variant == "sota_dp_aut6":
                nxt_pts = batch_affine_add(ic, normal_pairs)
                for idx_pos, w in enumerate(normal_indices):
                    _, a, b = herd[w]
                    br = normal_branches[idx_pos]
                    ncp, nu = canonicalize_point(nxt_pts[idx_pos], p, order, "aut6", endo, ic.counts)
                    herd[w] = (
                        ncp,
                        (nu * (a + step_a[br])) % order,
                        (nu * (b + step_b[br])) % order,
                    )
                    trail_lens[w] += 1
                    walk_steps += 1
            else:
                # sota_plus_aut6: evaluate both cp + R and cp - R and keep canonical-x winner.
                look_inputs = [
                    (herd[w][0], step_pts[br])  # type: ignore[misc]
                    for w, br in zip(normal_indices, normal_branches)
                    if herd[w][0] is not None
                ]
                none_walkers = [
                    (pos, w, normal_branches[pos])
                    for pos, w in enumerate(normal_indices)
                    if herd[w][0] is None
                ]
                active_positions = [
                    (pos, w, normal_branches[pos])
                    for pos, w in enumerate(normal_indices)
                    if herd[w][0] is not None
                ]
                for _, w, br in none_walkers:
                    _, a, b = herd[w]
                    ncp, nu = canonicalize_point(step_pts[br], p, order, "aut6", endo, ic.counts)
                    herd[w] = (
                        ncp,
                        (nu * (a + step_a[br])) % order,
                        (nu * (b + step_b[br])) % order,
                    )
                    trail_lens[w] += 1
                    walk_steps += 1
                if look_inputs:
                    step_outcomes = batch_aut6_lookahead_step(ic, look_inputs, endo, order)
                    for (_, w, br), (ncp, nu, sign) in zip(active_positions, step_outcomes):
                        _, a, b = herd[w]
                        herd[w] = (
                            ncp,
                            (nu * (a + sign * step_a[br])) % order,
                            (nu * (b + sign * step_b[br])) % order,
                        )
                        trail_lens[w] += 1
                        walk_steps += 1

    raise RuntimeError(f"{variant} failed after {round_cap} rounds on order {order}")
