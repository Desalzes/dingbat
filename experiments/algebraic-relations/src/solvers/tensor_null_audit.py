"""Boolean linking-tensor GF(2) kernel witnesses, Aut6 3k-corank mechanism, and null-model calibration."""
from functools import lru_cache
import math
import random
import statistics

from src.curve.tiny import Curve
from src.relations.rank_validation import CurveData
from src.solvers.endomorphism import EndomorphismParams
from src.solvers.modular_rank import scalar_mul
from src.solvers.tensor_contraction import _roots_in_fp, gf2_rank_from_masks


@lru_cache(maxsize=32)
def _anf_masks(num_bits: int) -> tuple[tuple[int, ...], tuple[int, ...]]:
    """Precompute periodic bit-0 masks and per-Hamming-weight masks for 2^num_bits ANF."""
    size = 1 << num_bits
    full_mask = (1 << size) - 1
    even_masks: list[int] = []
    for bit in range(num_bits):
        step = 1 << bit
        period = 2 * step
        m = (1 << step) - 1
        w = period
        while w < size:
            m |= m << w
            w <<= 1
        even_masks.append(m & full_mask)

    deg_masks = [0] * (num_bits + 1)
    for idx in range(size):
        deg_masks[idx.bit_count()] |= 1 << idx
    return tuple(even_masks), tuple(deg_masks)


def fast_boolean_anf_stats(truth_mask: int, num_bits: int) -> tuple[int, int]:
    """Compute exact (max_algebraic_degree, monomial_count) over F_2^num_bits via packed Mobius XOR."""
    size = 1 << num_bits
    if truth_mask < 0 or truth_mask >= (1 << size):
        raise ValueError(f"truth_mask out of range for {num_bits} bits")
    even_masks, deg_masks = _anf_masks(num_bits)
    anf = truth_mask
    for bit in range(num_bits):
        anf ^= (anf & even_masks[bit]) << (1 << bit)
    monomials = anf.bit_count()
    max_deg = 0
    for deg in range(num_bits, 0, -1):
        if anf & deg_masks[deg]:
            max_deg = deg
            break
    return max_deg, monomials


def gf2_left_kernel_basis(row_masks: list[int]) -> list[int]:
    """Return an F_2 basis of {v in F_2^m : XOR_{i in supp(v)} row_masks[i] == 0} as row bitmasks."""
    pivots: dict[int, tuple[int, int]] = {}
    kernel: list[int] = []
    for idx, mask in enumerate(row_masks):
        cur = mask
        comb = 1 << idx
        while cur:
            pivot_bit = cur.bit_length() - 1
            entry = pivots.get(pivot_bit)
            if entry is not None:
                p_mask, p_comb = entry
                cur ^= p_mask
                comb ^= p_comb
            else:
                pivots[pivot_bit] = (cur, comb)
                break
        else:
            kernel.append(comb)
    return kernel


def verify_gf2_kernel_basis(row_masks: list[int], kernel_masks: list[int]) -> bool:
    """Verify every kernel vector annihilates row_masks, vectors are independent, and rank + nullity == m."""
    for kmask in kernel_masks:
        acc = 0
        tmp = kmask
        while tmp:
            lsb = tmp & -tmp
            row_idx = lsb.bit_length() - 1
            if row_idx >= len(row_masks):
                return False
            acc ^= row_masks[row_idx]
            tmp ^= lsb
        if acc != 0:
            return False
    if gf2_rank_from_masks(kernel_masks) != len(kernel_masks):
        return False
    return gf2_rank_from_masks(row_masks) + len(kernel_masks) == len(row_masks)


def s3_linking_matrix_details(curve: Curve, xs: list[int] | tuple[int, ...]) -> dict:
    """Build exact S_3 linking matrix row masks, active columns, row weights, and GF(2) kernel."""
    p = curve.p
    a, b = curve.a, curve.b
    sqrt_table = {(y * y) % p: y for y in range(p)}

    pairs: list[tuple[int, int]] = []
    row_masks: list[int] = []
    diag_weights: list[int] = []
    off_weights: list[int] = []
    active_union = 0

    m = len(xs)
    for i in range(m):
        xi = xs[i]
        for j in range(i, m):
            roots = _roots_in_fp(p, a, b, xi, xs[j], sqrt_table)
            mask = 0
            for root in roots:
                mask |= 1 << root
            pairs.append((i, j))
            row_masks.append(mask)
            active_union |= mask
            w = len(roots)
            if i == j:
                diag_weights.append(w)
            else:
                off_weights.append(w)

    kernel_masks = gf2_left_kernel_basis(row_masks)
    if not verify_gf2_kernel_basis(row_masks, kernel_masks):
        raise AssertionError("GF(2) kernel basis verification failed")

    anf_bits = (p - 1).bit_length()
    anf_max_deg, anf_monomials = fast_boolean_anf_stats(active_union, anf_bits)

    return dict(
        p=p,
        base_size=m,
        pair_count=len(pairs),
        active_linking_coords=active_union.bit_count(),
        gf2_rank=len(row_masks) - len(kernel_masks),
        corank=len(kernel_masks),
        anf_bits=anf_bits,
        anf_max_degree=anf_max_deg,
        anf_monomials=anf_monomials,
        anf_full_monomial_space=1 << anf_bits,
        diag_weights=diag_weights,
        off_weights=off_weights,
        row_masks=row_masks,
        kernel_masks=kernel_masks,
    )


def _mean_std(vals: list[float | int]) -> tuple[float, float]:
    mean_v = statistics.mean(vals)
    std_v = statistics.stdev(vals) if len(vals) > 1 else 0.0
    return mean_v, std_v


def audit_tensor_null_models(
    curve: Curve,
    xs: list[int] | tuple[int, ...],
    num_trials: int = 200,
    seed: int = 20261117,
) -> dict:
    """Calibrate S_3 GF(2) rank and Boolean ANF stats against dense, sparse-matched, and random-indicator nulls."""
    if num_trials < 2:
        raise ValueError(f"expected num_trials >= 2, got {num_trials}")
    obs = s3_linking_matrix_details(curve, xs)
    p = obs["p"]
    pair_count = obs["pair_count"]
    active_cols = obs["active_linking_coords"]
    anf_bits = obs["anf_bits"]
    diag_weights = obs["diag_weights"]
    off_weights = obs["off_weights"]

    rng = random.Random(seed)
    dense_ranks: list[int] = []
    sparse_ranks: list[int] = []
    null_anf_degs: list[int] = []
    null_anf_monos: list[int] = []

    col_indices = list(range(active_cols))
    fp_indices = list(range(p))

    for _ in range(num_trials):
        # 1. Dense Bernoulli(1/2) matrix of shape pair_count x active_cols.
        d_rows = [rng.getrandbits(active_cols) for _ in range(pair_count)]
        dense_ranks.append(gf2_rank_from_masks(d_rows))

        # 2. Matched-row-weight sparse binary matrix on active_cols columns.
        s_rows: list[int] = []
        for w in diag_weights:
            mask = 0
            if w > 0:
                for col in rng.sample(col_indices, min(w, active_cols)):
                    mask |= 1 << col
            s_rows.append(mask)
        for w in off_weights:
            mask = 0
            if w > 0:
                for col in rng.sample(col_indices, min(w, active_cols)):
                    mask |= 1 << col
            s_rows.append(mask)
        sparse_ranks.append(gf2_rank_from_masks(s_rows))

        # 3. Random indicator subset of size active_cols supported inside [0, p).
        ind_mask = 0
        for idx in rng.sample(fp_indices, active_cols):
            ind_mask |= 1 << idx
        deg, monos = fast_boolean_anf_stats(ind_mask, anf_bits)
        null_anf_degs.append(deg)
        null_anf_monos.append(monos)

    dense_mean, dense_std = _mean_std(dense_ranks)
    sparse_mean, sparse_std = _mean_std(sparse_ranks)
    deg_mean, deg_std = _mean_std(null_anf_degs)
    mono_mean, mono_std = _mean_std(null_anf_monos)
    mono_z = (
        (obs["anf_monomials"] - mono_mean) / mono_std
        if mono_std > 0
        else 0.0
    )
    sparse_rank_z = (
        (obs["gf2_rank"] - sparse_mean) / sparse_std
        if sparse_std > 0
        else 0.0
    )

    return dict(
        p=p,
        base_size=obs["base_size"],
        pair_count=pair_count,
        active_linking_coords=active_cols,
        num_trials=num_trials,
        obs_gf2_rank=obs["gf2_rank"],
        obs_corank=obs["corank"],
        obs_anf_bits=anf_bits,
        obs_anf_max_degree=obs["anf_max_degree"],
        obs_anf_monomials=obs["anf_monomials"],
        dense_rank_mean=round(dense_mean, 4),
        dense_rank_std=round(dense_std, 4),
        dense_rank_full_frac=sum(r == pair_count for r in dense_ranks) / num_trials,
        sparse_rank_mean=round(sparse_mean, 4),
        sparse_rank_std=round(sparse_std, 4),
        sparse_rank_min=min(sparse_ranks),
        sparse_rank_max=max(sparse_ranks),
        sparse_rank_full_frac=sum(r == pair_count for r in sparse_ranks) / num_trials,
        sparse_rank_z=round(sparse_rank_z, 3),
        null_anf_deg_mean=round(deg_mean, 4),
        null_anf_deg_min=min(null_anf_degs),
        null_anf_deg_max=max(null_anf_degs),
        null_anf_mono_mean=round(mono_mean, 2),
        null_anf_mono_std=round(mono_std, 2),
        null_anf_mono_z=round(mono_z, 3),
        null_anf_mono_percentile=round(
            sum(m <= obs["anf_monomials"] for m in null_anf_monos) / num_trials, 4
        ),
    )


def _select_aut6_reps(
    curve_data: CurveData,
    endo: EndomorphismParams,
    base_size: int,
    seed: int,
) -> list[int]:
    """Select base_size Aut6-distinct x-representatives excluding G's Aut6 orbit."""
    p = curve_data.curve.p
    w = endo.omega
    w2 = (w * w) % p
    g_orbit = {
        curve_data.generator[0],
        (w * curve_data.generator[0]) % p,
        (w2 * curve_data.generator[0]) % p,
    }
    candidates = sorted(
        {
            min(x, (w * x) % p, (w2 * x) % p)
            for x in curve_data.reps
            if x not in g_orbit
        }
    )
    if len(candidates) < base_size:
        raise ValueError(f"insufficient Aut6 orbits ({len(candidates)}) for base_size={base_size}")
    rng = random.Random(seed)
    return sorted(rng.sample(candidates, base_size))


def close_under_aut6(xs: list[int] | tuple[int, ...], endo: EndomorphismParams, p: int) -> list[int]:
    """Expand x-coordinates to their Aut6 closure {x, omega*x, omega^2*x}."""
    w = endo.omega
    w2 = (w * w) % p
    closed: list[int] = []
    seen: set[int] = set()
    for x in xs:
        for mx in (x, (w * x) % p, (w2 * x) % p):
            if mx not in seen:
                seen.add(mx)
                closed.append(mx)
    return closed


def audit_aut6_corank_mechanism(
    curve: Curve,
    order: int,
    generator: tuple[int, int],
    curve_data: CurveData,
    endo: EndomorphismParams,
    base_size: int,
    seeds: list[int],
) -> dict:
    """Measure Aut6-closed F_2 corank distribution across seeds and verify kernel witnesses."""
    p = curve.p
    coranks: list[int] = []
    non_mult3 = 0
    orbit_count = (order - 1) // 6
    pair_orbits_choose2 = math.comb(base_size, 2)

    for s in seeds:
        reps = _select_aut6_reps(curve_data, endo, base_size, s)
        closed = close_under_aut6(reps, endo, p)
        details = s3_linking_matrix_details(curve, closed)
        corank = details["corank"]
        coranks.append(corank)
        if corank % 3 != 0:
            non_mult3 += 1

    hist: dict[int, int] = {}
    for c in coranks:
        hist[c] = hist.get(c, 0) + 1

    return dict(
        p=p,
        order=order,
        base_size=base_size,
        closed_size=3 * base_size,
        pair_count=3 * base_size * (3 * base_size + 1) // 2,
        num_seeds=len(seeds),
        nonzero_corank_seeds=sum(c > 0 for c in coranks),
        nonzero_fraction=round(sum(c > 0 for c in coranks) / len(seeds), 4),
        approx_collision_rate=round(min(1.0, pair_orbits_choose2 / max(1, orbit_count)), 4),
        non_mult3_coranks=non_mult3,
        corank_histogram={str(k): hist[k] for k in sorted(hist)},
    )


def verify_planted_aut6_corank(
    curve: Curve,
    order: int,
    generator: tuple[int, int],
    endo: EndomorphismParams,
) -> dict:
    """Construct Q = (-2*lam - 1)*G on any j=0 curve and verify Aut6 closure forces corank >= 3."""
    p = curve.p
    k_q = (-2 * endo.lam - 1) % order
    q_pt = scalar_mul(curve, k_q, generator)
    if q_pt is None or q_pt[0] == generator[0]:
        raise ValueError("degenerate planted Q point")
    closed = close_under_aut6([generator[0], q_pt[0]], endo, p)
    details = s3_linking_matrix_details(curve, closed)
    if details["corank"] < 3 or details["corank"] % 3 != 0:
        raise AssertionError(
            f"expected planted 2-orbit Aut6 corank >= 3 (multiple of 3), got {details['corank']}"
        )
    return dict(
        p=p,
        order=order,
        g_x=generator[0],
        q_x=q_pt[0],
        closed_size=len(closed),
        pair_count=details["pair_count"],
        active_linking_coords=details["active_linking_coords"],
        gf2_rank=details["gf2_rank"],
        corank=details["corank"],
        kernel_verified=True,
    )
