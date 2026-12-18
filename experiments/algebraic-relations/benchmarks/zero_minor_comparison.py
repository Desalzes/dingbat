"""AR-016 paired comparison: zero-minor Las Vegas searches vs Pollard rho and BSGS on identical targets."""
import argparse
import json
import math
import platform
import random
import statistics
from pathlib import Path

from benchmarks.ecdlp_comparison import _timed, target_scalars_for_fixture
from src.baselines.pollard_rho import pollard_rho_solve
from src.curve.tiny import Curve
from src.relations.rank_validation import verified_curve_data
from src.solvers.modular_rank import scalar_mul
from src.solvers.zero_minor import ZeroMinorSolver, audit_equivalence, bsgs_solve


SEARCHES = (("zm_random", "solve_random"), ("zm_completion", "solve_completion"), ("zm_ratio", "solve_ratio"))
EXTRA_KEYS = ("degree", "pool_size", "pool_rank", "singular_minors", "form_evaluations",
              "rank_deficient_guesses", "degenerate_relations", "baby_steps", "giant_steps")


def run_audits(config: dict):
    """Part A: exhaustive and sampled equivalence audits (det == 0 iff sum == O)."""
    for fix in config.get("audit_exhaustive", ()):
        curve = Curve(fix["p"], fix["a"], fix["b"])
        for degree in fix["degrees"]:
            yield dict(kind="audit", order=fix["order"], **audit_equivalence(curve, degree))
    for fix in config.get("audit_sampled", ()):
        curve = Curve(fix["p"], fix["a"], fix["b"])
        for degree in fix["degrees"]:
            yield dict(kind="audit", order=fix["order"],
                       **audit_equivalence(curve, degree, sample=fix["samples"], seed=config["seed"] + degree))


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


def compare_fixture(fixture: dict, config: dict, profile: bool = False, degrees: list[int] | None = None) -> list[dict]:
    """Run Pollard rho, BSGS and the three zero-minor searches per degree on identical targets."""
    seed = config["seed"]
    curve = Curve(fixture["p"], fixture["a"], fixture["b"])
    order = fixture["order"]
    generator = tuple(fixture["generator"])
    verified_curve_data(curve, order, generator)
    degrees = list(config["degrees"] if degrees is None else degrees)
    cap = config.get("random_trial_cap_multiplier", 8)

    scalars = target_scalars_for_fixture(order, config["targets_per_curve"], seed)
    rows: list[dict] = []
    for idx, true_k in enumerate(scalars):
        target_pt = scalar_mul(curve, true_k, generator)
        run_seed = seed + order * 100 + idx

        rho = _timed(lambda: pollard_rho_solve(curve, order, generator, target_pt, seed=run_seed,
                                               branches=config["pollard_branches"]), profile)
        if rho["recovered_scalar"] != true_k:
            raise ValueError(f"Pollard rho mismatch: {rho['recovered_scalar']} != {true_k}")
        rho["work_units"] = rho["walk_steps"]
        rows.append(_record(curve, order, idx, true_k, target_pt, "pollard_rho", rho, profile))

        bsgs = _timed(lambda: bsgs_solve(curve, order, generator, target_pt), profile)
        if bsgs["recovered_scalar"] != true_k:
            raise ValueError(f"BSGS mismatch: {bsgs['recovered_scalar']} != {true_k}")
        rows.append(_record(curve, order, idx, true_k, target_pt, "bsgs", bsgs, profile))

        for degree in degrees:
            for name, method in SEARCHES:
                def run(method=method, degree=degree):
                    solver = ZeroMinorSolver(curve, order, generator, target_pt, degree, seed=run_seed,
                                             branches=config["pollard_branches"])
                    if method == "solve_random":
                        return solver.solve_random(trial_cap_multiplier=cap)
                    return getattr(solver, method)()
                res = _timed(run, profile)
                if res["recovered_scalar"] is not None and res["recovered_scalar"] != true_k:
                    raise ValueError(f"{name}_d{degree} mismatch: {res['recovered_scalar']} != {true_k}")
                rows.append(_record(curve, order, idx, true_k, target_pt, f"{name}_d{degree}", res, profile))
    return rows


def bootstrap_mean_ci(values: list[float], rng: random.Random, resamples: int) -> list[float]:
    if len(values) < 2:
        return [values[0], values[0]] if values else [math.nan, math.nan]
    means = sorted(statistics.mean(rng.choice(values) for _ in values) for _ in range(resamples))
    return [means[int(0.025 * (resamples - 1))], means[int(0.975 * (resamples - 1))]]


def bootstrap_ratio_ci(num: list[float], den: list[float], rng: random.Random, resamples: int) -> list[float]:
    """Paired bootstrap over target indices of mean(num) / mean(den)."""
    n = len(num)
    ratios = []
    for _ in range(resamples):
        idx = [rng.randrange(n) for _ in range(n)]
        d = statistics.mean(den[i] for i in idx)
        ratios.append(statistics.mean(num[i] for i in idx) / d if d else math.nan)
    ratios.sort()
    return [ratios[int(0.025 * (resamples - 1))], ratios[int(0.975 * (resamples - 1))]]


def summarize_fixture(fixture: dict, rows: list[dict], config: dict, profile: bool):
    rng = random.Random(config["seed"] + fixture["order"])
    resamples = config.get("bootstrap_resamples", 2000)
    rho_rows = sorted((r for r in rows if r["solver"] == "pollard_rho"), key=lambda r: r["target_index"])
    rho_totals = [r["total_field_ops"] for r in rho_rows]
    for solver in sorted({r["solver"] for r in rows}, key=lambda s: (s != "pollard_rho", s != "bsgs", s)):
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
            search_group_ops_mean=statistics.mean(r["query_group_ops"] for r in recs),
            search_field_inv_mean=statistics.mean(r["query_field_inv"] for r in recs),
            total_field_ops_mean=statistics.mean(totals),
            total_field_ops_range=[min(totals), max(totals)],
            total_field_ops_ci95=bootstrap_mean_ci(totals, rng, resamples),
            total_group_ops_mean=statistics.mean(r["total_group_ops"] for r in recs),
            vs_rho_total_ratio=statistics.mean(totals) / statistics.mean(rho_totals),
            vs_rho_total_ratio_ci95=bootstrap_ratio_ci(totals, rho_totals, rng, resamples),
        )
        for key in EXTRA_KEYS:
            vals = [r[key] for r in recs if key in r]
            if vals:
                summary[f"{key}_mean"] = statistics.mean(vals)
        if profile:
            summary["elapsed_ms_mean"] = statistics.mean(r["elapsed_ns"] for r in recs) / 1e6
            summary["peak_traced_bytes_max"] = max(r["peak_traced_bytes"] for r in recs)
            summary["python"] = platform.python_version()
        yield summary


def _fit_slope(xs: list[float], ys: list[float]) -> tuple[float, float]:
    lx = [math.log(x) for x in xs]
    ly = [math.log(y) for y in ys]
    mx, my = statistics.mean(lx), statistics.mean(ly)
    sxx = sum((x - mx) ** 2 for x in lx)
    sxy = sum((x - mx) * (y - my) for x, y in zip(lx, ly))
    slope = sxy / sxx
    intercept = my - slope * mx
    ss_res = sum((y - (intercept + slope * x)) ** 2 for x, y in zip(lx, ly))
    ss_tot = sum((y - my) ** 2 for y in ly)
    return slope, 1.0 - ss_res / ss_tot if ss_tot else 1.0


def slope_records(summaries: list[dict], min_order: int):
    """Log-log slopes of mean search and total field ops over orders >= min_order per solver."""
    for solver in sorted({s["solver"] for s in summaries}):
        recs = sorted((s for s in summaries if s["solver"] == solver and s["order"] >= min_order and s["failures"] == 0),
                      key=lambda s: s["order"])
        if len(recs) < 3:
            continue
        orders = [s["order"] for s in recs]
        search_slope, search_r2 = _fit_slope(orders, [s["search_field_ops_mean"] for s in recs])
        total_slope, total_r2 = _fit_slope(orders, [s["total_field_ops_mean"] for s in recs])
        units_slope, units_r2 = _fit_slope(orders, [s["work_units_mean"] for s in recs])
        yield dict(kind="slope", solver=solver, orders=orders, search_field_ops_slope=search_slope,
                   search_r2=search_r2, total_field_ops_slope=total_slope, total_r2=total_r2,
                   work_units_slope=units_slope, work_units_r2=units_r2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/zero-minor.json"))
    parser.add_argument("--rows", type=argparse.FileType("w"))
    parser.add_argument("--profile", action="store_true")
    parser.add_argument("--skip-audit", action="store_true")
    args = parser.parse_args()

    config = json.loads(args.config.read_text())
    if not args.skip_audit:
        for tally in run_audits(config):
            print(json.dumps(tally), flush=True)
    summaries: list[dict] = []
    for fixture in config["fixtures"]:
        rows = compare_fixture(fixture, config, args.profile)
        if args.rows:
            for rec in rows:
                print(json.dumps(rec, separators=(",", ":")), file=args.rows)
        for summary in summarize_fixture(fixture, rows, config, args.profile):
            summaries.append(summary)
            print(json.dumps(summary), flush=True)
    for rec in slope_records(summaries, config.get("slope_min_order", 571)):
        print(json.dumps(rec), flush=True)


if __name__ == "__main__":
    main()
