"""Measure modular rank and relative-log recovery across all rational factor bases."""
import argparse
import itertools
import json
from pathlib import Path

from benchmarks.factor_base_census import verified_targets
from src.curve.tiny import Curve
from src.solvers.modular_rank import (
    collision_matrix,
    pure_three_point_matrix,
    recover_relative_logs,
    rref_mod,
    scalar_mul,
    sparse_pair_to_dense,
)


def verify_base_logs(curve, base, logs):
    """Verify recovered relative logs d_i satisfy d_i * P_0 == P_i on the curve."""
    if logs is None:
        return False
    points = list(base.values())
    p0 = points[0]
    return all(scalar_mul(curve, scalar, p0) == pt for scalar, pt in zip(logs, points))


def verify_covered_targets(curve, n, base, base_logs, target_pairs):
    """Verify every covered canonical target's recovered log via scalar multiplication."""
    base_index = {x: idx for idx, x in enumerate(base)}
    p0 = next(iter(base.values()))
    for target, pairs in target_pairs.items():
        for pair in pairs:
            vec = sparse_pair_to_dense(pair, base, base_index)
            t_log = sum(c * d for c, d in zip(vec, base_logs)) % n
            if scalar_mul(curve, t_log, p0) != target:
                raise ValueError(f"target log verification failed for {target}")


def analyze_base(curve, n, base, canonical_targets):
    size = len(base)
    pure_raw, pure_unique = pure_three_point_matrix(curve, base)
    _, pure_pivots = rref_mod(pure_unique, n, size)
    pure_rank = len(pure_pivots)
    pure_logs = recover_relative_logs(pure_unique, n, size)
    if pure_rank == size - 1 and not verify_base_logs(curve, base, pure_logs):
        raise ValueError(f"pure 3-point log verification failed for {curve}, {list(base)}")

    coll_raw, coll_unique, target_pairs = collision_matrix(curve, base, canonical_targets)
    _, coll_pivots = rref_mod(coll_unique, n, size)
    coll_rank = len(coll_pivots)
    coll_logs = recover_relative_logs(coll_unique, n, size)
    if coll_rank == size - 1:
        if not verify_base_logs(curve, base, coll_logs):
            raise ValueError(f"collision log verification failed for {curve}, {list(base)}")
        verify_covered_targets(curve, n, base, coll_logs, target_pairs)

    return dict(
        p=curve.p,
        order=n,
        base=list(base),
        base_size=size,
        target_rank=size - 1,
        pure_3pt=dict(
            raw_rows=len(pure_raw),
            unique_rows=len(pure_unique),
            zero_rows_mod_n=sum(all(v % n == 0 for v in row) for row in pure_raw),
            rank=pure_rank,
            full_rank=(pure_rank == size - 1),
        ),
        collision_2pt=dict(
            raw_rows=len(coll_raw),
            unique_rows=len(coll_unique),
            zero_rows_mod_n=sum(all(v % n == 0 for v in row) for row in coll_raw),
            rank=coll_rank,
            full_rank=(coll_rank == size - 1),
            covered_sign_classes=sum(bool(pairs) for pairs in target_pairs.values()),
        ),
    )


def census(fixture):
    curve = Curve(fixture["p"], fixture["a"], fixture["b"])
    n = fixture["order"]
    targets = verified_targets(curve, n, tuple(fixture["generator"]))
    reps = {x: (x, y) for x, y in targets if y < curve.p - y}
    canonical_targets = list(reps.values())
    for size in range(1, len(reps) + 1):
        for base_xs in itertools.combinations(reps, size):
            base = {x: reps[x] for x in base_xs}
            yield analyze_base(curve, n, base, canonical_targets)


def summarize(records):
    n = records[0]["order"]
    size = records[0]["base_size"]
    pure_ranks = [r["pure_3pt"]["rank"] for r in records]
    coll_ranks = [r["collision_2pt"]["rank"] for r in records]
    return dict(
        order=n,
        base_size=size,
        bases=len(records),
        target_rank=size - 1,
        pure_3pt=dict(
            rank_range=[min(pure_ranks), max(pure_ranks)],
            full_rank_bases=sum(r["pure_3pt"]["full_rank"] for r in records),
            total_raw_rows=sum(r["pure_3pt"]["raw_rows"] for r in records),
            total_unique_rows=sum(r["pure_3pt"]["unique_rows"] for r in records),
        ),
        collision_2pt=dict(
            rank_range=[min(coll_ranks), max(coll_ranks)],
            full_rank_bases=sum(r["collision_2pt"]["full_rank"] for r in records),
            total_raw_rows=sum(r["collision_2pt"]["raw_rows"] for r in records),
            total_unique_rows=sum(r["collision_2pt"]["unique_rows"] for r in records),
            total_zero_rows=sum(r["collision_2pt"]["zero_rows_mod_n"] for r in records),
        ),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/factor-bases.json"))
    parser.add_argument("--rows", type=argparse.FileType("w"))
    args = parser.parse_args()
    for fixture in json.loads(args.config.read_text()):
        for _, batch_iter in itertools.groupby(census(fixture), key=lambda r: r["base_size"]):
            batch = list(batch_iter)
            if args.rows:
                for row in batch:
                    print(json.dumps(row, separators=(",", ":")), file=args.rows)
            print(json.dumps(summarize(batch)))


if __name__ == "__main__":
    main()
