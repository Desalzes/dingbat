import itertools
import json
import unittest
from pathlib import Path

from src.algebra.semaev import s4
from src.curve.ops import OpCounters
from src.curve.tiny import Curve
from src.relations.four_point import (
    collect_three_point_mitm_s3,
    collect_three_point_sym_macaulay,
    three_point_oracle_decompositions,
)
from src.relations.rank_validation import select_bases, verified_curve_data
from src.solvers.groebner import (
    cubic_roots_fp,
    fglm_grevlex_to_lex,
    field_equation_poly,
    groebner_basis,
    poly_eval,
    s4_sym_target_poly,
    solve_lex_variety,
    sym_factor_base_polys,
)
from src.solvers.macaulay import (
    SymMacaulay3PtSolver,
    f4_grevlex_basis,
    macaulay_xl_grevlex_basis,
)
from src.solvers.modular_rank import scalar_mul


CONFIG = json.loads((Path(__file__).resolve().parents[1] / "configs/macaulay-sym.json").read_text())


class TestMacaulaySymS4(unittest.TestCase):
    def test_f4_and_macaulay_xl_match_buchberger_grevlex_basis(self):
        for fix in CONFIG["collector_fixtures"][:2]:
            curve = Curve(fix["p"], fix["a"], fix["b"])
            data = verified_curve_data(curve, fix["order"], tuple(fix["generator"]))
            xs = sorted(data.reps)
            s4_sym = s4_sym_target_poly(curve.p, curve.a, curve.b, fix["target"][0])
            for m in (3, 4, 5, 6, 7):
                fb_sym = sym_factor_base_polys(xs[:m], curve.p)
                gens = [s4_sym] + fb_sym
                gb = groebner_basis(gens, "grevlex", curve.p, timeout_s=5.0)
                xl = macaulay_xl_grevlex_basis(gens, curve.p, 3, timeout_s=5.0)
                f4 = f4_grevlex_basis(gens, curve.p, 3, timeout_s=5.0)
                self.assertFalse(gb.timed_out)
                self.assertFalse(xl.timed_out)
                self.assertFalse(f4.timed_out)
                self.assertEqual(xl.basis, gb.basis)
                self.assertEqual(f4.basis, gb.basis)
                self.assertGreater(xl.op_counts.total_field_ops, 0)
                self.assertGreater(f4.op_counts.total_field_ops, 0)

    def test_collect_three_point_sym_macaulay_matches_oracle_past_buchberger_cliff(self):
        fix = CONFIG["collector_fixtures"][1]  # p = 107, n = 103
        curve = Curve(fix["p"], fix["a"], fix["b"])
        data = verified_curve_data(curve, fix["order"], tuple(fix["generator"]))
        target = tuple(fix["target"])
        xs = sorted(data.reps)

        for m in (3, 5, 8):
            base_reps = {x: data.reps[x] for x in xs[:m]}
            oracle = three_point_oracle_decompositions(curve, base_reps, target)
            for mode in ("macaulay_xl", "f4_grevlex"):
                res, stats = collect_three_point_sym_macaulay(
                    curve, base_reps, target, solver_mode=mode, timeout_s=5.0
                )
                self.assertFalse(stats["timed_out"])
                self.assertEqual(res, oracle)
                self.assertGreater(stats["total_field_ops"], 0)

        # Verify f4_grevlex matches s3_mitm cleanly past Buchberger's m=11 timeout cliff.
        for m in (11, 12):
            base_reps = {x: data.reps[x] for x in xs[:m]}
            res_f4, stats_f4 = collect_three_point_sym_macaulay(
                curve, base_reps, target, solver_mode="f4_grevlex", timeout_s=5.0
            )
            res_mitm, _ = collect_three_point_mitm_s3(curve, base_reps, target)
            self.assertFalse(stats_f4["timed_out"])
            self.assertEqual(res_f4, res_mitm)

    def test_f4_field_equations_and_counted_fglm(self):
        for fix in CONFIG["field_equation_fixtures"]:
            p, a, b, tx = fix["p"], fix["a"], fix["b"], fix["target_x"]
            s4_sym = s4_sym_target_poly(p, a, b, tx)
            feqs = [field_equation_poly(i, p, 3) for i in range(3)]
            f4 = f4_grevlex_basis([s4_sym] + feqs, p, 3, timeout_s=5.0)
            self.assertFalse(f4.timed_out)
            fglm_counts = OpCounters()
            lex_basis = fglm_grevlex_to_lex(f4.basis, p, 3, counts=fglm_counts)
            self.assertGreater(fglm_counts.total_field_ops, 0)
            sols = solve_lex_variety(lex_basis, p, 3)
            split_triples = set()
            for sol in sols:
                self.assertEqual(poly_eval(s4_sym, sol, p), 0)
                roots = cubic_roots_fp(sol[0], sol[1], sol[2], p)
                if len(roots) == 3:
                    split_triples.add(tuple(sorted(roots)))
            expected = {
                tuple(sorted((x1, x2, x3)))
                for x1, x2, x3 in itertools.combinations(range(p), 3)
                if s4(p, a, b, x1, x2, x3, tx) == 0
            }
            self.assertEqual(split_triples, expected)

    def test_guards_and_timeouts(self):
        curve = Curve(107, 5, 2)
        data = verified_curve_data(curve, 103, (32, 9))
        xs = sorted(data.reps)
        base_reps = {x: data.reps[x] for x in xs[:4]}
        with self.assertRaises(ValueError):
            SymMacaulay3PtSolver(curve, 15, (32, 9), base_reps)
        with self.assertRaises(ValueError):
            SymMacaulay3PtSolver(curve, 103, (32, 9), {x: data.reps[x] for x in xs[:2]})
        with self.assertRaises(ValueError):
            SymMacaulay3PtSolver(curve, 103, (32, 9), base_reps, method="unknown")
        with self.assertRaises(ValueError):
            collect_three_point_sym_macaulay(curve, base_reps, (32, 9), solver_mode="bad")

        sol = SymMacaulay3PtSolver(curve, 103, (32, 9), base_reps)
        with self.assertRaises(RuntimeError):
            sol.solve_target((32, 9), seed=1)

        s4_sym = s4_sym_target_poly(107, 5, 2, 32)
        fb_sym = sym_factor_base_polys(xs[:12], 107)
        to_f4 = f4_grevlex_basis([s4_sym] + fb_sym, 107, 3, timeout_s=1e-6)
        self.assertTrue(to_f4.timed_out)
        to_xl = macaulay_xl_grevlex_basis([s4_sym] + fb_sym, 107, 3, timeout_s=1e-6)
        self.assertTrue(to_xl.timed_out)

    def test_sym_macaulay_3pt_solver_recovers_verified_edge_scalars(self):
        for fix in CONFIG["ecdlp_fixtures"][:2]:
            curve = Curve(fix["p"], fix["a"], fix["b"])
            order = fix["order"]
            gen = tuple(fix["generator"])
            m = fix["base_size"]
            data = verified_curve_data(curve, order, gen)
            base_xs = select_bases(data, m, CONFIG["seed"] + order + m)["random_no_g"]
            base_reps = {x: data.reps[x] for x in base_xs}

            solver = SymMacaulay3PtSolver(curve, order, gen, base_reps, method="f4_grevlex")
            pre = solver.precompute(seed=CONFIG["seed"] + order)
            self.assertTrue(pre["verified_base_logs"])
            self.assertGreater(pre["total_counts"]["total_field_ops"], 0)

            for k in (1, order - 1, 17 % order):
                target = scalar_mul(curve, k, gen)
                res = solver.solve_target(target, seed=CONFIG["seed"] + order * 100 + k)
                self.assertEqual(res["recovered_scalar"], k)
                self.assertTrue(res["verified"])
                self.assertGreater(res["counts"]["total_field_ops"], 0)
