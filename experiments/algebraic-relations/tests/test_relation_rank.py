import json
import unittest
from pathlib import Path

from benchmarks.relation_rank import exhaustive_traces, scaling_traces
from src.curve.tiny import Curve
from src.relations.rank_validation import (
    build_target_orders,
    collect_target_coefficient_rows,
    fast_affine_points,
    trace_rank_growth,
    verified_curve_data,
)
from src.solvers.incremental_rank import IncrementalModularMatrix
from src.solvers.modular_rank import rref_mod, scalar_mul


CONFIG = json.loads((Path(__file__).resolve().parents[1] / "configs/relation-rank.json").read_text())


class TestIncrementalRank(unittest.TestCase):
    def test_incremental_matches_rref_and_classifies_rows(self):
        mod = 13
        mat = IncrementalModularMatrix(3, mod)
        rows = [
            [0, 0, 0],     # zero
            [1, 2, 3],     # rank 1
            [1, 2, 3],     # exact duplicate
            [12, 11, 10],  # sign duplicate (-row mod 13)
            [2, 4, 6],     # dependent non-duplicate
            [0, 1, 5],     # rank 2
            [1, 3, 8],     # sum of prior two -> dependent non-duplicate
            [0, 0, 1],     # rank 3
        ]
        outcomes = [mat.add_row(r) for r in rows]
        self.assertTrue(outcomes[0].is_zero)
        self.assertFalse(outcomes[0].is_dependent)

        self.assertTrue(outcomes[1].increased_rank)
        self.assertTrue(outcomes[2].is_exact_duplicate)
        self.assertTrue(outcomes[2].is_sign_duplicate)
        self.assertTrue(outcomes[2].is_dependent)

        self.assertFalse(outcomes[3].is_exact_duplicate)
        self.assertTrue(outcomes[3].is_sign_duplicate)
        self.assertTrue(outcomes[3].is_dependent)

        self.assertFalse(outcomes[4].is_sign_duplicate)
        self.assertTrue(outcomes[4].is_dependent)

        self.assertTrue(outcomes[5].increased_rank)
        self.assertTrue(outcomes[6].is_dependent)
        self.assertTrue(outcomes[7].increased_rank)
        _, pivots = rref_mod(rows, mod, 3)
        self.assertEqual(mat.rank, len(pivots))
        self.assertEqual(mat.rank, 3)

    def test_solve_and_inconsistency_guard(self):
        mat = IncrementalModularMatrix(2, 19)
        mat.add_row([1, 2], rhs=7)
        with self.assertRaises(ValueError):
            mat.solve()
        with self.assertRaises(ValueError):
            mat.add_row([2, 4], rhs=1)
        mat.add_row([3, 1], rhs=11)
        self.assertEqual(mat.solve(), [3, 2])


class TestRelationRankValidation(unittest.TestCase):
    def test_fast_points_matches_tiny_curve(self):
        for fixture in CONFIG["exhaustive_fixtures"] + CONFIG["scaling_fixtures"][:1]:
            curve = Curve(fixture["p"], fixture["a"], fixture["b"])
            self.assertEqual(fast_affine_points(curve), curve.affine_points())

    def test_negative_sign_generator_recovers_exact_logs(self):
        curve = Curve(17, 2, 2)
        neg_g = (5, 16)
        data = verified_curve_data(curve, 19, neg_g)
        base_xs = (0, 3, 5, 6)
        coeff_rows = collect_target_coefficient_rows(data, base_xs)
        orders = build_target_orders(data, seed=99)
        for system in ("known_log", "collision_homogeneous"):
            rec = trace_rank_growth(data, base_xs, orders["canonical_coordinate"], coeff_rows, system)
            self.assertEqual(rec["gap_from_full_rank"], 0)
            self.assertTrue(rec["verified_solve"])
            for x in base_xs:
                self.assertEqual(
                    scalar_mul(curve, data.dlogs[data.reps[x]], neg_g),
                    data.reps[x],
                )

    def test_exhaustive_ar002_fixtures_rank_invariants(self):
        f19 = CONFIG["exhaustive_fixtures"][1]
        records = [
            r
            for r in exhaustive_traces(f19, CONFIG["seed"])
            if r["target_order"] == "canonical_coordinate"
        ]
        by_ms = {}
        for r in records:
            by_ms.setdefault((r["base_size"], r["system"]), []).append(r)

        # Size 3 in order 19: all 84 reach full rank under known_log, with 28 zero rows
        # (from 2*G = 2*P_g when G in B) and 56 sign-duplicates (P_i +- G).
        kl_3 = by_ms[(3, "known_log")]
        self.assertEqual(len(kl_3), 84)
        self.assertTrue(all(r["gap_from_full_rank"] == 0 for r in kl_3))
        self.assertEqual(sum(r["zero_rows"] for r in kl_3), 28)
        self.assertEqual(sum(r["sign_duplicate_rows"] for r in kl_3), 56)

        # Under collision_homogeneous at size 3, 71/84 reach full rank and the 3
        # full-coverage (18-target) bases all have gap 1.
        ch_3 = by_ms[(3, "collision_homogeneous")]
        self.assertEqual(sum(r["gap_from_full_rank"] == 0 for r in ch_3), 71)
        full_cov_3 = [r for r in ch_3 if r["total_covered_targets"] == 18]
        self.assertEqual(len(full_cov_3), 3)
        self.assertTrue(all(r["gap_from_full_rank"] == 1 for r in full_cov_3))

        # At size 4, only [3, 6, 13, 16] has gap 1 under collision_homogeneous.
        ch_4 = by_ms[(4, "collision_homogeneous")]
        gaps_4 = [r for r in ch_4 if r["gap_from_full_rank"] > 0]
        self.assertEqual([r["base"] for r in gaps_4], [[3, 6, 13, 16]])
        self.assertEqual(gaps_4[0]["gap_from_full_rank"], 1)

        # Universal threshold 4*m > n (m >= 5 for order 19): zero gap for all bases.
        for size in range(5, 10):
            for system in ("known_log", "collision_homogeneous"):
                self.assertTrue(all(r["gap_from_full_rank"] == 0 for r in by_ms[(size, system)]))

    def test_scaling_fixture_determinism_and_guards(self):
        fix = CONFIG["scaling_fixtures"][0]
        run1 = list(scaling_traces(fix, CONFIG["seed"]))
        run2 = list(scaling_traces(fix, CONFIG["seed"]))
        self.assertEqual(run1, run2)
        self.assertTrue(all(r["verified_solve"] for r in run1 if r["gap_from_full_rank"] == 0))
        with self.assertRaises(ValueError):
            verified_curve_data(Curve(107, 5, 2), 102, (32, 9))
