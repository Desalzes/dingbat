import itertools
import unittest

from benchmarks.s3_census import census
from src.algebra.semaev import s3
from src.curve.tiny import Curve
from src.relations.oracle import relation_triples


def line_triples(curve):
    """Intersect every nonvertical rational line with the cubic, via multiplicities."""
    p = curve.p
    triples = set()
    for m, c in itertools.product(range(p), repeat=2):
        # Coefficients of x³ + ax + b - (mx+c)², highest degree first.
        poly = [1, -m*m, curve.a - 2*m*c, curve.b - c*c]
        roots = []
        for x in range(p):
            while len(poly) > 1:
                quotient = [poly[0]]
                for coeff in poly[1:-1]:
                    quotient.append((coeff + quotient[-1] * x) % p)
                if (poly[-1] + x * quotient[-1]) % p:
                    break
                roots.append(x)
                poly = quotient
        if len(roots) == 3:
            triples.update(itertools.permutations(roots))
    return triples


class TestSummation(unittest.TestCase):
    def test_domain(self):
        for args in [(3, 1, 1), (25, 1, 1), (5, 0, 0)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                Curve(*args)

    def test_group_law(self):
        e = Curve(17, 2, 2)
        g = (5, 1)
        self.assertEqual(e.add(g, g), (6, 3))
        self.assertEqual(e.add(g, (6, 3)), (10, 6))
        self.assertEqual(e.add(g, (5, 16)), None)
        orbit = {None}
        point = g
        while point not in orbit:
            orbit.add(point)
            point = e.add(point, g)
        self.assertIsNone(point)
        self.assertEqual(orbit, {None, *e.affine_points()})
        self.assertEqual(len(orbit), 19)

    def test_twist_only_prime_order_example(self):
        e = Curve(17, 2, 2)
        triple = (1, 2, 4)
        self.assertEqual(s3(e.p, e.a, e.b, *triple), 0)
        squares = {y*y % e.p for y in range(e.p)}
        self.assertTrue(all(e.rhs(x) not in squares for x in triple))
        d, twist = e.twist()
        self.assertIn(tuple(d*x % e.p for x in triple), line_triples(twist))

    def test_torsion_and_tangents(self):
        e = Curve(7, -1, 0)
        result = census(e, 8)
        self.assertEqual(result["both"], 6)
        self.assertIsNone(e.add((0, 0), (0, 0)))
        self.assertIn((0, 1, 6), line_triples(e))
        self.assertNotIn((0, 0, 0), line_triples(e))
        self.assertIn((0, 0, 0), line_triples(Curve(5, 0, 1)))

    def test_all_models_over_five_and_seven(self):
        for p in (5, 7):
            for a, b in itertools.product(range(p), repeat=2):
                if (4*a**3 + 27*b*b) % p == 0:
                    continue
                with self.subTest(p=p, a=a, b=b):
                    e = Curve(p, a, b)
                    points = e.affine_points()
                    self.assertEqual(relation_triples(e, points), line_triples(e))
                    census(e, 1 + len(points))

    def test_fixture_order_guard(self):
        with self.assertRaisesRegex(ValueError, "order mismatch"):
            census(Curve(17, 2, 2), 18)
