"""AR-022: Exhaustive S_4 purity/degree-drop audit & S_3 tensor null-model/Aut6 corank audit."""
import argparse
import json
import platform
import random
from pathlib import Path

from benchmarks.ecdlp_comparison import _timed
from benchmarks.endomorphism_comparison import select_aut6_base_reps
from src.curve.tiny import Curve
from src.relations.rank_validation import select_bases, verified_curve_data
from src.relations.s4_purity import s4_purity_audit_primes
from src.solvers.endomorphism import j0_endomorphism_params
from src.solvers.isogeny import verified_subgroup_data
from src.solvers.tensor_contraction import montgomery_params
from src.solvers.tensor_null_audit import (
    audit_aut6_corank_mechanism,
    audit_tensor_null_models,
    close_under_aut6,
    s3_linking_matrix_details,
    verify_planted_aut6_corank,
)


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row) + "\n")


def run_s4_purity_part(config: dict, profile: bool = False) -> tuple[list[dict], list[dict], dict]:
    """Run exhaustive S_4 purity and Sylvester degree-drop audit across all curves."""
    primes = tuple(config["s4_primes"])
    full_grid_max_p = config["full_grid_max_p"]

    def _run():
        curve_rows, summary_rows = s4_purity_audit_primes(
            primes=primes, full_grid_max_p=full_grid_max_p
        )
        return dict(curve_rows=curve_rows, summary_rows=summary_rows)

    res = _timed(_run, profile)
    curve_rows = res["curve_rows"]
    summary_rows = res["summary_rows"]
    prof = dict(
        part="s4_purity_328_curves",
        primes=list(primes),
        total_curves=len(curve_rows),
    )
    if profile:
        prof["elapsed_ns"] = res["elapsed_ns"]
        prof["peak_traced_bytes"] = res["peak_traced_bytes"]
    return curve_rows, summary_rows, prof


def run_tensor_null_part(config: dict, profile: bool = False) -> tuple[list[dict], list[dict], list[dict]]:
    """Run S_3 Boolean tensor null-model calibration and Aut6 3k-corank mechanism audit."""
    seed = config["seed"]
    num_trials = config["null_trials"]
    sweep_count = config["aut6_sweep_count"]

    null_rows: list[dict] = []
    summary_rows: list[dict] = []
    prof_rows: list[dict] = []

    # 1. Calibrate AR-008 prime-order fixtures against dense, sparse-matched, and indicator nulls.
    for fix in config["ar008_fixtures"]:
        curve = Curve(fix["p"], fix["a"], fix["b"])
        order = fix["order"]
        generator = tuple(fix["generator"])
        base_size = fix["base_size"]
        cd = verified_curve_data(curve, order, generator)
        xs = select_bases(cd, base_size, seed + order + base_size)["random_no_g"]
        res = _timed(
            lambda: audit_tensor_null_models(
                curve, xs, num_trials=num_trials, seed=seed + order
            ),
            profile,
        )
        row = dict(track="AR-008", basis_mode="random_no_g", order=order, **res)
        null_rows.append(row)
        summary_rows.append(dict(kind="null_calibration", **row))
        if profile:
            prof_rows.append(
                dict(
                    part="null_calibration",
                    track="AR-008",
                    order=order,
                    p=curve.p,
                    elapsed_ns=res["elapsed_ns"],
                    peak_traced_bytes=res["peak_traced_bytes"],
                )
            )

    # 2. Calibrate AR-019 j=0 fixtures (random, aut6_reps, aut6_closed) + Aut6 corank mechanism.
    for fix in config["ar019_j0_fixtures"]:
        curve = Curve(fix["p"], fix["a"], fix["b"])
        order = fix["order"]
        generator = tuple(fix["generator"])
        base_size = fix["base_size"]
        cd = verified_curve_data(curve, order, generator)
        endo, _ = j0_endomorphism_params(curve, order, generator)

        random_xs = select_bases(cd, base_size, seed + order + base_size)["random_no_g"]
        aut6_reps = select_aut6_base_reps(cd, endo, base_size, seed + order + base_size)
        aut6_rep_xs = list(aut6_reps.keys())
        aut6_closed_xs = close_under_aut6(aut6_rep_xs, endo, curve.p)

        for mode, xs in (
            ("weierstrass_random", random_xs),
            ("weierstrass_aut6_reps", aut6_rep_xs),
            ("weierstrass_aut6_closed", aut6_closed_xs),
        ):
            res = _timed(
                lambda xs=xs: audit_tensor_null_models(
                    curve, xs, num_trials=num_trials, seed=seed + order
                ),
                profile,
            )
            row = dict(track="AR-019_j0", basis_mode=mode, order=order, **res)
            null_rows.append(row)
            summary_rows.append(dict(kind="null_calibration", **row))
            if profile:
                prof_rows.append(
                    dict(
                        part="null_calibration",
                        track="AR-019_j0",
                        basis_mode=mode,
                        order=order,
                        p=curve.p,
                        elapsed_ns=res["elapsed_ns"],
                        peak_traced_bytes=res["peak_traced_bytes"],
                    )
                )

        # Verify exact kernel of the AR-019 config seed.
        ar019_details = s3_linking_matrix_details(curve, aut6_closed_xs)
        summary_rows.append(
            dict(
                kind="ar019_config_kernel",
                p=curve.p,
                order=order,
                base_size=base_size,
                pair_count=ar019_details["pair_count"],
                gf2_rank=ar019_details["gf2_rank"],
                corank=ar019_details["corank"],
                kernel_weights=[bin(m).count("1") for m in ar019_details["kernel_masks"]],
            )
        )

        # Sweep 100 seeds for Aut6-closed corank distribution.
        seeds = list(range(sweep_count))
        sweep_res = _timed(
            lambda: audit_aut6_corank_mechanism(
                curve, order, generator, cd, endo, base_size, seeds
            ),
            profile,
        )
        summary_rows.append(dict(kind="aut6_corank_sweep", **sweep_res))
        if profile:
            prof_rows.append(
                dict(
                    part="aut6_corank_sweep",
                    order=order,
                    p=curve.p,
                    elapsed_ns=sweep_res["elapsed_ns"],
                    peak_traced_bytes=sweep_res["peak_traced_bytes"],
                )
            )

        # Verify planted 2-orbit witness Q = (-2*lam - 1)*G produces corank >= 3.
        planted = verify_planted_aut6_corank(curve, order, generator, endo)
        summary_rows.append(dict(kind="aut6_planted_witness", **planted))

    # 3. Calibrate AR-019 cofactor-4 Weierstrass indicator null (including b=15 at p=31721).
    for fix in config["ar019_coord_fixtures"]:
        curve = Curve(fix["p"], fix["a"], fix["b"])
        order = fix["order"]
        generator = tuple(fix["generator"])
        x0 = fix["x0"]
        sub = verified_subgroup_data(curve, order, generator, expected_cofactor=fix["cofactor"])
        _, _, inv_alpha = montgomery_params(curve, x0)
        rng = random.Random(seed + order + fix["base_size"])
        eligible = [
            pt
            for pt in sub.reps.values()
            if pt[0] != generator[0] and (((pt[0] - x0) * inv_alpha) % curve.p) != curve.p - 1
        ]
        base_points = sorted(rng.sample(eligible, fix["base_size"]))
        xs = [pt[0] for pt in base_points]
        res = _timed(
            lambda: audit_tensor_null_models(
                curve, xs, num_trials=num_trials, seed=seed + order
            ),
            profile,
        )
        row = dict(track="AR-019_coord", basis_mode="weierstrass_cof4", order=order, **res)
        null_rows.append(row)
        summary_rows.append(dict(kind="null_calibration", **row))
        if profile:
            prof_rows.append(
                dict(
                    part="null_calibration",
                    track="AR-019_coord",
                    order=order,
                    p=curve.p,
                    elapsed_ns=res["elapsed_ns"],
                    peak_traced_bytes=res["peak_traced_bytes"],
                )
            )

    return null_rows, summary_rows, prof_rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("configs/s4-purity-tensor-audit.json"),
    )
    parser.add_argument(
        "--s4-curve-rows",
        type=Path,
        default=Path("results/s4-purity-audit-curves.jsonl"),
    )
    parser.add_argument(
        "--s4-summary",
        type=Path,
        default=Path("results/s4-purity-audit-summary.jsonl"),
    )
    parser.add_argument(
        "--null-rows",
        type=Path,
        default=Path("results/tensor-null-audit-rows.jsonl"),
    )
    parser.add_argument(
        "--null-summary",
        type=Path,
        default=Path("results/tensor-null-audit-summary.jsonl"),
    )
    parser.add_argument("--profile", action="store_true")
    parser.add_argument(
        "--profile-out",
        type=Path,
        default=Path("results/s4-purity-tensor-audit-profile.jsonl"),
    )
    args = parser.parse_args()

    config = json.loads(args.config.read_text(encoding="utf-8"))
    s4_curve_rows, s4_summary_rows, s4_prof = run_s4_purity_part(config, profile=args.profile)
    null_rows, null_summary_rows, null_prof_rows = run_tensor_null_part(
        config, profile=args.profile
    )

    if args.profile:
        env = dict(
            kind="environment",
            python=platform.python_version(),
            machine=platform.machine(),
            seed=config["seed"],
        )
        _write_jsonl(args.profile_out, [env, s4_prof, *null_prof_rows])
        for row in [s4_prof, *null_prof_rows]:
            print(json.dumps(row))
        return

    _write_jsonl(args.s4_curve_rows, s4_curve_rows)
    _write_jsonl(args.s4_summary, s4_summary_rows)
    _write_jsonl(args.null_rows, null_rows)
    _write_jsonl(args.null_summary, null_summary_rows)

    for row in s4_summary_rows:
        print(json.dumps({"audit": "s4_purity", **row}))
    for row in null_summary_rows:
        print(json.dumps({"audit": "tensor_null", **row}))


if __name__ == "__main__":
    main()
