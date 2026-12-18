"""Benchmark certificate-guided Sidon and hybrid chain-Sidon factor bases (AR-015)."""
import argparse
from itertools import combinations
import json
from pathlib import Path
import platform
import statistics
import time
import tracemalloc

from benchmarks.ecdlp_comparison import target_scalars_for_fixture
from src.baselines.pollard_rho import pollard_rho_solve
from src.curve.tiny import Curve
from src.relations.rank_validation import (
    build_target_orders,
    collect_target_coefficient_rows,
    select_bases,
    trace_rank_growth,
    verified_curve_data,
)
from src.solvers.factor_base_selection import (
    analyze_base_2sums,
    select_hybrid_chain_sidon,
    select_sidon_greedy,
)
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


def run_exhaustive_census(fixture: dict, seed: int) -> tuple[list[dict], list[dict]]:
    """Part A: Cross-tabulate Sidon collisions vs rank on exhaustive tiny curves."""
    curve = Curve(fixture["p"], fixture["a"], fixture["b"])
    order = fixture["order"]
    generator = tuple(fixture["generator"])
    cd = verified_curve_data(curve, order, generator)
    target_seq = build_target_orders(cd, seed + order)["canonical_coordinate"]
    coord_xs = sorted(cd.reps)

    raw_rows: list[dict] = []
    summaries: list[dict] = []
    for base_size in fixture["base_sizes"]:
        buckets: dict[int, list[dict]] = {}
        for base_xs in combinations(coord_xs, base_size):
            cert = analyze_base_2sums(curve, cd.reps, base_xs)
            trows = collect_target_coefficient_rows(cd, base_xs)
            tr_kl = trace_rank_growth(cd, base_xs, target_seq, trows, "known_log")
            tr_ch = trace_rank_growth(cd, base_xs, target_seq, trows, "collision_homogeneous")
            row = dict(
                section="exhaustive_sidon_rank",
                p=curve.p,
                order=order,
                base_size=base_size,
                base=list(base_xs),
                distinct_canon_sums=cert["distinct_canon_sums"],
                signed_coverage=cert["signed_coverage"],
                pair_collisions=cert["pair_collisions"],
                is_exact_sidon=cert["is_exact_sidon"],
                known_log_steps=tr_kl["steps_to_full_rank"],
                known_log_full_rank=tr_kl["gap_from_full_rank"] == 0,
                collision_hom_rank=tr_ch["rank_after_generator"],
                collision_hom_ncols=tr_ch["ncols"],
                collision_hom_gap=tr_ch["gap_from_full_rank"],
                collision_hom_full_rank=tr_ch["gap_from_full_rank"] == 0,
            )
            raw_rows.append(row)
            buckets.setdefault(cert["pair_collisions"], []).append(row)

        for collisions in sorted(buckets):
            grp = buckets[collisions]
            covs = [r["signed_coverage"] for r in grp]
            kl_steps = [r["known_log_steps"] for r in grp if r["known_log_steps"] is not None]
            gaps = [r["collision_hom_gap"] for r in grp]
            summaries.append(dict(
                section="exhaustive_sidon_rank",
                p=curve.p,
                order=order,
                base_size=base_size,
                pair_collisions=collisions,
                bases=len(grp),
                exact_sidon_bases=sum(1 for r in grp if r["is_exact_sidon"]),
                signed_coverage_range=[min(covs), max(covs)],
                known_log_full_rank_bases=sum(1 for r in grp if r["known_log_full_rank"]),
                known_log_steps_mean=statistics.mean(kl_steps) if kl_steps else None,
                collision_hom_full_rank_bases=sum(1 for r in grp if r["collision_hom_full_rank"]),
                collision_hom_gap_mean=statistics.mean(gaps),
                collision_hom_gap_range=[min(gaps), max(gaps)],
            ))
    return raw_rows, summaries


def _select_by_name(
    cd,
    selector: str,
    size: int,
    seed: int,
    candidate_budget: int,
    profile: bool,
) -> dict:
    """Dispatch deterministic factor-base selection with optional profiling."""
    if selector == "random_no_g":
        def run_rand():
            bx = select_bases(cd, size, seed)["random_no_g"]
            cert = analyze_base_2sums(cd.curve, cd.reps, bx)
            return dict(
                selector="random_no_g",
                base_xs=bx,
                selection_counts=dict(total_field_ops=0, total_group_ops=0),
                certificate=cert,
            )
        return _timed(run_rand, profile)

    if selector == "orbit_prefix":
        def run_orbit():
            bx = select_bases(cd, size, seed)["orbit_prefix"]
            cert = analyze_base_2sums(cd.curve, cd.reps, bx)
            return dict(
                selector="orbit_prefix",
                base_xs=bx,
                selection_counts=dict(total_field_ops=0, total_group_ops=0),
                certificate=cert,
            )
        return _timed(run_orbit, profile)

    if selector == "sidon_greedy":
        return _timed(
            lambda: select_sidon_greedy(
                cd.curve,
                cd.reps,
                cd.generator[0],
                size,
                seed=seed + 999,
                candidate_budget=candidate_budget,
            ),
            profile,
        )

    if selector == "hybrid_chain_sidon":
        return _timed(
            lambda: select_hybrid_chain_sidon(
                cd.curve,
                cd.reps,
                cd.generator[0],
                size,
                seed=seed + 1999,
                candidate_budget=candidate_budget,
            ),
            profile,
        )

    raise ValueError(f"unknown selector: {selector}")


def run_rank_vs_coverage(fixture: dict, config: dict, profile: bool) -> list[dict]:
    """Part B: Compare rank-vs-coverage across selectors on scaling fixtures."""
    seed = config["seed"]
    budget = config["candidate_budget"]
    curve = Curve(fixture["p"], fixture["a"], fixture["b"])
    order = fixture["order"]
    generator = tuple(fixture["generator"])
    cd = verified_curve_data(curve, order, generator)
    target_seq = build_target_orders(cd, seed + order)["random_canonical"]

    rows: list[dict] = []
    for base_size in fixture["base_sizes"]:
        for selector in ("random_no_g", "sidon_greedy", "hybrid_chain_sidon", "orbit_prefix"):
            sel = _select_by_name(cd, selector, base_size, seed + order + base_size, budget, profile)
            bx = sel["base_xs"]
            trows = collect_target_coefficient_rows(cd, bx)
            tr_kl = trace_rank_growth(cd, bx, target_seq, trows, "known_log")
            tr_ch = trace_rank_growth(cd, bx, target_seq, trows, "collision_homogeneous")
            cert = sel["certificate"]
            rec = dict(
                section="rank_vs_coverage",
                p=curve.p,
                order=order,
                base_size=base_size,
                selector=selector,
                distinct_canon_sums=cert["distinct_canon_sums"],
                max_pair_sums=cert["max_pair_sums"],
                signed_coverage=cert["signed_coverage"],
                pair_collisions=cert["pair_collisions"],
                is_exact_sidon=cert["is_exact_sidon"],
                coverage_efficiency=cert["coverage_efficiency"],
                selection_field_ops=sel["selection_counts"]["total_field_ops"],
                selection_group_ops=sel["selection_counts"]["total_group_ops"],
                known_log_steps_to_full_rank=tr_kl["steps_to_full_rank"],
                known_log_verified=tr_kl["verified_solve"],
                collision_hom_rank=tr_ch["rank_after_generator"],
                collision_hom_ncols=tr_ch["ncols"],
                collision_hom_gap=tr_ch["gap_from_full_rank"],
                collision_hom_verified=tr_ch["verified_solve"],
            )
            if profile:
                rec["selection_elapsed_ns"] = sel["elapsed_ns"]
                rec["selection_peak_traced_bytes"] = sel["peak_traced_bytes"]
            rows.append(rec)
    return rows


def run_ecdlp_comparison(
    fixture: dict, config: dict, profile: bool
) -> tuple[list[dict], list[dict]]:
    """Part C: Paired Pollard rho vs index calculus across base selectors."""
    seed = config["seed"]
    budget = config["candidate_budget"]
    multi_trials = config["multi_seed_trials"]
    curve = Curve(fixture["p"], fixture["a"], fixture["b"])
    order = fixture["order"]
    generator = tuple(fixture["generator"])
    base_size = fixture["base_size"]
    cd = verified_curve_data(curve, order, generator)

    scalars = target_scalars_for_fixture(order, config["targets_per_curve"], seed)
    targets = [(k, scalar_mul(curve, k, generator)) for k in scalars]

    target_rows: list[dict] = []
    summaries: list[dict] = []

    # Baseline: full-group Pollard rho on identical targets.
    rho_recs: list[dict] = []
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
        rec = dict(
            section="ecdlp_comparison",
            p=curve.p,
            order=order,
            base_size=base_size,
            selector="none",
            solver="pollard_rho",
            target_index=idx,
            true_scalar=true_k,
            recovered_scalar=rho_res["recovered_scalar"],
            verified=rho_res["verified"],
            retries=rho_res["retries"],
            work_units=rho_res["walk_steps"],
            setup_field_ops=rho_res["setup_counts"]["total_field_ops"],
            search_field_ops=rho_res["search_counts"]["total_field_ops"],
            query_field_ops=rho_res["total_counts"]["total_field_ops"],
            query_group_ops=rho_res["total_counts"]["total_group_ops"],
            **({k: rho_res[k] for k in ("elapsed_ns", "peak_traced_bytes")} if profile else {}),
        )
        rho_recs.append(rec)
        target_rows.append(rec)

    rho_summary = dict(
        section="ecdlp_comparison",
        p=curve.p,
        a=curve.a,
        b=curve.b,
        order=order,
        base_size=base_size,
        selector="none",
        solver="pollard_rho",
        targets=len(rho_recs),
        verified_targets=sum(r["verified"] for r in rho_recs),
        total_retries=sum(r["retries"] for r in rho_recs),
        work_units_mean=statistics.mean(r["work_units"] for r in rho_recs),
        query_field_ops_mean=statistics.mean(r["query_field_ops"] for r in rho_recs),
        query_group_ops_mean=statistics.mean(r["query_group_ops"] for r in rho_recs),
        single_target_total_field_ops=statistics.mean(r["query_field_ops"] for r in rho_recs),
    )
    if profile:
        rho_summary["query_elapsed_ns_mean"] = statistics.mean(r["elapsed_ns"] for r in rho_recs)
        rho_summary["query_peak_traced_bytes_max"] = max(r["peak_traced_bytes"] for r in rho_recs)
        rho_summary["python"] = platform.python_version()
    summaries.append(rho_summary)

    # Index-calculus selectors & modes.
    for selector in ("random_no_g", "sidon_greedy", "hybrid_chain_sidon"):
        # Multi-seed certificate stability check (without repeating 10-target solves).
        trial_covs: list[int] = []
        trial_colls: list[int] = []
        trial_sel_ops: list[int] = []
        for s_off in range(multi_trials):
            t_sel = _select_by_name(
                cd, selector, base_size, seed + order + base_size + s_off * 31, budget, False
            )
            trial_covs.append(t_sel["certificate"]["distinct_canon_sums"])
            trial_colls.append(t_sel["certificate"]["pair_collisions"])
            trial_sel_ops.append(t_sel["selection_counts"]["total_field_ops"])

        sel = _select_by_name(cd, selector, base_size, seed + order + base_size, budget, profile)
        base_reps = {x: cd.reps[x] for x in sel["base_xs"]}
        cert = sel["certificate"]

        for mode in ("pair_table", "semaev_quadratic"):
            solver = IndexCalculusSolver(curve, order, generator, base_reps, mode=mode)
            pre = _timed(lambda s=solver: s.precompute(seed=seed + order), profile)
            mode_recs: list[dict] = []
            for idx, (true_k, target_pt) in enumerate(targets):
                run_seed = seed + order * 100 + idx
                res = _timed(lambda s=solver: s.solve_target(target_pt, seed=run_seed), profile)
                if res["recovered_scalar"] != true_k:
                    raise ValueError(f"{selector}/{mode} mismatch: {res['recovered_scalar']} != {true_k}")
                rec = dict(
                    section="ecdlp_comparison",
                    p=curve.p,
                    order=order,
                    base_size=base_size,
                    selector=selector,
                    solver=mode,
                    target_index=idx,
                    true_scalar=true_k,
                    recovered_scalar=res["recovered_scalar"],
                    verified=res["verified"],
                    retries=res["retries"],
                    work_units=res["probes"],
                    setup_field_ops=0,
                    search_field_ops=res["counts"]["total_field_ops"],
                    query_field_ops=res["counts"]["total_field_ops"],
                    query_group_ops=res["counts"]["total_group_ops"],
                    **({k: res[k] for k in ("elapsed_ns", "peak_traced_bytes")} if profile else {}),
                )
                mode_recs.append(rec)
                target_rows.append(rec)

            q_mean = statistics.mean(r["query_field_ops"] for r in mode_recs)
            pre_ops = pre["total_counts"]["total_field_ops"]
            sel_ops = sel["selection_counts"]["total_field_ops"]
            summary = dict(
                section="ecdlp_comparison",
                p=curve.p,
                a=curve.a,
                b=curve.b,
                order=order,
                base_size=base_size,
                selector=selector,
                solver=mode,
                targets=len(mode_recs),
                verified_targets=sum(r["verified"] for r in mode_recs),
                total_retries=sum(r["retries"] for r in mode_recs),
                work_units_mean=statistics.mean(r["work_units"] for r in mode_recs),
                work_units_range=[
                    min(r["work_units"] for r in mode_recs),
                    max(r["work_units"] for r in mode_recs),
                ],
                certificate=dict(
                    distinct_canon_sums=cert["distinct_canon_sums"],
                    max_pair_sums=cert["max_pair_sums"],
                    pair_collisions=cert["pair_collisions"],
                    is_exact_sidon=cert["is_exact_sidon"],
                    coverage_efficiency=cert["coverage_efficiency"],
                    multi_seed_canon_sums_mean=statistics.mean(trial_covs),
                    multi_seed_canon_sums_range=[min(trial_covs), max(trial_covs)],
                    multi_seed_collisions_mean=statistics.mean(trial_colls),
                    multi_seed_sel_ops_mean=statistics.mean(trial_sel_ops),
                ),
                selection=dict(
                    field_ops=sel_ops,
                    group_ops=sel["selection_counts"]["total_group_ops"],
                    candidates_tested=sel.get("candidates_tested", 0),
                    early_exits=sel.get("early_exits", 0),
                ),
                precompute=dict(
                    probes=pre["probes"],
                    hits=pre["hits"],
                    rows_collected=pre["rows_collected"],
                    retries=pre["retries"],
                    field_ops=pre_ops,
                    group_ops=pre["total_counts"]["total_group_ops"],
                    linalg_ops=pre["total_counts"]["linalg_ops"],
                ),
                query_field_ops_mean=q_mean,
                query_group_ops_mean=statistics.mean(r["query_group_ops"] for r in mode_recs),
                single_target_excl_selection=pre_ops + q_mean,
                single_target_incl_selection=sel_ops + pre_ops + q_mean,
            )
            if profile:
                summary["selection"]["elapsed_ns"] = sel["elapsed_ns"]
                summary["selection"]["peak_traced_bytes"] = sel["peak_traced_bytes"]
                summary["precompute"]["elapsed_ns"] = pre["elapsed_ns"]
                summary["precompute"]["peak_traced_bytes"] = pre["peak_traced_bytes"]
                summary["query_elapsed_ns_mean"] = statistics.mean(r["elapsed_ns"] for r in mode_recs)
                summary["query_peak_traced_bytes_max"] = max(
                    r["peak_traced_bytes"] for r in mode_recs
                )
                summary["python"] = platform.python_version()
            summaries.append(summary)

    return target_rows, summaries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config", type=Path, default=Path("configs/sidon-factor-bases.json")
    )
    parser.add_argument("--rows", type=argparse.FileType("w"))
    parser.add_argument("--exhaustive-rows", type=argparse.FileType("w"))
    parser.add_argument("--profile", action="store_true")
    args = parser.parse_args()

    config = json.loads(args.config.read_text())
    seed = config["seed"]

    for fixture in config["exhaustive_fixtures"]:
        ex_rows, ex_summaries = run_exhaustive_census(fixture, seed)
        if args.exhaustive_rows:
            for row in ex_rows:
                print(json.dumps(row, separators=(",", ":")), file=args.exhaustive_rows)
        for summary in ex_summaries:
            print(json.dumps(summary))

    for fixture in config["rank_scaling_fixtures"]:
        for row in run_rank_vs_coverage(fixture, config, args.profile):
            print(json.dumps(row))

    for fixture in config["ecdlp_fixtures"]:
        t_rows, ecdlp_summaries = run_ecdlp_comparison(fixture, config, args.profile)
        if args.rows:
            for row in t_rows:
                print(json.dumps(row, separators=(",", ":")), file=args.rows)
        for summary in ecdlp_summaries:
            print(json.dumps(summary))


if __name__ == "__main__":
    main()
