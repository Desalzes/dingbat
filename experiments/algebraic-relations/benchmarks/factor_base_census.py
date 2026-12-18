"""Enumerate all nonempty rational x-factor bases on the configured tiny curves."""
import argparse
import itertools
import json
import platform
import time
import tracemalloc
from math import isqrt
from pathlib import Path

from src.curve.tiny import Curve
from src.relations.two_point import addition_relations, negate, polynomial_relations


def verified_targets(curve, order, generator):
    """Check the entire orbit against brute-force affine point enumeration."""
    if order <= 2 or any(order % divisor == 0 for divisor in range(2, isqrt(order) + 1)):
        raise ValueError(f"expected an odd prime group order, got {order}")
    points = set(curve.affine_points())
    if len(points) + 1 != order or generator not in points:
        raise ValueError(f"invalid order or generator for {curve}")
    orbit = {None}
    target = generator
    while target not in orbit:
        orbit.add(target)
        target = curve.add(target, generator)
    if target is not None or orbit != points | {None}:
        raise ValueError(f"generator orbit mismatch for {curve}")
    return sorted(points)


def expand_targets(p, representative_rows):
    full = dict(representative_rows)
    for target, pairs in representative_rows.items():
        full[negate(p, target)] = {
            tuple(sorted(negate(p, point) for point in pair)) for pair in pairs
        }
    return full


def coefficient_row(pair, representatives):
    """Sparse row for the right side of T = sum of signed base points."""
    coefficients = {}
    for x, y in pair:
        coefficient = 1 if (x, y) == representatives[x] else -1
        coefficients[x] = coefficients.get(x, 0) + coefficient
    return sorted((x, coefficient) for x, coefficient in coefficients.items() if coefficient)


def run_collector(collector, curve, base, targets, profile):
    if not profile:
        return collector(curve, base, targets)
    tracemalloc.start()
    start = time.perf_counter_ns()
    rows, work = collector(curve, base, targets)
    work["elapsed_ns"] = time.perf_counter_ns() - start
    work["peak_traced_bytes"] = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return rows, work


def census(fixture, profile=False):
    curve = Curve(fixture["p"], fixture["a"], fixture["b"])
    n = fixture["order"]
    targets = verified_targets(curve, n, tuple(fixture["generator"]))
    if any(y == 0 for _, y in targets):
        raise ValueError("expected a group without affine 2-torsion")
    reps = {x: (x, y) for x, y in targets if y < curve.p - y}
    canonical_targets = list(reps.values())
    for size in range(1, len(reps) + 1):
        for base_xs in itertools.combinations(reps, size):
            base = {x: reps[x] for x in base_xs}
            roots, poly_work = run_collector(
                polynomial_relations, curve, base, canonical_targets, profile)
            direct, direct_work = run_collector(
                addition_relations, curve, base, canonical_targets, profile)
            if roots != direct:
                raise ValueError(f"collector mismatch for {curve}, {base_xs}")
            rows = expand_targets(curve.p, roots)
            target_rows = []
            for target in targets:
                pairs = sorted(rows[target])
                coefficients = [coefficient_row(pair, base) for pair in pairs]
                target_rows.append(dict(
                    target=target,
                    signed_ordered_count=sum(1 if left == right else 2 for left, right in pairs),
                    unordered_signed_pairs=pairs,
                    coefficient_rows=coefficients,
                ))
            if (sum(row["signed_ordered_count"] for row in target_rows) != 2 * size * (2 * size - 1)
                    or sum(len(row["coefficient_rows"]) for row in target_rows) != 2 * size**2):
                raise ValueError(f"representation count mismatch for {curve}, {base_xs}")
            covered = sum(bool(row["coefficient_rows"]) for row in target_rows)
            yield dict(p=curve.p, order=n, base=base_xs, covered_targets=covered,
                       polynomial=poly_work, direct=direct_work, targets=target_rows)


def summarize(records):
    covered = [row["covered_targets"] for row in records]
    target_rows = [target for row in records for target in row["targets"]]
    signed_ordered = sum(row["signed_ordered_count"] for row in target_rows)
    normalized = sum(len(row["coefficient_rows"]) for row in target_rows)
    polynomial = [row["polynomial"] for row in records]
    direct = [row["direct"] for row in records]
    size = len(records[0]["base"])
    total_covered = sum(covered)
    direct_calls = sum(row["additions"] + row["doublings"] for row in direct)
    s3_calls = sum(row["s3_evaluations"] for row in polynomial)
    lifts = sum(row["lift_secants"] + row["lift_tangents"] for row in polynomial)
    result = dict(
        order=records[0]["order"], base_size=size, bases=len(records),
        covered_target_range=[min(covered), max(covered)],
        full_coverage_bases=covered.count(len(records[0]["targets"])),
        uncovered_targets=len(target_rows) - total_covered,
        signed_ordered_representations=signed_ordered,
        normalized_rows=normalized,
        s3_evaluations=s3_calls, lift_inversions=lifts,
        direct_inversions=direct_calls,
        s3_evaluations_per_covered_target=s3_calls / total_covered,
        lift_inversions_per_covered_target=lifts / total_covered,
        direct_inversions_per_covered_target=direct_calls / total_covered,
    )
    if "elapsed_ns" in polynomial[0]:
        result["profile"] = {
            label: dict(total_elapsed_ns=sum(row["elapsed_ns"] for row in work),
                        max_peak_traced_bytes=max(row["peak_traced_bytes"] for row in work))
            for label, work in (("polynomial", polynomial), ("direct", direct))
        }
        result["python"] = platform.python_version()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/factor-bases.json"))
    parser.add_argument("--rows", type=argparse.FileType("w"))
    parser.add_argument("--profile", action="store_true")
    args = parser.parse_args()
    for fixture in json.loads(args.config.read_text()):
        for _, records in itertools.groupby(census(fixture, args.profile), key=lambda row: len(row["base"])):
            batch = list(records)
            if args.rows:
                for row in batch:
                    print(json.dumps(row, separators=(",", ":")), file=args.rows)
            print(json.dumps(summarize(batch)))


if __name__ == "__main__":
    main()
