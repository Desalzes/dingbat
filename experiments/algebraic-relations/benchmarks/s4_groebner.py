"""Audit S4 rational/twist fibers and benchmark S3/S4 Gröbner systems vs 3-point collectors."""
import argparse
import json
import platform
import time
import tracemalloc
from pathlib import Path

from src.curve.tiny import Curve
from src.relations.four_point import (
    collect_three_point_groebner,
    collect_three_point_mitm_s3,
    collect_three_point_s4_enum,
    s4_fp2_audit,
    three_point_oracle_decompositions,
)
from src.relations.rank_validation import verified_curve_data
from src.solvers.groebner import (
    field_equation_poly,
    groebner_basis,
    s3_target_poly,
    s4_target_poly,
    univariate_vanishing_poly,
)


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


def run_s4_audits(config: dict, profile: bool):
    for fix in config["s4_oracle_fixtures"]:
        curve = Curve(fix["p"], fix["a"], fix["b"])
        row, elapsed_ns, peak_bytes = _profiled(lambda c=curve: s4_fp2_audit(c), profile)
        row["suite"] = "s4_fp2_audit"
        if profile:
            row.update(elapsed_ns=elapsed_ns, peak_traced_bytes=peak_bytes, python=platform.python_version())
        yield row


def run_groebner_benchmarks(config: dict, profile: bool):
    """Compare S3 vs S4 Gröbner bases and 3-point collectors across factor-base sizes."""
    # Generous cap on deterministic fixtures so m <= 6 never spuriously times out.
    det_timeout_s = max(10.0, config["timeout_s"])
    for fix in config["groebner_fixtures"]:
        curve = Curve(fix["p"], fix["a"], fix["b"])
        data = verified_curve_data(curve, fix["order"], tuple(fix["generator"]))
        target = tuple(fix["target"])
        pool_xs = sorted(data.reps)

        for m in fix["base_sizes"]:
            base_xs = pool_xs[:m]
            base_reps = {x: data.reps[x] for x in base_xs}

            # Ground truth and direct / MITM 3-point collectors.
            oracle = three_point_oracle_decompositions(curve, base_reps, target)
            (s4_res, s4_stats), s4_ns, s4_mem = _profiled(
                lambda: collect_three_point_s4_enum(curve, base_reps, target), profile
            )
            (mitm_res, mitm_stats), mitm_ns, mitm_mem = _profiled(
                lambda: collect_three_point_mitm_s3(curve, base_reps, target), profile
            )
            if s4_res != oracle or mitm_res != oracle:
                raise ValueError(f"3-point collector mismatch at p={curve.p}, m={m}")

            collector_summary = dict(
                suite="three_point_collectors",
                p=curve.p,
                order=fix["order"],
                base_size=m,
                target=list(target),
                decompositions=len(oracle),
                s4_enum=s4_stats,
                s3_mitm=mitm_stats,
            )
            if profile:
                collector_summary["s4_enum"].update(elapsed_ns=s4_ns, peak_traced_bytes=s4_mem)
                collector_summary["s3_mitm"].update(elapsed_ns=mitm_ns, peak_traced_bytes=mitm_mem)
                collector_summary["python"] = platform.python_version()
            yield collector_summary

            # S3 (2 variables) vs S4 (3 variables) Buchberger benchmarks.
            s3_p = s3_target_poly(curve.p, curve.a, curve.b, target[0])
            fb2 = [univariate_vanishing_poly(i, base_xs, curve.p, 2) for i in range(2)]
            for order_name in ("grevlex", "lex"):
                gb3, ns3, mem3 = _profiled(
                    lambda on=order_name: groebner_basis([s3_p] + fb2, on, curve.p, timeout_s=det_timeout_s),
                    profile,
                )
                row3 = dict(
                    suite="groebner_factor_base",
                    polynomial="S3",
                    nvars=2,
                    p=curve.p,
                    order=fix["order"],
                    base_size=m,
                    monomial_order=order_name,
                    field_equations="factor_base_only",
                    timed_out=gb3.timed_out,
                    solving_degree=gb3.solving_degree,
                    s_polynomials=gb3.s_polynomials,
                    discarded_pairs=gb3.discarded_pairs,
                    basis_size=gb3.basis_size,
                    peak_terms=gb3.peak_terms,
                )
                if profile:
                    row3.update(elapsed_ns=ns3, peak_traced_bytes=mem3, python=platform.python_version())
                yield row3

            for order_name in ("grevlex", "lex"):
                (gb_res, gb_stats), gb_ns, gb_mem = _profiled(
                    lambda on=order_name: collect_three_point_groebner(
                        curve, base_reps, target, order_name=on, timeout_s=det_timeout_s
                    ),
                    profile,
                )
                if gb_stats["timed_out"]:
                    raise RuntimeError(f"unexpected timeout at p={curve.p}, m={m}, {order_name}")
                if order_name == "lex" and gb_res != oracle:
                    raise ValueError(f"Gröbner lex variety mismatch at p={curve.p}, m={m}")

                row4 = dict(
                    suite="groebner_factor_base",
                    polynomial="S4",
                    nvars=3,
                    p=curve.p,
                    order=fix["order"],
                    base_size=m,
                    monomial_order=order_name,
                    field_equations="factor_base_only",
                    timed_out=gb_stats["timed_out"],
                    solving_degree=gb_stats["solving_degree"],
                    s_polynomials=gb_stats["s_polynomials"],
                    discarded_pairs=gb_stats["discarded_pairs"],
                    basis_size=gb_stats["basis_size"],
                    peak_terms=gb_stats["peak_terms"],
                )
                if order_name == "lex":
                    row4["ordered_zeros"] = gb_stats["ordered_zeros"]
                    row4["decompositions"] = len(gb_res)
                if profile:
                    row4.update(elapsed_ns=gb_ns, peak_traced_bytes=gb_mem, python=platform.python_version())
                yield row4


def run_field_equation_benchmarks(config: dict, profile: bool):
    """Benchmark S4 + full field equations x_i^p - x_i = 0 over F_5 and F_7."""
    det_timeout_s = max(10.0, config["timeout_s"])
    for fix in config["field_equation_fixtures"]:
        p, a, b, tx = fix["p"], fix["a"], fix["b"], fix["target_x"]
        s4_p = s4_target_poly(p, a, b, tx)
        feqs = [field_equation_poly(i, p, 3) for i in range(3)]
        for order_name in ("grevlex", "lex"):
            gb, ns, mem = _profiled(
                lambda on=order_name: groebner_basis([s4_p] + feqs, on, p, timeout_s=det_timeout_s),
                profile,
            )
            row = dict(
                suite="groebner_field_equations",
                polynomial="S4",
                nvars=3,
                p=p,
                a=a,
                b=b,
                target_x=tx,
                monomial_order=order_name,
                field_equations="x_i^p - x_i",
                timed_out=gb.timed_out,
                solving_degree=gb.solving_degree,
                s_polynomials=gb.s_polynomials,
                discarded_pairs=gb.discarded_pairs,
                basis_size=gb.basis_size,
                peak_terms=gb.peak_terms,
            )
            if profile:
                row.update(elapsed_ns=ns, peak_traced_bytes=mem, python=platform.python_version())
            yield row


def run_timeout_probe(config: dict):
    """Run timeout-cliff probes under --profile with configured timeout_s."""
    for fix in config["timeout_probe_fixtures"]:
        if fix["suite"] == "factor_base_timeout":
            curve = Curve(fix["p"], fix["a"], fix["b"])
            data = verified_curve_data(curve, fix["order"], tuple(fix["generator"]))
            base_xs = sorted(data.reps)[: fix["base_size"]]
            base_reps = {x: data.reps[x] for x in base_xs}
            target = tuple(fix["target"])
            for order_name in ("grevlex", "lex"):
                (_, stats), ns, mem = _profiled(
                    lambda on=order_name: collect_three_point_groebner(
                        curve, base_reps, target, order_name=on, timeout_s=config["timeout_s"]
                    ),
                    True,
                )
                yield dict(
                    suite="groebner_timeout_probe",
                    polynomial="S4",
                    nvars=3,
                    p=curve.p,
                    order=fix["order"],
                    base_size=fix["base_size"],
                    field_equations="factor_base_only",
                    timeout_budget_s=config["timeout_s"],
                    **stats,
                    profile_elapsed_ns=ns,
                    peak_traced_bytes=mem,
                    python=platform.python_version(),
                )
        else:
            p, a, b, tx = fix["p"], fix["a"], fix["b"], fix["target_x"]
            s4_p = s4_target_poly(p, a, b, tx)
            feqs = [field_equation_poly(i, p, 3) for i in range(3)]
            for order_name in ("grevlex", "lex"):
                gb, ns, mem = _profiled(
                    lambda on=order_name: groebner_basis([s4_p] + feqs, on, p, timeout_s=config["timeout_s"]),
                    True,
                )
                yield dict(
                    suite="groebner_timeout_probe",
                    polynomial="S4",
                    nvars=3,
                    p=p,
                    a=a,
                    b=b,
                    target_x=tx,
                    monomial_order=order_name,
                    field_equations="x_i^p - x_i",
                    timeout_budget_s=config["timeout_s"],
                    timed_out=gb.timed_out,
                    solving_degree=gb.solving_degree,
                    s_polynomials=gb.s_polynomials,
                    discarded_pairs=gb.discarded_pairs,
                    basis_size=gb.basis_size,
                    peak_terms=gb.peak_terms,
                    elapsed_ns=gb.elapsed_ns,
                    profile_elapsed_ns=ns,
                    peak_traced_bytes=mem,
                    python=platform.python_version(),
                )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/s4-groebner.json"))
    parser.add_argument("--profile", action="store_true")
    args = parser.parse_args()

    config = json.loads(args.config.read_text())
    for row in run_s4_audits(config, args.profile):
        print(json.dumps(row))
    for row in run_groebner_benchmarks(config, args.profile):
        print(json.dumps(row))
    for row in run_field_equation_benchmarks(config, args.profile):
        print(json.dumps(row))
    if args.profile:
        for row in run_timeout_probe(config):
            print(json.dumps(row))


if __name__ == "__main__":
    main()
