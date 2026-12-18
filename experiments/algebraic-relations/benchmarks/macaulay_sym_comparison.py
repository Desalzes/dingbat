"""Benchmark Macaulay/XL and F4 matrix solving on symmetrized S4 vs Buchberger, S3 MITM, tensor_3pt, and Pollard rho (AR-020)."""
import argparse
import json
import platform
import statistics
import time
import tracemalloc
from pathlib import Path

from benchmarks.ecdlp_comparison import _timed, target_scalars_for_fixture
from benchmarks.symmetrized_groebner import _verify_sym_field_eq_variety
from src.baselines.pollard_rho import pollard_rho_solve
from src.curve.ops import OpCounters
from src.curve.tiny import Curve
from src.relations.four_point import (
    collect_three_point_mitm_s3,
    collect_three_point_sym_groebner,
    collect_three_point_sym_macaulay,
    three_point_oracle_decompositions,
)
from src.relations.rank_validation import select_bases, verified_curve_data
from src.solvers.groebner import (
    fglm_grevlex_to_lex,
    field_equation_poly,
    s4_sym_target_poly,
)
from src.solvers.lower_bounds import fit_log_log_slope
from src.solvers.macaulay import SymMacaulay3PtSolver, f4_grevlex_basis
from src.solvers.modular_rank import scalar_mul
from src.solvers.tensor_contraction import TensorContraction3PtSolver


def _profiled(fn, profile: bool):
    if not profile:
        return fn(), None, None
    tracemalloc.start()
    start = time.perf_counter_ns()
    res = fn()
    elapsed_ns = time.perf_counter_ns() - start
    peak_bytes = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return res, elapsed_ns, peak_bytes


def run_collector_scaling(config: dict, profile: bool):
    """Compare s3_mitm, sym_buchberger, macaulay_xl, and f4_grevlex across m = 3..13."""
    timeout_s = max(10.0, config["timeout_s"])
    for fix in config["collector_fixtures"]:
        curve = Curve(fix["p"], fix["a"], fix["b"])
        data = verified_curve_data(curve, fix["order"], tuple(fix["generator"]))
        target = tuple(fix["target"])
        pool_xs = sorted(data.reps)
        xl_sizes = set(fix["xl_base_sizes"])
        f4_sizes = fix["f4_base_sizes"]

        mitm_series: list[tuple[float, float]] = []
        f4_series: list[tuple[float, float]] = []
        xl_series: list[tuple[float, float]] = []

        for m in f4_sizes:
            base_reps = {x: data.reps[x] for x in pool_xs[:m]}
            oracle = three_point_oracle_decompositions(curve, base_reps, target) if m <= 9 else None

            (mitm_res, mitm_stats), mitm_ns, mitm_mem = _profiled(
                lambda: collect_three_point_mitm_s3(curve, base_reps, target), profile
            )
            if oracle is not None and mitm_res != oracle:
                raise ValueError(f"s3_mitm oracle mismatch at p={curve.p}, m={m}")

            mitm_row = dict(
                suite="collector_scaling",
                p=curve.p,
                order=fix["order"],
                base_size=m,
                solver="s3_mitm",
                decompositions=len(mitm_res),
                s3_quadratic_solves=mitm_stats["s3_quadratic_solves"],
                total_field_ops=mitm_stats["field_ops"],
                total_group_ops=mitm_stats["group_ops"],
            )
            if profile:
                mitm_row.update(elapsed_ns=mitm_ns, peak_traced_bytes=mitm_mem, python=platform.python_version())
            yield mitm_row
            if m >= 6:
                mitm_series.append((float(m), float(mitm_stats["field_ops"])))

            if m <= 10:
                (gb_res, gb_stats), gb_ns, gb_mem = _profiled(
                    lambda: collect_three_point_sym_groebner(
                        curve, base_reps, target, order_name="grevlex_fglm", timeout_s=timeout_s
                    ),
                    profile,
                )
                if gb_stats["timed_out"] or gb_res != mitm_res:
                    raise RuntimeError(f"sym_buchberger error at p={curve.p}, m={m}")
                gb_row = dict(
                    suite="collector_scaling",
                    p=curve.p,
                    order=fix["order"],
                    base_size=m,
                    solver="sym_buchberger",
                    solving_degree=gb_stats["solving_degree"],
                    s_polynomials=gb_stats["s_polynomials"],
                    discarded_pairs=gb_stats["discarded_pairs"],
                    basis_size=gb_stats["basis_size"],
                    decompositions=len(gb_res),
                )
                if profile:
                    gb_row.update(
                        elapsed_ns=gb_ns,
                        gb_elapsed_ns=gb_stats["elapsed_ns"],
                        fglm_elapsed_ns=gb_stats.get("fglm_elapsed_ns", 0),
                        peak_traced_bytes=gb_mem,
                        python=platform.python_version(),
                    )
                yield gb_row

            if m in xl_sizes:
                (xl_res, xl_stats), xl_ns, xl_mem = _profiled(
                    lambda: collect_three_point_sym_macaulay(
                        curve, base_reps, target, solver_mode="macaulay_xl", timeout_s=timeout_s
                    ),
                    profile,
                )
                if xl_stats["timed_out"] or xl_res != mitm_res:
                    raise RuntimeError(f"macaulay_xl mismatch at p={curve.p}, m={m}")
                xl_row = dict(
                    suite="collector_scaling",
                    p=curve.p,
                    order=fix["order"],
                    base_size=m,
                    solver="macaulay_xl",
                    solving_degree=xl_stats["solving_degree"],
                    steps=xl_stats["steps"],
                    s_polynomials=xl_stats["s_polynomials"],
                    basis_size=xl_stats["basis_size"],
                    peak_matrix_rows=xl_stats["peak_matrix_rows"],
                    peak_matrix_cols=xl_stats["peak_matrix_cols"],
                    peak_matrix_nnz=xl_stats["peak_matrix_nnz"],
                    gb_field_ops=xl_stats["gb_field_ops"],
                    fglm_field_ops=xl_stats["fglm_field_ops"],
                    diagonal_field_ops=xl_stats["diagonal_field_ops"],
                    total_field_ops=xl_stats["total_field_ops"],
                    decompositions=len(xl_res),
                )
                if profile:
                    xl_row.update(
                        elapsed_ns=xl_ns,
                        gb_elapsed_ns=xl_stats["elapsed_ns"],
                        fglm_elapsed_ns=xl_stats["fglm_elapsed_ns"],
                        peak_traced_bytes=xl_mem,
                        python=platform.python_version(),
                    )
                yield xl_row
                if m >= 5:
                    xl_series.append((float(m), float(xl_stats["total_field_ops"])))

            (f4_res, f4_stats), f4_ns, f4_mem = _profiled(
                lambda: collect_three_point_sym_macaulay(
                    curve, base_reps, target, solver_mode="f4_grevlex", timeout_s=timeout_s
                ),
                profile,
            )
            if f4_stats["timed_out"] or f4_res != mitm_res:
                raise RuntimeError(f"f4_grevlex mismatch at p={curve.p}, m={m}")
            f4_row = dict(
                suite="collector_scaling",
                p=curve.p,
                order=fix["order"],
                base_size=m,
                solver="f4_grevlex",
                solving_degree=f4_stats["solving_degree"],
                steps=f4_stats["steps"],
                s_polynomials=f4_stats["s_polynomials"],
                discarded_pairs=f4_stats["discarded_pairs"],
                basis_size=f4_stats["basis_size"],
                peak_matrix_rows=f4_stats["peak_matrix_rows"],
                peak_matrix_cols=f4_stats["peak_matrix_cols"],
                peak_matrix_nnz=f4_stats["peak_matrix_nnz"],
                gb_field_ops=f4_stats["gb_field_ops"],
                fglm_field_ops=f4_stats["fglm_field_ops"],
                diagonal_field_ops=f4_stats["diagonal_field_ops"],
                total_field_ops=f4_stats["total_field_ops"],
                mitm_field_ops=mitm_stats["field_ops"],
                ops_vs_mitm=round(f4_stats["total_field_ops"] / mitm_stats["field_ops"], 2),
                decompositions=len(f4_res),
            )
            if profile:
                f4_row.update(
                    elapsed_ns=f4_ns,
                    gb_elapsed_ns=f4_stats["elapsed_ns"],
                    fglm_elapsed_ns=f4_stats["fglm_elapsed_ns"],
                    peak_traced_bytes=f4_mem,
                    python=platform.python_version(),
                )
            yield f4_row
            if m >= 6:
                f4_series.append((float(m), float(f4_stats["total_field_ops"])))

        if len(f4_series) >= 3:
            for name, series in (("s3_mitm", mitm_series), ("f4_grevlex", f4_series), ("macaulay_xl", xl_series)):
                if len(series) >= 3:
                    fit = fit_log_log_slope([pt[0] for pt in series], [pt[1] for pt in series])
                    yield dict(
                        suite="collector_slope",
                        p=curve.p,
                        order=fix["order"],
                        solver=name,
                        m_min=int(series[0][0]),
                        m_max=int(series[-1][0]),
                        field_ops_slope_in_m=fit["slope"],
                        r2=fit["r2"],
                    )


def run_field_equations(config: dict, profile: bool):
    """Benchmark F4 on <S4_sym, e_i^p - e_i> for p in {5, 7, 11}."""
    timeout_s = max(10.0, config["timeout_s"])
    for fix in config["field_equation_fixtures"]:
        p, a, b, tx = fix["p"], fix["a"], fix["b"], fix["target_x"]
        s4_sym = s4_sym_target_poly(p, a, b, tx)
        feqs = [field_equation_poly(i, p, 3) for i in range(3)]

        def _run():
            f4 = f4_grevlex_basis([s4_sym] + feqs, p, 3, timeout_s=timeout_s)
            if f4.timed_out:
                raise RuntimeError(f"f4 field equation timeout at p={p}")
            fglm_counts = OpCounters()
            lex_b = fglm_grevlex_to_lex(f4.basis, p, 3, counts=fglm_counts)
            total_sols, split_cnt = _verify_sym_field_eq_variety(p, a, b, tx, s4_sym, lex_b)
            return f4, fglm_counts, total_sols, split_cnt

        (f4, fglm_counts, total_sols, split_cnt), ns, mem = _profiled(_run, profile)
        row = dict(
            suite="sym_field_equations_f4",
            p=p,
            a=a,
            b=b,
            target_x=tx,
            solving_degree=f4.solving_degree,
            steps=f4.steps,
            s_polynomials=f4.s_polynomials,
            basis_size=f4.basis_size,
            peak_matrix_rows=f4.peak_matrix_rows,
            peak_matrix_cols=f4.peak_matrix_cols,
            peak_matrix_nnz=f4.peak_matrix_nnz,
            gb_field_ops=f4.op_counts.total_field_ops,
            fglm_field_ops=fglm_counts.total_field_ops,
            total_field_ops=f4.op_counts.total_field_ops + fglm_counts.total_field_ops,
            sym_zeros=total_sols,
            split_rational_triples=split_cnt,
        )
        if profile:
            row.update(elapsed_ns=ns, peak_traced_bytes=mem, python=platform.python_version())
        yield row


def run_paired_ecdlp(config: dict, profile: bool):
    """Compare pollard_rho, tensor_3pt, and sym_f4_3pt on n = 103..2,083 (10 targets/curve)."""
    seed = config["seed"]
    target_rows: list[dict] = []
    summaries: list[dict] = []

    for fix in config["ecdlp_fixtures"]:
        curve = Curve(fix["p"], fix["a"], fix["b"])
        order = fix["order"]
        gen = tuple(fix["generator"])
        m = fix["base_size"]
        curve_data = verified_curve_data(curve, order, gen)
        base_xs = select_bases(curve_data, m, seed + order + m)["random_no_g"]
        base_reps = {x: curve_data.reps[x] for x in base_xs}

        scalars = target_scalars_for_fixture(order, config["targets_per_curve"], seed)
        targets = [(k, scalar_mul(curve, k, gen)) for k in scalars]

        tensor_solver = TensorContraction3PtSolver(curve, order, gen, base_reps)
        tensor_pre = _timed(lambda: tensor_solver.precompute(seed=seed + order), profile)
        f4_solver = SymMacaulay3PtSolver(curve, order, gen, base_reps, method="f4_grevlex")
        f4_pre = _timed(lambda: f4_solver.precompute(seed=seed + order), profile)

        curve_rows: list[dict] = []
        for idx, (true_k, target_pt) in enumerate(targets):
            run_seed = seed + order * 100 + idx
            rho_res = _timed(
                lambda: pollard_rho_solve(
                    curve, order, gen, target_pt, seed=run_seed, branches=config["pollard_branches"]
                ),
                profile,
            )
            t_res = _timed(lambda: tensor_solver.solve_target(target_pt, seed=run_seed), profile)
            f4_res = _timed(lambda: f4_solver.solve_target(target_pt, seed=run_seed), profile)

            for name, res, work_key in (
                ("pollard_rho", rho_res, "walk_steps"),
                ("tensor_3pt", t_res, "probes"),
                ("sym_f4_3pt", f4_res, "probes"),
            ):
                if res["recovered_scalar"] != true_k or not res["verified"]:
                    raise ValueError(f"{name} verification failed at n={order}, target={idx}")
                if name == "pollard_rho":
                    setup_f = res["setup_counts"]["total_field_ops"]
                    query_f = res["search_counts"]["total_field_ops"]
                    total_f = res["total_counts"]["total_field_ops"]
                    total_g = res["total_counts"]["total_group_ops"]
                else:
                    setup_f = 0
                    query_f = res["counts"]["total_field_ops"]
                    total_f = query_f
                    total_g = res["counts"]["total_group_ops"]
                rec = dict(
                    suite="paired_ecdlp_row",
                    p=curve.p,
                    order=order,
                    base_size=m,
                    target_index=idx,
                    true_scalar=true_k,
                    target=list(target_pt),
                    solver=name,
                    recovered_scalar=res["recovered_scalar"],
                    verified=res["verified"],
                    retries=res["retries"],
                    work_units=res[work_key],
                    setup_field_ops=setup_f,
                    query_field_ops=query_f,
                    total_field_ops=total_f,
                    total_group_ops=total_g,
                )
                if profile:
                    rec.update(
                        elapsed_ns=res["elapsed_ns"],
                        peak_traced_bytes=res["peak_traced_bytes"],
                        python=platform.python_version(),
                    )
                curve_rows.append(rec)
                target_rows.append(rec)

        rho_mean = statistics.mean(r["total_field_ops"] for r in curve_rows if r["solver"] == "pollard_rho")
        for solver_name, pre in (
            ("pollard_rho", None),
            ("tensor_3pt", tensor_pre),
            ("sym_f4_3pt", f4_pre),
        ):
            recs = [r for r in curve_rows if r["solver"] == solver_name]
            fops = [r["total_field_ops"] for r in recs]
            gops = [r["total_group_ops"] for r in recs]
            work = [r["work_units"] for r in recs]
            pre_fops = pre["total_counts"]["total_field_ops"] if pre else 0
            single_total = pre_fops + statistics.mean(fops)
            summary = dict(
                suite="paired_ecdlp",
                p=curve.p,
                order=order,
                base_size=m,
                solver=solver_name,
                targets=len(recs),
                verified_targets=sum(1 for r in recs if r["verified"]),
                retries_total=sum(r["retries"] for r in recs),
                work_units_mean=round(statistics.mean(work), 2),
                work_units_min=min(work),
                work_units_max=max(work),
                precompute_probes=pre["probes"] if pre else 0,
                precompute_field_ops=pre_fops,
                query_field_ops_mean=round(statistics.mean(fops), 2),
                query_field_ops_min=min(fops),
                query_field_ops_max=max(fops),
                query_group_ops_mean=round(statistics.mean(gops), 2),
                single_target_total_field_ops=round(single_total, 2),
                vs_pollard_rho=round(single_total / rho_mean, 2),
            )
            if profile:
                summary["query_elapsed_ns_mean"] = round(statistics.mean(r["elapsed_ns"] for r in recs), 1)
                summary["query_peak_traced_bytes_max"] = max(r["peak_traced_bytes"] for r in recs)
                if pre is not None:
                    summary["precompute_elapsed_ns"] = pre["elapsed_ns"]
                    summary["precompute_peak_traced_bytes"] = pre["peak_traced_bytes"]
                summary["python"] = platform.python_version()
            summaries.append(summary)

    return target_rows, summaries


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/macaulay-sym.json")
    parser.add_argument("--rows", default=None, help="Optional JSONL path for per-target ECDLP rows.")
    parser.add_argument("--profile", action="store_true", help="Include wall time and peak memory.")
    args = parser.parse_args()

    config = json.loads(Path(args.config).read_text())
    summary_rows: list[dict] = []
    summary_rows.extend(run_collector_scaling(config, args.profile))
    summary_rows.extend(run_field_equations(config, args.profile))
    ecdlp_rows, ecdlp_summaries = run_paired_ecdlp(config, args.profile)
    summary_rows.extend(ecdlp_summaries)

    if args.rows:
        Path(args.rows).parent.mkdir(parents=True, exist_ok=True)
        with Path(args.rows).open("w", encoding="utf-8") as handle:
            for row in ecdlp_rows:
                handle.write(json.dumps(row, sort_keys=True) + "\n")

    for row in summary_rows:
        print(json.dumps(row, sort_keys=True))


if __name__ == "__main__":
    main()
