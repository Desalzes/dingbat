"""Benchmark sparse modular linear algebra (SGE + Wiedemann) vs dense RREF and Pollard rho."""
import argparse
import json
from pathlib import Path
import platform
import random
import statistics

from benchmarks.ecdlp_comparison import _timed, target_scalars_for_fixture
from src.baselines.pollard_rho import pollard_rho_solve
from src.curve.tiny import Curve
from src.relations.rank_validation import select_bases, verified_curve_data
from src.relations.sparse_relations import (
    _build_canonical_pair_table,
    _canonical_row_key,
    collect_two_point_relations,
    sample_factor_base,
    verify_prime_order_curve,
)
from src.relations.two_point import negate
from src.solvers.index_calculus import IndexCalculusSolver
from src.solvers.modular_rank import scalar_mul
from src.solvers.sparse_linalg import (
    SparseSystem,
    dense_rref_solve,
    sge_dense_solve,
    sge_reduce,
    sge_wiedemann_solve,
    wiedemann_solve,
)


def _collect_full_rank_three_point_system(
    curve: Curve,
    order: int,
    generator: tuple[int, int],
    base_reps: dict[int, tuple[int, int]],
    seed: int,
) -> tuple[SparseSystem, dict]:
    """Collect balanced weight <= 3 S3-derived relations until full rank mod order."""
    m = len(base_reps)
    pair_table = _build_canonical_pair_table(curve, base_reps)
    base_items = list(enumerate(base_reps.values()))
    rng = random.Random(seed)
    rows: list[tuple[dict[int, int], int]] = []
    seen: set[tuple[tuple[int, int], ...]] = set()
    col_cnt = [0] * m
    alpha = rng.randrange(1, order)
    delta = rng.randrange(1, order)
    target = scalar_mul(curve, alpha, generator)
    step_pt = scalar_mul(curve, delta, generator)
    target_rows = m + max(8, m // 5)
    probes = 0
    rank_checks = 0

    while True:
        while len(rows) < target_rows or min(col_cnt) == 0:
            probes += 1
            if target is not None:
                uncovered = [i for i, cnt in enumerate(col_cnt) if cnt == 0]
                candidates = uncovered if uncovered else [rng.randrange(m) for _ in range(8)]
                for col_k in candidates:
                    _, pk = base_items[col_k]
                    hit = False
                    for sign_k, spk in ((1, pk), (-1, negate(curve.p, pk))):
                        rem = curve.add(target, negate(curve.p, spk))
                        if rem is None:
                            continue
                        entry = pair_table.get(rem[0])
                        if entry is None:
                            continue
                        canon_pt, pair_coeffs = entry
                        flip = 1 if rem == canon_pt else -1
                        row = {col: (flip * v) % order for col, v in pair_coeffs.items()}
                        row[col_k] = (row.get(col_k, 0) + sign_k) % order
                        clean = {col: v for col, v in row.items() if v != 0}
                        if not clean:
                            continue
                        key = _canonical_row_key(clean, order)
                        if key in seen:
                            continue
                        seen.add(key)
                        rows.append((clean, alpha))
                        for col in clean:
                            col_cnt[col] += 1
                        hit = True
                        break
                    if hit:
                        break
            target = curve.add(target, step_pt)
            alpha = (alpha + delta) % order

        rank_checks += 1
        system = SparseSystem.from_rows(m, order, rows)
        try:
            sge_dense_solve(system)
            return system, {
                "relation_type": "three_point_s3",
                "probes": probes,
                "pair_table_entries": len(pair_table),
                "rank_checks": rank_checks,
            }
        except ValueError:
            target_rows = len(rows) + max(4, m // 10)


def _collect_full_rank_two_point_system(
    curve: Curve,
    order: int,
    generator: tuple[int, int],
    base_reps: dict[int, tuple[int, int]],
    seed: int,
) -> tuple[SparseSystem, dict]:
    """Collect weight <= 2 pair-table relations until full rank mod order."""
    m = len(base_reps)
    rows = int(2.2 * m) + 10
    while True:
        system, meta = collect_two_point_relations(curve, order, generator, base_reps, rows, seed)
        try:
            sge_dense_solve(system)
            return system, meta
        except ValueError:
            rows += max(8, m // 2)


def benchmark_matrix_scaling(config: dict, profile: bool = False) -> list[dict]:
    """Compare dense_rref, sge_dense, pure_wiedemann, and sge_wiedemann across m."""
    mc = config["matrix_curve"]
    curve = Curve(mc["p"], mc["a"], mc["b"])
    order = mc["order"]
    generator = tuple(mc["generator"])
    verify_prime_order_curve(curve, order, generator)
    seed = config["seed"]
    records: list[dict] = []

    datasets: list[tuple[str, list[int], object]] = [
        ("three_point_s3", config["three_point_base_sizes"], _collect_full_rank_three_point_system),
        ("two_point_pair_table", config["two_point_base_sizes"], _collect_full_rank_two_point_system),
    ]

    for rel_kind, sizes, collector in datasets:
        for m in sizes:
            base_reps = sample_factor_base(curve, order, generator, m, seed + m)
            system, meta = collector(curve, order, generator, base_reps, seed + m)
            reduction = sge_reduce(system)

            solvers: list[tuple[str, object]] = [
                ("dense_rref", lambda s=system: dense_rref_solve(s)),
                ("sge_dense", lambda s=system: sge_dense_solve(s)),
                ("sge_wiedemann", lambda s=system, sd=seed + m: sge_wiedemann_solve(s, seed=sd)),
            ]
            if rel_kind == "three_point_s3" and m <= config["pure_wiedemann_max_m"]:
                solvers.append(
                    ("pure_wiedemann", lambda s=system, sd=seed + m: wiedemann_solve(s, seed=sd))
                )

            ref_solution: list[int] | None = None
            for solver_name, fn in solvers:
                def _run(solve_fn=fn):
                    sol, st = solve_fn()
                    return {"solution": sol, "stats": st}

                res = _timed(_run, profile)
                sol = res["solution"]
                st = res["stats"]
                if ref_solution is None:
                    ref_solution = sol
                    for x, d in zip(base_reps, sol):
                        if scalar_mul(curve, d, generator) != base_reps[x]:
                            raise ValueError(f"scalar_mul verification failed at m={m}, x={x}")
                elif sol != ref_solution:
                    raise ValueError(f"{solver_name} disagreed with dense_rref at m={m}")

                rec = {
                    "kind": "matrix_scaling",
                    "relation_type": rel_kind,
                    "p": curve.p,
                    "order": order,
                    "base_size": m,
                    "nrows": system.nrows,
                    "nnz": system.nnz,
                    "core_nrows": reduction.stats["core_nrows"],
                    "core_ncols": reduction.stats["core_ncols"],
                    "core_nnz": reduction.stats["core_nnz"],
                    "solver": solver_name,
                    "mod_add": st["mod_add"],
                    "mod_mul": st["mod_mul"],
                    "mod_inv": st["mod_inv"],
                    "total_mod_ops": st["total_mod_ops"],
                    "retries": st.get("retries", 0),
                    "verified_scalar_mul": True,
                }
                if profile:
                    rec["elapsed_ns"] = res["elapsed_ns"]
                    rec["peak_traced_bytes"] = res["peak_traced_bytes"]
                    rec["python"] = platform.python_version()
                records.append(rec)
    return records


def compare_ecdlp_fixture(fixture: dict, config: dict, profile: bool = False):
    """Compare pollard_rho, pair_table (dense_rref), pair_table_sge_dense, and pair_table_sge_wiedemann."""
    seed = config["seed"]
    curve = Curve(fixture["p"], fixture["a"], fixture["b"])
    order = fixture["order"]
    generator = tuple(fixture["generator"])
    base_size = fixture["base_size"]

    if order <= 8000:
        curve_data = verified_curve_data(curve, order, generator)
        base_xs = select_bases(curve_data, base_size, seed + order + base_size)["random_no_g"]
        base_reps = {x: curve_data.reps[x] for x in base_xs}
    else:
        verify_prime_order_curve(curve, order, generator)
        base_reps = sample_factor_base(curve, order, generator, base_size, seed + order + base_size)

    scalars = target_scalars_for_fixture(order, config["targets_per_curve"], seed)
    targets = [(k, scalar_mul(curve, k, generator)) for k in scalars]

    precomputes: dict[str, dict] = {}
    solvers: dict[str, IndexCalculusSolver] = {}
    solver_modes = (
        ("pair_table_dense", "dense_rref"),
        ("pair_table_sge_dense", "sge_dense"),
        ("pair_table_sge_wiedemann", "sge_wiedemann"),
    )
    for name, linalg_mode in solver_modes:
        solver = IndexCalculusSolver(
            curve, order, generator, base_reps, mode="pair_table", linalg_mode=linalg_mode
        )
        pre = _timed(lambda s=solver: s.precompute(seed=seed + order), profile)
        pre.update(p=curve.p, order=order, base_size=base_size)
        precomputes[name] = pre
        solvers[name] = solver

    target_records: list[dict] = []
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
        target_records.append({
            "p": curve.p,
            "order": order,
            "base_size": base_size,
            "target_index": idx,
            "true_scalar": true_k,
            "target": list(target_pt),
            "solver": "pollard_rho",
            "recovered_scalar": rho_res["recovered_scalar"],
            "verified": rho_res["verified"],
            "retries": rho_res["retries"],
            "work_units": rho_res["walk_steps"],
            "setup_field_ops": rho_res["setup_counts"]["total_field_ops"],
            "setup_group_ops": rho_res["setup_counts"]["total_group_ops"],
            "query_field_ops": rho_res["search_counts"]["total_field_ops"],
            "query_group_ops": rho_res["search_counts"]["total_group_ops"],
            "total_field_ops": rho_res["total_counts"]["total_field_ops"],
            "total_group_ops": rho_res["total_counts"]["total_group_ops"],
            **({k: rho_res[k] for k in ("elapsed_ns", "peak_traced_bytes")} if profile else {}),
        })

        for name, _ in solver_modes:
            res = _timed(lambda s=solvers[name]: s.solve_target(target_pt, seed=run_seed), profile)
            if res["recovered_scalar"] != true_k:
                raise ValueError(f"{name} mismatch: {res['recovered_scalar']} != {true_k}")
            target_records.append({
                "p": curve.p,
                "order": order,
                "base_size": base_size,
                "target_index": idx,
                "true_scalar": true_k,
                "target": list(target_pt),
                "solver": name,
                "recovered_scalar": res["recovered_scalar"],
                "verified": res["verified"],
                "retries": res["retries"],
                "work_units": res["probes"],
                "setup_field_ops": 0,
                "setup_group_ops": 0,
                "query_field_ops": res["counts"]["total_field_ops"],
                "query_group_ops": res["counts"]["total_group_ops"],
                "total_field_ops": res["counts"]["total_field_ops"],
                "total_group_ops": res["counts"]["total_group_ops"],
                **({k: res[k] for k in ("elapsed_ns", "peak_traced_bytes")} if profile else {}),
            })

    return precomputes, target_records


def summarize_ecdlp_fixture(fixture: dict, precomputes: dict, target_records: list[dict], profile: bool):
    """Aggregate precomputation and per-target query metrics for each ECDLP solver."""
    for solver_name in (
        "pollard_rho",
        "pair_table_dense",
        "pair_table_sge_dense",
        "pair_table_sge_wiedemann",
    ):
        recs = [r for r in target_records if r["solver"] == solver_name]
        fops = [r["total_field_ops"] for r in recs]
        gops = [r["total_group_ops"] for r in recs]
        sfops = [r["setup_field_ops"] for r in recs]
        sgops = [r["setup_group_ops"] for r in recs]
        qfops = [r["query_field_ops"] for r in recs]
        qgops = [r["query_group_ops"] for r in recs]
        units = [r["work_units"] for r in recs]
        summary = {
            "kind": "ecdlp_comparison",
            "p": fixture["p"],
            "a": fixture["a"],
            "b": fixture["b"],
            "order": fixture["order"],
            "base_size": fixture["base_size"],
            "solver": solver_name,
            "targets": len(recs),
            "verified_targets": sum(r["verified"] for r in recs),
            "total_retries": sum(r["retries"] for r in recs),
            "work_units_mean": statistics.mean(units),
            "work_units_range": [min(units), max(units)],
            "setup_field_ops_mean": statistics.mean(sfops),
            "setup_group_ops_mean": statistics.mean(sgops),
            "search_field_ops_mean": statistics.mean(qfops),
            "search_group_ops_mean": statistics.mean(qgops),
            "query_field_ops_mean": statistics.mean(fops),
            "query_field_ops_range": [min(fops), max(fops)],
            "query_group_ops_mean": statistics.mean(gops),
            "query_group_ops_range": [min(gops), max(gops)],
        }
        if solver_name in precomputes:
            pre = precomputes[solver_name]
            summary["precompute"] = {
                "probes": pre["probes"],
                "hits": pre["hits"],
                "rows_collected": pre["rows_collected"],
                "zero_rows": pre["zero_rows"],
                "duplicate_rows": pre["duplicate_rows"],
                "retries": pre["retries"],
                "field_ops": pre["total_counts"]["total_field_ops"],
                "group_ops": pre["total_counts"]["total_group_ops"],
                "linalg_ops": pre["total_counts"]["linalg_ops"],
            }
            if "linalg_stats" in pre:
                ls = pre["linalg_stats"]
                summary["precompute"]["core_nrows"] = ls["core_nrows"]
                summary["precompute"]["core_ncols"] = ls["core_ncols"]
                summary["precompute"]["linalg_retries"] = ls.get("retries", 0)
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
    parser.add_argument("--config", type=Path, default=Path("configs/sparse-linalg.json"))
    parser.add_argument("--rows", type=argparse.FileType("w"))
    parser.add_argument("--profile", action="store_true")
    args = parser.parse_args()

    config = json.loads(args.config.read_text())
    for rec in benchmark_matrix_scaling(config, args.profile):
        print(json.dumps(rec))

    for fixture in config["ecdlp_fixtures"]:
        precomputes, records = compare_ecdlp_fixture(fixture, config, args.profile)
        if args.rows:
            for rec in records:
                print(json.dumps(rec, separators=(",", ":")), file=args.rows)
        for summary in summarize_ecdlp_fixture(fixture, precomputes, records, args.profile):
            print(json.dumps(summary))


if __name__ == "__main__":
    main()
