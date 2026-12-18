"""Paired full-group ECDLP comparison: Pollard rho vs two-point index calculus."""
import argparse
import json
import platform
import random
import statistics
import time
import tracemalloc
from pathlib import Path

from src.baselines.pollard_rho import pollard_rho_solve
from src.curve.tiny import Curve
from src.relations.rank_validation import select_bases, verified_curve_data
from src.solvers.index_calculus import IndexCalculusSolver
from src.solvers.modular_rank import scalar_mul


def _timed(fn, profile: bool):
    if not profile:
        return fn()
    tracemalloc.start()
    start = time.perf_counter_ns()
    result = fn()
    elapsed_ns = time.perf_counter_ns() - start
    peak_bytes = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    result["elapsed_ns"] = elapsed_ns
    result["peak_traced_bytes"] = peak_bytes
    return result


def target_scalars_for_fixture(order: int, count: int, seed: int) -> list[int]:
    """Deterministic known-answer scalars including edge values 1 and order - 1."""
    if count < 2 or count >= order:
        raise ValueError(f"invalid target count {count} for order {order}")
    rng = random.Random(seed + order)
    interior = rng.sample(range(2, order - 1), count - 2)
    return [1, order - 1, *interior]


def compare_fixture(fixture: dict, config: dict, profile: bool = False):
    """Run Pollard rho, semaev_quadratic, and pair_table on identical targets."""
    seed = config["seed"]
    curve = Curve(fixture["p"], fixture["a"], fixture["b"])
    order = fixture["order"]
    generator = tuple(fixture["generator"])
    curve_data = verified_curve_data(curve, order, generator)

    base_size = fixture["base_size"]
    base_xs = select_bases(curve_data, base_size, seed + order + base_size)["random_no_g"]
    base_reps = {x: curve_data.reps[x] for x in base_xs}

    scalars = target_scalars_for_fixture(order, config["targets_per_curve"], seed)
    targets = [(k, scalar_mul(curve, k, generator)) for k in scalars]

    precomputes = {}
    solvers = {}
    for mode in ("semaev_quadratic", "pair_table"):
        solver = IndexCalculusSolver(curve, order, generator, base_reps, mode=mode)
        pre = _timed(lambda s=solver: s.precompute(seed=seed + order), profile)
        pre.update(p=curve.p, order=order, base=list(base_xs))
        precomputes[mode] = pre
        solvers[mode] = solver

    target_records = []
    for idx, (true_k, target_pt) in enumerate(targets):
        run_seed = seed + order * 100 + idx
        rho_res = _timed(
            lambda: pollard_rho_solve(
                curve,
                order,
                generator,
                target_pt,
                seed=run_seed,
                branches=config["pollard_branches"],
            ),
            profile,
        )
        if rho_res["recovered_scalar"] != true_k:
            raise ValueError(f"Pollard rho mismatch: {rho_res['recovered_scalar']} != {true_k}")
        target_records.append(dict(
            p=curve.p,
            order=order,
            base_size=base_size,
            target_index=idx,
            true_scalar=true_k,
            target=list(target_pt),
            solver="pollard_rho",
            recovered_scalar=rho_res["recovered_scalar"],
            verified=rho_res["verified"],
            retries=rho_res["retries"],
            work_units=rho_res["walk_steps"],
            setup_field_ops=rho_res["setup_counts"]["total_field_ops"],
            setup_group_ops=rho_res["setup_counts"]["total_group_ops"],
            query_field_ops=rho_res["search_counts"]["total_field_ops"],
            query_group_ops=rho_res["search_counts"]["total_group_ops"],
            total_field_ops=rho_res["total_counts"]["total_field_ops"],
            total_group_ops=rho_res["total_counts"]["total_group_ops"],
            **({k: rho_res[k] for k in ("elapsed_ns", "peak_traced_bytes")} if profile else {}),
        ))

        for mode in ("semaev_quadratic", "pair_table"):
            res = _timed(lambda s=solvers[mode]: s.solve_target(target_pt, seed=run_seed), profile)
            if res["recovered_scalar"] != true_k:
                raise ValueError(f"{mode} mismatch: {res['recovered_scalar']} != {true_k}")
            target_records.append(dict(
                p=curve.p,
                order=order,
                base_size=base_size,
                target_index=idx,
                true_scalar=true_k,
                target=list(target_pt),
                solver=mode,
                recovered_scalar=res["recovered_scalar"],
                verified=res["verified"],
                retries=res["retries"],
                work_units=res["probes"],
                setup_field_ops=0,
                setup_group_ops=0,
                query_field_ops=res["counts"]["total_field_ops"],
                query_group_ops=res["counts"]["total_group_ops"],
                total_field_ops=res["counts"]["total_field_ops"],
                total_group_ops=res["counts"]["total_group_ops"],
                **({k: res[k] for k in ("elapsed_ns", "peak_traced_bytes")} if profile else {}),
            ))

    return precomputes, target_records


def summarize_fixture(fixture, precomputes, target_records, profile: bool):
    """Aggregate per-target metrics and precomputation overhead per solver."""
    p = fixture["p"]
    order = fixture["order"]
    base_size = fixture["base_size"]
    for solver_name in ("pollard_rho", "semaev_quadratic", "pair_table"):
        recs = [r for r in target_records if r["solver"] == solver_name]
        fops = [r["total_field_ops"] for r in recs]
        gops = [r["total_group_ops"] for r in recs]
        sfops = [r["setup_field_ops"] for r in recs]
        sgops = [r["setup_group_ops"] for r in recs]
        qfops = [r["query_field_ops"] for r in recs]
        qgops = [r["query_group_ops"] for r in recs]
        units = [r["work_units"] for r in recs]
        summary = dict(
            p=p,
            a=fixture["a"],
            b=fixture["b"],
            order=order,
            base_size=base_size,
            solver=solver_name,
            targets=len(recs),
            verified_targets=sum(r["verified"] for r in recs),
            total_retries=sum(r["retries"] for r in recs),
            work_units_mean=statistics.mean(units),
            work_units_range=[min(units), max(units)],
            setup_field_ops_mean=statistics.mean(sfops),
            setup_group_ops_mean=statistics.mean(sgops),
            search_field_ops_mean=statistics.mean(qfops),
            search_group_ops_mean=statistics.mean(qgops),
            query_field_ops_mean=statistics.mean(fops),
            query_field_ops_range=[min(fops), max(fops)],
            query_group_ops_mean=statistics.mean(gops),
            query_group_ops_range=[min(gops), max(gops)],
        )
        if solver_name in precomputes:
            pre = precomputes[solver_name]
            summary["precompute"] = dict(
                probes=pre["probes"],
                hits=pre["hits"],
                rows_collected=pre["rows_collected"],
                zero_rows=pre["zero_rows"],
                duplicate_rows=pre["duplicate_rows"],
                retries=pre["retries"],
                field_ops=pre["total_counts"]["total_field_ops"],
                group_ops=pre["total_counts"]["total_group_ops"],
                linalg_ops=pre["total_counts"]["linalg_ops"],
            )
            if profile:
                summary["precompute"]["elapsed_ns"] = pre["elapsed_ns"]
                summary["precompute"]["peak_traced_bytes"] = pre["peak_traced_bytes"]
        if profile:
            summary["query_elapsed_ns_mean"] = statistics.mean(r["elapsed_ns"] for r in recs)
            summary["query_peak_traced_bytes_max"] = max(r["peak_traced_bytes"] for r in recs)
            summary["python"] = platform.python_version()
        yield summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/ecdlp-comparison.json"))
    parser.add_argument("--rows", type=argparse.FileType("w"))
    parser.add_argument("--profile", action="store_true")
    args = parser.parse_args()

    config = json.loads(args.config.read_text())
    for fixture in config["fixtures"]:
        precomputes, records = compare_fixture(fixture, config, args.profile)
        if args.rows:
            for rec in records:
                print(json.dumps(rec, separators=(",", ":")), file=args.rows)
        for summary in summarize_fixture(fixture, precomputes, records, args.profile):
            print(json.dumps(summary))


if __name__ == "__main__":
    main()
