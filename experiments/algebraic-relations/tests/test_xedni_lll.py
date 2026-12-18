from fractions import Fraction
import json
from pathlib import Path
import unittest

from benchmarks.xedni_comparison import run_paired_comparison, run_planted_control, run_sweep_fixture
from src.curve.tiny import Curve
from src.relations.rank_validation import verified_curve_data
from src.solvers.xedni_lll import (
    balanced_lift_point,
    exact_lll,
    find_small_q_dependence,
    hnf_nullspace,
    probe_xedni_ecdlp,
    verify_lll_reduced,
    weierstrass_add_fp,
    weierstrass_add_q,
    weierstrass_mul_q,
    xedni_weierstrass_lift,
)


CONFIG = json.loads((Path(__file__).resolve().parents[1] / "configs/xedni-lll.json").read_text())


class TestXedniLatticeAndGroupLaw(unittest.TestCase):
    def test_hnf_nullspace_and_exact_lll_invariants(self):
        mat = [
            [2, -4, 6, 8],
            [1, 3, -5, 7],
        ]
        ns = hnf_nullspace(mat)
        self.assertEqual(len(ns), 2)
        for v in ns:
            self.assertEqual([sum(a * b for a, b in zip(row, v)) for row in mat], [0, 0])

        basis = [
            [1, 0, 1009, 0],
            [0, 1, 0, 1009],
            [0, 0, 2029, 0],
            [0, 0, 0, 2029],
        ]
        red = exact_lll(basis)
        self.assertTrue(verify_lll_reduced(red))
        self.assertEqual(len(red), 4)
        self.assertLess(max(abs(x) for x in red[0]), 2029)

    def test_weierstrass_q_group_law_and_mod_p_homomorphism(self):
        coeffs = (1, -2, 3, 5, 7)  # y^2 + xy + 3y = x^3 - 2x^2 + 5x + 7
        # Pick small integral curve y^2 = x^3 + x + 6 for exact points
        coeffs2 = (0, 0, 0, 1, 6)
        p1 = (Fraction(-1), Fraction(2))
        p2 = (Fraction(3), Fraction(-6))
        p3 = (Fraction(2), Fraction(4))
        self.assertEqual(weierstrass_add_q(coeffs2, p1, p1), p2)
        self.assertEqual(weierstrass_add_q(coeffs2, p1, p2), p3)
        self.assertEqual(weierstrass_mul_q(coeffs2, 3, p1), p3)
        self.assertIsNone(weierstrass_add_q(coeffs2, p1, (Fraction(-1), Fraction(-2))))

        # Verify mod-p homomorphism on p=2011
        p = 2011
        cmod = tuple(c % p for c in coeffs2)
        self.assertEqual(
            weierstrass_add_fp(cmod, p, (-1 % p, 2), (3, -6 % p)),
            (2, 4),
        )
        # Verify general Weierstrass coefficients at a lifted curve match mod p
        curve = Curve(107, 5, 2)
        cd = verified_curve_data(curve, 103, (32, 9))
        sample_pts = [cd.reps[x] for x in sorted(cd.reps)[:4]]
        lifted = [balanced_lift_point(curve.p, pt) for pt in sample_pts]
        res = xedni_weierstrass_lift(curve, lifted, weighting="weierstrass_scaled")
        self.assertIsNotNone(res["selected"])
        sel = res["selected"]
        u0, _, _, u3, _, _, _ = sel["u_vec"]
        scale_c = (u0 * u3) % curve.p
        self.assertNotEqual(scale_c, 0)
        # Sum on E~(Q) reduced mod p must match scaled sum on E(F_p)
        q_sum = weierstrass_add_q(sel["coeffs"], sel["pts_q"][0], sel["pts_q"][1])
        self.assertIsNotNone(q_sum)
        fp_sum = curve.add(sample_pts[0], sample_pts[1])
        self.assertIsNotNone(fp_sum)
        u0_sq_u3 = (u0 * u0 * u3) % curve.p
        exp_x = (u0 * u3 * fp_sum[0]) % curve.p
        exp_y = (u0_sq_u3 * fp_sum[1]) % curve.p
        got_x = (q_sum[0].numerator * pow(q_sum[0].denominator, -1, curve.p)) % curve.p
        got_y = (q_sum[1].numerator * pow(q_sum[1].denominator, -1, curve.p)) % curve.p
        self.assertEqual((got_x, got_y), (exp_x, exp_y))


class TestXedniPlantedControlAndDeterminism(unittest.TestCase):
    def test_planted_control_recovers_all_targets_and_detects_exact_dependence(self):
        rows, sums = run_planted_control(CONFIG, profile=False)
        self.assertEqual(len(sums), len(CONFIG["weightings"]))
        for s in sums:
            self.assertEqual(s["verified_recoveries"], CONFIG["targets_per_curve"])
            self.assertEqual(s["nontrivial_dependences"], CONFIG["targets_per_curve"])
        self.assertTrue(all(r["verified"] for r in rows))

        # Direct unit check of find_small_q_dependence on planted points
        coeffs = (0, 0, 0, 1, 6)
        pts_q = [(Fraction(-1), Fraction(2)), (Fraction(2), Fraction(4)), (Fraction(95), Fraction(926))]
        dep = find_small_q_dependence(coeffs, pts_q, bound=3)
        self.assertEqual(dep, (1, -2, 1))

    def test_guards_and_determinism(self):
        fix = CONFIG["scaling_fixtures"][0]
        curve = Curve(fix["p"], fix["a"], fix["b"])
        with self.assertRaises(ValueError):
            probe_xedni_ecdlp(curve, fix["order"], tuple(fix["generator"]), None, r=4)
        with self.assertRaises(ValueError):
            xedni_weierstrass_lift(curve, [(0, 0)], weighting="invalid")

        rows1, sums1 = run_sweep_fixture(fix, "scaling", {**CONFIG, "trials_per_r": 3}, profile=False)
        rows2, sums2 = run_sweep_fixture(fix, "scaling", {**CONFIG, "trials_per_r": 3}, profile=False)
        self.assertEqual(rows1, rows2)
        self.assertEqual(sums1, sums2)

        p_rows1, p_sums1 = run_paired_comparison(fix, CONFIG, profile=False)
        p_rows2, p_sums2 = run_paired_comparison(fix, CONFIG, profile=False)
        self.assertEqual(p_rows1, p_rows2)
        self.assertEqual(p_sums1, p_sums2)
