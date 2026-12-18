"""AR-021 positive control: Smart's anomalous-curve attack vs Pollard rho under the AR-016/AR-019 accounting."""
import argparse
import json
import math
import platform
import random
import statistics
from pathlib import Path

from benchmarks.ecdlp_comparison import _timed, target_scalars_for_fixture
from benchmarks.zero_minor_comparison import _fit_slope, bootstrap_mean_ci, bootstrap_ratio_ci, slope_records
from src.baselines.pollard_rho import pollard_rho_solve
from src.curve.tiny import Curve
from src.curves.cm_anomalous import NotAnomalous, is_prime, verify_anomalous_order
from src.solvers.modular_rank import scalar_mul
from src.solvers.smart_anomalous import check_anomalous, smart_anomalous_solve

EXTRA_KEYS = ("lift_retries", "setup_p2_group_ops", "p2_raw_setup", "p2_raw_total", "curve_lift")


def _record(curve: Curve, order: int, idx: int, true_k: int, target_pt, solver: str, res: dict, profile: bool) -> dict:
    row = dict(
        kind="target",
        p=curve.p,
        order=order,
        target_index=idx,
        true_scalar=true_k,
        target=list(target_pt),
        solver=solver,
        recovered_scalar=res["recovered_scalar"],
        verified=bool(res["verified"]),
        retries=res.get("retries", 0),
        work_units=res["work_units"],
        setup_field_ops=res["setup_counts"]["total_field_ops"],
        setup_group_ops=res["setup_counts"]["total_group_ops"],
        query_field_ops=res["search_counts"]["total_field_ops"],
        query_group_ops=res["search_counts"]["total_group_ops"],
        query_field_inv=res["search_counts"]["field_inv"],
        total_field_ops=res["total_counts"]["total_field_ops"],
        total_group_ops=res["total_counts"]["total_group_ops"],
    )
    for key in EXTRA_KEYS:
        if key in res:
            row[key] = res[key]
    if profile:
        row["elapsed_ns"] = res["elapsed_ns"]
        row["peak_traced_bytes"] = res["peak_traced_bytes"]
    return row


def verified_anomalous_fixture(fixture: dict) -> tuple[Curve, tuple[int, int]]:
    """Re-prove #E = p from the fixture data before any solver runs."""
    curve = Curve(fixture["p"], fixture["a"], fixture["b"])
    generator = tuple(fixture["generator"])
    if fixture["order"] != curve.p or not is_prime(curve.p):
        raise NotAnomalous(f"fixture order {fixture['order']} is not the prime p = {curve.p}")
    if curve.rhs(generator[0]) != generator[1] ** 2 % curve.p:
        raise ValueError(f"generator {generator} is not on {curve}")
    verify_anomalous_order(curve, seed=fixture.get("v", 0))
    if scalar_mul(curve, curve.p, generator) is not None:
        raise NotAnomalous(f"p * G != O for fixture {fixture}")
    return curve, generator


def compare_fixture(fixture: dict, config: dict, profile: bool = False) -> list[dict]:
    """Run Pollard rho (up to rho_max_order) and Smart's attack on identical targets."""
    seed = config["seed"]
    curve, generator = verified_anomalous_fixture(fixture)
    order = fixture["order"]
    run_rho = order <= config["rho_max_order"]

    scalars = target_scalars_for_fixture(order, config["targets_per_curve"], seed)
    rows: list[dict] = []
    for idx, true_k in enumerate(scalars):
        target_pt = scalar_mul(curve, true_k, generator)
        run_seed = seed + order * 100 + idx

        if run_rho:
            rho = _timed(lambda: pollard_rho_solve(curve, order, generator, target_pt, seed=run_seed,
                                                   branches=config["pollard_branches"]), profile)
            if rho["recovered_scalar"] != true_k:
                raise ValueError(f"Pollard rho mismatch: {rho['recovered_scalar']} != {true_k}")
            rho["work_units"] = rho["walk_steps"]
            rows.append(_record(curve, order, idx, true_k, target_pt, "pollard_rho", rho, profile))

        smart = _timed(lambda: smart_anomalous_solve(curve, order, generator, target_pt, seed=run_seed), profile)
        if smart["recovered_scalar"] != true_k:
            raise ValueError(f"Smart mismatch: {smart['recovered_scalar']} != {true_k}")
        rows.append(_record(curve, order, idx, true_k, target_pt, "smart_anomalous", smart, profile))
    return rows


def control_record(control: dict) -> dict:
    """Applicability check of Smart's attack on a non-anomalous curve: must refuse."""
    curve = Curve(control["p"], control["a"], control["b"])
    generator = tuple(control["generator"])
    rec = dict(kind="control", p=curve.p, a=curve.a, b=curve.b, order=control["order"],
               note=control.get("note", ""), applicable=True, error=None, message=None)
    try:
        check_anomalous(curve, control["order"], generator)
        target = scalar_mul(curve, 5, generator)
        smart_anomalous_solve(curve, control["order"], generator, target, seed=1)
    except NotAnomalous as exc:
        rec.update(applicable=False, error="NotAnomalous", message=str(exc))
    except Exception as exc:  # any other failure is still a refusal, but recorded distinctly
        rec.update(applicable=False, error=type(exc).__name__, message=str(exc))
    return rec


def summarize_fixture(fixture: dict, rows: list[dict], config: dict, profile: bool):
    rng = random.Random(config["seed"] + fixture["order"])
    resamples = config.get("bootstrap_resamples", 2000)
    rho_rows = sorted((r for r in rows if r["solver"] == "pollard_rho"), key=lambda r: r["target_index"])
    rho_totals = [r["total_field_ops"] for r in rho_rows]
    rho_search = [r["query_field_ops"] for r in rho_rows]
    for solver in sorted({r["solver"] for r in rows}, key=lambda s: (s != "pollard_rho", s)):
        recs = sorted((r for r in rows if r["solver"] == solver), key=lambda r: r["target_index"])
        totals = [r["total_field_ops"] for r in recs]
        search = [r["query_field_ops"] for r in recs]
        summary = dict(
            kind="summary",
            p=fixture["p"], a=fixture["a"], b=fixture["b"], order=fixture["order"], solver=solver,
            targets=len(recs),
            verified_targets=sum(r["verified"] for r in recs),
            failures=sum(not r["verified"] for r in recs),
            total_retries=sum(r["retries"] for r in recs),
            work_units_mean=statistics.mean(r["work_units"] for r in recs),
            work_units_range=[min(r["work_units"] for r in recs), max(r["work_units"] for r in recs)],
            setup_field_ops_mean=statistics.mean(r["setup_field_ops"] for r in recs),
            setup_group_ops_mean=statistics.mean(r["setup_group_ops"] for r in recs),
            search_field_ops_mean=statistics.mean(search),
            search_field_ops_range=[min(search), max(search)],
            search_field_ops_ci95=bootstrap_mean_ci(search, rng, resamples),
            search_group_ops_mean=statistics.mean(r["query_group_ops"] for r in recs),
            search_field_inv_mean=statistics.mean(r["query_field_inv"] for r in recs),
            total_field_ops_mean=statistics.mean(totals),
            total_field_ops_range=[min(totals), max(totals)],
            total_field_ops_ci95=bootstrap_mean_ci(totals, rng, resamples),
            total_group_ops_mean=statistics.mean(r["total_group_ops"] for r in recs),
        )
        if rho_totals:
            summary["vs_rho_total_ratio"] = statistics.mean(totals) / statistics.mean(rho_totals)
            summary["vs_rho_total_ratio_ci95"] = bootstrap_ratio_ci(totals, rho_totals, rng, resamples)
            summary["vs_rho_search_ratio"] = statistics.mean(search) / statistics.mean(rho_search)
            summary["vs_rho_search_ratio_ci95"] = bootstrap_ratio_ci(search, rho_search, rng, resamples)
        if solver == "smart_anomalous":
            summary["lift_retries_mean"] = statistics.mean(r["lift_retries"] for r in recs)
            summary["setup_p2_group_ops_mean"] = statistics.mean(r["setup_p2_group_ops"] for r in recs)
            summary["p2_raw_total_mean"] = {
                key: statistics.mean(r["p2_raw_total"][key] for r in recs) for key in recs[0]["p2_raw_total"]
            }
        if profile:
            summary["elapsed_ms_mean"] = statistics.mean(r["elapsed_ns"] for r in recs) / 1e6
            summary["peak_traced_bytes_max"] = max(r["peak_traced_bytes"] for r in recs)
            summary["python"] = platform.python_version()
        yield summary


def shared_range_slopes(summaries: list[dict], min_order: int, max_order: int):
    """The AR slope rule restricted to the orders where both solvers ran."""
    shared = [s for s in summaries if min_order <= s["order"] <= max_order]
    for rec in slope_records(shared, min_order):
        rec["kind"] = "slope_shared"
        rec["max_order"] = max_order
        yield rec


def verdict_record(slopes: list[dict], shared: list[dict], summaries: list[dict], min_win_order: int) -> dict:
    """Criterion of AR-021: smart search-op slope < 0.1 and total ops below rho at every n >= min_win_order."""
    smart_slope = next((s["search_field_ops_slope"] for s in slopes if s["solver"] == "smart_anomalous"), math.nan)
    smart_shared = next((s["search_field_ops_slope"] for s in shared if s["solver"] == "smart_anomalous"), math.nan)
    rho_slope = next((s["search_field_ops_slope"] for s in slopes if s["solver"] == "pollard_rho"), math.nan)
    ratios = {s["order"]: s["vs_rho_total_ratio"] for s in summaries
              if s["solver"] == "smart_anomalous" and "vs_rho_total_ratio" in s and s["order"] >= min_win_order}
    slope_ok = smart_slope < 0.1
    ops_ok = bool(ratios) and all(r < 1.0 for r in ratios.values())
    return dict(
        kind="verdict",
        smart_search_slope=smart_slope,
        smart_search_slope_shared_range=smart_shared,
        rho_search_slope=rho_slope,
        slope_threshold=0.1,
        min_win_order=min_win_order,
        vs_rho_total_ratio_by_order={str(k): v for k, v in sorted(ratios.items())},
        slope_criterion_met=slope_ok,
        total_ops_criterion_met=ops_ok,
        harness_pass=slope_ok and ops_ok,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/positive-control.json"))
    parser.add_argument("--rows", type=argparse.FileType("w"))
    parser.add_argument("--profile", action="store_true")
    args = parser.parse_args()

    config = json.loads(args.config.read_text())
    for control in config.get("controls", ()):
        print(json.dumps(control_record(control)), flush=True)
    summaries: list[dict] = []
    for fixture in config["fixtures"]:
        rows = compare_fixture(fixture, config, args.profile)
        if args.rows:
            for rec in rows:
                print(json.dumps(rec, separators=(",", ":")), file=args.rows)
        for summary in summarize_fixture(fixture, rows, config, args.profile):
            summaries.append(summary)
            print(json.dumps(summary), flush=True)
    min_order = config.get("slope_min_order", 571)
    slopes = list(slope_records(summaries, min_order))
    shared = list(shared_range_slopes(summaries, min_order, config["rho_max_order"]))
    for rec in slopes + shared:
        print(json.dumps(rec), flush=True)
    print(json.dumps(verdict_record(slopes, shared, summaries, config.get("min_win_order", 7901))), flush=True)


if __name__ == "__main__":
    main()
