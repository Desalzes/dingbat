"""AR-013 benchmark: Xedni Weierstrass LLL lifting, height scaling, planted control, and rho comparison."""
import argparse
import json
import platform
import random
import statistics
import time
import tracemalloc
from pathlib import Path

from src.baselines.pollard_rho import pollard_rho_solve
from src.curve.ops import InstrumentedCurve
from src.curve.tiny import Curve
from src.relations.rank_validation import verified_curve_data
from src.solvers.modular_rank import scalar_mul
from src.solvers.xedni_lll import (
    probe_xedni_ecdlp,
    solve_from_lifted_points,
)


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


def target_scalars_for_fixture(order: int, count: int, seed: int) -> list[int]:
    """Deterministic known-answer scalars including 1 and order - 1."""
    rng = random.Random(seed + order)
    interior = rng.sample(range(2, order - 1), count - 2)
    return [1, order - 1, *interior]


def run_planted_control(config: dict, profile: bool = False) -> tuple[list[dict], list[dict]]:
    """Verify end-to-end Xedni LLL recovery on a planted low-height prime-order curve."""
    pc = config["planted_control"]
    seed = config["seed"]
    curve = Curve(pc["p"], pc["a"], pc["b"])
    order = pc["order"]
    generator = tuple(pc["generator"])
    curve_data = verified_curve_data(curve, order, generator)

    pts_fp = [(x % curve.p, y % curve.p) for x, y in pc["planted_points_z"]]
    dlogs_pts = [curve_data.dlogs[pt] for pt in pts_fp]
    scalars = target_scalars_for_fixture(order, config["targets_per_curve"], seed)

    rows: list[dict] = []
    summaries: list[dict] = []
    for weighting in config["weightings"]:
        w_rows: list[dict] = []
        for idx, true_k in enumerate(scalars):
            target_pt = scalar_mul(curve, true_k, generator)
            rng = random.Random(seed + 777 + idx)
            uv_pairs: list[tuple[int, int]] = []
            for d_i in dlogs_pts:
                v_i = rng.randrange(1, order)
                u_i = (d_i - v_i * true_k) % order
                uv_pairs.append((u_i, v_i))
            res = _timed(
                lambda: solve_from_lifted_points(
                    curve,
                    order,
                    generator,
                    target_pt,
                    pts_fp,
                    uv_pairs,
                    weighting=weighting,
                    coeff_bound=config["mitm_coeff_bound"],
                ),
                profile,
            )
            if res["recovered_scalar"] != true_k or not res["verified"]:
                raise ValueError(f"planted Xedni failed on target {true_k} ({weighting}): {res}")
            row = {
                "kind": "planted_control",
                "p": curve.p,
                "order": order,
                "r": len(pts_fp),
                "weighting": weighting,
                "target_index": idx,
                "true_scalar": true_k,
                "recovered_scalar": res["recovered_scalar"],
                "verified": res["verified"],
                "nontrivial_dependence": res["nontrivial_dependence"],
                "dependence": res["dependence"],
                "norm_inf_bits": round(res["norm_inf_bits"], 4),
                "disc_bits": res["disc_bits"],
                "h1_max_bits": round(res["heights"]["h1_max_bits"], 4),
                "h4_canon_proxy": round(res["heights"]["h4_canon_proxy"], 4),
                "bigint_ops": res["xedni_counts"]["bigint_ops"],
                "aux_group_ops": res["xedni_counts"]["aux_group_ops"],
                "q_exact_ops": res["xedni_counts"]["q_exact_ops"],
                **({k: res[k] for k in ("elapsed_ns", "peak_traced_bytes")} if profile else {}),
            }
            rows.append(row)
            w_rows.append(row)

        summaries.append({
            "kind": "planted_control_summary",
            "p": curve.p,
            "order": order,
            "r": len(pts_fp),
            "weighting": weighting,
            "targets": len(w_rows),
            "verified_recoveries": sum(1 for x in w_rows if x["verified"]),
            "nontrivial_dependences": sum(1 for x in w_rows if x["nontrivial_dependence"]),
            "mean_norm_inf_bits": round(statistics.mean(x["norm_inf_bits"] for x in w_rows), 3),
            "mean_disc_bits": round(statistics.mean(x["disc_bits"] for x in w_rows), 2),
            "mean_bigint_ops": round(statistics.mean(x["bigint_ops"] for x in w_rows), 1),
            **(
                {
                    "mean_elapsed_ms": round(statistics.mean(x["elapsed_ns"] for x in w_rows) / 1e6, 3),
                    "max_peak_bytes": max(x["peak_traced_bytes"] for x in w_rows),
                }
                if profile
                else {}
            ),
        })
    return rows, summaries


def run_sweep_fixture(
    fixture: dict,
    tier: str,
    config: dict,
    profile: bool = False,
) -> tuple[list[dict], list[dict]]:
    """Sweep r and weighting on one curve to measure height blowup and Q-dependence yield."""
    seed = config["seed"]
    curve = Curve(fixture["p"], fixture["a"], fixture["b"])
    order = fixture["order"]
    generator = tuple(fixture["generator"])
    verified_curve_data(curve, order, generator)

    target_k = target_scalars_for_fixture(order, config["targets_per_curve"], seed)[2]
    target_pt = scalar_mul(curve, target_k, generator)

    rows: list[dict] = []
    summaries: list[dict] = []
    for r in config["r_values"]:
        for weighting in config["weightings"]:
            sub_rows: list[dict] = []
            for trial in range(config["trials_per_r"]):
                probe_seed = seed + order * 1000 + r * 100 + trial
                res = _timed(
                    lambda: probe_xedni_ecdlp(
                        curve,
                        order,
                        generator,
                        target_pt,
                        r=r,
                        weighting=weighting,
                        seed=probe_seed,
                        coeff_bound=config["mitm_coeff_bound"],
                    ),
                    profile,
                )
                row = {
                    "kind": "xedni_sweep",
                    "tier": tier,
                    "p": curve.p,
                    "order": order,
                    "r": r,
                    "weighting": weighting,
                    "trial": trial,
                    "has_nonsingular_lift": res["has_nonsingular_lift"],
                    "norm_inf_bits": round(res["norm_inf_bits"], 4),
                    "disc_bits": res["disc_bits"],
                    "h1_max_bits": round(res["heights"]["h1_max_bits"], 4),
                    "h2_max_bits": round(res["heights"]["h2_max_bits"], 4),
                    "h4_max_bits": round(res["heights"]["h4_max_bits"], 4),
                    "h4_canon_proxy": round(res["heights"]["h4_canon_proxy"], 4),
                    "q_dependence_found": res["dependence"] is not None,
                    "nontrivial_dependence": res["nontrivial_dependence"],
                    "verified_recovery": res["verified"],
                    "field_ops": res["curve_counts"]["total_field_ops"],
                    "group_ops": res["curve_counts"]["total_group_ops"],
                    "bigint_ops": res["xedni_counts"]["bigint_ops"],
                    "aux_group_ops": res["xedni_counts"]["aux_group_ops"],
                    "q_exact_ops": res["xedni_counts"]["q_exact_ops"],
                    **({k: res[k] for k in ("elapsed_ns", "peak_traced_bytes")} if profile else {}),
                }
                rows.append(row)
                sub_rows.append(row)

            valid = [x for x in sub_rows if x["has_nonsingular_lift"]]
            summaries.append({
                "kind": "xedni_sweep_summary",
                "tier": tier,
                "p": curve.p,
                "order": order,
                "r": r,
                "weighting": weighting,
                "trials": len(sub_rows),
                "nonsingular_lifts": len(valid),
                "q_dependences": sum(1 for x in sub_rows if x["q_dependence_found"]),
                "nontrivial_q_dependences": sum(1 for x in sub_rows if x["nontrivial_dependence"]),
                "verified_recoveries": sum(1 for x in sub_rows if x["verified_recovery"]),
                "mean_norm_inf_bits": round(statistics.mean(x["norm_inf_bits"] for x in valid), 3) if valid else 0.0,
                "mean_disc_bits": round(statistics.mean(x["disc_bits"] for x in valid), 2) if valid else 0.0,
                "mean_h1_bits": round(statistics.mean(x["h1_max_bits"] for x in valid), 3) if valid else 0.0,
                "mean_h2_bits": round(statistics.mean(x["h2_max_bits"] for x in valid), 3) if valid else 0.0,
                "mean_h4_bits": round(statistics.mean(x["h4_max_bits"] for x in valid), 3) if valid else 0.0,
                "mean_h4_canon_proxy": round(statistics.mean(x["h4_canon_proxy"] for x in valid), 3) if valid else 0.0,
                "mean_field_ops": round(statistics.mean(x["field_ops"] for x in sub_rows), 1),
                "mean_bigint_ops": round(statistics.mean(x["bigint_ops"] for x in sub_rows), 1),
                "mean_aux_group_ops": round(statistics.mean(x["aux_group_ops"] for x in sub_rows), 1),
                **(
                    {
                        "mean_elapsed_ms": round(statistics.mean(x["elapsed_ns"] for x in sub_rows) / 1e6, 3),
                        "max_peak_bytes": max(x["peak_traced_bytes"] for x in sub_rows),
                    }
                    if profile
                    else {}
                ),
            })
    return rows, summaries


def run_paired_comparison(fixture: dict, config: dict, profile: bool = False) -> tuple[list[dict], list[dict]]:
    """Pair Pollard rho against 1 Xedni LLL probe (r=4, weierstrass_scaled) on identical targets."""
    seed = config["seed"]
    curve = Curve(fixture["p"], fixture["a"], fixture["b"])
    order = fixture["order"]
    generator = tuple(fixture["generator"])
    verified_curve_data(curve, order, generator)
    scalars = target_scalars_for_fixture(order, config["targets_per_curve"], seed)

    rows: list[dict] = []
    for idx, true_k in enumerate(scalars):
        target_pt = scalar_mul(curve, true_k, generator)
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
        rows.append({
            "kind": "paired_target",
            "p": curve.p,
            "order": order,
            "target_index": idx,
            "true_scalar": true_k,
            "solver": "pollard_rho",
            "verified": rho_res["verified"],
            "retries": rho_res["retries"],
            "field_ops": rho_res["total_counts"]["total_field_ops"],
            "group_ops": rho_res["total_counts"]["total_group_ops"],
            "bigint_ops": 0,
            "aux_group_ops": 0,
            **({k: rho_res[k] for k in ("elapsed_ns", "peak_traced_bytes")} if profile else {}),
        })

        x_res = _timed(
            lambda: probe_xedni_ecdlp(
                curve,
                order,
                generator,
                target_pt,
                r=4,
                weighting="weierstrass_scaled",
                seed=run_seed,
                coeff_bound=config["mitm_coeff_bound"],
            ),
            profile,
        )
        rows.append({
            "kind": "paired_target",
            "p": curve.p,
            "order": order,
            "target_index": idx,
            "true_scalar": true_k,
            "solver": "xedni_lll_probe",
            "verified": x_res["verified"],
            "retries": 0,
            "field_ops": x_res["curve_counts"]["total_field_ops"],
            "group_ops": x_res["curve_counts"]["total_group_ops"],
            "bigint_ops": x_res["xedni_counts"]["bigint_ops"],
            "aux_group_ops": x_res["xedni_counts"]["aux_group_ops"],
            **({k: x_res[k] for k in ("elapsed_ns", "peak_traced_bytes")} if profile else {}),
        })

    summaries: list[dict] = []
    for solver in ("pollard_rho", "xedni_lll_probe"):
        sub = [x for x in rows if x["solver"] == solver]
        summaries.append({
            "kind": "paired_summary",
            "p": curve.p,
            "order": order,
            "solver": solver,
            "targets": len(sub),
            "verified_recoveries": sum(1 for x in sub if x["verified"]),
            "mean_field_ops": round(statistics.mean(x["field_ops"] for x in sub), 1),
            "mean_group_ops": round(statistics.mean(x["group_ops"] for x in sub), 1),
            "mean_bigint_ops": round(statistics.mean(x["bigint_ops"] for x in sub), 1),
            "mean_aux_group_ops": round(statistics.mean(x["aux_group_ops"] for x in sub), 1),
            **(
                {
                    "mean_elapsed_ms": round(statistics.mean(x["elapsed_ns"] for x in sub) / 1e6, 3),
                    "max_peak_bytes": max(x["peak_traced_bytes"] for x in sub),
                }
                if profile
                else {}
            ),
        })
    return rows, summaries


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/xedni-lll.json")
    parser.add_argument("--rows", help="Optional JSONL path for per-trial and per-target rows.")
    parser.add_argument("--profile", action="store_true", help="Include wall times and tracemalloc peak bytes.")
    args = parser.parse_args()

    config = json.loads(Path(args.config).read_text())
    all_rows: list[dict] = []
    all_summaries: list[dict] = []

    p_rows, p_sums = run_planted_control(config, profile=args.profile)
    all_rows.extend(p_rows)
    all_summaries.extend(p_sums)

    for tier, key in (("tiny", "tiny_fixtures"), ("scaling", "scaling_fixtures")):
        for fixture in config[key]:
            s_rows, s_sums = run_sweep_fixture(fixture, tier, config, profile=args.profile)
            all_rows.extend(s_rows)
            all_summaries.extend(s_sums)

    for fixture in config["scaling_fixtures"]:
        c_rows, c_sums = run_paired_comparison(fixture, config, profile=args.profile)
        all_rows.extend(c_rows)
        all_summaries.extend(c_sums)

    if args.profile:
        all_summaries.append({
            "kind": "environment",
            "python_version": platform.python_version(),
            "platform": platform.platform(),
        })

    if args.rows:
        Path(args.rows).write_text("".join(json.dumps(r) + "\n" for r in all_rows))
    for summary in all_summaries:
        print(json.dumps(summary))


if __name__ == "__main__":
    main()
