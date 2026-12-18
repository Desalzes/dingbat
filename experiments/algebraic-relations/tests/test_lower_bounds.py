import unittest
from pathlib import Path

from benchmarks.lower_bounds_audit import (
    audit_ggm_and_setup_distortion,
    audit_spacetime_and_factor_base_bounds,
)
from src.solvers.lower_bounds import (
    fit_log_log_slope,
    ggm_birthday_steps,
    k_point_max_sums,
    min_base_for_k_coverage,
    multi_target_breakeven,
    simulate_ggm_birthday,
)

ROOT = Path(__file__).resolve().parents[1]


class TestLowerBounds(unittest.TestCase):
    def test_ggm_birthday_theory_matches_simulation(self):
        for order in (571, 1951, 8191):
            for equiv in (1, 2, 6):
                sim = simulate_ggm_birthday(order, equiv_size=equiv, trials=250, seed=20261117)
                self.assertGreater(sim["sim_over_theory"], 0.8)
                self.assertLess(sim["sim_over_theory"], 1.25)
        self.assertAlmostEqual(
            ggm_birthday_steps(1000, 1) / ggm_birthday_steps(1000, 6), 6**0.5, places=6
        )

    def test_log_log_fit_and_combinatorial_bounds(self):
        fit = fit_log_log_slope([10.0, 100.0, 1000.0], [3.0, 30.0, 300.0])
        self.assertAlmostEqual(fit["slope"], 1.0, places=4)
        self.assertAlmostEqual(fit["r2"], 1.0, places=4)
        self.assertEqual(k_point_max_sums(2, 2), 10)
        self.assertEqual(min_base_for_k_coverage(13, 2), 3)
        self.assertEqual(min_base_for_k_coverage(19, 2), 3)
        self.assertAlmostEqual(multi_target_breakeven(1000.0, 100.0, 600.0), 2.0)
        self.assertIsNone(multi_target_breakeven(1000.0, 700.0, 600.0))

    def test_small_case_distortion_and_crossover_checks(self):
        ggm_rows = audit_ggm_and_setup_distortion(ROOT)
        st_rows = audit_spacetime_and_factor_base_bounds(ROOT)

        slopes = {(r["dataset"], r["solver"]): r for r in ggm_rows if r["kind"] == "scaling_slope"}
        # Setup distortion makes total_query_slope artificially shallow vs work_units_slope.
        rho4 = slopes[("AR-004", "pollard_rho")]
        self.assertLess(rho4["total_query_slope"], rho4["search_only_slope"])
        self.assertLess(rho4["search_only_slope"], rho4["work_units_slope"])
        dp_v = slopes[("AR-006_j0", "dp_vanilla")]
        self.assertLess(dp_v["total_query_slope"], dp_v["search_only_slope"])
        self.assertLess(dp_v["search_only_slope"], dp_v["work_units_slope"])

        # pair_table only crosses above pollard_rho single-target cost at n = 7,901.
        pt4 = {r["order"]: r for r in st_rows if r["kind"] == "spacetime_bound" and r["solver"] == "pair_table"}
        self.assertLess(pt4[2083]["single_target_vs_rho"], 1.0)
        self.assertGreater(pt4[7901]["single_target_vs_rho"], 1.0)

        # k=2 combinatorial threshold matches AR-002 exact census.
        k2 = [r for r in st_rows if r["kind"] == "k_sum_bound"]
        for r in k2:
            if not r["combinatorial_full_coverage_possible"]:
                self.assertEqual(r["observed_full_coverage_bases"], 0)
