import json
import unittest
from pathlib import Path

from benchmarks.relation_rank_census import census, verify_base_logs
from src.curve.tiny import Curve
from src.solvers.modular_rank import (
    nullspace_basis_mod,
    recover_relative_logs,
    rref_mod,
    scalar_mul,
)

FIXTURES = json.loads((Path(__file__).resolve().parents[1] / "configs/factor-bases.json").read_text())


class TestModularRank(unittest.TestCase):
    def test_rref_and_nullspace_mod_prime(self):
        rows = [
            [1, 2, -1],
            [2, 4, -2],
            [0, 1, 3],
            [0, 0, 0],
        ]
        rref, pivots = rref_mod(rows, 19, 3)
        self.assertEqual(pivots, [0, 1])
        self.assertEqual(len(rref), 2)
        basis = nullspace_basis_mod(rows, 19, 3)
        self.assertEqual(len(basis), 1)
        logs = recover_relative_logs(rows, 19, 3)
        self.assertIsNotNone(logs)
        self.assertEqual(logs[0], 1)
        for row in rows:
            self.assertEqual(sum(c * d for c, d in zip(row, logs)) % 19, 0)

    def test_underdetermined_and_inconsistent_systems(self):
        self.assertIsNone(recover_relative_logs([[1, 1, 1]], 13, 3))
        self.assertIsNone(recover_relative_logs([[1, 0], [0, 1]], 13, 2))
        self.assertEqual(recover_relative_logs([], 13, 1), [1])

    def test_scalar_mul_matches_full_orbits(self):
        for fixture in FIXTURES:
            curve = Curve(fixture["p"], fixture["a"], fixture["b"])
            n = fixture["order"]
            g = tuple(fixture["generator"])
            step = None
            for k in range(n + 1):
                with self.subTest(order=n, k=k):
                    self.assertEqual(scalar_mul(curve, k, g), step)
                step = curve.add(step, g)

    def test_census_ranks_and_log_recovery_on_order_13(self):
        fixture = FIXTURES[0]
        curve = Curve(fixture["p"], fixture["a"], fixture["b"])
        n = fixture["order"]
        rows = list(census(fixture))
        self.assertEqual(len(rows), 63)
        for row in rows:
            m = row["base_size"]
            self.assertLessEqual(row["pure_3pt"]["rank"], max(0, m - 1))
            self.assertLessEqual(row["collision_2pt"]["rank"], max(0, m - 1))
            self.assertEqual(row["collision_2pt"]["zero_rows_mod_n"], 0)
            self.assertEqual(row["pure_3pt"]["zero_rows_mod_n"], 0)
        # Verify full-rank bases recover exact relative logs for concrete size-3 bases.
        from src.solvers.modular_rank import collision_matrix
        reps = {x: (x, y) for x, y in curve.affine_points() if y < curve.p - y}
        size3_full = [r for r in rows if r["base_size"] == 3 and r["collision_2pt"]["full_rank"]]
        self.assertGreater(len(size3_full), 0)
        for r in size3_full[:3]:
            base = {x: reps[x] for x in r["base"]}
            _, unique, _ = collision_matrix(curve, base, list(reps.values()))
            logs = recover_relative_logs(unique, n, len(base))
            self.assertIsNotNone(logs)
            self.assertTrue(verify_base_logs(curve, base, logs))
