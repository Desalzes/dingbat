"""AR-019: Coordinate/isogeny S3 Boolean tensor audit and tensor_3pt_aut6 vs dp_aut6 benchmark."""
import argparse
import json
import math
import platform
import random
import statistics
from pathlib import Path

from benchmarks.ecdlp_comparison import _timed, target_scalars_for_fixture
from benchmarks.endomorphism_comparison import select_aut6_base_reps
from src.baselines.pollard_rho_equiv import pollard_rho_dp_solve
from src.curve.tiny import Curve
from src.relations.rank_validation import select_bases, verified_curve_data
from src.solvers.endomorphism import j0_endomorphism_params
from src.solvers.isogeny import verified_subgroup_data
from src.solvers.modular_rank import scalar_mul
from src.solvers.tensor_contraction import (
    TensorContraction3PtAut6Solver,
    boolean_s3_matrix_stats,
    montgomery_params,
    s3_coordinate_matrix_stats,
)


def _ols_slope(xs: list[float], ys: list[float]) -> float:
    """Compute ordinary least-squares slope of ys vs xs."""
    mx = statistics.mean(xs)
    my = statistics.mean(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den = sum((x - mx) ** 2 for x in xs)
    return num / den if den else 0.0


def audit_coord_fixture(fixture: dict, seed: int) -> list[dict]:
    """Audit S3 Boolean rank & ANF degree across Weierstrass, 2-isogeny, Montgomery, and Edwards."""
    curve = Curve(fixture["p"], fixture["a"], fixture["b"])
    order = fixture["order"]
    generator = tuple(fixture["generator"])
    x0 = fixture["x0"]
    sub = verified_subgroup_data(curve, order, generator, expected_cofactor=fixture["cofactor"])

    _, _, inv_alpha = montgomery_params(curve, x0)
    rng = random.Random(seed + order + fixture["base_size"])
    eligible = [
        pt
        for pt in sub.reps.values()
        if pt[0] != generator[0] and (((pt[0] - x0) * inv_alpha) % curve.p) != curve.p - 1
    ]
    base_points = sorted(rng.sample(eligible, fixture["base_size"]))

    rows = []
    for coord_mode in ("weierstrass", "two_isogeny", "montgomery", "edwards"):
        stats = s3_coordinate_matrix_stats(curve, base_points, coord_mode=coord_mode, x0=x0)
        rows.append(dict(
            audit_type="coordinate_transform",
            p=curve.p,
            order=order,
            cofactor=fixture["cofactor"],
            coord_mode=coord_mode,
            **stats,
        ))
    return rows


def audit_j0_fixture(fixture: dict, seed: int) -> list[dict]:
    """Audit S3 Boolean rank & ANF degree for random vs Aut6-rep vs Aut6-closed bases on j=0."""
    curve = Curve(fixture["p"], fixture["a"], fixture["b"])
    order = fixture["order"]
    generator = tuple(fixture["generator"])
    base_size = fixture["base_size"]
    curve_data = verified_curve_data(curve, order, generator)
    endo, _ = j0_endomorphism_params(curve, order, generator)

    random_xs = select_bases(curve_data, base_size, seed + order + base_size)["random_no_g"]
    aut6_reps = select_aut6_base_reps(curve_data, endo, base_size, seed + order + base_size)
    aut6_rep_xs = list(aut6_reps.keys())

    aut6_closed_xs: list[int] = []
    seen = set()
    for x in aut6_rep_xs:
        for mult in (1, endo.omega, (endo.omega * endo.omega) % curve.p):
            ox = (x * mult) % curve.p
            if ox not in seen:
                seen.add(ox)
                aut6_closed_xs.append(ox)

    rows = []
    for basis_mode, xs in (
        ("weierstrass_random", random_xs),
        ("weierstrass_aut6_reps", aut6_rep_xs),
        ("weierstrass_aut6_closed", aut6_closed_xs),
    ):
        stats = boolean_s3_matrix_stats(curve, xs)
        rows.append(dict(
            audit_type="j0_basis",
            p=curve.p,
            order=order,
            basis_mode=basis_mode,
            **stats,
        ))
    return rows


def compare_j0_fixture(fixture: dict, config: dict, profile: bool = False):
    """Run paired dp_aut6 vs tensor_3pt_aut6 on identical verified targets."""
    seed = config["seed"]
    curve = Curve(fixture["p"], fixture["a"], fixture["b"])
    order = fixture["order"]
    generator = tuple(fixture["generator"])
    base_size = fixture["base_size"]
    curve_data = verified_curve_data(curve, order, generator)
    endo, endo_pre = j0_endomorphism_params(curve, order, generator)

    base_reps = select_aut6_base_reps(curve_data, endo, base_size, seed + order + base_size)
    solver = TensorContraction3PtAut6Solver(curve, order, generator, base_reps, endo)
    precompute = _timed(lambda: solver.precompute(seed=seed + order), profile)
    precompute.update(p=curve.p, order=order, base=list(base_reps), endo_counts=endo_pre)

    scalars = target_scalars_for_fixture(order, config["targets_per_curve"], seed)
    targets = [(k, scalar_mul(curve, k, generator)) for k in scalars]

    records = []
    for idx, (true_k, target_pt) in enumerate(targets):
        run_seed = seed + order * 100 + idx
        dp_res = _timed(
            lambda: pollard_rho_dp_solve(
                curve,
                order,
                generator,
                target_pt,
                mode="aut6",
                seed=run_seed,
                endo=endo,
                branches=config["pollard_branches"],
            ),
            profile,
        )
        if dp_res["recovered_scalar"] != true_k:
            raise ValueError(f"dp_aut6 mismatch: {dp_res['recovered_scalar']} != {true_k}")
        records.append(dict(
            p=curve.p,
            order=order,
            base_size=base_size,
            target_index=idx,
            true_scalar=true_k,
            solver="dp_aut6",
            recovered_scalar=dp_res["recovered_scalar"],
            verified=dp_res["verified"],
            retries=dp_res["retries"],
            work_units=dp_res["walk_steps"],
            setup_field_ops=dp_res["setup_counts"]["total_field_ops"],
            search_field_ops=dp_res["search_counts"]["total_field_ops"],
            total_field_ops=dp_res["total_counts"]["total_field_ops"],
            total_group_ops=dp_res["total_counts"]["total_group_ops"],
            **({k: dp_res[k] for k in ("elapsed_ns", "peak_traced_bytes")} if profile else {}),
        ))

        t_res = _timed(lambda: solver.solve_target(target_pt, seed=run_seed), profile)
        if t_res["recovered_scalar"] != true_k:
            raise ValueError(f"tensor_3pt_aut6 mismatch: {t_res['recovered_scalar']} != {true_k}")
        records.append(dict(
            p=curve.p,
            order=order,
            base_size=base_size,
            target_index=idx,
            true_scalar=true_k,
            solver="tensor_3pt_aut6",
            recovered_scalar=t_res["recovered_scalar"],
            verified=t_res["verified"],
            retries=t_res["retries"],
            work_units=t_res["probes"],
            setup_field_ops=0,
            search_field_ops=t_res["counts"]["total_field_ops"],
            total_field_ops=t_res["counts"]["total_field_ops"],
            total_group_ops=t_res["counts"]["total_group_ops"],
            **({k: t_res[k] for k in ("elapsed_ns", "peak_traced_bytes")} if profile else {}),
        ))

    return precompute, records


def summarize_j0_fixture(fixture, precompute, records, profile: bool):
    """Aggregate per-target metrics and precomputation costs for dp_aut6 and tensor_3pt_aut6."""
    summaries = []
    for solver_name in ("dp_aut6", "tensor_3pt_aut6"):
        recs = [r for r in records if r["solver"] == solver_name]
        fops = [r["total_field_ops"] for r in recs]
        sfops = [r["setup_field_ops"] for r in recs]
        qfops = [r["search_field_ops"] for r in recs]
        units = [r["work_units"] for r in recs]
        query_mean = statistics.mean(fops)
        pre_ops = precompute["total_counts"]["total_field_ops"] + precompute["endo_counts"]["total_field_ops"]
        single_target_total = query_mean if solver_name == "dp_aut6" else pre_ops + query_mean
        summary = dict(
            audit_type="solver_comparison",
            p=fixture["p"],
            order=fixture["order"],
            base_size=fixture["base_size"],
            solver=solver_name,
            targets=len(recs),
            verified_targets=sum(r["verified"] for r in recs),
            total_retries=sum(r["retries"] for r in recs),
            work_units_mean=statistics.mean(units),
            work_units_range=[min(units), max(units)],
            setup_field_ops_mean=statistics.mean(sfops),
            search_field_ops_mean=statistics.mean(qfops),
            query_field_ops_mean=query_mean,
            single_target_total_field_ops=single_target_total,
        )
        if solver_name == "tensor_3pt_aut6":
            summary["precompute"] = dict(
                linking_coords=precompute["linking_coords"],
                linking_pairs=precompute["linking_pairs"],
                probes=precompute["probes"],
                hits=precompute["hits"],
                rows_collected=precompute["rows_collected"],
                tensor_field_ops=precompute["tensor_counts"]["total_field_ops"],
                relation_field_ops=precompute["relation_counts"]["total_field_ops"],
                endo_field_ops=precompute["endo_counts"]["total_field_ops"],
                field_ops=pre_ops,
                linalg_ops=precompute["total_counts"]["linalg_ops"],
            )
            if profile:
                summary["precompute"]["elapsed_ns"] = precompute["elapsed_ns"]
                summary["precompute"]["peak_traced_bytes"] = precompute["peak_traced_bytes"]
        if profile:
            summary["query_elapsed_ns_mean"] = statistics.mean(r["elapsed_ns"] for r in recs)
            summary["query_peak_traced_bytes_max"] = max(r["peak_traced_bytes"] for r in recs)
            summary["python"] = platform.python_version()
        summaries.append(summary)
    return summaries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/tensor-aut6.json"))
    parser.add_argument("--rows", type=argparse.FileType("w"))
    parser.add_argument("--profile", action="store_true")
    args = parser.parse_args()

    config = json.loads(args.config.read_text())
    seed = config["seed"]

    for fixture in config["coord_fixtures"]:
        for row in audit_coord_fixture(fixture, seed):
            print(json.dumps(row))

    all_summaries = []
    for fixture in config["j0_fixtures"]:
        if fixture.get("audit_tensor"):
            for row in audit_j0_fixture(fixture, seed):
                print(json.dumps(row))
        precompute, records = compare_j0_fixture(fixture, config, args.profile)
        if args.rows:
            for rec in records:
                print(json.dumps(rec, separators=(",", ":")), file=args.rows)
        for summary in summarize_j0_fixture(fixture, precompute, records, args.profile):
            all_summaries.append(summary)
            print(json.dumps(summary))

    # Emit log-log scaling slopes across n = 571..24,979.
    for solver_name in ("dp_aut6", "tensor_3pt_aut6"):
        sub = [s for s in all_summaries if s["solver"] == solver_name]
        log_n = [math.log(s["order"]) for s in sub]
        query_slope = _ols_slope(log_n, [math.log(s["query_field_ops_mean"]) for s in sub])
        single_slope = _ols_slope(log_n, [math.log(s["single_target_total_field_ops"]) for s in sub])
        print(json.dumps(dict(
            audit_type="scaling_summary",
            solver=solver_name,
            orders=[s["order"] for s in sub],
            query_field_ops_slope=round(query_slope, 4),
            single_target_total_slope=round(single_slope, 4),
        )))


if __name__ == "__main__":
    main()
