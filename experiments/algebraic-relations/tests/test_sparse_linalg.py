"""Unit and integration tests for sparse modular linear algebra (AR-014)."""
import json
from pathlib import Path
import random
import unittest

from benchmarks.sparse_linalg_comparison import (
    benchmark_matrix_scaling,
    compare_ecdlp_fixture,
)
from src.curve.tiny import Curve
from src.relations.rank_validation import select_bases, verified_curve_data
from src.relations.sparse_relations import (
    collect_s3_three_point_relations,
    collect_two_point_relations,
    sample_factor_base,
    verify_prime_order_curve,
)
from src.solvers.incremental_rank import IncrementalModularMatrix
from src.solvers.index_calculus import IndexCalculusSolver
from src.solvers.modular_rank import scalar_mul
from src.solvers.sparse_linalg import (
    ModOpCounters,
    SparseSystem,
    berlekamp_massey_mod,
    dense_rref_solve,
    sge_dense_solve,
    sge_reduce,
    sge_wiedemann_solve,
    verify_solution,
    wiedemann_solve,
)


class TestSparseLinalg(unittest.TestCase):
    def test_berlekamp_massey_mod_exact_recurrence(self):
        # s_n = 2*s_{n-1} + 3*s_{n-2} (mod 7) -> C(z) = [1, 5, 4]
        seq = [1, 1]
        for _ in range(6):
            seq.append((2 * seq[-1] + 3 * seq[-2]) % 7)
        counters = ModOpCounters()
        conn = berlekamp_massey_mod(seq, 7, counters)
        self.assertEqual(conn, [1, 5, 4])
        self.assertGreater(counters.total_mod_ops, 0)

    def test_solvers_agree_with_incremental_matrix_and_reject_singular(self):
        mod = 103
        rng = random.Random(20261117)
        rows = []
        true_x = [rng.randrange(mod) for _ in range(12)]
        for i in range(12):
            row = {i: rng.randrange(1, mod), (i + 3) % 12: rng.randrange(1, mod)}
            rhs = sum(v * true_x[c] for c, v in row.items()) % mod
            rows.append((row, rhs))
        # Add 3 extra sparse weight-3 rows and a zero row.
        for _ in range(3):
            cols = rng.sample(range(12), 3)
            row = {c: rng.randrange(1, mod) for c in cols}
            rhs = sum(v * true_x[c] for c, v in row.items()) % mod
            rows.append((row, rhs))
        rows.append(({}, 0))

        system = SparseSystem.from_rows(12, mod, rows)
        inc = IncrementalModularMatrix(12, mod)
        for row_dict, rhs in system.rows:
            vec = [0] * 12
            for c, v in row_dict.items():
                vec[c] = v
            inc.add_row(vec, rhs)
        expected = inc.solve()
        self.assertEqual(expected, true_x)

        d_sol, d_st = dense_rref_solve(system)
        sd_sol, sd_st = sge_dense_solve(system)
        w_sol, w_st = wiedemann_solve(system, seed=20261117)
        sw_sol, sw_st = sge_wiedemann_solve(system, seed=20261117)
        self.assertEqual(d_sol, expected)
        self.assertEqual(sd_sol, expected)
        self.assertEqual(w_sol, expected)
        self.assertEqual(sw_sol, expected)
        self.assertTrue(verify_solution(system, sw_sol))
        self.assertGreater(d_st["total_mod_ops"], 0)
        self.assertGreaterEqual(sd_st["total_mod_ops"], 0)
        self.assertGreater(w_st["total_mod_ops"], 0)
        self.assertGreaterEqual(sw_st["total_mod_ops"], 0)

        # Make column 11 identical to column 0 everywhere so rank <= 11 while system stays consistent.
        rank_def_rows = []
        for i in range(12):
            row = {i % 11: rng.randrange(1, mod), (i + 1) % 11: rng.randrange(1, mod)}
            if 0 in row:
                row[11] = row[0]
            rhs = sum(v * true_x[c] for c, v in row.items()) % mod
            rank_def_rows.append((row, rhs))
        bad_sys = SparseSystem.from_rows(12, mod, rank_def_rows)
        for fn in (
            lambda: dense_rref_solve(bad_sys),
            lambda: sge_dense_solve(bad_sys),
            lambda: wiedemann_solve(bad_sys, seed=20261117),
            lambda: sge_wiedemann_solve(bad_sys, seed=20261117),
        ):
            with self.assertRaises(ValueError):
                fn()

    def test_inconsistent_and_parameter_guards(self):
        with self.assertRaises(ValueError):
            SparseSystem.from_rows(3, 15, [({0: 1}, 1)])
        with self.assertRaises(ValueError):
            SparseSystem.from_rows(3, 7, [({3: 1}, 1)])

        inconsistent = SparseSystem.from_rows(
            2, 7, [({0: 1, 1: 1}, 2), ({0: 1, 1: 1}, 3)]
        )
        for fn in (
            lambda: dense_rref_solve(inconsistent),
            lambda: sge_reduce(inconsistent),
            lambda: wiedemann_solve(inconsistent),
        ):
            with self.assertRaises(ValueError):
                fn()

    def test_s3_relations_and_hasse_guard(self):
        curve = Curve(107, 5, 2)
        order = 103
        generator = (32, 9)
        verify_prime_order_curve(curve, order, generator)
        with self.assertRaises(ValueError):
            verify_prime_order_curve(curve, 101, generator)
        with self.assertRaises(ValueError):
            verify_prime_order_curve(curve, 105, generator)

        base_reps = sample_factor_base(curve, order, generator, 8, seed=20261117)
        sys3, meta3 = collect_s3_three_point_relations(
            curve, order, generator, base_reps, target_rows=18, seed=20261117, verify_s3=True
        )
        self.assertGreater(meta3["s3_verified"], 0)
        d_sol, _ = dense_rref_solve(sys3)
        sw_sol, _ = sge_wiedemann_solve(sys3, seed=20261117)
        self.assertEqual(d_sol, sw_sol)
        for x, d in zip(base_reps, sw_sol):
            self.assertEqual(scalar_mul(curve, d, generator), base_reps[x])

        sys2, _ = collect_two_point_relations(
            curve, order, generator, base_reps, target_rows=20, seed=20261117
        )
        self.assertLessEqual(max(len(r) for r, _ in sys2.rows), 2)

    def test_index_calculus_sparse_backends_on_order_103_and_24979(self):
        # Order 103 edge scalars with all three linalg_modes.
        c103 = Curve(107, 5, 2)
        cd103 = verified_curve_data(c103, 103, (32, 9))
        base_xs = select_bases(cd103, 5, 20261117 + 103 + 5)["random_no_g"]
        base103 = {x: cd103.reps[x] for x in base_xs}
        for lmode in ("dense_rref", "sge_dense", "sge_wiedemann"):
            solver = IndexCalculusSolver(
                c103, 103, (32, 9), base103, mode="pair_table", linalg_mode=lmode
            )
            pre = solver.precompute(seed=20261117 + 103)
            self.assertTrue(pre["verified_base_logs"])
            for k in (1, 102, 41):
                target = scalar_mul(c103, k, (32, 9))
                res = solver.solve_target(target, seed=99 + k)
                self.assertEqual(res["recovered_scalar"], k)

        # Order 24,979 regression case where initial 40 collected rows had rank 29 < 30.
        c25k = Curve(25057, 0, 5)
        g25k = (8305, 6235)
        base25k = sample_factor_base(c25k, 24979, g25k, 30, 20261117 + 24979 + 30)
        solver25k = IndexCalculusSolver(
            c25k, 24979, g25k, base25k, mode="pair_table", linalg_mode="sge_wiedemann"
        )
        pre25k = solver25k.precompute(seed=20261117 + 24979)
        self.assertTrue(pre25k["verified_base_logs"])
        for k in (1, 24978):
            target = scalar_mul(c25k, k, g25k)
            res = solver25k.solve_target(target, seed=123 + k)
            self.assertEqual(res["recovered_scalar"], k)

    def test_benchmark_determinism(self):
        cfg = json.loads(Path("configs/sparse-linalg.json").read_text())
        mini_cfg = {
            **cfg,
            "targets_per_curve": 3,
            "three_point_base_sizes": [20],
            "two_point_base_sizes": [20],
        }
        m1 = benchmark_matrix_scaling(mini_cfg, profile=False)
        m2 = benchmark_matrix_scaling(mini_cfg, profile=False)
        self.assertEqual(m1, m2)

        fx = cfg["ecdlp_fixtures"][0]
        p1, r1 = compare_ecdlp_fixture(fx, mini_cfg, profile=False)
        p2, r2 = compare_ecdlp_fixture(fx, mini_cfg, profile=False)
        self.assertEqual(p1, p2)
        self.assertEqual(r1, r2)


if __name__ == "__main__":
    unittest.main()
