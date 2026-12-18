"""Paired ECDLP comparison: Pollard rho vs 3-point Boolean/fiber tensor contraction (AR-008)."""
import argparse
import json
import platform
import statistics
from pathlib import Path

from benchmarks.ecdlp_comparison import _timed, target_scalars_for_fixture
from src.baselines.pollard_rho import pollard_rho_solve
from src.curve.ops import OpCounters
from src.curve.tiny import Curve
from src.relations.rank_validation import select_bases, verified_curve_data
from src.solvers.modular_rank import scalar_mul
from src.solvers.tensor_contraction import (
    TensorContraction3PtSolver,
    boolean_s3_matrix_stats,
    s4_sylvester_resultant,
)


def measure_s4_probe_cost(curve: Curve, base_xs: tuple[int, ...], target_x: int) -> dict[str, int]:
    """Measure exact straight-line field ops of evaluating S4 resultants across (i<=j, k) for one probe."""
    counts = OpCounters()
    evals = 0
    hits = 0
    m = len(base_xs)
    for i in range(m):
        xi = base_xs[i]
        for j in range(i, m):
            xj = base_xs[j]
            for xk in base_xs:
                evals += 1
                if s4_sylvester_resultant(curve.p, curve.a, curve.b, xi, xj, xk, target_x, counts) == 0:
                    hits += 1
    return dict(evals=evals, hits=hits, field_ops=counts.total_field_ops)


def compare_fixture(fixture: dict, config: dict, profile: bool = False):
    """Run Pollard rho and TensorContraction3PtSolver on identical verified targets."""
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

    tensor_audit = boolean_s3_matrix_stats(curve, base_xs)
    s4_probe = measure_s4_probe_cost(curve, base_xs, targets[0][1][0])

    solver = TensorContraction3PtSolver(curve, order, generator, base_reps)
    precompute = _timed(lambda: solver.precompute(seed=seed + order), profile)
    precompute.update(
        p=curve.p,
        order=order,
        base=list(base_xs),
        tensor_audit=tensor_audit,
        s4_probe=s4_probe,
    )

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

        t_res = _timed(lambda: solver.solve_target(target_pt, seed=run_seed), profile)
        if t_res["recovered_scalar"] != true_k:
            raise ValueError(f"tensor_3pt mismatch: {t_res['recovered_scalar']} != {true_k}")
        target_records.append(dict(
            p=curve.p,
            order=order,
            base_size=base_size,
            target_index=idx,
            true_scalar=true_k,
            target=list(target_pt),
            solver="tensor_3pt",
            recovered_scalar=t_res["recovered_scalar"],
            verified=t_res["verified"],
            retries=t_res["retries"],
            work_units=t_res["probes"],
            setup_field_ops=0,
            setup_group_ops=0,
            query_field_ops=t_res["counts"]["total_field_ops"],
            query_group_ops=t_res["counts"]["total_group_ops"],
            total_field_ops=t_res["counts"]["total_field_ops"],
            total_group_ops=t_res["counts"]["total_group_ops"],
            **({k: t_res[k] for k in ("elapsed_ns", "peak_traced_bytes")} if profile else {}),
        ))

    return precompute, target_records


def summarize_fixture(fixture, precompute, target_records, profile: bool):
    """Aggregate per-target metrics, tensor audit stats, and precomputation overhead."""
    p = fixture["p"]
    order = fixture["order"]
    base_size = fixture["base_size"]
    for solver_name in ("pollard_rho", "tensor_3pt"):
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
        if solver_name == "tensor_3pt":
            summary["precompute"] = dict(
                linking_coords=precompute["linking_coords"],
                linking_pairs=precompute["linking_pairs"],
                probes=precompute["probes"],
                hits=precompute["hits"],
                rows_collected=precompute["rows_collected"],
                zero_rows=precompute["zero_rows"],
                duplicate_rows=precompute["duplicate_rows"],
                retries=precompute["retries"],
                tensor_field_ops=precompute["tensor_counts"]["total_field_ops"],
                tensor_group_ops=precompute["tensor_counts"]["total_group_ops"],
                relation_field_ops=precompute["relation_counts"]["total_field_ops"],
                relation_group_ops=precompute["relation_counts"]["total_group_ops"],
                field_ops=precompute["total_counts"]["total_field_ops"],
                group_ops=precompute["total_counts"]["total_group_ops"],
                linalg_ops=precompute["total_counts"]["linalg_ops"],
                tensor_audit=precompute["tensor_audit"],
                s4_probe=precompute["s4_probe"],
            )
            if profile:
                summary["precompute"]["elapsed_ns"] = precompute["elapsed_ns"]
                summary["precompute"]["peak_traced_bytes"] = precompute["peak_traced_bytes"]
        if profile:
            summary["query_elapsed_ns_mean"] = statistics.mean(r["elapsed_ns"] for r in recs)
            summary["query_peak_traced_bytes_max"] = max(r["peak_traced_bytes"] for r in recs)
            summary["python"] = platform.python_version()
        yield summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/tensor-contraction.json"))
    parser.add_argument("--rows", type=argparse.FileType("w"))
    parser.add_argument("--profile", action="store_true")
    args = parser.parse_args()

    config = json.loads(args.config.read_text())
    for fixture in config["fixtures"]:
        precompute, records = compare_fixture(fixture, config, args.profile)
        if args.rows:
            for rec in records:
                print(json.dumps(rec, separators=(",", ":")), file=args.rows)
        for summary in summarize_fixture(fixture, precompute, records, args.profile):
            print(json.dumps(summary))


if __name__ == "__main__":
    main()
