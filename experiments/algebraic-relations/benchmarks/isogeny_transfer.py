"""Benchmark AR-010: j=1728 aut4 equivalence classes and explicit Velu 3-isogeny transfer."""
import argparse
import json
import platform
import random
import statistics
import time
import tracemalloc
from pathlib import Path

from benchmarks.ecdlp_comparison import _timed, target_scalars_for_fixture
from src.baselines.pollard_rho import pollard_rho_solve
from src.baselines.pollard_rho_equiv import pollard_rho_dp_solve
from src.curve.tiny import Curve
from src.relations.rank_validation import select_bases, verified_curve_data
from src.solvers.endomorphism import (
    IndexCalculusAut4Solver,
    canonicalize_point,
    j1728_endomorphism_params,
)
from src.solvers.index_calculus import IndexCalculusSolver
from src.solvers.isogeny import (
    Iso3IndexCalculusSolver,
    audit_isogeny_factor_base_transfer,
    iso3_pollard_rho_solve,
    iso3_to_j0_dp_aut6_solve,
    velu_3_isogeny,
    verified_subgroup_data,
    verify_dual_3_isogeny,
    verify_isogeny_homomorphism,
)
from src.solvers.modular_rank import scalar_mul


def select_aut4_base_reps(subgroup_data, endo, size: int, seed: int) -> dict[int, tuple[int, int]]:
    """Sample `size` base points from distinct aut4 equivalence classes excluding G's class."""
    p = subgroup_data.curve.p
    n = subgroup_data.order
    g_canon, _ = canonicalize_point(subgroup_data.generator, p, n, "aut4", endo)
    classes: set[tuple[int, int]] = set()
    for pt in subgroup_data.reps.values():
        cpt, _ = canonicalize_point(pt, p, n, "aut4", endo)
        if cpt != g_canon:
            classes.add(cpt)
    pool = sorted(classes)
    rng = random.Random(seed)
    chosen = sorted(rng.sample(pool, size))
    return {pt[0]: pt for pt in chosen}


def compare_j1728_fixture(fixture: dict, config: dict, is_j1728: bool, profile: bool = False):
    """Run dp_vanilla, dp_neg, and (on j=1728) dp_aut4 + pair_table_aut4."""
    seed = config["seed"]
    curve = Curve(fixture["p"], fixture["a"], fixture["b"])
    order = fixture["order"]
    cofactor = fixture["cofactor"]
    generator = tuple(fixture["generator"])
    sub_data = verified_subgroup_data(curve, order, generator, expected_cofactor=cofactor)

    scalars = target_scalars_for_fixture(order, config["targets_per_curve"], seed)
    targets = [(k, scalar_mul(curve, k, generator)) for k in scalars]

    endo = None
    endo_pre = None
    aut4_solver = None
    aut4_pre = None
    modes = ["vanilla", "neg"]

    if is_j1728:
        if not profile:
            endo, endo_pre = j1728_endomorphism_params(curve, order, generator)
        else:
            tracemalloc.start()
            t0 = time.perf_counter_ns()
            endo, endo_pre = j1728_endomorphism_params(curve, order, generator)
            endo_pre["elapsed_ns"] = time.perf_counter_ns() - t0
            endo_pre["peak_traced_bytes"] = tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()

        modes.append("aut4")
        base_size = fixture["base_size"]
        base_reps = select_aut4_base_reps(sub_data, endo, base_size, seed + order + base_size)
        aut4_solver = IndexCalculusAut4Solver(curve, order, generator, base_reps, endo)
        aut4_pre = _timed(lambda: aut4_solver.precompute(seed=seed + order), profile)
        aut4_pre.update(p=curve.p, order=order, cofactor=cofactor, base=list(base_reps))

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
                    endo=endo if m == "aut4" else None,
                    branches=config["pollard_branches"],
                ),
                profile,
            )
            if res["recovered_scalar"] != true_k:
                raise ValueError(f"dp_{mode} mismatch: {res['recovered_scalar']} != {true_k}")
            records.append(dict(
                suite="j1728",
                p=curve.p,
                a=curve.a,
                b=curve.b,
                cofactor=cofactor,
                order=order,
                family="j1728" if is_j1728 else "general",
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

        if aut4_solver is not None:
            res = _timed(lambda: aut4_solver.solve_target(target_pt, seed=run_seed), profile)
            if res["recovered_scalar"] != true_k:
                raise ValueError(f"pair_table_aut4 mismatch: {res['recovered_scalar']} != {true_k}")
            records.append(dict(
                suite="j1728",
                p=curve.p,
                a=curve.a,
                b=curve.b,
                cofactor=cofactor,
                order=order,
                family="j1728",
                base_size=fixture["base_size"],
                target_index=idx,
                true_scalar=true_k,
                solver="pair_table_aut4",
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

    return endo_pre, aut4_pre, records


def _summarize_j1728(fixture, is_j1728: bool, endo_pre, aut4_pre, records, profile: bool):
    solvers = ["dp_vanilla", "dp_neg"]
    if is_j1728:
        solvers.extend(["dp_aut4", "pair_table_aut4"])
    for solver_name in solvers:
        recs = [r for r in records if r["solver"] == solver_name]
        units = [r["work_units"] for r in recs]
        summary = dict(
            suite="j1728",
            p=fixture["p"],
            a=fixture["a"],
            b=fixture["b"],
            cofactor=fixture["cofactor"],
            order=fixture["order"],
            family="j1728" if is_j1728 else "general",
            solver=solver_name,
            targets=len(recs),
            verified_targets=sum(r["verified"] for r in recs),
            total_escapes=sum(r["escapes"] for r in recs),
            total_retries=sum(r["retries"] for r in recs),
            work_units_mean=statistics.mean(units),
            work_units_range=[min(units), max(units)],
            setup_field_ops_mean=statistics.mean(r["setup_field_ops"] for r in recs),
            setup_group_ops_mean=statistics.mean(r["setup_group_ops"] for r in recs),
            search_field_ops_mean=statistics.mean(r["search_field_ops"] for r in recs),
            search_group_ops_mean=statistics.mean(r["search_group_ops"] for r in recs),
            query_field_ops_mean=statistics.mean(r["total_field_ops"] for r in recs),
            query_group_ops_mean=statistics.mean(r["total_group_ops"] for r in recs),
        )
        if solver_name in ("dp_aut4", "pair_table_aut4") and endo_pre is not None:
            summary["endo_precompute"] = endo_pre
        if solver_name == "pair_table_aut4" and aut4_pre is not None:
            summary["base_size"] = fixture["base_size"]
            summary["table_precompute"] = dict(
                table_classes=aut4_pre["table_classes"],
                probes=aut4_pre["probes"],
                hits=aut4_pre["hits"],
                rows_collected=aut4_pre["rows_collected"],
                retries=aut4_pre["retries"],
                field_ops=aut4_pre["total_counts"]["total_field_ops"],
                group_ops=aut4_pre["total_counts"]["total_group_ops"],
                linalg_ops=aut4_pre["total_counts"]["linalg_ops"],
                **(
                    {
                        "elapsed_ns": aut4_pre["elapsed_ns"],
                        "peak_traced_bytes": aut4_pre["peak_traced_bytes"],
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


def run_isogeny_tiny_audit(fixture: dict) -> dict:
    """Verify full homomorphism, dual isogeny, and S3 factor-base invariance on small curves."""
    curve = Curve(fixture["p"], fixture["a"], fixture["b"])
    order = fixture["order"]
    generator = tuple(fixture["generator"])
    x0 = fixture["kernel_x"]
    data = verified_curve_data(curve, order, generator)
    _, phi = velu_3_isogeny(curve, x0)
    verify_isogeny_homomorphism(phi, [None, *data.points])
    dual_root, iso_u = verify_dual_3_isogeny(curve, x0, generator)
    audit = audit_isogeny_factor_base_transfer(
        curve, order, generator, x0, max_base_size=fixture["max_base_size"]
    )
    audit["suite"] = "isogeny_tiny_audit"
    audit["dual_root"] = dual_root
    audit["dual_iso_u"] = iso_u
    audit["homomorphism_pairs_checked"] = order * order
    return audit


def compare_isogeny_scaling_fixture(fixture: dict, config: dict, profile: bool = False):
    """Compare direct curve solving vs 3-isogeny transferred solving on prime-order curves."""
    seed = config["seed"]
    curve = Curve(fixture["p"], fixture["a"], fixture["b"])
    order = fixture["order"]
    generator = tuple(fixture["generator"])
    x0 = fixture["kernel_x"]
    base_size = fixture["base_size"]
    curve_data = verified_curve_data(curve, order, generator)

    scalars = target_scalars_for_fixture(order, config["targets_per_curve"], seed)
    targets = [(k, scalar_mul(curve, k, generator)) for k in scalars]

    base_xs = select_bases(curve_data, base_size, seed + order + base_size)["random_no_g"]
    base_reps = {x: curve_data.reps[x] for x in base_xs}

    direct_pt = IndexCalculusSolver(curve, order, generator, base_reps, mode="pair_table")
    direct_pre = _timed(lambda: direct_pt.precompute(seed=seed + order), profile)

    iso_pt = Iso3IndexCalculusSolver(
        curve, order, generator, base_size=base_size, mode="pair_table", seed=seed, x0=x0
    )
    iso_pre = _timed(lambda: iso_pt.precompute(seed=seed + order), profile)

    records = []
    for idx, (true_k, target_pt) in enumerate(targets):
        run_seed = seed + order * 100 + idx

        res_rho = _timed(
            lambda: pollard_rho_solve(
                curve, order, generator, target_pt, seed=run_seed, branches=config["pollard_branches"]
            ),
            profile,
        )
        if res_rho["recovered_scalar"] != true_k:
            raise ValueError("direct pollard_rho mismatch")
        records.append(dict(
            suite="isogeny_transfer",
            p=curve.p,
            a=curve.a,
            b=curve.b,
            order=order,
            target_index=idx,
            true_scalar=true_k,
            solver="pollard_rho_direct",
            recovered_scalar=res_rho["recovered_scalar"],
            verified=res_rho["verified"],
            work_units=res_rho["walk_steps"],
            retries=res_rho["retries"],
            iso_field_ops=0,
            search_field_ops=res_rho["search_counts"]["total_field_ops"],
            total_field_ops=res_rho["total_counts"]["total_field_ops"],
            total_group_ops=res_rho["total_counts"]["total_group_ops"],
            **({k: res_rho[k] for k in ("elapsed_ns", "peak_traced_bytes")} if profile else {}),
        ))

        res_irho = _timed(
            lambda: iso3_pollard_rho_solve(
                curve, order, generator, target_pt, seed=run_seed, x0=x0, branches=config["pollard_branches"]
            ),
            profile,
        )
        if res_irho["recovered_scalar"] != true_k:
            raise ValueError("iso3 pollard_rho mismatch")
        records.append(dict(
            suite="isogeny_transfer",
            p=curve.p,
            a=curve.a,
            b=curve.b,
            order=order,
            codomain=list(res_irho["codomain"]),
            target_index=idx,
            true_scalar=true_k,
            solver="iso3_pollard_rho",
            recovered_scalar=res_irho["recovered_scalar"],
            verified=res_irho["verified"],
            work_units=res_irho["walk_steps"],
            retries=res_irho["retries"],
            iso_field_ops=res_irho["iso_counts"]["total_field_ops"],
            search_field_ops=res_irho["search_counts"]["total_field_ops"],
            total_field_ops=res_irho["total_with_iso_counts"]["total_field_ops"],
            total_group_ops=res_irho["total_with_iso_counts"]["total_group_ops"],
            **({k: res_irho[k] for k in ("elapsed_ns", "peak_traced_bytes")} if profile else {}),
        ))

        res_dpt = _timed(lambda: direct_pt.solve_target(target_pt, seed=run_seed), profile)
        if res_dpt["recovered_scalar"] != true_k:
            raise ValueError("direct pair_table mismatch")
        records.append(dict(
            suite="isogeny_transfer",
            p=curve.p,
            a=curve.a,
            b=curve.b,
            order=order,
            base_size=base_size,
            target_index=idx,
            true_scalar=true_k,
            solver="pair_table_direct",
            recovered_scalar=res_dpt["recovered_scalar"],
            verified=res_dpt["verified"],
            work_units=res_dpt["probes"],
            retries=res_dpt["retries"],
            iso_field_ops=0,
            search_field_ops=res_dpt["counts"]["total_field_ops"],
            total_field_ops=res_dpt["counts"]["total_field_ops"],
            total_group_ops=res_dpt["counts"]["total_group_ops"],
            **({k: res_dpt[k] for k in ("elapsed_ns", "peak_traced_bytes")} if profile else {}),
        ))

        res_ipt = _timed(lambda: iso_pt.solve_target(target_pt, seed=run_seed), profile)
        if res_ipt["recovered_scalar"] != true_k:
            raise ValueError("iso3 pair_table mismatch")
        records.append(dict(
            suite="isogeny_transfer",
            p=curve.p,
            a=curve.a,
            b=curve.b,
            order=order,
            base_size=base_size,
            codomain=list(iso_pre["codomain"]),
            target_index=idx,
            true_scalar=true_k,
            solver="iso3_pair_table",
            recovered_scalar=res_ipt["recovered_scalar"],
            verified=res_ipt["verified"],
            work_units=res_ipt["probes"],
            retries=res_ipt["retries"],
            iso_field_ops=res_ipt["iso_map_counts"]["total_field_ops"],
            search_field_ops=res_ipt["counts"]["total_field_ops"],
            total_field_ops=res_ipt["total_with_iso_counts"]["total_field_ops"],
            total_group_ops=res_ipt["total_with_iso_counts"]["total_group_ops"],
            **({k: res_ipt[k] for k in ("elapsed_ns", "peak_traced_bytes")} if profile else {}),
        ))

    return direct_pre, iso_pre, records


def _summarize_isogeny_transfer(fixture, direct_pre, iso_pre, records, profile: bool):
    for solver_name in ("pollard_rho_direct", "iso3_pollard_rho", "pair_table_direct", "iso3_pair_table"):
        recs = [r for r in records if r["solver"] == solver_name]
        units = [r["work_units"] for r in recs]
        summary = dict(
            suite="isogeny_transfer",
            p=fixture["p"],
            a=fixture["a"],
            b=fixture["b"],
            order=fixture["order"],
            solver=solver_name,
            targets=len(recs),
            verified_targets=sum(r["verified"] for r in recs),
            total_retries=sum(r["retries"] for r in recs),
            work_units_mean=statistics.mean(units),
            work_units_range=[min(units), max(units)],
            iso_field_ops_mean=statistics.mean(r["iso_field_ops"] for r in recs),
            search_field_ops_mean=statistics.mean(r["search_field_ops"] for r in recs),
            query_field_ops_mean=statistics.mean(r["total_field_ops"] for r in recs),
            query_group_ops_mean=statistics.mean(r["total_group_ops"] for r in recs),
        )
        if solver_name == "pair_table_direct":
            summary["base_size"] = fixture["base_size"]
            summary["precompute"] = dict(
                probes=direct_pre["probes"],
                hits=direct_pre["hits"],
                field_ops=direct_pre["total_counts"]["total_field_ops"],
                group_ops=direct_pre["total_counts"]["total_group_ops"],
                linalg_ops=direct_pre["total_counts"]["linalg_ops"],
                **({k: direct_pre[k] for k in ("elapsed_ns", "peak_traced_bytes")} if profile else {}),
            )
        if solver_name == "iso3_pair_table":
            summary["base_size"] = fixture["base_size"]
            summary["codomain"] = list(iso_pre["codomain"])
            summary["precompute"] = dict(
                probes=iso_pre["probes"],
                hits=iso_pre["hits"],
                iso_setup_field_ops=iso_pre["iso_setup_counts"]["total_field_ops"],
                field_ops=iso_pre["total_with_iso_counts"]["total_field_ops"],
                group_ops=iso_pre["total_with_iso_counts"]["total_group_ops"],
                linalg_ops=iso_pre["total_with_iso_counts"]["linalg_ops"],
                **({k: iso_pre[k] for k in ("elapsed_ns", "peak_traced_bytes")} if profile else {}),
            )
        if profile:
            summary["query_elapsed_ns_mean"] = statistics.mean(r["elapsed_ns"] for r in recs)
            summary["query_peak_traced_bytes_max"] = max(r["peak_traced_bytes"] for r in recs)
            summary["python"] = platform.python_version()
        yield summary


def compare_iso3_to_j0_fixture(fixture: dict, config: dict, profile: bool = False):
    """Compare direct dp_vanilla vs 3-isogeny push onto j=0 (dp_aut6)."""
    seed = config["seed"]
    curve = Curve(fixture["p"], fixture["a"], fixture["b"])
    order = fixture["order"]
    generator = tuple(fixture["generator"])
    x0 = fixture["kernel_x"]
    verified_curve_data(curve, order, generator)

    scalars = target_scalars_for_fixture(order, config["targets_per_curve"], seed)
    targets = [(k, scalar_mul(curve, k, generator)) for k in scalars]

    records = []
    for idx, (true_k, target_pt) in enumerate(targets):
        run_seed = seed + order * 100 + idx
        res_direct = _timed(
            lambda: pollard_rho_dp_solve(
                curve, order, generator, target_pt, mode="vanilla", seed=run_seed, branches=config["pollard_branches"]
            ),
            profile,
        )
        if res_direct["recovered_scalar"] != true_k:
            raise ValueError("direct dp_vanilla mismatch")
        records.append(dict(
            suite="iso3_to_j0",
            p=curve.p,
            a=curve.a,
            b=curve.b,
            order=order,
            target_index=idx,
            true_scalar=true_k,
            solver="dp_vanilla_direct",
            recovered_scalar=res_direct["recovered_scalar"],
            verified=res_direct["verified"],
            work_units=res_direct["walk_steps"],
            escapes=res_direct["escapes"],
            retries=res_direct["retries"],
            iso_field_ops=0,
            endo_field_ops=0,
            search_field_ops=res_direct["search_counts"]["total_field_ops"],
            total_field_ops=res_direct["total_counts"]["total_field_ops"],
            **({k: res_direct[k] for k in ("elapsed_ns", "peak_traced_bytes")} if profile else {}),
        ))

        res_iso_j0 = _timed(
            lambda: iso3_to_j0_dp_aut6_solve(
                curve, order, generator, target_pt, seed=run_seed, x0=x0, branches=config["pollard_branches"]
            ),
            profile,
        )
        if res_iso_j0["recovered_scalar"] != true_k:
            raise ValueError("iso3_to_j0 dp_aut6 mismatch")
        records.append(dict(
            suite="iso3_to_j0",
            p=curve.p,
            a=curve.a,
            b=curve.b,
            order=order,
            codomain=list(res_iso_j0["codomain"]),
            target_index=idx,
            true_scalar=true_k,
            solver="iso3_to_j0_dp_aut6",
            recovered_scalar=res_iso_j0["recovered_scalar"],
            verified=res_iso_j0["verified"],
            work_units=res_iso_j0["walk_steps"],
            escapes=res_iso_j0["escapes"],
            retries=res_iso_j0["retries"],
            iso_field_ops=res_iso_j0["iso_counts"]["total_field_ops"],
            endo_field_ops=res_iso_j0["endo_precompute"]["total_field_ops"],
            search_field_ops=res_iso_j0["search_counts"]["total_field_ops"],
            total_field_ops=res_iso_j0["total_with_iso_counts"]["total_field_ops"],
            **({k: res_iso_j0[k] for k in ("elapsed_ns", "peak_traced_bytes")} if profile else {}),
        ))

    return records


def _summarize_iso3_to_j0(fixture, records, profile: bool):
    for solver_name in ("dp_vanilla_direct", "iso3_to_j0_dp_aut6"):
        recs = [r for r in records if r["solver"] == solver_name]
        units = [r["work_units"] for r in recs]
        summary = dict(
            suite="iso3_to_j0",
            p=fixture["p"],
            a=fixture["a"],
            b=fixture["b"],
            order=fixture["order"],
            solver=solver_name,
            targets=len(recs),
            verified_targets=sum(r["verified"] for r in recs),
            total_escapes=sum(r["escapes"] for r in recs),
            total_retries=sum(r["retries"] for r in recs),
            work_units_mean=statistics.mean(units),
            work_units_range=[min(units), max(units)],
            iso_field_ops_mean=statistics.mean(r["iso_field_ops"] for r in recs),
            endo_field_ops_mean=statistics.mean(r["endo_field_ops"] for r in recs),
            search_field_ops_mean=statistics.mean(r["search_field_ops"] for r in recs),
            query_field_ops_mean=statistics.mean(r["total_field_ops"] for r in recs),
        )
        if solver_name == "iso3_to_j0_dp_aut6":
            summary["codomain"] = recs[0]["codomain"]
        if profile:
            summary["query_elapsed_ns_mean"] = statistics.mean(r["elapsed_ns"] for r in recs)
            summary["query_peak_traced_bytes_max"] = max(r["peak_traced_bytes"] for r in recs)
            summary["python"] = platform.python_version()
        yield summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/isogeny-transfer.json"))
    parser.add_argument("--rows", type=argparse.FileType("w"))
    parser.add_argument("--profile", action="store_true")
    args = parser.parse_args()

    config = json.loads(args.config.read_text())

    for is_j1728, key in ((True, "j1728_fixtures"), (False, "general_controls")):
        for fixture in config[key]:
            endo_pre, aut4_pre, records = compare_j1728_fixture(fixture, config, is_j1728, args.profile)
            if args.rows:
                for rec in records:
                    print(json.dumps(rec, separators=(",", ":")), file=args.rows)
            for summary in _summarize_j1728(fixture, is_j1728, endo_pre, aut4_pre, records, args.profile):
                print(json.dumps(summary))

    for fixture in config["isogeny_tiny_fixtures"]:
        audit = run_isogeny_tiny_audit(fixture)
        if args.rows:
            print(json.dumps(audit, separators=(",", ":")), file=args.rows)
        print(json.dumps(audit))

    for fixture in config["isogeny_scaling_fixtures"]:
        direct_pre, iso_pre, records = compare_isogeny_scaling_fixture(fixture, config, args.profile)
        if args.rows:
            for rec in records:
                print(json.dumps(rec, separators=(",", ":")), file=args.rows)
        for summary in _summarize_isogeny_transfer(fixture, direct_pre, iso_pre, records, args.profile):
            print(json.dumps(summary))

    for fixture in config["isogeny_to_j0_fixtures"]:
        records = compare_iso3_to_j0_fixture(fixture, config, args.profile)
        if args.rows:
            for rec in records:
                print(json.dumps(rec, separators=(",", ":")), file=args.rows)
        for summary in _summarize_iso3_to_j0(fixture, records, args.profile):
            print(json.dumps(summary))


if __name__ == "__main__":
    main()
