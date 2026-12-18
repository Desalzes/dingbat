import itertools
import json
import unittest
from pathlib import Path

from src.algebra.semaev import s4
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
    groebner_basis,
    leading_term,
    make_monic,
    order_key_fn,
    poly_eval,
    poly_mul_term,
    poly_reduce,
    poly_sub,
    s4_target_poly,
    solve_lex_variety,
    univariate_vanishing_poly,
)


CONFIG = json.loads((Path(__file__).resolve().parents[1] / "configs/s4-groebner.json").read_text())


def _naive_buchberger(generators, order_name, mod):
    """Reference Buchberger without Gebauer-Möller criteria for differential testing."""
    key_fn = order_key_fn(order_name)
    basis = [make_monic(g, key_fn, mod) for g in generators if g]
    pairs = [(i, j) for i in range(len(basis)) for j in range(i + 1, len(basis))]
    while pairs:
        i, j = pairs.pop(0)
        lt_i = leading_term(basis[i], key_fn)
        lt_j = leading_term(basis[j], key_fn)
        lcm_e = tuple(max(a, b) for a, b in zip(lt_i, lt_j))
        d1 = tuple(a - b for a, b in zip(lcm_e, lt_i))
        d2 = tuple(a - b for a, b in zip(lcm_e, lt_j))
        sp = poly_sub(poly_mul_term(basis[i], d1, 1, mod), poly_mul_term(basis[j], d2, 1, mod), mod)
        basis_lts = [(leading_term(g, key_fn), g) for g in basis]
        rem, _, _ = poly_reduce(sp, basis_lts, key_fn, mod)
        if rem:
            k = len(basis)
            basis.append(make_monic(rem, key_fn, mod))
            pairs.extend((idx, k) for idx in range(k))
    from src.solvers.groebner import _interreduce
    return _interreduce(basis, key_fn, mod)


class TestS4Summation(unittest.TestCase):
    def test_s4_symmetry_and_fp2_oracle_match(self):
        for fix in CONFIG["s4_oracle_fixtures"][:3]:
            curve = Curve(fix["p"], fix["a"], fix["b"])
            audit = s4_fp2_audit(curve)
            self.assertGreater(audit["s4_zeros"], 0)
            for q in itertools.islice(itertools.product(range(curve.p), repeat=4), 200):
                val = s4(curve.p, curve.a, curve.b, *q)
                self.assertEqual(val, s4(curve.p, curve.a, curve.b, q[2], q[0], q[3], q[1]))

    def test_s4_rational_target_still_admits_mixed_twist_zeros(self):
        # Prime-order curve over F11 (t = 1): x_T = 2 has y != 0, x_tw = 0 is on twist.
        curve = Curve(11, 1, 6)
        self.assertEqual(s4(11, 1, 6, 2, 0, 0, 2), 0)
        squares = {y * y % 11 for y in range(11)}
        self.assertIn(curve.rhs(2), squares)
        self.assertNotIn(curve.rhs(0), squares)
        audit = s4_fp2_audit(curve)
        self.assertEqual(audit["target_y_nz_nonrational"], 90)

        # Full 2-torsion curve (t = 4) admits distinct-coordinate mixed-twist zeros with y_T != 0.
        audit_t4 = s4_fp2_audit(Curve(7, 6, 0))
        self.assertEqual(audit_t4["target_y_nz_nonrational"], 48)


class TestGroebnerAndThreePointCollectors(unittest.TestCase):
    def test_gm_buchberger_matches_naive_buchberger(self):
        p, a, b, tx = 17, 2, 2, 5
        s4_p = s4_target_poly(p, a, b, tx)
        for xs in ([0, 3], [0, 3, 5]):
            fb = [univariate_vanishing_poly(i, xs, p, 3) for i in range(3)]
            for order in ("grevlex", "lex"):
                gm = groebner_basis([s4_p] + fb, order, p, timeout_s=5.0)
                ref = _naive_buchberger([s4_p] + fb, order, p)
                self.assertFalse(gm.timed_out)
                self.assertEqual(gm.basis, ref)

    def test_s4_symbolic_matches_scalar_eval_and_lex_variety(self):
        p, a, b, tx = 17, 2, 2, 5
        s4_p = s4_target_poly(p, a, b, tx)
        for triple in [(0, 3, 5), (3, 6, 7), (5, 5, 5)]:
            self.assertEqual(poly_eval(s4_p, triple, p), s4(p, a, b, *triple, tx))

        xs = [0, 3, 5, 6]
        fb = [univariate_vanishing_poly(i, xs, p, 3) for i in range(3)]
        gb = groebner_basis([s4_p] + fb, "lex", p, timeout_s=5.0)
        self.assertFalse(gb.timed_out)
        sols = solve_lex_variety(gb.basis, p, 3)
        expected = sorted(t for t in itertools.product(xs, repeat=3) if s4(p, a, b, *t, tx) == 0)
        self.assertEqual(sols, expected)

    def test_three_point_collectors_agree_with_oracle_and_timeout_guard(self):
        fix = CONFIG["groebner_fixtures"][0]
        curve = Curve(fix["p"], fix["a"], fix["b"])
        data = verified_curve_data(curve, fix["order"], tuple(fix["generator"]))
        base_reps = {x: data.reps[x] for x in sorted(data.reps)[:4]}

        for tx in sorted(data.reps)[:3]:
            target = data.reps[tx]
            oracle = three_point_oracle_decompositions(curve, base_reps, target)
            s4_res, _ = collect_three_point_s4_enum(curve, base_reps, target)
            mitm_res, _ = collect_three_point_mitm_s3(curve, base_reps, target)
            gb_res, gb_stats = collect_three_point_groebner(curve, base_reps, target, "lex", 5.0)
            self.assertFalse(gb_stats["timed_out"])
            self.assertEqual(s4_res, oracle)
            self.assertEqual(mitm_res, oracle)
            self.assertEqual(gb_res, oracle)

        # Timeout guard on m=7 with tiny budget.
        big_reps = {x: data.reps[x] for x in sorted(data.reps)[:7]}
        res, stats = collect_three_point_groebner(curve, big_reps, tuple(fix["target"]), "grevlex", 0.001)
        self.assertIsNone(res)
        self.assertTrue(stats["timed_out"])
