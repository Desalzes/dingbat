import json
import random
import unittest
from pathlib import Path

from benchmarks.zero_minor_comparison import compare_fixture
from src.curve.ops import OpCounters
from src.curve.tiny import Curve
from src.solvers.modular_rank import scalar_mul
from src.solvers.zero_minor import (
    ZeroMinorSolver,
    audit_equivalence,
    bsgs_solve,
    evaluate_basis,
    evaluate_form,
    is_singular_square,
    rank_mod_p,
    riemann_roch_exponents,
    right_kernel_mod_p,
)


CONFIG = json.loads((Path(__file__).resolve().parents[1] / "configs/zero-minor.json").read_text())


def _det3(m, p):
    (a, b, c), (d, e, f), (g, h, i) = m
    return (a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)) % p


class TestRiemannRochBasis(unittest.TestCase):
    def test_exponent_count_and_pole_orders(self):
        for degree in range(1, 7):
            exps = riemann_roch_exponents(degree)
            self.assertEqual(len(exps), 3 * degree)
            orders = sorted(2 * i + 3 * j for i, j in exps)
            self.assertEqual(orders, [o for o in range(3 * degree + 1) if o != 1])
        with self.assertRaises(ValueError):
            riemann_roch_exponents(0)

    def test_basis_evaluation_values_and_charges(self):
        counts = OpCounters()
        row = evaluate_basis((3, 5), riemann_roch_exponents(2), 17, counts)
        # Pole orders 0, 2, 3, 4, 5, 6 -> 1, x, y, x^2, x y, x^3.
        self.assertEqual(row, [1, 3, 5, 9, 15, 27 % 17])
        self.assertEqual(counts.field_mul, 3)


class TestEliminationHelpers(unittest.TestCase):
    def test_singularity_matches_explicit_determinant(self):
        rng = random.Random(7)
        p = 101
        for _ in range(200):
            m = [[rng.randrange(p) for _ in range(3)] for _ in range(3)]
            counts = OpCounters()
            self.assertEqual(is_singular_square(m, p, counts), _det3(m, p) == 0)
        singular = [[1, 2, 3], [2, 4, 6], [0, 1, 1]]
        self.assertTrue(is_singular_square(singular, p, OpCounters()))
        self.assertEqual(rank_mod_p(singular, p, OpCounters()), 2)

    def test_right_kernel_annihilates_rows(self):
        rng = random.Random(11)
        p = 107
        for nrows, ncols in ((2, 3), (5, 6), (4, 9)):
            m = [[rng.randrange(p) for _ in range(ncols)] for _ in range(nrows)]
            counts = OpCounters()
            kernel = right_kernel_mod_p(m, p, counts)
            self.assertEqual(len(kernel), ncols - rank_mod_p(m, p, OpCounters()))
            for v in kernel:
                for row in m:
                    self.assertEqual(evaluate_form(v, row, p, OpCounters()), 0)
            self.assertGreater(counts.field_inv, 0)


class TestEquivalenceAudit(unittest.TestCase):
    def test_exhaustive_singular_iff_zero_sum_on_tiny_fixtures(self):
        for p, a, b, degrees in ((11, 1, 6, (1, 2, 3)), (17, 2, 2, (1, 2))):
            curve = Curve(p, a, b)
            for degree in degrees:
                tally = audit_equivalence(curve, degree)
                self.assertEqual(tally["mismatches"], 0, tally)
                self.assertEqual(tally["singular"], tally["zero_sum"])
                self.assertGreater(tally["zero_sum"], 0)

    def test_sampled_audit_is_deterministic(self):
        curve = Curve(107, 5, 2)
        t1 = audit_equivalence(curve, 2, sample=500, seed=3)
        t2 = audit_equivalence(curve, 2, sample=500, seed=3)
        self.assertEqual(t1, t2)
        self.assertEqual(t1["mismatches"], 0)
        self.assertEqual(t1["mode"], "sampled")


class TestZeroMinorSolvers(unittest.TestCase):
    def setUp(self):
        fix = CONFIG["fixtures"][0]
        self.curve = Curve(fix["p"], fix["a"], fix["b"])
        self.order = fix["order"]
        self.g = tuple(fix["generator"])

    def test_all_searches_recover_edge_scalars_with_verified_sums(self):
        for k in (1, 2, self.order - 1):
            target = scalar_mul(self.curve, k, self.g)
            for degree in (1, 2):
                for method in ("solve_random", "solve_completion", "solve_ratio"):
                    solver = ZeroMinorSolver(self.curve, self.order, self.g, target, degree, seed=100 + k)
                    res = getattr(solver, method)()
                    self.assertTrue(res["verified"], (method, degree, k, res))
                    self.assertEqual(res["recovered_scalar"], k)
                    self.assertEqual(res["degree"], degree)
                    self.assertGreater(res["search_counts"]["total_field_ops"], 0)
                    self.assertGreaterEqual(res["setup_counts"]["total_group_ops"], 16)
            bsgs = bsgs_solve(self.curve, self.order, self.g, target)
            self.assertEqual(bsgs["recovered_scalar"], k)
            self.assertTrue(bsgs["verified"])

    def test_pool_matrix_has_full_column_rank(self):
        target = scalar_mul(self.curve, 5, self.g)
        solver = ZeroMinorSolver(self.curve, self.order, self.g, target, 2, seed=9)
        res = solver.solve_random()
        self.assertEqual(res["pool_rank"], 6)
        self.assertEqual(res["pool_size"], ZeroMinorSolver.random_pool_size(self.order, 6))
        self.assertGreaterEqual(res["singular_minors"], 1)

    def test_rejects_invalid_inputs(self):
        with self.assertRaises(ValueError):
            ZeroMinorSolver(self.curve, self.order - 1, self.g, self.g, 1, seed=1)
        with self.assertRaises(ValueError):
            ZeroMinorSolver(self.curve, self.order, self.g, None, 1, seed=1)
        with self.assertRaises(ValueError):
            bsgs_solve(self.curve, self.order, self.g, None)

    def test_paired_comparison_is_deterministic(self):
        fix = CONFIG["fixtures"][0]
        rows1 = compare_fixture(fix, CONFIG, profile=False, degrees=[1])
        rows2 = compare_fixture(fix, CONFIG, profile=False, degrees=[1])
        self.assertEqual(rows1, rows2)
        self.assertEqual(len(rows1), 5 * CONFIG["targets_per_curve"])
        self.assertTrue(all(r["verified"] for r in rows1))
        self.assertEqual({r["solver"] for r in rows1},
                         {"pollard_rho", "bsgs", "zm_random_d1", "zm_completion_d1", "zm_ratio_d1"})
