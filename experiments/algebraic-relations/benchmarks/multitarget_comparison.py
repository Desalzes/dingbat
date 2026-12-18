"""Multi-target ECDLP amortization comparison across batch sizes K = 1..32."""
import argparse
import json
from math import sqrt
import platform
import random
import statistics
import time
import tracemalloc
from pathlib import Path

from src.baselines.multitarget import BSGSTunedSolver, SharedDPRhoSolver
from src.baselines.pollard_rho import pollard_rho_solve
from src.curve.tiny import Curve
from src.relations.rank_validation import select_bases, verified_curve_data
from src.solvers.index_calculus import IndexCalculusSolver
from src.solvers.modular_rank import scalar_mul


SOLVERS = ("indep_pollard_rho", "shared_dp_rho", "bsgs_tuned", "semaev_quadratic", "pair_table")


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


def target_scalars_for_batch(order: int, count: int, seed: int) -> list[int]:
    """Deterministic known-answer batch scalars; prefix[0] is interior, [1, order-1] included for count >= 3."""
    if count < 1 or count >= order:
        raise ValueError(f"invalid target count {count} for order {order}")
    if count == 1:
        rng = random.Random(seed + order)
        return [rng.randrange(2, order - 1)]
    rng = random.Random(seed + order)
    interior = rng.sample(range(2, order - 1), count - 2) if count > 2 else []
    if count == 2:
        return [rng.randrange(2, order - 1), 1]
    return [interior[0], 1, order - 1, *interior[1:]]


def _precompute_row(
    curve: Curve,
    order: int,
    base_size: int,
    batch_size: int,
    solver_name: str,
    res: dict,
    extra: dict | None = None,
) -> dict:
    counts = res["total_counts"]
    row = dict(
        record_type="precompute",
        p=curve.p,
        order=order,
        base_size=base_size,
        batch_size=batch_size,
        solver=solver_name,
        retries=res.get("retries", 0),
        escapes=res.get("escapes", 0),
        field_ops=counts["total_field_ops"],
        group_ops=counts["total_group_ops"],
        linalg_ops=counts["linalg_ops"],
    )
    if extra:
        row.update(extra)
    for key in ("elapsed_ns", "peak_traced_bytes"):
        if key in res:
            row[key] = res[key]
    return row


def _target_row(
    curve: Curve,
    order: int,
    base_size: int,
    batch_size: int,
    idx: int,
    true_k: int,
    target_pt: tuple[int, int],
    solver_name: str,
    res: dict,
    work_units: int,
    counts: dict,
) -> dict:
    if res["recovered_scalar"] != true_k:
        raise ValueError(f"{solver_name} mismatch: {res['recovered_scalar']} != {true_k}")
    row = dict(
        record_type="target",
        p=curve.p,
        order=order,
        base_size=base_size,
        batch_size=batch_size,
        target_index=idx,
        true_scalar=true_k,
        target=list(target_pt),
        solver=solver_name,
        recovered_scalar=res["recovered_scalar"],
        verified=res["verified"],
        retries=res.get("retries", 0),
        escapes=res.get("escapes", 0),
        work_units=work_units,
        field_ops=counts["total_field_ops"],
        group_ops=counts["total_group_ops"],
    )
    for key in ("elapsed_ns", "peak_traced_bytes"):
        if key in res:
            row[key] = res[key]
    return row


def compare_multitarget_fixture(fixture: dict, config: dict, profile: bool = False):
    """Run all five solvers across batch_sizes on identical curves and known-answer targets."""
    seed = config["seed"]
    batch_sizes = sorted(config["batch_sizes"])
    max_k = batch_sizes[-1]
    curve = Curve(fixture["p"], fixture["a"], fixture["b"])
    order = fixture["order"]
    generator = tuple(fixture["generator"])
    curve_data = verified_curve_data(curve, order, generator)
    base_size = fixture["base_size"]
    base_xs = select_bases(curve_data, base_size, seed + order + base_size)["random_no_g"]
    base_reps = {x: curve_data.reps[x] for x in base_xs}

    scalars = target_scalars_for_batch(order, max_k, seed)
    targets = [(k, scalar_mul(curve, k, generator)) for k in scalars]

    all_rows: list[dict] = []
    summaries: list[dict] = []

    # Curve-once precomputations and max_k target sweeps for index calculus + independent rho.
    ic_pre: dict[str, dict] = {}
    ic_solvers: dict[str, IndexCalculusSolver] = {}
    for mode in ("semaev_quadratic", "pair_table"):
        solver = IndexCalculusSolver(curve, order, generator, base_reps, mode=mode)
        res = _timed(lambda s=solver: s.precompute(seed=seed + order), profile)
        ic_solvers[mode] = solver
        ic_pre[mode] = _precompute_row(
            curve,
            order,
            base_size,
            batch_size=0,
            solver_name=mode,
            res=res,
            extra=dict(probes=res["probes"], hits=res["hits"]),
        )
        all_rows.append(ic_pre[mode])

    per_target_shared: dict[str, list[dict]] = {
        "indep_pollard_rho": [],
        "semaev_quadratic": [],
        "pair_table": [],
    }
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
        per_target_shared["indep_pollard_rho"].append(
            _target_row(
                curve,
                order,
                base_size,
                batch_size=0,
                idx=idx,
                true_k=true_k,
                target_pt=target_pt,
                solver_name="indep_pollard_rho",
                res=rho_res,
                work_units=rho_res["walk_steps"],
                counts=rho_res["total_counts"],
            )
        )
        for mode in ("semaev_quadratic", "pair_table"):
            res = _timed(lambda s=ic_solvers[mode]: s.solve_target(target_pt, seed=run_seed), profile)
            per_target_shared[mode].append(
                _target_row(
                    curve,
                    order,
                    base_size,
                    batch_size=0,
                    idx=idx,
                    true_k=true_k,
                    target_pt=target_pt,
                    solver_name=mode,
                    res=res,
                    work_units=res["probes"],
                    counts=res["counts"],
                )
            )
    for solver_name in ("indep_pollard_rho", "semaev_quadratic", "pair_table"):
        all_rows.extend(per_target_shared[solver_name])

    for k in batch_sizes:
        batch_pre: dict[str, dict | None] = {
            "indep_pollard_rho": None,
            "semaev_quadratic": ic_pre["semaev_quadratic"],
            "pair_table": ic_pre["pair_table"],
        }
        batch_targets: dict[str, list[dict]] = {
            "indep_pollard_rho": per_target_shared["indep_pollard_rho"][:k],
            "semaev_quadratic": per_target_shared["semaev_quadratic"][:k],
            "pair_table": per_target_shared["pair_table"][:k],
            "shared_dp_rho": [],
            "bsgs_tuned": [],
        }

        dp_solver = SharedDPRhoSolver(curve, order, generator)
        dp_pre_res = _timed(
            lambda: dp_solver.precompute(
                batch_size=k,
                seed=seed + order * 1000 + k,
                branches=config["pollard_branches"],
            ),
            profile,
        )
        dp_pre_row = _precompute_row(
            curve,
            order,
            base_size,
            batch_size=k,
            solver_name="shared_dp_rho",
            res=dp_pre_res,
            extra=dict(
                dp_mod=dp_pre_res["dp_mod"],
                dp_stored=dp_pre_res["dp_stored"],
                walk_steps=dp_pre_res["walk_steps"],
            ),
        )
        batch_pre["shared_dp_rho"] = dp_pre_row
        all_rows.append(dp_pre_row)

        bsgs_solver = BSGSTunedSolver(curve, order, generator)
        bsgs_pre_res = _timed(lambda: bsgs_solver.precompute(batch_size=k), profile)
        bsgs_pre_row = _precompute_row(
            curve,
            order,
            base_size,
            batch_size=k,
            solver_name="bsgs_tuned",
            res=bsgs_pre_res,
            extra=dict(baby_size=bsgs_pre_res["baby_size"]),
        )
        batch_pre["bsgs_tuned"] = bsgs_pre_row
        all_rows.append(bsgs_pre_row)

        for idx, (true_k, target_pt) in enumerate(targets[:k]):
            run_seed = seed + order * 10000 + k * 100 + idx
            dp_res = _timed(lambda: dp_solver.solve_target(target_pt, seed=run_seed), profile)
            dp_row = _target_row(
                curve,
                order,
                base_size,
                batch_size=k,
                idx=idx,
                true_k=true_k,
                target_pt=target_pt,
                solver_name="shared_dp_rho",
                res=dp_res,
                work_units=dp_res["walk_steps"],
                counts=dp_res["counts"],
            )
            batch_targets["shared_dp_rho"].append(dp_row)
            all_rows.append(dp_row)

            bsgs_res = _timed(lambda: bsgs_solver.solve_target(target_pt), profile)
            bsgs_row = _target_row(
                curve,
                order,
                base_size,
                batch_size=k,
                idx=idx,
                true_k=true_k,
                target_pt=target_pt,
                solver_name="bsgs_tuned",
                res=bsgs_res,
                work_units=bsgs_res["giant_steps"],
                counts=bsgs_res["counts"],
            )
            batch_targets["bsgs_tuned"].append(bsgs_row)
            all_rows.append(bsgs_row)

        batch_totals: dict[str, dict] = {}
        sqrt_kn = sqrt(k * order)
        for solver_name in SOLVERS:
            pre = batch_pre[solver_name]
            trecs = batch_targets[solver_name]
            pre_fops = 0 if pre is None else pre["field_ops"]
            pre_gops = 0 if pre is None else pre["group_ops"]
            pre_lops = 0 if pre is None else pre["linalg_ops"]
            q_fops = [r["field_ops"] for r in trecs]
            q_gops = [r["group_ops"] for r in trecs]
            units = [r["work_units"] for r in trecs]
            total_fops = pre_fops + sum(q_fops)
            total_gops = pre_gops + sum(q_gops)
            item = dict(
                p=curve.p,
                a=curve.a,
                b=curve.b,
                order=order,
                base_size=base_size,
                batch_size=k,
                solver=solver_name,
                verified_targets=sum(int(r["verified"]) for r in trecs),
                total_retries=(0 if pre is None else pre["retries"]) + sum(r["retries"] for r in trecs),
                total_escapes=(0 if pre is None else pre["escapes"]) + sum(r["escapes"] for r in trecs),
                precompute_field_ops=pre_fops,
                precompute_group_ops=pre_gops,
                precompute_linalg_ops=pre_lops,
                query_field_ops_mean=statistics.mean(q_fops),
                query_group_ops_mean=statistics.mean(q_gops),
                work_units_mean=statistics.mean(units),
                batch_total_field_ops=total_fops,
                batch_total_group_ops=total_gops,
                amortized_field_ops_per_target=total_fops / k,
                amortized_group_ops_per_target=total_gops / k,
                kuhn_struik_group_ratio=total_gops / sqrt_kn,
            )
            if solver_name == "shared_dp_rho" and pre is not None:
                item["dp_mod"] = pre["dp_mod"]
                item["dp_stored"] = pre["dp_stored"]
            if solver_name == "bsgs_tuned" and pre is not None:
                item["baby_size"] = pre["baby_size"]
            if profile:
                pre_ms = 0.0 if pre is None else pre["elapsed_ns"] / 1e6
                pre_bytes = 0 if pre is None else pre["peak_traced_bytes"]
                q_ms = [r["elapsed_ns"] / 1e6 for r in trecs]
                q_bytes = [r["peak_traced_bytes"] for r in trecs]
                item.update(
                    precompute_ms=round(pre_ms, 3),
                    precompute_peak_bytes=pre_bytes,
                    query_ms_mean=round(statistics.mean(q_ms), 3),
                    query_peak_bytes_max=max(q_bytes),
                    batch_total_ms=round(pre_ms + sum(q_ms), 3),
                    peak_bytes_max=max(pre_bytes, max(q_bytes)),
                )
            batch_totals[solver_name] = item

        indep_fops = batch_totals["indep_pollard_rho"]["batch_total_field_ops"]
        shared_fops = batch_totals["shared_dp_rho"]["batch_total_field_ops"]
        for solver_name in SOLVERS:
            item = batch_totals[solver_name]
            item["vs_indep_rho_ratio"] = item["batch_total_field_ops"] / indep_fops
            item["vs_shared_dp_ratio"] = item["batch_total_field_ops"] / shared_fops
            summaries.append(item)

    return all_rows, summaries


def run_benchmark(config: dict, profile: bool = False):
    """Run all fixtures and return raw rows, summary rows, and profile metadata."""
    all_rows: list[dict] = []
    summaries: list[dict] = []
    started_ns = time.perf_counter_ns()
    for fixture in config["fixtures"]:
        rows, summary_items = compare_multitarget_fixture(fixture, config, profile=profile)
        all_rows.extend(rows)
        summaries.extend(summary_items)
    elapsed_ns = time.perf_counter_ns() - started_ns
    profile_info = dict(
        python_version=platform.python_version(),
        seed=config["seed"],
        batch_sizes=config["batch_sizes"],
        fixtures=len(config["fixtures"]),
        total_elapsed_s=round(elapsed_ns / 1e9, 4),
        peak_bytes_max=max((s.get("peak_bytes_max", 0) for s in summaries), default=0),
    )
    return all_rows, summaries, profile_info


def main(argv=None):
    parser = argparse.ArgumentParser(description="AR-011 multi-target ECDLP amortization benchmark")
    parser.add_argument("--config", default="configs/multitarget-comparison.json")
    parser.add_argument("--rows", default=None, help="Optional path to write raw JSONL rows")
    parser.add_argument("--profile", action="store_true", help="Include wall times and tracemalloc peaks")
    args = parser.parse_args(argv)

    config = json.loads(Path(args.config).read_text())
    all_rows, summaries, profile_info = run_benchmark(config, profile=args.profile)

    if args.rows:
        rows_path = Path(args.rows)
        rows_path.parent.mkdir(parents=True, exist_ok=True)
        rows_path.write_text("".join(json.dumps(r) + "\n" for r in all_rows))

    for item in summaries:
        print(json.dumps(item))

    if args.profile:
        profile_path = Path("results/multitarget-comparison-profile.jsonl")
        profile_path.parent.mkdir(parents=True, exist_ok=True)
        lines = [json.dumps(dict(record_type="profile_meta", **profile_info))]
        lines.extend(json.dumps(dict(record_type="profile_summary", **item)) for item in summaries)
        profile_path.write_text("".join(line + "\n" for line in lines))


if __name__ == "__main__":
    main()
