"""Benchmark symmetrized S4 Gröbner solving (Gauss reduction + FGLM) vs unsymmetrized S4 and S3 MITM."""
import argparse
import itertools
import json
import platform
import time
import tracemalloc
from pathlib import Path

from src.algebra.semaev import s4
from src.curve.tiny import Curve
from src.relations.four_point import (
    collect_three_point_groebner,
    collect_three_point_mitm_s3,
    collect_three_point_s4_enum,
    collect_three_point_sym_groebner,
    three_point_oracle_decompositions,
)
from src.relations.rank_validation import verified_curve_data
from src.solvers.groebner import (
    cubic_roots_fp,
    fglm_grevlex_to_lex,
    field_equation_poly,
    groebner_basis,
    poly_eval,
    s4_sym_target_poly,
    s4_target_poly,
    solve_lex_variety,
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


def run_compression_audit(config: dict):
    """Compare unsymmetrized S4 vs symmetrized S4_sym degree and term counts."""
    for fix in config["paired_fixtures"]:
        p, a, b, tx = fix["p"], fix["a"], fix["b"], fix["target"][0]
        unsym = s4_target_poly(p, a, b, tx)
        sym = s4_sym_target_poly(p, a, b, tx)
        yield dict(
            suite="polynomial_compression",
            p=p,
            order=fix["order"],
            target_x=tx,
            unsym_terms=len(unsym),
            unsym_total_degree=max(sum(e) for e in unsym),
            sym_terms=len(sym),
            sym_total_degree=max(sum(e) for e in sym),
        )


def run_sym_vs_unsym_benchmarks(config: dict, profile: bool):
    """Compare unsymmetrized S4, symmetrized S4 (lex/grevlex_fglm), s4_enum, and s3_mitm."""
    det_timeout_s = max(10.0, config["timeout_s"])
    for fix in config["paired_fixtures"]:
        curve = Curve(fix["p"], fix["a"], fix["b"])
        data = verified_curve_data(curve, fix["order"], tuple(fix["generator"]))
        target = tuple(fix["target"])
        pool_xs = sorted(data.reps)
        unsym_sizes = set(fix["unsym_base_sizes"])

        for m in fix["sym_base_sizes"]:
            base_xs = pool_xs[:m]
            base_reps = {x: data.reps[x] for x in base_xs}
            oracle = three_point_oracle_decompositions(curve, base_reps, target)

            (s4_res, s4_stats), s4_ns, s4_mem = _profiled(
                lambda: collect_three_point_s4_enum(curve, base_reps, target), profile
            )
            (mitm_res, mitm_stats), mitm_ns, mitm_mem = _profiled(
                lambda: collect_three_point_mitm_s3(curve, base_reps, target), profile
            )
            if s4_res != oracle or mitm_res != oracle:
                raise ValueError(f"3-point collector mismatch at p={curve.p}, m={m}")

            coll_row = dict(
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
                coll_row["s4_enum"].update(elapsed_ns=s4_ns, peak_traced_bytes=s4_mem)
                coll_row["s3_mitm"].update(elapsed_ns=mitm_ns, peak_traced_bytes=mitm_mem)
                coll_row["python"] = platform.python_version()
            yield coll_row

            if m in unsym_sizes:
                for order_name in ("grevlex", "lex"):
                    (u_res, u_stats), u_ns, u_mem = _profiled(
                        lambda on=order_name: collect_three_point_groebner(
                            curve, base_reps, target, order_name=on, timeout_s=det_timeout_s
                        ),
                        profile,
                    )
                    if u_stats["timed_out"]:
                        raise RuntimeError(f"unexpected unsym timeout at p={curve.p}, m={m}, {order_name}")
                    if order_name == "lex" and u_res != oracle:
                        raise ValueError(f"unsym lex variety mismatch at p={curve.p}, m={m}")
                    u_row = dict(
                        suite="groebner_sym_vs_unsym",
                        representation="unsym_S4",
                        p=curve.p,
                        order=fix["order"],
                        base_size=m,
                        monomial_order=order_name,
                        timed_out=u_stats["timed_out"],
                        solving_degree=u_stats["solving_degree"],
                        s_polynomials=u_stats["s_polynomials"],
                        discarded_pairs=u_stats["discarded_pairs"],
                        basis_size=u_stats["basis_size"],
                        peak_terms=u_stats["peak_terms"],
                    )
                    if order_name == "lex":
                        u_row["ordered_zeros"] = u_stats["ordered_zeros"]
                        u_row["decompositions"] = len(u_res)
                    if profile:
                        u_row.update(elapsed_ns=u_ns, peak_traced_bytes=u_mem, python=platform.python_version())
                    yield u_row

            # Symmetrized S4: direct lex finishes cleanly for m <= 5; grevlex_fglm covers all m.
            sym_modes = ("lex", "grevlex_fglm") if m <= 5 else ("grevlex_fglm",)
            for sym_mode in sym_modes:
                (s_res, s_stats), s_ns, s_mem = _profiled(
                    lambda sm=sym_mode: collect_three_point_sym_groebner(
                        curve, base_reps, target, order_name=sm, timeout_s=det_timeout_s
                    ),
                    profile,
                )
                if s_stats["timed_out"]:
                    raise RuntimeError(f"unexpected sym timeout at p={curve.p}, m={m}, {sym_mode}")
                if s_res != oracle:
                    raise ValueError(f"sym {sym_mode} variety mismatch at p={curve.p}, m={m}")
                s_row = dict(
                    suite="groebner_sym_vs_unsym",
                    representation="sym_S4",
                    p=curve.p,
                    order=fix["order"],
                    base_size=m,
                    monomial_order=sym_mode,
                    sym_poly_terms=s_stats["sym_poly_terms"],
                    sym_poly_degree=s_stats["sym_poly_degree"],
                    fb_poly_degree=s_stats["fb_poly_degree"],
                    timed_out=s_stats["timed_out"],
                    solving_degree=s_stats["solving_degree"],
                    s_polynomials=s_stats["s_polynomials"],
                    discarded_pairs=s_stats["discarded_pairs"],
                    basis_size=s_stats["basis_size"],
                    peak_terms=s_stats["peak_terms"],
                    sym_zeros=s_stats["sym_zeros"],
                    diagonal_evals=s_stats["diagonal_evals"],
                    diagonal_hits=s_stats["diagonal_hits"],
                    decompositions=len(s_res),
                )
                if profile:
                    s_row.update(
                        elapsed_ns=s_ns,
                        gb_elapsed_ns=s_stats["elapsed_ns"],
                        fglm_elapsed_ns=s_stats.get("fglm_elapsed_ns", 0),
                        peak_traced_bytes=s_mem,
                        python=platform.python_version(),
                    )
                yield s_row


def _verify_sym_field_eq_variety(
    p: int, a: int, b: int, tx: int, s4_sym: dict, lex_basis: list
) -> tuple[int, int]:
    """Verify lex variety evaluates s4_sym to 0 and its split cubics match rational distinct S4 triples."""
    sols = solve_lex_variety(lex_basis, p, 3)
    split_triples: set[tuple[int, int, int]] = set()
    for sol in sols:
        if poly_eval(s4_sym, sol, p) != 0:
            raise ValueError(f"sym field-equation solution {sol} does not satisfy S4_sym == 0")
        roots = cubic_roots_fp(sol[0], sol[1], sol[2], p)
        if len(roots) == 3:
            split_triples.add(tuple(sorted(roots)))

    expected_split = {
        tuple(sorted((x1, x2, x3)))
        for x1, x2, x3 in itertools.combinations(range(p), 3)
        if s4(p, a, b, x1, x2, x3, tx) == 0
    }
    if split_triples != expected_split:
        raise ValueError(f"split cubic mismatch at p={p}: got {len(split_triples)}, expected {len(expected_split)}")
    return len(sols), len(split_triples)


def run_field_equation_benchmarks(config: dict, profile: bool):
    """Benchmark <S4_sym, e_i^p - e_i> over F_5 and F_7 with variety verification."""
    det_timeout_s = max(10.0, config["timeout_s"])
    for fix in config["field_equation_fixtures"]:
        p, a, b, tx = fix["p"], fix["a"], fix["b"], fix["target_x"]
        s4_sym = s4_sym_target_poly(p, a, b, tx)
        feqs = [field_equation_poly(i, p, 3) for i in range(3)]
        for mode in ("grevlex_fglm", "lex"):
            gb_order = "grevlex" if mode == "grevlex_fglm" else "lex"
            def _run():
                gb = groebner_basis([s4_sym] + feqs, gb_order, p, timeout_s=det_timeout_s)
                if gb.timed_out:
                    raise RuntimeError(f"unexpected sym field-eq timeout at p={p}, {mode}")
                lex_b = fglm_grevlex_to_lex(gb.basis, p, 3) if mode == "grevlex_fglm" else gb.basis
                total_sols, split_cnt = _verify_sym_field_eq_variety(p, a, b, tx, s4_sym, lex_b)
                return gb, total_sols, split_cnt

            (gb, total_sols, split_cnt), ns, mem = _profiled(_run, profile)
            row = dict(
                suite="sym_field_equations",
                representation="sym_S4",
                p=p,
                a=a,
                b=b,
                target_x=tx,
                monomial_order=mode,
                field_equations="e_i^p - e_i",
                timed_out=gb.timed_out,
                solving_degree=gb.solving_degree,
                s_polynomials=gb.s_polynomials,
                discarded_pairs=gb.discarded_pairs,
                basis_size=gb.basis_size,
                peak_terms=gb.peak_terms,
                sym_zeros=total_sols,
                split_rational_triples=split_cnt,
            )
            if profile:
                row.update(elapsed_ns=ns, peak_traced_bytes=mem, python=platform.python_version())
            yield row


def run_timeout_probes(config: dict):
    """Run direct-lex m=6, grevlex m=11, and field-equation p=11 timeout probes under --profile."""
    budget = config["timeout_s"]
    for fix in config["timeout_probe_fixtures"]:
        suite = fix["suite"]
        if suite in ("sym_direct_lex_timeout", "sym_grevlex_timeout"):
            curve = Curve(fix["p"], fix["a"], fix["b"])
            data = verified_curve_data(curve, fix["order"], tuple(fix["generator"]))
            base_xs = sorted(data.reps)[: fix["base_size"]]
            base_reps = {x: data.reps[x] for x in base_xs}
            target = tuple(fix["target"])
            (_, stats), ns, mem = _profiled(
                lambda: collect_three_point_sym_groebner(
                    curve, base_reps, target, order_name=fix["mode"], timeout_s=budget
                ),
                True,
            )
            yield dict(
                suite="sym_timeout_probe",
                probe_kind=suite,
                representation="sym_S4",
                p=curve.p,
                order=fix["order"],
                base_size=fix["base_size"],
                timeout_budget_s=budget,
                **stats,
                profile_elapsed_ns=ns,
                peak_traced_bytes=mem,
                python=platform.python_version(),
            )
        else:
            p, a, b, tx = fix["p"], fix["a"], fix["b"], fix["target_x"]
            s4_sym = s4_sym_target_poly(p, a, b, tx)
            feqs = [field_equation_poly(i, p, 3) for i in range(3)]
            for order_name in ("grevlex", "lex"):
                gb, ns, mem = _profiled(
                    lambda on=order_name: groebner_basis([s4_sym] + feqs, on, p, timeout_s=budget),
                    True,
                )
                yield dict(
                    suite="sym_timeout_probe",
                    probe_kind=suite,
                    representation="sym_S4",
                    p=p,
                    a=a,
                    b=b,
                    target_x=tx,
                    monomial_order=order_name,
                    field_equations="e_i^p - e_i",
                    timeout_budget_s=budget,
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
    parser.add_argument("--config", type=Path, default=Path("configs/symmetrized-groebner.json"))
    parser.add_argument("--profile", action="store_true")
    args = parser.parse_args()

    config = json.loads(args.config.read_text())
    for row in run_compression_audit(config):
        print(json.dumps(row))
    for row in run_sym_vs_unsym_benchmarks(config, args.profile):
        print(json.dumps(row))
    for row in run_field_equation_benchmarks(config, args.profile):
        print(json.dumps(row))
    if args.profile:
        for row in run_timeout_probes(config):
            print(json.dumps(row))


if __name__ == "__main__":
    main()
