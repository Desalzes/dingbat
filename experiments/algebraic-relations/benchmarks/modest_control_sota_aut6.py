"""AR-023: Modest-constant positive control (dp_aut6 vs dp_vanilla) and SOTA-style j=0 walks (N14)."""
from __future__ import annotations

import argparse
import json
import math
import platform
import random
import statistics
from pathlib import Path

from benchmarks.ecdlp_comparison import _timed, target_scalars_for_fixture
from benchmarks.zero_minor_comparison import (
    _fit_slope,
    bootstrap_mean_ci,
    bootstrap_ratio_ci,
    slope_records,
)
from src.baselines.pollard_rho_equiv import pollard_rho_dp_solve
from src.curve.tiny import Curve
from src.curves.cm_j0 import NotPrimeOrderJ0, verify_j0_prime_order
from src.solvers.endomorphism import j0_endomorphism_params
from src.solvers.modular_rank import scalar_mul
from src.solvers.sota_aut6 import fermat_inv_mul_cost, mul_equiv_ops, sota_aut6_solve


SOLVER_ORDER = ("dp_vanilla", "dp_aut6", "sota_dp_aut6", "sota_plus_aut6")


def _record(
    curve: Curve,
    order: int,
    idx: int,
    true_k: int,
    target_pt: tuple[int, int],
    solver: str,
    res: dict,
    profile: bool,
) -> dict:
    p = curve.p
    setup_counts = res["setup_counts"]
    search_counts = res["search_counts"]
    total_counts = res["total_counts"]
    row = dict(
        kind="target",
        p=p,
        order=order,
        target_index=idx,
        true_scalar=true_k,
        target=list(target_pt),
        solver=solver,
        recovered_scalar=res["recovered_scalar"],
        verified=bool(res["verified"]),
        retries=res.get("retries", 0),
        escapes=res.get("escapes", 0),
        dp_mod=res.get("dp_mod", 0),
        dp_stored=res.get("dp_stored", 0),
        work_units=res["walk_steps"],
        setup_field_ops=setup_counts["total_field_ops"],
        setup_group_ops=setup_counts["total_group_ops"],
        query_field_ops=search_counts["total_field_ops"],
        query_group_ops=search_counts["total_group_ops"],
        query_field_inv=search_counts["field_inv"],
        query_field_mul=search_counts["field_mul"],
        query_field_sq=search_counts["field_sq"],
        query_field_add=search_counts["field_add"],
        total_field_ops=total_counts["total_field_ops"],
        total_group_ops=total_counts["total_group_ops"],
        total_field_inv=total_counts["field_inv"],
        mul_equiv_setup=res.get("mul_equiv_setup", mul_equiv_ops(setup_counts, p)),
        mul_equiv_search=res.get("mul_equiv_search", mul_equiv_ops(search_counts, p)),
        mul_equiv_total=res.get("mul_equiv_total", mul_equiv_ops(total_counts, p)),
        inv_mul_cost=fermat_inv_mul_cost(p),
    )
    if profile:
        row["elapsed_ns"] = res["elapsed_ns"]
        row["peak_traced_bytes"] = res["peak_traced_bytes"]
    return row


def control_record(control: dict) -> dict:
    """Verify that non-j=0 or wrong-order controls are refused before solving."""
    curve = Curve(control["p"], control["a"], control["b"])
    generator = tuple(control["generator"])
    order = control["order"]
    rec = dict(
        kind="control",
        p=curve.p,
        a=curve.a,
        b=curve.b,
        order=order,
        note=control.get("note", ""),
        applicable=True,
        error=None,
        message=None,
    )
    try:
        verify_j0_prime_order(curve, order, generator)
        endo, _ = j0_endomorphism_params(curve, order, generator)
        target = scalar_mul(curve, 5, generator)
        assert target is not None
        sota_aut6_solve(curve, order, generator, target, endo, seed=1)
    except (NotPrimeOrderJ0, ValueError) as exc:
        rec.update(applicable=False, error=type(exc).__name__, message=str(exc))
    return rec


def compare_fixture(fixture: dict, config: dict, profile: bool = False) -> tuple[dict, list[dict]]:
    """Run dp_vanilla, dp_aut6, sota_dp_aut6, and sota_plus_aut6 on identical targets."""
    seed = config["seed"]
    curve = Curve(fixture["p"], fixture["a"], fixture["b"])
    order = fixture["order"]
    generator = tuple(fixture["generator"])
    proof = verify_j0_prime_order(curve, order, generator, seed=seed)
    endo, endo_counts = j0_endomorphism_params(curve, order, generator)
    endo_record = dict(
        kind="fixture_verify",
        p=curve.p,
        order=order,
        omega=endo.omega,
        lam=endo.lam,
        hasse_proof=proof,
        endo_field_ops=endo_counts["total_field_ops"],
        endo_mul_equiv=mul_equiv_ops(endo_counts, curve.p),
    )

    scalars = target_scalars_for_fixture(order, config["targets_per_curve"], seed)
    branches = config.get("pollard_branches", 16)
    herd_size = config.get("herd_size", 8)
    rows: list[dict] = []

    for idx, true_k in enumerate(scalars):
        target_pt = scalar_mul(curve, true_k, generator)
        assert target_pt is not None
        run_seed = seed + order * 100 + idx

        for solver in SOLVER_ORDER:
            if solver in ("dp_vanilla", "dp_aut6"):
                mode = "vanilla" if solver == "dp_vanilla" else "aut6"
                res = _timed(
                    lambda m=mode: pollard_rho_dp_solve(
                        curve,
                        order,
                        generator,
                        target_pt,
                        mode=m,
                        seed=run_seed,
                        endo=endo if m == "aut6" else None,
                        branches=branches,
                    ),
                    profile,
                )
            else:
                res = _timed(
                    lambda v=solver: sota_aut6_solve(
                        curve,
                        order,
                        generator,
                        target_pt,
                        endo,
                        seed=run_seed,
                        variant=v,
                        herd_size=herd_size,
                        branches=branches,
                    ),
                    profile,
                )
            if res["recovered_scalar"] != true_k:
                raise ValueError(f"{solver} scalar mismatch: {res['recovered_scalar']} != {true_k}")
            rows.append(_record(curve, order, idx, true_k, target_pt, solver, res, profile))

    return endo_record, rows


def summarize_fixture(fixture: dict, rows: list[dict], config: dict, profile: bool):
    rng = random.Random(config["seed"] + fixture["order"])
    resamples = config.get("bootstrap_resamples", 2000)

    van_rows = sorted((r for r in rows if r["solver"] == "dp_vanilla"), key=lambda r: r["target_index"])
    aut6_rows = sorted((r for r in rows if r["solver"] == "dp_aut6"), key=lambda r: r["target_index"])
    van_tot = [r["total_field_ops"] for r in van_rows]
    van_search = [r["query_field_ops"] for r in van_rows]
    van_mtot = [r["mul_equiv_total"] for r in van_rows]
    aut6_tot = [r["total_field_ops"] for r in aut6_rows]
    aut6_mtot = [r["mul_equiv_total"] for r in aut6_rows]
    aut6_msearch = [r["mul_equiv_search"] for r in aut6_rows]

    for solver in SOLVER_ORDER:
        recs = sorted((r for r in rows if r["solver"] == solver), key=lambda r: r["target_index"])
        if not recs:
            continue
        totals = [r["total_field_ops"] for r in recs]
        search = [r["query_field_ops"] for r in recs]
        mtotals = [r["mul_equiv_total"] for r in recs]
        msearch = [r["mul_equiv_search"] for r in recs]
        summary = dict(
            kind="summary",
            p=fixture["p"],
            order=fixture["order"],
            solver=solver,
            targets=len(recs),
            verified_targets=sum(r["verified"] for r in recs),
            failures=sum(not r["verified"] for r in recs),
            total_retries=sum(r["retries"] for r in recs),
            total_escapes=sum(r["escapes"] for r in recs),
            work_units_mean=statistics.mean(r["work_units"] for r in recs),
            work_units_range=[min(r["work_units"] for r in recs), max(r["work_units"] for r in recs)],
            setup_field_ops_mean=statistics.mean(r["setup_field_ops"] for r in recs),
            search_field_ops_mean=statistics.mean(search),
            search_field_ops_ci95=bootstrap_mean_ci(search, rng, resamples),
            total_field_ops_mean=statistics.mean(totals),
            total_field_ops_ci95=bootstrap_mean_ci(totals, rng, resamples),
            search_field_inv_mean=statistics.mean(r["query_field_inv"] for r in recs),
            mul_equiv_setup_mean=statistics.mean(r["mul_equiv_setup"] for r in recs),
            mul_equiv_search_mean=statistics.mean(msearch),
            mul_equiv_search_ci95=bootstrap_mean_ci(msearch, rng, resamples),
            mul_equiv_total_mean=statistics.mean(mtotals),
            mul_equiv_total_ci95=bootstrap_mean_ci(mtotals, rng, resamples),
            vs_vanilla_total_ratio=statistics.mean(totals) / statistics.mean(van_tot),
            vs_vanilla_total_ratio_ci95=bootstrap_ratio_ci(totals, van_tot, rng, resamples),
            vs_vanilla_search_ratio=statistics.mean(search) / statistics.mean(van_search),
            vs_vanilla_search_ratio_ci95=bootstrap_ratio_ci(search, van_search, rng, resamples),
            vs_vanilla_mul_total_ratio=statistics.mean(mtotals) / statistics.mean(van_mtot),
            vs_dp_aut6_total_ratio=statistics.mean(totals) / statistics.mean(aut6_tot),
            vs_dp_aut6_total_ratio_ci95=bootstrap_ratio_ci(totals, aut6_tot, rng, resamples),
            vs_dp_aut6_mul_total_ratio=statistics.mean(mtotals) / statistics.mean(aut6_mtot),
            vs_dp_aut6_mul_total_ratio_ci95=bootstrap_ratio_ci(mtotals, aut6_mtot, rng, resamples),
            vs_dp_aut6_mul_search_ratio=statistics.mean(msearch) / statistics.mean(aut6_msearch),
            vs_dp_aut6_mul_search_ratio_ci95=bootstrap_ratio_ci(msearch, aut6_msearch, rng, resamples),
        )
        if profile:
            summary["elapsed_ms_mean"] = statistics.mean(r["elapsed_ns"] for r in recs) / 1e6
            summary["peak_traced_bytes_max"] = max(r["peak_traced_bytes"] for r in recs)
            summary["python"] = platform.python_version()
        yield summary


def extended_slope_records(summaries: list[dict], min_order: int):
    for rec in slope_records(summaries, min_order):
        solver_rows = sorted(
            (s for s in summaries if s["solver"] == rec["solver"] and s["order"] >= min_order),
            key=lambda s: s["order"],
        )
        xs = [float(s["order"]) for s in solver_rows]
        m_search_slope, m_search_r2 = _fit_slope(xs, [s["mul_equiv_search_mean"] for s in solver_rows])
        m_tot_slope, m_tot_r2 = _fit_slope(xs, [s["mul_equiv_total_mean"] for s in solver_rows])
        rec["mul_equiv_search_slope"] = m_search_slope
        rec["mul_equiv_search_r2"] = m_search_r2
        rec["mul_equiv_total_slope"] = m_tot_slope
        rec["mul_equiv_total_r2"] = m_tot_r2
        yield rec


def verdict_record(
    summaries: list[dict],
    slopes: list[dict],
    min_modest_win_order: int,
    min_n14_order: int,
) -> dict:
    """Evaluate Part A (modest constant-factor positive control) and Part B (N14)."""
    aut6_sums = [s for s in summaries if s["solver"] == "dp_aut6" and s["order"] >= min_modest_win_order]
    modest_total_win = bool(aut6_sums) and all(
        s["vs_vanilla_total_ratio_ci95"][1] < 1.0 for s in aut6_sums
    )
    modest_search_win = bool(aut6_sums) and all(
        s["vs_vanilla_search_ratio"] < 0.75 for s in aut6_sums
    )
    aut6_slope = next(
        (s["search_field_ops_slope"] for s in slopes if s["solver"] == "dp_aut6"),
        math.nan,
    )
    van_slope = next(
        (s["search_field_ops_slope"] for s in slopes if s["solver"] == "dp_vanilla"),
        math.nan,
    )
    modest_control_pass = modest_total_win and modest_search_win and aut6_slope >= 0.45 and van_slope >= 0.45

    sota_sums = [s for s in summaries if s["solver"] == "sota_dp_aut6" and s["order"] >= min_n14_order]
    sota_plus_sums = [s for s in summaries if s["solver"] == "sota_plus_aut6" and s["order"] >= min_n14_order]
    n14_mul_pass = bool(sota_sums) and all(
        s["vs_dp_aut6_mul_total_ratio"] <= 0.90 for s in sota_sums
    )
    n14_unit_pass = bool(sota_sums) and all(
        s["vs_dp_aut6_total_ratio"] <= 0.90 for s in sota_sums
    )
    sota_plus_beats_sota_mul = bool(sota_plus_sums) and all(
        sp["mul_equiv_total_mean"] < sd["mul_equiv_total_mean"]
        for sp, sd in zip(
            sorted(sota_plus_sums, key=lambda r: r["order"]),
            sorted(sota_sums, key=lambda r: r["order"]),
        )
    )
    return dict(
        kind="verdict",
        min_modest_win_order=min_modest_win_order,
        min_n14_order=min_n14_order,
        dp_vanilla_search_slope=van_slope,
        dp_aut6_search_slope=aut6_slope,
        modest_total_win_ci95_below_1=modest_total_win,
        modest_search_win_below_075=modest_search_win,
        modest_control_pass=modest_control_pass,
        sota_dp_aut6_mul_total_ratios={str(s["order"]): s["vs_dp_aut6_mul_total_ratio"] for s in sota_sums},
        sota_dp_aut6_unit_total_ratios={str(s["order"]): s["vs_dp_aut6_total_ratio"] for s in sota_sums},
        n14_mul_equiv_pass_10pct=n14_mul_pass,
        n14_unit_ops_pass_10pct=n14_unit_pass,
        sota_plus_beats_sota_mul=sota_plus_beats_sota_mul,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("configs/modest-control-sota-aut6.json"),
    )
    parser.add_argument("--rows", type=argparse.FileType("w"))
    parser.add_argument("--profile", action="store_true")
    args = parser.parse_args()

    config = json.loads(args.config.read_text())
    for control in config.get("controls", ()):
        print(json.dumps(control_record(control)), flush=True)

    summaries: list[dict] = []
    for fixture in config["fixtures"]:
        endo_rec, rows = compare_fixture(fixture, config, args.profile)
        print(json.dumps(endo_rec), flush=True)
        if args.rows:
            for rec in rows:
                print(json.dumps(rec, separators=(",", ":")), file=args.rows)
        for summary in summarize_fixture(fixture, rows, config, args.profile):
            summaries.append(summary)
            print(json.dumps(summary), flush=True)

    min_order = config.get("slope_min_order", 571)
    slopes = list(extended_slope_records(summaries, min_order))
    for rec in slopes:
        print(json.dumps(rec), flush=True)
    print(
        json.dumps(
            verdict_record(
                summaries,
                slopes,
                config.get("min_modest_win_order", 65677),
                config.get("min_n14_order", 8191),
            )
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
