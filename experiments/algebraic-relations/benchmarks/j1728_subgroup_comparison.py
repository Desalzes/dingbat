"""Paired comparison on j=1728 prime-order subgroups: dp_vanilla, dp_neg, dp_aut4, pair_table_aut4."""
import argparse
import json
import math
import platform
import statistics
import time
import tracemalloc
from pathlib import Path

from benchmarks.ecdlp_comparison import target_scalars_for_fixture
from src.baselines.pollard_rho_equiv import pollard_rho_dp_solve
from src.curve.tiny import Curve
from src.solvers.endomorphism import j1728_endomorphism_params
from src.solvers.j1728_subgroup import (
    IndexCalculusAut4Solver,
    select_aut4_subgroup_base,
    verified_subgroup_data,
)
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


def compare_fixture(fixture: dict, config: dict, profile: bool = False) -> dict:
    seed = config["seed"]
    curve = Curve(fixture["p"], fixture["a"], fixture["b"])
    full_order = fixture["full_order"]
    cofactor = fixture["cofactor"]
    q = fixture["subgroup_order"]
    generator = tuple(fixture["generator"])
    sg_data = verified_subgroup_data(curve, full_order, cofactor, q, generator)

    def _measure_endo():
        params, counts = j1728_endomorphism_params(curve, q, generator)
        return dict(endo=params, endo_counts=counts)

    endo_res = _timed(_measure_endo, profile)
    endo = endo_res["endo"]
    endo_counts = endo_res["endo_counts"]

    scalars = target_scalars_for_fixture(q, config["targets_per_curve"], seed)
    targets = [(k, scalar_mul(curve, k, generator)) for k in scalars]

    m = max(2, math.ceil((q / 4.0) ** (1.0 / 3.0)))
    base_reps = select_aut4_subgroup_base(
        sg_data["points"], curve.p, q, endo, base_size=m, seed=seed + q + m
    )
    ic_solver = IndexCalculusAut4Solver(curve, q, generator, base_reps, endo)
    table_pre = _timed(lambda: ic_solver.precompute(seed=seed + q), profile)

    rows = []
    for idx, (true_k, target_pt) in enumerate(targets):
        run_seed = seed + q * 100 + idx
        runs = [
            ("dp_vanilla", lambda s=run_seed, t=target_pt: pollard_rho_dp_solve(
                curve, q, generator, t, mode="vanilla", seed=s, branches=config["pollard_branches"]
            )),
            ("dp_neg", lambda s=run_seed, t=target_pt: pollard_rho_dp_solve(
                curve, q, generator, t, mode="neg", seed=s, branches=config["pollard_branches"]
            )),
            ("dp_aut4", lambda s=run_seed, t=target_pt: pollard_rho_dp_solve(
                curve, q, generator, t, mode="aut4", endo=endo, seed=s, branches=config["pollard_branches"]
            )),
            ("pair_table_aut4", lambda s=run_seed, t=target_pt: ic_solver.solve_target(t, seed=s)),
        ]
        for label, fn in runs:
            res = _timed(fn, profile)
            if res["recovered_scalar"] != true_k:
                raise ValueError(f"{label} mismatch: {res['recovered_scalar']} != {true_k}")
            setup_counts = res.get("setup_counts", {})
            search_counts = res.get("search_counts", res.get("counts", {}))
            total_counts = res.get("total_counts", res.get("counts", {}))
            rows.append(
                dict(
                    p=curve.p,
                    a=curve.a,
                    full_order=full_order,
                    cofactor=cofactor,
                    subgroup_order=q,
                    target_index=idx,
                    true_scalar=true_k,
                    solver=label,
                    recovered_scalar=res["recovered_scalar"],
                    verified=res["verified"],
                    work_units=res.get("walk_steps", res.get("probes", 0)),
                    escapes=res.get("escapes", 0),
                    retries=res.get("retries", 0),
                    dp_stored=res.get("dp_stored", 0),
                    setup_field_ops=setup_counts.get("total_field_ops", 0),
                    search_field_ops=search_counts.get("total_field_ops", 0),
                    search_group_ops=search_counts.get("total_group_ops", 0),
                    total_field_ops=total_counts.get("total_field_ops", 0),
                    **({k: res[k] for k in ("elapsed_ns", "peak_traced_bytes")} if profile else {}),
                )
            )
    return dict(
        p=curve.p,
        a=curve.a,
        full_order=full_order,
        cofactor=cofactor,
        subgroup_order=q,
        endo_counts=endo_counts,
        table_precompute=table_pre,
        rows=rows,
    )


def summarize(bundle: dict) -> list[dict]:
    rows = bundle["rows"]
    q = bundle["subgroup_order"]
    pre = bundle["table_precompute"]
    endo = bundle["endo_counts"]
    out = []
    for solver in ("dp_vanilla", "dp_neg", "dp_aut4", "pair_table_aut4"):
        batch = [r for r in rows if r["solver"] == solver]
        item = dict(
            p=bundle["p"],
            a=bundle["a"],
            full_order=bundle["full_order"],
            cofactor=bundle["cofactor"],
            subgroup_order=q,
            solver=solver,
            targets=len(batch),
            verified=sum(r["verified"] for r in batch),
            work_units_mean=round(statistics.mean(r["work_units"] for r in batch), 2),
            total_escapes=sum(r["escapes"] for r in batch),
            total_retries=sum(r["retries"] for r in batch),
            setup_field_ops_mean=round(statistics.mean(r["setup_field_ops"] for r in batch), 1),
            search_field_ops_mean=round(statistics.mean(r["search_field_ops"] for r in batch), 1),
            search_group_ops_mean=round(statistics.mean(r["search_group_ops"] for r in batch), 1),
            query_field_ops_mean=round(statistics.mean(r["total_field_ops"] for r in batch), 1),
        )
        if solver in ("dp_aut4", "pair_table_aut4"):
            item["endo_field_ops"] = endo["total_field_ops"]
        if solver == "pair_table_aut4":
            item["base_size"] = pre["base_size"]
            item["table_classes"] = pre["table_classes"]
            item["table_precompute_field_ops"] = pre["total_counts"]["total_field_ops"]
            item["table_probes"] = pre["probes"]
        if "elapsed_ns" in batch[0]:
            item["mean_elapsed_ms"] = round(
                statistics.mean(r["elapsed_ns"] for r in batch) / 1e6, 3
            )
            item["max_peak_traced_bytes"] = max(r["peak_traced_bytes"] for r in batch)
            item["python"] = platform.python_version()
        out.append(item)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/j1728-subgroup.json"))
    parser.add_argument("--rows", type=argparse.FileType("w"))
    parser.add_argument("--profile", action="store_true")
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    for fixture in config["fixtures"]:
        bundle = compare_fixture(fixture, config, profile=args.profile)
        if args.rows:
            for r in bundle["rows"]:
                print(json.dumps(r, separators=(",", ":")), file=args.rows)
        for s in summarize(bundle):
            print(json.dumps(s))


if __name__ == "__main__":
    main()
