"""Certificate-guided Sidon (B2) and hybrid chain-Sidon factor-base selectors."""
from math import isqrt
import random

from src.curve.ops import InstrumentedCurve
from src.curve.tiny import Curve
from src.relations.two_point import negate


def analyze_base_2sums(
    curve: Curve,
    reps: dict[int, tuple[int, int]],
    base_xs: tuple[int, ...] | list[int],
) -> dict:
    """Compute exact canonical two-point sum-set and Sidon collision metrics."""
    if not base_xs:
        raise ValueError("expected nonempty factor base")
    xs = list(base_xs)
    if len(set(xs)) != len(xs):
        raise ValueError("factor base contains duplicate x-coordinates")
    for x in xs:
        if x not in reps:
            raise ValueError(f"x={x} is not a canonical curve representative")

    p = curve.p
    m = len(xs)
    sum_counts: dict[int, int] = {}
    identity_hits = 0
    for i in range(m):
        pi = reps[xs[i]]
        dbl = curve.add(pi, pi)
        if dbl is None:
            identity_hits += 1
        else:
            sum_counts[dbl[0]] = sum_counts.get(dbl[0], 0) + 1
        for j in range(i + 1, m):
            pj = reps[xs[j]]
            for signed_pj in (pj, negate(p, pj)):
                res = curve.add(pi, signed_pj)
                if res is None:
                    identity_hits += 1
                else:
                    sum_counts[res[0]] = sum_counts.get(res[0], 0) + 1

    emitted_sums = sum(sum_counts.values())
    distinct_canon_sums = len(sum_counts)
    max_pair_sums = m * m
    return dict(
        base_size=m,
        max_pair_sums=max_pair_sums,
        emitted_sums=emitted_sums,
        identity_hits=identity_hits,
        distinct_canon_sums=distinct_canon_sums,
        signed_coverage=2 * distinct_canon_sums,
        pair_collisions=emitted_sums - distinct_canon_sums,
        multi_hit_targets=sum(1 for count in sum_counts.values() if count >= 2),
        is_exact_sidon=(distinct_canon_sums == max_pair_sums and identity_hits == 0),
        coverage_efficiency=distinct_canon_sums / max_pair_sums,
    )


def _candidate_2sum_xs(
    ic: InstrumentedCurve,
    reps: dict[int, tuple[int, int]],
    cand_x: int,
    chosen: list[int],
) -> list[int]:
    """Compute canonical x-coordinates of 2*cand and cand +- chosen[i]."""
    p = ic.curve.p
    pc = reps[cand_x]
    out: list[int] = []
    dbl = ic.add(pc, pc)
    if dbl is not None:
        out.append(dbl[0])
    for bx in chosen:
        pb = reps[bx]
        for pt in (ic.add(pc, pb), ic.add(pc, negate(p, pb))):
            if pt is not None:
                out.append(pt[0])
    return out


def _sidon_fill(
    ic: InstrumentedCurve,
    reps: dict[int, tuple[int, int]],
    chosen: list[int],
    seen_sum_xs: set[int],
    remaining_pool: list[int],
    target_size: int,
    candidate_budget: int,
) -> tuple[int, int]:
    """Greedily extend chosen to target_size by minimizing new 2-sum collisions."""
    candidates_tested = 0
    early_exits = 0
    cursor = 0

    while len(chosen) < target_size:
        pool_len = len(remaining_pool)
        trials = min(candidate_budget, pool_len)
        expected_new = 2 * len(chosen) + 1
        best_x = None
        best_coll = expected_new + 1
        best_new_set: set[int] = set()
        best_pos = 0

        for offset in range(trials):
            pos = (cursor + offset) % pool_len
            cand = remaining_pool[pos]
            candidates_tested += 1
            new_xs = _candidate_2sum_xs(ic, reps, cand, chosen)
            new_distinct = set(new_xs) - seen_sum_xs
            coll = expected_new - len(new_distinct)
            if coll < best_coll:
                best_coll = coll
                best_x = cand
                best_new_set = new_distinct
                best_pos = pos
                if coll == 0:
                    early_exits += 1
                    break

        assert best_x is not None
        chosen.append(best_x)
        seen_sum_xs.update(best_new_set)
        remaining_pool.pop(best_pos)
        if remaining_pool:
            cursor = best_pos % len(remaining_pool)

    return candidates_tested, early_exits


def select_sidon_greedy(
    curve: Curve,
    reps: dict[int, tuple[int, int]],
    generator_x: int,
    size: int,
    seed: int,
    candidate_budget: int = 16,
    include_generator: bool = False,
) -> dict:
    """Select an instrumented greedy Sidon (B2) factor base maximizing 2-sum coverage."""
    if candidate_budget < 1:
        raise ValueError(f"candidate_budget must be >= 1, got {candidate_budget}")
    pool = [x for x in sorted(reps) if include_generator or x != generator_x]
    if not 1 <= size <= len(pool):
        raise ValueError(f"invalid base size {size} for pool of size {len(pool)}")

    rng = random.Random(seed)
    rng.shuffle(pool)
    ic = InstrumentedCurve(curve)
    chosen: list[int] = []
    seen_sum_xs: set[int] = set()
    candidates_tested, early_exits = _sidon_fill(
        ic, reps, chosen, seen_sum_xs, pool, size, candidate_budget
    )
    base_xs = tuple(sorted(chosen))
    cert = analyze_base_2sums(curve, reps, base_xs)
    return dict(
        selector="sidon_greedy",
        base_xs=base_xs,
        candidate_budget=candidate_budget,
        candidates_tested=candidates_tested,
        early_exits=early_exits,
        selection_counts=ic.counts.to_dict(),
        certificate=cert,
    )


def select_hybrid_chain_sidon(
    curve: Curve,
    reps: dict[int, tuple[int, int]],
    generator_x: int,
    size: int,
    seed: int,
    chain_len: int | None = None,
    candidate_budget: int = 16,
    include_generator: bool = False,
) -> dict:
    """Select a short arithmetic-chain prefix (for rank closure) plus a Sidon tail."""
    if candidate_budget < 1:
        raise ValueError(f"candidate_budget must be >= 1, got {candidate_budget}")
    pool = [x for x in sorted(reps) if include_generator or x != generator_x]
    if not 1 <= size <= len(pool):
        raise ValueError(f"invalid base size {size} for pool of size {len(pool)}")

    c_len = min(size, chain_len if chain_len is not None else max(2, isqrt(size)))
    rng = random.Random(seed)
    rng.shuffle(pool)
    ic = InstrumentedCurve(curve)

    chosen: list[int] = []
    chosen_set: set[int] = set()
    for start_x in pool:
        chain: list[int] = [start_x]
        chain_set = {start_x}
        q_pt = reps[start_x]
        cur = q_pt
        ok = True
        for _ in range(1, c_len):
            cur = ic.add(cur, q_pt)
            if cur is None or (not include_generator and cur[0] == generator_x) or cur[0] in chain_set:
                ok = False
                break
            chain.append(cur[0])
            chain_set.add(cur[0])
        if ok:
            chosen = chain
            chosen_set = chain_set
            break

    if not chosen:
        chosen = [pool[0]]
        chosen_set = {pool[0]}
        c_len = 1

    seen_sum_xs: set[int] = set()
    for idx in range(len(chosen)):
        seen_sum_xs.update(_candidate_2sum_xs(ic, reps, chosen[idx], chosen[:idx]))

    remaining_pool = [x for x in pool if x not in chosen_set]
    candidates_tested, early_exits = _sidon_fill(
        ic, reps, chosen, seen_sum_xs, remaining_pool, size, candidate_budget
    )
    base_xs = tuple(sorted(chosen))
    cert = analyze_base_2sums(curve, reps, base_xs)
    return dict(
        selector="hybrid_chain_sidon",
        base_xs=base_xs,
        chain_len=c_len,
        candidate_budget=candidate_budget,
        candidates_tested=candidates_tested,
        early_exits=early_exits,
        selection_counts=ic.counts.to_dict(),
        certificate=cert,
    )
