import json
import unittest
from pathlib import Path

from benchmarks.mov_positive_control import control_record
from src.curve.ops import OpCounters
from src.curve.tiny import Curve
from src.curves.cm_supersingular import Fp2, distortion_map, is_prime, supersingular_curve
from src.solvers.field_index_calculus import solve_field_dlp
from src.solvers.modular_rank import scalar_mul
from src.solvers.mov import check_mov_applicable, mov_solve, reduced_tate_pairing


CONFIG = json.loads((Path(__file__).resolve().parents[1] / "configs/mov-positive-control.json").read_text())


class TestFp2(unittest.TestCase):
    def test_fp2_arithmetic(self):
        p = 1163
        a = Fp2(p, -1, 3, 5)
        b = Fp2(p, -1, 7, 2)
        one = Fp2(p, -1, 1, 0)
        zero = Fp2(p, -1, 0, 0)
        self.assertEqual(a + b, Fp2(p, -1, 10, 7))
        self.assertEqual(a - b, Fp2(p, -1, (-4) % p, 3))
        self.assertEqual(-a, Fp2(p, -1, (-3) % p, (-5) % p))
        # (3 + 5i)(7 + 2i) = 21 - 10 + (6 + 35)i = 11 + 41 i over d = -1
        self.assertEqual(a * b, Fp2(p, -1, 11, 41))
        self.assertEqual(a * a.inv(), one)
        self.assertEqual(a.conj(), Fp2(p, -1, 3, (-5) % p))
        self.assertEqual(a.norm(), (3 * 3 + 5 * 5) % p)
        self.assertEqual(a ** 0, one)
        self.assertEqual(a ** 1, a)
        self.assertEqual(a ** 5, a * a * a * a * a)
        self.assertEqual(a + zero, a)
        self.assertEqual(a * one, a)


class TestSupersingularCurves(unittest.TestCase):
    def test_supersingular_curve_order_and_generator(self):
        for p in (1163, 4547, 65651):
            curve, ell, gen, proof = supersingular_curve(p, seed=0)
            self.assertEqual(curve.a, 0)
            self.assertEqual(curve.b, 1)
            self.assertEqual(ell, (p + 1) // 12)
            self.assertTrue(is_prime(ell))
            self.assertEqual(proof["order"], p + 1)
            # generator is a nonidentity point of order ell on the curve
            self.assertIsNotNone(gen)
            self.assertEqual(curve.rhs(gen[0]), gen[1] ** 2 % p)
            self.assertIsNone(scalar_mul(curve, ell, gen))

    def test_config_fixtures_are_supersingular(self):
        for fix in CONFIG["fixtures"]:
            p = fix["p"]
            self.assertEqual(p % 12, 11)
            self.assertEqual(fix["order"], (p + 1) // 12)
            self.assertEqual((p + 1) % fix["order"], 0)
            self.assertTrue(is_prime(fix["order"]))
            curve = Curve(p, fix["a"], fix["b"])
            gen = tuple(fix["generator"])
            self.assertEqual(curve.rhs(gen[0]), gen[1] ** 2 % p)
            self.assertIsNotNone(scalar_mul(curve, 1, gen))
            self.assertIsNone(scalar_mul(curve, fix["order"], gen))


class TestMovPairing(unittest.TestCase):
    def test_pairing_primitive_and_bilinear(self):
        p, ell = 1163, 97
        curve, _, P, _ = supersingular_curve(p, seed=0)
        counts = OpCounters()
        psiP = distortion_map(p, P)
        g = reduced_tate_pairing(P, psiP, ell, -1, counts)
        one = Fp2(p, -1, 1, 0)
        # g is a primitive ell-th root of unity: g^ell = 1, g != 1, and g not in F_p (v != 0)
        self.assertEqual(g ** ell, one)
        self.assertNotEqual(g, one)
        self.assertNotEqual(g.v, 0)
        # bilinearity in the first argument: e(kP, psi(P)) = e(P, psi(P))^k
        for k in (2, 3, 5, 7, ell - 1):
            kP = scalar_mul(curve, k, P)
            c2 = OpCounters()
            e_k = reduced_tate_pairing(kP, psiP, ell, -1, c2)
            self.assertEqual(e_k, g ** k)


class TestMovSolver(unittest.TestCase):
    def test_mov_solve_recovers_log_on_2_16_fixture(self):
        fix = CONFIG["fixtures"][3]  # p = 65651, ell = 5471
        curve = Curve(fix["p"], fix["a"], fix["b"])
        ell = fix["order"]
        P = tuple(fix["generator"])
        for k in (2, ell - 1):
            Q = scalar_mul(curve, k, P)
            res = mov_solve(curve, ell, P, Q, seed=0)
            self.assertEqual(res["recovered_scalar"], k)
            self.assertTrue(res["verified"])
            self.assertTrue(res["pairing_primitive"])
            self.assertEqual(scalar_mul(curve, res["recovered_scalar"], P), Q)

    def test_field_dlp_vs_brute_force(self):
        p, ell = 1163, 97
        curve, _, P, _ = supersingular_curve(p, seed=0)
        counts = OpCounters()
        psiP = distortion_map(p, P)
        g = reduced_tate_pairing(P, psiP, ell, -1, counts)
        h = g ** 13
        k, stats = solve_field_dlp(p, ell, g, h, seed=0)
        self.assertEqual(k, 13)
        self.assertEqual(g ** k, h)
        # independent brute force over the whole order-ell subgroup
        acc = Fp2(p, -1, 1, 0)
        found = None
        for i in range(ell):
            if acc == h:
                found = i
                break
            acc = acc * g
        self.assertEqual(found, 13)


class TestControlRefusal(unittest.TestCase):
    def test_control_curves_refused(self):
        for ctl in CONFIG["controls"]:
            curve = Curve(ctl["p"], ctl["a"], ctl["b"])
            gen = tuple(ctl["generator"])
            with self.assertRaises(ValueError):
                check_mov_applicable(curve, ctl["order"], gen, gen)
            rec = control_record(ctl)
            self.assertFalse(rec["applicable"])
            self.assertEqual(rec["error"], "ValueError")


if __name__ == "__main__":
    unittest.main()
