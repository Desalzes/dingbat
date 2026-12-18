"""Paired comparison of endomorphism-accelerated vs general ECDLP solvers."""
import argparse
import json
import platform
import random
import statistics
import time
import tracemalloc
from pathlib import Path

from benchmarks.ecdlp_comparison import _timed, target_scalars_for_fixture
from src.baselines.pollard_rho_equiv import pollard_rho_dp_solve
from src.curve.tiny import Curve
from src.relations.rank_validation import verified_curve_data
from src.solvers.endomorphism import (
    IndexCalculusAut6Solver,
    canonicalize_point,
    j0_endomorphism_params,
)
from src.solvers.modular_rank import scalar_mul


def select_aut6_base_reps(curve_data, endo, size: int, seed: int) -> dict[int, tuple[int, int]]:
    """Sample `size` base points from distinct aut6 equivalence classes excluding G's class."""
    p = curve_data.curve.p
    n = curve_data.order
    g_canon, _ = canonicalize_point(curve_data.generator, p, n, "aut6", endo)
    classes: set[tuple[int, int]] = set()
    for pt in curve_data.reps.values():
        cpt, _ = canonicalize_point(pt, p, n, "aut6", endo)
        if cpt != g_canon:
            classes.add(cpt)
    pool = sorted(classes)
    rng = random.Random(seed)
    chosen = sorted(rng.sample(pool, size))
    return {pt[0]: pt for pt in chosen}


def compare_fixture(fixture: dict, config: dict, is_j0: bool, profile: bool = False):
    """Run applicable equivalence-class solvers on identical verified targets."""
    seed = config["seed"]
    curve = Curve(fixture["p"], fixture["a"], fixture["b"])
    order = fixture["order"]
    generator = tuple(fixture["generator"])
    curve_data = verified_curve_data(curve, order, generator)

    scalars = target_scalars_for_fixture(order, config["targets_per_curve"], seed)
    targets = [(k, scalar_mul(curve, k, generator)) for k in scalars]

    endo = None
    endo_pre = None
    aut6_solver = None
    aut6_pre = None
    modes = ["vanilla", "neg"]

    if is_j0:
        if not profile:
            endo, endo_pre = j0_endomorphism_params(curve, order, generator)
        else:
            tracemalloc.start()
            t0 = time.perf_counter_ns()
            endo, endo_pre = j0_endomorphism_params(curve, order, generator)
            endo_pre["elapsed_ns"] = time.perf_counter_ns() - t0
            endo_pre["peak_traced_bytes"] = tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()

        modes.append("aut6")
        base_size = fixture["base_size"]
        base_reps = select_aut6_base_reps(curve_data, endo, base_size, seed + order + base_size)
        aut6_solver = IndexCalculusAut6Solver(curve, order, generator, base_reps, endo)
        aut6_pre = _timed(lambda: aut6_solver.precompute(seed=seed + order), profile)
        aut6_pre.update(p=curve.p, order=order, base=list(base_reps))

    records = []
    for idx, (true_k, target_pt) in enumerate(targets):
        run_seed = seed + order * 100 + idx
        for mode in modes:
            res = _timed(
                lambda m=mode: pollard_rho_dp_solve(
                    curve,
                    order,
                    generator,
                    target_pt,
                    mode=m,
                    seed=run_seed,
                    endo=endo if m == "aut6" else None,
                    branches=config["pollard_branches"],
                ),
                profile,
            )
            if res["recovered_scalar"] != true_k:
                raise ValueError(f"dp_{mode} mismatch: {res['recovered_scalar']} != {true_k}")
            records.append(dict(
                p=curve.p,
                a=curve.a,
                b=curve.b,
                order=order,
                family="j0" if is_j0 else "general",
                target_index=idx,
                true_scalar=true_k,
                solver=f"dp_{mode}",
                recovered_scalar=res["recovered_scalar"],
                verified=res["verified"],
                work_units=res["walk_steps"],
                escapes=res["escapes"],
                retries=res["retries"],
                dp_stored=res["dp_stored"],
                setup_field_ops=res["setup_counts"]["total_field_ops"],
                setup_group_ops=res["setup_counts"]["total_group_ops"],
                search_field_ops=res["search_counts"]["total_field_ops"],
                search_group_ops=res["search_counts"]["total_group_ops"],
                total_field_ops=res["total_counts"]["total_field_ops"],
                total_group_ops=res["total_counts"]["total_group_ops"],
                **({k: res[k] for k in ("elapsed_ns", "peak_traced_bytes")} if profile else {}),
            ))

        if aut6_solver is not None:
            res = _timed(lambda: aut6_solver.solve_target(target_pt, seed=run_seed), profile)
            if res["recovered_scalar"] != true_k:
                raise ValueError(f"pair_table_aut6 mismatch: {res['recovered_scalar']} != {true_k}")
            records.append(dict(
                p=curve.p,
                a=curve.a,
                b=curve.b,
                order=order,
                family="j0",
                base_size=fixture["base_size"],
                target_index=idx,
                true_scalar=true_k,
                solver="pair_table_aut6",
                recovered_scalar=res["recovered_scalar"],
                verified=res["verified"],
                work_units=res["probes"],
                escapes=0,
                retries=res["retries"],
                dp_stored=0,
                setup_field_ops=0,
                setup_group_ops=0,
                search_field_ops=res["counts"]["total_field_ops"],
                search_group_ops=res["counts"]["total_group_ops"],
                total_field_ops=res["counts"]["total_field_ops"],
                total_group_ops=res["counts"]["total_group_ops"],
                **({k: res[k] for k in ("elapsed_ns", "peak_traced_bytes")} if profile else {}),
            ))

    return endo_pre, aut6_pre, records


def summarize_fixture(fixture, is_j0: bool, endo_pre, aut6_pre, records, profile: bool):
    """Aggregate per-target metrics and precomputation costs for each solver."""
    solvers = ["dp_vanilla", "dp_neg"]
    if is_j0:
        solvers.extend(["dp_aut6", "pair_table_aut6"])
    for solver_name in solvers:
        recs = [r for r in records if r["solver"] == solver_name]
        units = [r["work_units"] for r in recs]
        sfops = [r["setup_field_ops"] for r in recs]
        sgops = [r["setup_group_ops"] for r in recs]
        qfops = [r["search_field_ops"] for r in recs]
        qgops = [r["search_group_ops"] for r in recs]
        fops = [r["total_field_ops"] for r in recs]
        gops = [r["total_group_ops"] for r in recs]
        summary = dict(
            p=fixture["p"],
            a=fixture["a"],
            b=fixture["b"],
            order=fixture["order"],
            family="j0" if is_j0 else "general",
            solver=solver_name,
            targets=len(recs),
            verified_targets=sum(r["verified"] for r in recs),
            total_escapes=sum(r["escapes"] for r in recs),
            total_retries=sum(r["retries"] for r in recs),
            work_units_mean=statistics.mean(units),
            work_units_range=[min(units), max(units)],
            setup_field_ops_mean=statistics.mean(sfops),
            setup_group_ops_mean=statistics.mean(sgops),
            search_field_ops_mean=statistics.mean(qfops),
            search_group_ops_mean=statistics.mean(qgops),
            query_field_ops_mean=statistics.mean(fops),
            query_group_ops_mean=statistics.mean(gops),
        )
        if solver_name in ("dp_aut6", "pair_table_aut6") and endo_pre is not None:
            summary["endo_precompute"] = endo_pre
        if solver_name == "pair_table_aut6" and aut6_pre is not None:
            summary["base_size"] = fixture["base_size"]
            summary["table_precompute"] = dict(
                table_classes=aut6_pre["table_classes"],
                probes=aut6_pre["probes"],
                hits=aut6_pre["hits"],
                rows_collected=aut6_pre["rows_collected"],
                retries=aut6_pre["retries"],
                field_ops=aut6_pre["total_counts"]["total_field_ops"],
                group_ops=aut6_pre["total_counts"]["total_group_ops"],
                linalg_ops=aut6_pre["total_counts"]["linalg_ops"],
                **(
                    {
                        "elapsed_ns": aut6_pre["elapsed_ns"],
                        "peak_traced_bytes": aut6_pre["peak_traced_bytes"],
                    }
                    if profile
                    else {}
                ),
            )
        if profile:
            summary["query_elapsed_ns_mean"] = statistics.mean(r["elapsed_ns"] for r in recs)
            summary["query_peak_traced_bytes_max"] = max(r["peak_traced_bytes"] for r in recs)
            summary["python"] = platform.python_version()
        yield summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/endomorphism.json"))
    parser.add_argument("--rows", type=argparse.FileType("w"))
    parser.add_argument("--profile", action="store_true")
    args = parser.parse_args()

    config = json.loads(args.config.read_text())
    for is_j0, key in ((True, "j0_fixtures"), (False, "general_controls")):
        for fixture in config[key]:
            endo_pre, aut6_pre, records = compare_fixture(fixture, config, is_j0, args.profile)
            if args.rows:
                for rec in records:
                    print(json.dumps(rec, separators=(",", ":")), file=args.rows)
            for summary in summarize_fixture(fixture, is_j0, endo_pre, aut6_pre, records, args.profile):
                print(json.dumps(summary))


if __name__ == "__main__":
    main()
