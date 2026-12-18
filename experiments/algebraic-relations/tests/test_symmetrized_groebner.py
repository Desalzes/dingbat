import itertools
import json
import unittest
from pathlib import Path

from src.algebra.semaev import s4
from src.curve.tiny import Curve
from src.relations.four_point import (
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
    sym_factor_base_polys,
    symmetrize_poly_3vars,
)


CONFIG = json.loads((Path(__file__).resolve().parents[1] / "configs/symmetrized-groebner.json").read_text())


class TestSymmetrizedGroebner(unittest.TestCase):
    def test_symmetrize_s4_polynomial_identity_and_guards(self):
        with self.assertRaises(ValueError):
            symmetrize_poly_3vars({(1, 0, 0): 1}, 17)

        for fix in CONFIG["paired_fixtures"]:
            p, a, b, tx = fix["p"], fix["a"], fix["b"], fix["target"][0]
            unsym = s4_target_poly(p, a, b, tx)
            sym = s4_sym_target_poly(p, a, b, tx)
            self.assertEqual(max(sum(e) for e in unsym), 12)
            self.assertEqual(max(sum(e) for e in sym), 4)
            self.assertLessEqual(len(sym), 35)

            for x0, x1, x2 in itertools.product(range(min(5, p)), repeat=3):
                e1 = (x0 + x1 + x2) % p
                e2 = (x0 * x1 + x1 * x2 + x2 * x0) % p
                e3 = (x0 * x1 * x2) % p
                self.assertEqual(poly_eval(sym, (e1, e2, e3), p), s4(p, a, b, x0, x1, x2, tx))

    def test_sym_factor_base_polys_exactness_and_guards(self):
        with self.assertRaises(ValueError):
            sym_factor_base_polys([1, 2], 17)
        with self.assertRaises(ValueError):
            sym_factor_base_polys([1, 2, 1], 17)

        p = 17
        roots = [2, 5, 9, 12]
        fb_sym = sym_factor_base_polys(roots, p)
        self.assertEqual(max(sum(e) for g in fb_sym for e in g), len(roots) - 2)

        distinct_e = {
            ((a + b + c) % p, (a * b + b * c + c * a) % p, (a * b * c) % p)
            for a, b, c in itertools.combinations(roots, 3)
        }
        gb = groebner_basis(fb_sym, "lex", p, timeout_s=5.0)
        self.assertFalse(gb.timed_out)
        self.assertEqual(set(solve_lex_variety(gb.basis, p, 3)), distinct_e)

    def test_fglm_matches_direct_lex_buchberger_and_guards(self):
        # Empty ideal (<1>) and non-zero-dimensional ideal guards.
        self.assertEqual(fglm_grevlex_to_lex([{(0, 0, 0): 1}], 17, 3), [{(0, 0, 0): 1}])
        with self.assertRaises(ValueError):
            fglm_grevlex_to_lex([{(1, 0, 0): 1}], 17, 3)

        for fix in CONFIG["paired_fixtures"][:2]:
            curve = Curve(fix["p"], fix["a"], fix["b"])
            data = verified_curve_data(curve, fix["order"], tuple(fix["generator"]))
            xs = sorted(data.reps)
            s4_sym = s4_sym_target_poly(curve.p, curve.a, curve.b, fix["target"][0])
            for m in (3, 4, 5):
                fb_sym = sym_factor_base_polys(xs[:m], curve.p)
                gb_grev = groebner_basis([s4_sym] + fb_sym, "grevlex", curve.p, timeout_s=5.0)
                gb_lex = groebner_basis([s4_sym] + fb_sym, "lex", curve.p, timeout_s=5.0)
                self.assertFalse(gb_grev.timed_out)
                self.assertFalse(gb_lex.timed_out)
                self.assertEqual(fglm_grevlex_to_lex(gb_grev.basis, curve.p, 3), gb_lex.basis)

    def test_collect_three_point_sym_groebner_matches_oracle(self):
        for fix in CONFIG["paired_fixtures"][:2]:
            curve = Curve(fix["p"], fix["a"], fix["b"])
            data = verified_curve_data(curve, fix["order"], tuple(fix["generator"]))
            target = tuple(fix["target"])
            xs = sorted(data.reps)
            for m in (3, 4, 5, 6):
                base_reps = {x: data.reps[x] for x in xs[:m]}
                oracle = three_point_oracle_decompositions(curve, base_reps, target)
                res, stats = collect_three_point_sym_groebner(
                    curve, base_reps, target, order_name="grevlex_fglm", timeout_s=5.0
                )
                self.assertFalse(stats["timed_out"])
                self.assertEqual(res, oracle)

        # Verify timeout guard for direct lex on m=6 with tiny budget.
        fix0 = CONFIG["paired_fixtures"][0]
        curve0 = Curve(fix0["p"], fix0["a"], fix0["b"])
        data0 = verified_curve_data(curve0, fix0["order"], tuple(fix0["generator"]))
        base6 = {x: data0.reps[x] for x in sorted(data0.reps)[:6]}
        res_to, stats_to = collect_three_point_sym_groebner(
            curve0, base6, tuple(fix0["target"]), order_name="lex", timeout_s=0.001
        )
        self.assertIsNone(res_to)
        self.assertTrue(stats_to["timed_out"])

    def test_sym_field_equations_split_roots_match_s4_oracle(self):
        for fix in CONFIG["field_equation_fixtures"]:
            p, a, b, tx = fix["p"], fix["a"], fix["b"], fix["target_x"]
            s4_sym = s4_sym_target_poly(p, a, b, tx)
            feqs = [field_equation_poly(i, p, 3) for i in range(3)]
            gb = groebner_basis([s4_sym] + feqs, "grevlex", p, timeout_s=5.0)
            self.assertFalse(gb.timed_out)
            lex_basis = fglm_grevlex_to_lex(gb.basis, p, 3)
            sols = solve_lex_variety(lex_basis, p, 3)
            split_triples = {
                tuple(sorted(roots))
                for e1, e2, e3 in sols
                for roots in [cubic_roots_fp(e1, e2, e3, p)]
                if len(roots) == 3
            }
            expected = {
                tuple(sorted((x1, x2, x3)))
                for x1, x2, x3 in itertools.combinations(range(p), 3)
                if s4(p, a, b, x1, x2, x3, tx) == 0
            }
            self.assertEqual(split_triples, expected)
