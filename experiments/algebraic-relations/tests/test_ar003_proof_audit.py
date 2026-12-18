import unittest

from benchmarks.ar003_proof_audit import audit_curve, audit_primes, psi3
from src.algebra.semaev import s3
from src.curve.tiny import Curve


class TestAR003ProofAudit(unittest.TestCase):
    def test_all_curves_over_five_seven_and_eleven(self):
        summary = audit_primes((5, 7, 11))
        self.assertEqual([row["curves"] for row in summary], [20, 42, 110])
        self.assertEqual(summary[0]["two_torsion_counts"], {1: 8, 2: 10, 4: 2})
        self.assertEqual(summary[1]["two_torsion_counts"], {1: 16, 2: 21, 4: 5})
        self.assertEqual(summary[2]["two_torsion_counts"], {1: 40, 2: 55, 4: 15})

    def test_s3_diagonal_equals_minus_psi3(self):
        for p in (5, 7, 11, 13):
            for a in range(p):
                for b in range(p):
                    if (4 * a**3 + 27 * b**2) % p == 0:
                        continue
                    curve = Curve(p, a, b)
                    for x in range(p):
                        self.assertEqual(s3(p, a, b, x, x, x), (-psi3(curve, x)) % p)

    def test_two_torsion_target_can_lift_only_on_twist(self):
        # On y^2 = x^3 - x over F_7 (n = 8, t = 4), x3 = 0 has y3 = 0.
        # Verify some S3(x1, x2, 0) = 0 triples lift only on the twist,
        # demonstrating why y != 0 is necessary in docs/math/rational-triples.md.
        curve = Curve(7, -1, 0)
        row = audit_curve(curve)
        self.assertEqual(row["t"], 4)
        self.assertEqual(row["h"], 6)
        self.assertEqual(row["both"], 6)
        d, twist = curve.twist()
        curve_xs = {x for x, _ in curve.affine_points()}
        twist_only_two_torsion_target = False
        for x1 in range(7):
            for x2 in range(7):
                if s3(7, -1, 0, x1, x2, 0) == 0 and (x1 not in curve_xs or x2 not in curve_xs):
                    self.assertIn((d * x1 % 7, (twist.rhs(d * x1 % 7))), {(pt[0], twist.rhs(pt[0])) for pt in twist.affine_points()})
                    twist_only_two_torsion_target = True
        self.assertTrue(twist_only_two_torsion_target)
