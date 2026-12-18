import itertools
import json
import unittest
from collections import Counter
from pathlib import Path

from benchmarks.factor_base_census import census, verified_targets
from src.curve.tiny import Curve


FIXTURES = json.loads((Path(__file__).resolve().parents[1] / "configs/factor-bases.json").read_text())


class TestFactorBaseCensus(unittest.TestCase):
    def test_every_target_against_naive_ordered_signed_pairs(self):
        for fixture in FIXTURES:
            curve = Curve(fixture["p"], fixture["a"], fixture["b"])
            points = curve.affine_points()
            rows = list(census(fixture))
            self.assertEqual(len(rows), 2**(len(points) // 2) - 1)
            for record in rows:
                size = len(record["base"])
                with self.subTest(p=curve.p, base=record["base"]):
                    signed = [point for point in points if point[0] in record["base"]]
                    counts = Counter(curve.add(a, b) for a, b in itertools.product(signed, repeat=2))
                    actual = {tuple(row["target"]): row["signed_ordered_count"]
                              for row in record["targets"]}
                    self.assertEqual(actual, {point: counts[point] for point in points})
                    self.assertEqual(record["direct"]["additions"] + record["direct"]["doublings"],
                                     size**2)
                    polynomial = record["polynomial"]
                    self.assertEqual(polynomial["lift_secants"] + polynomial["lift_tangents"],
                                     size**2)
                    self.assertEqual(polynomial["s3_evaluations"],
                                     len(points) // 2 * size * (size + 1) // 2)
                    for row in record["targets"]:
                        coefficients = list(map(tuple, row["coefficient_rows"]))
                        self.assertEqual(len(coefficients), len(set(coefficients)))

    def test_size_one_doubling_keeps_coefficient_sign(self):
        record = next(census(FIXTURES[1]))
        base_x, = record["base"]
        nonempty = [row for row in record["targets"] if row["coefficient_rows"]]
        self.assertEqual(sorted(row["coefficient_rows"][0] for row in nonempty),
                         [[(base_x, -2)], [(base_x, 2)]])
        self.assertTrue(all(row["signed_ordered_count"] == 1 for row in nonempty))

    def test_reject_invalid_fixture(self):
        curve = Curve(17, 2, 2)
        for order, generator in [(18, (5, 1)), (17, (5, 1)), (19, (5, 2))]:
            with self.subTest(order=order, generator=generator), self.assertRaises(ValueError):
                verified_targets(curve, order, generator)
