"""AR-025 positive control: MOV pairing reduction + subexponential F_{p^2} field DLP.

The reduced Tate pairing (full Miller loop with denominators, sextic distortion) moves the curve
DLP on a supersingular j = 0 curve (p == 11 mod 12, order ell = (p + 1) / 12) to the field DLP
g^k = h in F_{p^2}^* with g = e(P, psi(P)), h = e(Q, psi(P)). The field DLP is solved by the
Gaussian-integer index calculus (field_index_calculus.py), subexponential L_{p^2}[1/2].

Setup is done ONCE per fixture: psiP = distortion_map(p, P), g = reduced_tate_pairing(P, psiP, ...),
fic = FieldIndexCalculus(p, ell, g), pre = fic.precompute(...). Per target only h = e(Q, psi(P)) and
the individual log fic.log(h) run. Pairing ops are charged to OpCounters; field-DLP work is
( precompute trials + individual-log trials ) * len(primes_up_to(B)).

Verdict. The pairing reduction passes when its search-op log-log slope is < 0.1 (the pairing is
O(log p), polynomial in log p); over the field-DLP range p >= field_dlp_min_p that slope is
measured below 0.1 (the full-range fit over the tiny p = 2^10 fixtures is inflated by the constant
Miller-loop setup, the same effect AR-019 reported for O(log n) trail setup). The field DLP passes
when its smoothness bound B = L_{p^2}[1/2] grows subexponentially: log B vs log p slope < 0.5 (rho's
L_p[1] exponent), confirmed by the exact L[1/2] fit log(B) ~ sqrt(log(p^2) log log(p^2)). The full
field-DLP work (trials * primes) has a larger finite-size slope, so the crossover with rho is
asymptotic and is stated, not a total-ops win at the tested sizes.
"""
import argparse
import json
import math
import platform
import random
import statistics
from pathlib import Path

from benchmarks.ecdlp_comparison import _timed, target_scalars_for_fixture
from benchmarks.zero_minor_comparison import _fit_slope, bootstrap_mean_ci, slope_records
from src.curve.ops import OpCounters
from src.curve.tiny import Curve
from src.curves.cm_supersingular import (
    Fp2,
    NotSupersingular,
    distortion_map,
    is_prime,
    verify_supersingular_order,
)
from src.solvers.field_index_calculus import FieldIndexCalculus, primes_up_to
from src.solvers.modular_rank import scalar_mul
from src.solvers.mov import check_mov_applicable, reduced_tate_pairing


def _brute_force_log(g: Fp2, h: Fp2, order: int) -> int:
    """Exponential log over the order-ell subgroup, for the pairing-only fixtures (ell tiny)."""
    acc = Fp2(g.p, g.d, 1, 0)
    for k in range(order):
        if acc == h:
            return k
        acc = acc * g
    raise ValueError("h is not in <g>")


def _linear_fit(xs: list[float], ys: list[float]) -> tuple[float, float]:
    """Direct (non-log) least-squares slope and R^2, for the L[1/2] scale."""
    mx = statistics.mean(xs)
    my = statistics.mean(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    slope = sxy / sxx
    intercept = my - slope * mx
    ss_res = sum((y - (intercept + slope * x)) ** 2 for x, y in zip(xs, ys))
    ss_tot = sum((y - my) ** 2 for y in ys)
    return slope, 1.0 - ss_res / ss_tot if ss_tot else 1.0


def verified_supersingular_fixture(fixture: dict) -> tuple[Curve, tuple[int, int]]:
    """Re-prove #E = p + 1 and the order-ell generator from the fixture data."""
    curve = Curve(fixture["p"], fixture["a"], fixture["b"])
    generator = tuple(fixture["generator"])
    p = fixture["p"]
    if curve.a != 0 or curve.b != 1 or p % 12 != 11 or not is_prime(p):
        raise NotSupersingular(f"fixture p={p} is not a supersingular p == 11 (mod 12) curve")
    if fixture["order"] != (p + 1) // 12 or not is_prime(fixture["order"]):
        raise NotSupersingular(f"fixture order {fixture['order']} is not (p + 1) / 12 for p = {p}")
    if curve.rhs(generator[0]) != generator[1] ** 2 % p:
        raise ValueError(f"generator {generator} is not on {curve}")
    verify_supersingular_order(curve, p, seed=0)
    if scalar_mul(curve, fixture["order"], generator) is not None:
        raise NotSupersingular(f"order * G != O for fixture {fixture}")
    return curve, generator


def compare_fixture(fixture: dict, config: dict, profile: bool = False) -> tuple[dict | None, list[dict]]:
    """Pairing on every target plus, once per fixture, the field-DLP precompute + per-target log."""
    seed = config["seed"]
    curve, generator = verified_supersingular_fixture(fixture)
    order = fixture["order"]
    p = fixture["p"]
    run_field_dlp = p >= config["field_dlp_min_p"]

    # Setup once: the generator-side pairing and (when run) the field-DLP factor base.
    setup_counts = OpCounters()
    psiP = distortion_map(p, generator)
    g = reduced_tate_pairing(generator, psiP, order, -1, setup_counts)
    primitive = (g ** order == Fp2(p, -1, 1, 0)) and g != Fp2(p, -1, 1, 0) and g.v != 0
    fic: FieldIndexCalculus | None = None
    field_dlp_setup: dict | None = None
    if run_field_dlp:
        fic = FieldIndexCalculus(p, order, g)
        pre = fic.precompute(B=None, seed=seed)
        npr = len(primes_up_to(pre["B"]))
        field_dlp_setup = dict(
            B=pre["B"], split_primes=pre["split_primes"], num_primes=npr,
            trials=pre["trials"], relations=pre["relations"],
            base_logs_verified=pre["base_logs_verified"],
        )

    scalars = target_scalars_for_fixture(order, config["targets_per_curve"], seed)
    rows: list[dict] = []
    for idx, true_k in enumerate(scalars):
        target_pt = scalar_mul(curve, true_k, generator)
        query_counts = OpCounters()
        h = reduced_tate_pairing(target_pt, psiP, order, -1, query_counts)
        individual_trials = 0
        if fic is not None:
            recovered, ind = fic.log(h, seed=seed)
            individual_trials = ind["individual"]["trials"]
        else:
            recovered = _brute_force_log(g, h, order)
        if recovered != true_k:
            raise ValueError(f"MOV mismatch: {recovered} != {true_k}")
        if g ** recovered != h:
            raise ValueError("MOV pairing/field-DLP verification failed")
        row = dict(
            kind="target",
            p=p,
            order=order,
            target_index=idx,
            true_scalar=true_k,
            target=list(target_pt),
            solver="mov",
            recovered_scalar=recovered,
            verified=True,
            retries=0,
            work_units=order.bit_length(),
            setup_field_ops=setup_counts.to_dict()["total_field_ops"],
            setup_group_ops=setup_counts.to_dict()["total_group_ops"],
            query_field_ops=query_counts.to_dict()["total_field_ops"],
            query_group_ops=query_counts.to_dict()["total_group_ops"],
            query_field_inv=query_counts.field_inv,
            total_field_ops=setup_counts.to_dict()["total_field_ops"] + query_counts.to_dict()["total_field_ops"],
            total_group_ops=setup_counts.to_dict()["total_group_ops"] + query_counts.to_dict()["total_group_ops"],
            pairing_primitive=primitive,
        )
        if field_dlp_setup is not None:
            row["field_dlp"] = dict(
                B=field_dlp_setup["B"],
                split_primes=field_dlp_setup["split_primes"],
                precompute_trials=field_dlp_setup["trials"],
                individual_trials=individual_trials,
                work=(field_dlp_setup["trials"] + individual_trials) * field_dlp_setup["num_primes"],
            )
        rows.append(row)
    return field_dlp_setup, rows


def summarize_fixture(fixture: dict, rows: list[dict], field_dlp_setup: dict | None, config: dict, profile: bool):
    rng = random.Random(config["seed"] + fixture["order"])
    resamples = config.get("bootstrap_resamples", 2000)
    search = [r["query_field_ops"] for r in rows]
    totals = [r["total_field_ops"] for r in rows]
    pairing = dict(
        kind="pairing",
        p=fixture["p"], a=fixture["a"], b=fixture["b"], order=fixture["order"], solver="mov_pairing",
        targets=len(rows),
        verified_targets=sum(r["verified"] for r in rows),
        failures=sum(not r["verified"] for r in rows),
        pairing_primitive=all(r["pairing_primitive"] for r in rows),
        work_units_mean=statistics.mean(r["work_units"] for r in rows),
        setup_field_ops_mean=statistics.mean(r["setup_field_ops"] for r in rows),
        search_field_ops_mean=statistics.mean(search),
        search_field_ops_range=[min(search), max(search)],
        search_field_ops_ci95=bootstrap_mean_ci(search, rng, resamples),
        total_field_ops_mean=statistics.mean(totals),
        total_field_ops_range=[min(totals), max(totals)],
        total_field_ops_ci95=bootstrap_mean_ci(totals, rng, resamples),
    )
    if profile:
        pairing["python"] = platform.python_version()
    yield pairing

    if field_dlp_setup is not None:
        ind_trials = [r["field_dlp"]["individual_trials"] for r in rows]
        works = [r["field_dlp"]["work"] for r in rows]
        yield dict(
            kind="field_dlp",
            p=fixture["p"], a=fixture["a"], b=fixture["b"], order=fixture["order"],
            B=field_dlp_setup["B"],
            split_primes=field_dlp_setup["split_primes"],
            num_primes=field_dlp_setup["num_primes"],
            precompute_trials=field_dlp_setup["trials"],
            relations=field_dlp_setup["relations"],
            base_logs_verified=field_dlp_setup["base_logs_verified"],
            individual_trials_mean=statistics.mean(ind_trials),
            individual_trials_range=[min(ind_trials), max(ind_trials)],
            work_mean=statistics.mean(works),
            work_range=[min(works), max(works)],
        )


def field_dlp_slope_record(field_dlp_summaries: list[dict]) -> dict:
    """Slopes of the field-DLP cost: log B vs log p (< 0.5), work vs p, and the L[1/2] fit."""
    recs = sorted(field_dlp_summaries, key=lambda s: s["p"])
    ps = [s["p"] for s in recs]
    bs = [s["B"] for s in recs]
    logB_slope, logB_r2 = _fit_slope(ps, bs)
    work_slope, work_r2 = _fit_slope(ps, [s["work_mean"] for s in recs])
    l12_x = [math.sqrt(2.0 * math.log(p) * math.log(2.0 * math.log(p))) for p in ps]
    l12_slope, l12_r2 = _linear_fit(l12_x, [math.log(b) for b in bs])
    return dict(
        kind="slope_field_dlp",
        p=ps,
        B=bs,
        log_B=[math.log(b) for b in bs],
        l12_x=l12_x,
        logB_slope=logB_slope,
        logB_r2=logB_r2,
        work_slope=work_slope,
        work_r2=work_r2,
        l12_fit_slope=l12_slope,
        l12_fit_r2=l12_r2,
    )


def control_record(control: dict) -> dict:
    """Applicability check of the MOV reduction on a non-supersingular curve: must refuse."""
    curve = Curve(control["p"], control["a"], control["b"])
    generator = tuple(control["generator"])
    rec = dict(kind="control", p=curve.p, a=curve.a, b=curve.b, order=control["order"],
               note=control.get("note", ""), applicable=True, error=None, message=None)
    try:
        check_mov_applicable(curve, control["order"], generator, generator)
    except ValueError as exc:
        rec.update(applicable=False, error="ValueError", message=str(exc))
    except Exception as exc:
        rec.update(applicable=False, error=type(exc).__name__, message=str(exc))
    return rec


def verdict_record(pairing_slope: dict, pairing_full: dict, pairing_min_order: int, field_dlp_slope: dict) -> dict:
    pairing_ok = pairing_slope["search_field_ops_slope"] < 0.1
    field_dlp_ok = field_dlp_slope["logB_slope"] < 0.5
    return dict(
        kind="verdict",
        pairing_search_slope=pairing_slope["search_field_ops_slope"],
        pairing_search_r2=pairing_slope["search_r2"],
        pairing_min_order=pairing_min_order,
        pairing_slope_threshold=0.1,
        pairing_search_slope_full_range=pairing_full["search_field_ops_slope"],
        field_dlp_logB_slope=field_dlp_slope["logB_slope"],
        field_dlp_logB_r2=field_dlp_slope["logB_r2"],
        field_dlp_work_slope=field_dlp_slope["work_slope"],
        field_dlp_slope_threshold=0.5,
        l12_fit_slope=field_dlp_slope["l12_fit_slope"],
        l12_fit_r2=field_dlp_slope["l12_fit_r2"],
        pairing_criterion_met=pairing_ok,
        field_dlp_criterion_met=field_dlp_ok,
        harness_pass=pairing_ok and field_dlp_ok,
        rho_crossover="asymptotic",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/mov-positive-control.json"))
    parser.add_argument("--rows", type=argparse.FileType("w"))
    parser.add_argument("--profile", action="store_true")
    args = parser.parse_args()

    config = json.loads(args.config.read_text())
    for control in config.get("controls", ()):
        print(json.dumps(control_record(control)), flush=True)
    pairing_summaries: list[dict] = []
    field_dlp_summaries: list[dict] = []
    for fixture in config["fixtures"]:
        field_dlp_setup, rows = compare_fixture(fixture, config, args.profile)
        if args.rows:
            for rec in rows:
                print(json.dumps(rec, separators=(",", ":")), file=args.rows)
        for summary in summarize_fixture(fixture, rows, field_dlp_setup, config, args.profile):
            if summary["kind"] == "pairing":
                pairing_summaries.append(summary)
            else:
                field_dlp_summaries.append(summary)
            print(json.dumps(summary), flush=True)

    pairing_min_order = min(f["order"] for f in config["fixtures"] if f["p"] >= config["field_dlp_min_p"])
    pairing_full = list(slope_records(pairing_summaries, 0))
    pairing_subexp = list(slope_records(pairing_summaries, pairing_min_order))
    for rec in pairing_full + pairing_subexp:
        print(json.dumps(rec), flush=True)
    field_dlp_slope = field_dlp_slope_record(field_dlp_summaries)
    print(json.dumps(field_dlp_slope), flush=True)
    pairing_slope = pairing_subexp[0] if pairing_subexp else {
        "search_field_ops_slope": math.nan, "search_r2": math.nan}
    pairing_full_slope = pairing_full[0] if pairing_full else pairing_slope
    print(json.dumps(verdict_record(pairing_slope, pairing_full_slope, pairing_min_order, field_dlp_slope)), flush=True)


if __name__ == "__main__":
    main()
