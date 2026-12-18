"""Tests for certificate-guided Sidon and hybrid chain-Sidon factor-base selection."""
from itertools import combinations
import json
from pathlib import Path
import unittest

from benchmarks.sidon_factor_bases import (
    run_ecdlp_comparison,
    run_exhaustive_census,
    run_rank_vs_coverage,
)
from src.curve.tiny import Curve
from src.relations.rank_validation import (
    collect_target_coefficient_rows,
    verified_curve_data,
)
from src.solvers.factor_base_selection import (
    analyze_base_2sums,
    select_hybrid_chain_sidon,
    select_sidon_greedy,
)
from src.solvers.index_calculus import IndexCalculusSolver
from src.solvers.modular_rank import scalar_mul


class TestSidonFactorBases(unittest.TestCase):
    def test_analyze_base_2sums_matches_ar002_census_on_order_19(self):
        curve = Curve(17, 2, 2)
        cd = verified_curve_data(curve, 19, (5, 1))
        exact_sidon = 0
        for base_xs in combinations(sorted(cd.reps), 3):
            cert = analyze_base_2sums(curve, cd.reps, base_xs)
            trows = collect_target_coefficient_rows(cd, base_xs)
            covered_targets = sum(1 for rows in trows.values() if rows)
            multi_hits = sum(
                1 for x in cd.reps if len(trows[cd.reps[x]]) >= 2
            )
            self.assertEqual(cert["signed_coverage"], covered_targets)
            self.assertEqual(cert["multi_hit_targets"], multi_hits)
            self.assertEqual(cert["emitted_sums"], 9)
            self.assertEqual(cert["identity_hits"], 0)
            if cert["is_exact_sidon"]:
                exact_sidon += 1
        self.assertEqual(exact_sidon, 3)

    def test_selectors_are_deterministic_and_respect_guards(self):
        curve = Curve(107, 5, 2)
        cd = verified_curve_data(curve, 103, (32, 9))

        s1 = select_sidon_greedy(curve, cd.reps, cd.generator[0], 5, seed=42)
        s2 = select_sidon_greedy(curve, cd.reps, cd.generator[0], 5, seed=42)
        self.assertEqual(s1, s2)
        self.assertEqual(len(s1["base_xs"]), 5)
        self.assertNotIn(cd.generator[0], s1["base_xs"])
        self.assertTrue(s1["certificate"]["is_exact_sidon"])
        self.assertGreater(s1["selection_counts"]["total_field_ops"], 0)

        h1 = select_hybrid_chain_sidon(curve, cd.reps, cd.generator[0], 8, seed=42)
        h2 = select_hybrid_chain_sidon(curve, cd.reps, cd.generator[0], 8, seed=42)
        self.assertEqual(h1, h2)
        self.assertEqual(len(h1["base_xs"]), 8)
        self.assertNotIn(cd.generator[0], h1["base_xs"])
        self.assertGreater(h1["certificate"]["pair_collisions"], 0)

        with self.assertRaises(ValueError):
            analyze_base_2sums(curve, cd.reps, ())
        with self.assertRaises(ValueError):
            analyze_base_2sums(curve, cd.reps, (32, 32))
        with self.assertRaises(ValueError):
            analyze_base_2sums(curve, cd.reps, (999999,))
        with self.assertRaises(ValueError):
            select_sidon_greedy(curve, cd.reps, cd.generator[0], 0, seed=42)
        with self.assertRaises(ValueError):
            select_sidon_greedy(curve, cd.reps, cd.generator[0], 5, seed=42, candidate_budget=0)

    def test_index_calculus_recovers_edge_scalars_with_sidon_and_hybrid_bases(self):
        curve = Curve(107, 5, 2)
        order = 103
        gen = (32, 9)
        cd = verified_curve_data(curve, order, gen)

        for sel in (
            select_sidon_greedy(curve, cd.reps, gen[0], 5, seed=77),
            select_hybrid_chain_sidon(curve, cd.reps, gen[0], 5, seed=77),
        ):
            base_reps = {x: cd.reps[x] for x in sel["base_xs"]}
            for mode in ("pair_table", "semaev_quadratic"):
                solver = IndexCalculusSolver(curve, order, gen, base_reps, mode=mode)
                pre = solver.precompute(seed=100)
                self.assertTrue(pre["verified_base_logs"])
                for scalar in (1, order - 1, 51):
                    target = scalar_mul(curve, scalar, gen)
                    res = solver.solve_target(target, seed=1000 + scalar)
                    self.assertTrue(res["verified"])
                    self.assertEqual(res["recovered_scalar"], scalar)

    def test_benchmark_sections_are_deterministic_on_small_fixtures(self):
        config = json.loads(Path("configs/sidon-factor-bases.json").read_text())
        ex_rows1, ex_sum1 = run_exhaustive_census(config["exhaustive_fixtures"][0], config["seed"])
        ex_rows2, ex_sum2 = run_exhaustive_census(config["exhaustive_fixtures"][0], config["seed"])
        self.assertEqual(ex_rows1, ex_rows2)
        self.assertEqual(ex_sum1, ex_sum2)

        rk1 = run_rank_vs_coverage(config["rank_scaling_fixtures"][0], config, profile=False)
        rk2 = run_rank_vs_coverage(config["rank_scaling_fixtures"][0], config, profile=False)
        self.assertEqual(rk1, rk2)

        ec_rows1, ec_sum1 = run_ecdlp_comparison(config["ecdlp_fixtures"][0], config, profile=False)
        ec_rows2, ec_sum2 = run_ecdlp_comparison(config["ecdlp_fixtures"][0], config, profile=False)
        self.assertEqual(ec_rows1, ec_rows2)
        self.assertEqual(ec_sum1, ec_sum2)


if __name__ == "__main__":
    unittest.main()
