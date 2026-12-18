"""Compare modular rank growth across base selections and target sampling orders."""
import argparse
import itertools
import json
import platform
import time
import tracemalloc
from pathlib import Path

from src.curve.tiny import Curve
from src.relations.rank_validation import (
    build_target_orders,
    collect_target_coefficient_rows,
    select_bases,
    trace_rank_growth,
    verified_curve_data,
)

SYSTEMS = ("known_log", "collision_homogeneous")


def _run_trace(curve_data, base_xs, target_order_name, sequence, coeff_rows, system, profile):
    if not profile:
        return trace_rank_growth(curve_data, base_xs, sequence, coeff_rows, system)
    tracemalloc.start()
    start = time.perf_counter_ns()
    record = trace_rank_growth(curve_data, base_xs, sequence, coeff_rows, system)
    record["elapsed_ns"] = time.perf_counter_ns() - start
    record["peak_traced_bytes"] = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return record


def exhaustive_traces(fixture, seed, profile=False):
    """Yield rank-growth traces for every nonempty base, target order, and system."""
    curve = Curve(fixture["p"], fixture["a"], fixture["b"])
    curve_data = verified_curve_data(curve, fixture["order"], tuple(fixture["generator"]))
    coord_xs = sorted(curve_data.reps)
    target_orders = build_target_orders(curve_data, seed + fixture["order"])

    for size in range(1, len(coord_xs) + 1):
        for base_xs in itertools.combinations(coord_xs, size):
            coeff_rows = collect_target_coefficient_rows(curve_data, base_xs)
            covered_targets = sum(bool(rows) for rows in coeff_rows.values())
            for order_name, sequence in target_orders.items():
                for system in SYSTEMS:
                    record = _run_trace(
                        curve_data, base_xs, order_name, sequence, coeff_rows, system, profile
                    )
                    record.update(
                        suite="exhaustive",
                        p=curve.p,
                        order=curve_data.order,
                        target_order=order_name,
                        total_covered_targets=covered_targets,
                    )
                    yield record


def scaling_traces(fixture, seed, profile=False):
    """Yield rank-growth traces across selected base families on larger prime-order curves."""
    curve = Curve(fixture["p"], fixture["a"], fixture["b"])
    curve_data = verified_curve_data(curve, fixture["order"], tuple(fixture["generator"]))
    target_orders = build_target_orders(curve_data, seed + fixture["order"])

    for size in fixture["base_sizes"]:
        bases = select_bases(curve_data, size, seed + fixture["order"] + size)
        for base_selection, base_xs in bases.items():
            coeff_rows = collect_target_coefficient_rows(curve_data, base_xs)
            covered_targets = sum(bool(rows) for rows in coeff_rows.values())
            for order_name, sequence in target_orders.items():
                for system in SYSTEMS:
                    record = _run_trace(
                        curve_data, base_xs, order_name, sequence, coeff_rows, system, profile
                    )
                    record.update(
                        suite="scaling",
                        p=curve.p,
                        order=curve_data.order,
                        base_selection=base_selection,
                        target_order=order_name,
                        total_covered_targets=covered_targets,
                    )
                    yield record


def summarize_exhaustive_group(records):
    """Aggregate exhaustive rank-growth traces at fixed (order, base_size, system, target_order)."""
    first = records[0]
    gaps = [row["gap_from_full_rank"] for row in records]
    steps = [row["steps_to_full_rank"] for row in records if row["steps_to_full_rank"] is not None]
    ranks = [row["rank_after_generator"] for row in records]
    result = dict(
        suite="exhaustive",
        p=first["p"],
        order=first["order"],
        base_size=first["base_size"],
        system=first["system"],
        target_order=first["target_order"],
        bases=len(records),
        full_rank_bases=gaps.count(0),
        gap_range=[min(gaps), max(gaps)],
        rank_after_generator_range=[min(ranks), max(ranks)],
        steps_to_full_rank_range=[min(steps), max(steps)] if steps else None,
        total_raw_rows=sum(row["raw_rows"] for row in records),
        total_zero_rows=sum(row["zero_rows"] for row in records),
        total_exact_duplicate_rows=sum(row["exact_duplicate_rows"] for row in records),
        total_sign_duplicate_rows=sum(row["sign_duplicate_rows"] for row in records),
        total_dependent_non_duplicate_rows=sum(
            row["dependent_non_duplicate_rows"] for row in records
        ),
    )
    if "elapsed_ns" in first:
        result["profile"] = dict(
            total_elapsed_ns=sum(row["elapsed_ns"] for row in records),
            max_peak_traced_bytes=max(row["peak_traced_bytes"] for row in records),
            python=platform.python_version(),
        )
    return result


def summarize_scaling_record(record):
    """Return a compact summary record without the full per-step rank curve."""
    summary = {k: v for k, v in record.items() if k != "rank_curve"}
    if "elapsed_ns" in record:
        summary["python"] = platform.python_version()
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/relation-rank.json"))
    parser.add_argument("--exhaustive-rows", type=argparse.FileType("w"))
    parser.add_argument("--scaling-rows", type=argparse.FileType("w"))
    parser.add_argument("--profile", action="store_true")
    args = parser.parse_args()

    config = json.loads(args.config.read_text())
    seed = config["seed"]

    for fixture in config["exhaustive_fixtures"]:
        records = list(exhaustive_traces(fixture, seed, args.profile))
        if args.exhaustive_rows:
            for row in records:
                print(json.dumps(row, separators=(",", ":")), file=args.exhaustive_rows)
        key_fn = lambda r: (r["base_size"], r["system"], r["target_order"])
        for _, batch in itertools.groupby(sorted(records, key=key_fn), key=key_fn):
            print(json.dumps(summarize_exhaustive_group(list(batch))))

    for fixture in config["scaling_fixtures"]:
        for row in scaling_traces(fixture, seed, args.profile):
            if args.scaling_rows:
                print(json.dumps(row, separators=(",", ":")), file=args.scaling_rows)
            print(json.dumps(summarize_scaling_record(row)))


if __name__ == "__main__":
    main()
