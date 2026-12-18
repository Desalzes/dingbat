import json
import unittest
from pathlib import Path

from benchmarks.multitarget_comparison import compare_multitarget_fixture, target_scalars_for_batch
from src.baselines.multitarget import BSGSTunedSolver, SharedDPRhoSolver
from src.curve.tiny import Curve
from src.solvers.modular_rank import scalar_mul


CONFIG = json.loads(
    (Path(__file__).resolve().parents[1] / "configs/multitarget-comparison.json").read_text()
)


class TestMultiTargetSolvers(unittest.TestCase):
    def test_shared_dp_and_bsgs_recover_edge_scalars_and_guard_inputs(self):
        fix = CONFIG["fixtures"][0]
        curve = Curve(fix["p"], fix["a"], fix["b"])
        order = fix["order"]
        g = tuple(fix["generator"])

        for batch_size in (1, 8, 32):
            dp = SharedDPRhoSolver(curve, order, g)
            dp_pre = dp.precompute(batch_size=batch_size, seed=42 + batch_size)
            self.assertGreaterEqual(dp_pre["dp_stored"], 1)

            bsgs = BSGSTunedSolver(curve, order, g)
            bsgs_pre = bsgs.precompute(batch_size=batch_size)
            self.assertEqual(bsgs_pre["baby_size"], min(order, max(1, int((batch_size * order) ** 0.5))))

            for k in (1, 2, (order - 1) // 2, order - 1):
                q = scalar_mul(curve, k, g)
                dp_res = dp.solve_target(q, seed=1000 + k)
                bsgs_res = bsgs.solve_target(q)
                self.assertTrue(dp_res["verified"])
                self.assertTrue(bsgs_res["verified"])
                self.assertEqual(dp_res["recovered_scalar"], k)
                self.assertEqual(bsgs_res["recovered_scalar"], k)
                self.assertLessEqual(bsgs_res["giant_steps"], bsgs_pre["giant_limit"])

        with self.assertRaises(ValueError):
            SharedDPRhoSolver(curve, order - 1, g)
        with self.assertRaises(ValueError):
            BSGSTunedSolver(curve, order - 1, g)
        with self.assertRaises(ValueError):
            SharedDPRhoSolver(curve, order, None)
        with self.assertRaises(RuntimeError):
            SharedDPRhoSolver(curve, order, g).solve_target(g, seed=1)
        with self.assertRaises(RuntimeError):
            BSGSTunedSolver(curve, order, g).solve_target(g)

        dp = SharedDPRhoSolver(curve, order, g)
        dp.precompute(batch_size=4, seed=7)
        with self.assertRaises(ValueError):
            dp.solve_target(None, seed=7)
        with self.assertRaises(ValueError):
            dp.precompute(batch_size=0, seed=7)

        bsgs = BSGSTunedSolver(curve, order, g)
        with self.assertRaises(ValueError):
            bsgs.precompute(batch_size=0)
        bsgs.precompute(batch_size=4)
        with self.assertRaises(ValueError):
            bsgs.solve_target(None)

    def test_target_scalars_and_fixture_determinism(self):
        scalars = target_scalars_for_batch(103, 32, 20261117)
        self.assertEqual(len(scalars), 32)
        self.assertEqual(len(set(scalars)), 32)
        self.assertIn(1, scalars[:4])
        self.assertIn(102, scalars[:4])
        self.assertNotIn(scalars[0], (1, 102))

        fix = CONFIG["fixtures"][0]
        rows1, sum1 = compare_multitarget_fixture(fix, CONFIG, profile=False)
        rows2, sum2 = compare_multitarget_fixture(fix, CONFIG, profile=False)
        self.assertEqual(rows1, rows2)
        self.assertEqual(sum1, sum2)
        self.assertEqual(len(sum1), len(CONFIG["batch_sizes"]) * 5)
        self.assertTrue(all(r["verified"] for r in rows1 if r["record_type"] == "target"))
        self.assertTrue(all(s["verified_targets"] == s["batch_size"] for s in sum1))
