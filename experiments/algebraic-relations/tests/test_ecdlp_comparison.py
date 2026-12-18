import json
import unittest
from pathlib import Path

from benchmarks.ecdlp_comparison import compare_fixture
from src.algebra.semaev import s3
from src.baselines.pollard_rho import pollard_rho_solve
from src.curve.ops import InstrumentedCurve
from src.curve.tiny import Curve
from src.relations.rank_validation import verified_curve_data
from src.solvers.index_calculus import (
    IndexCalculusSolver,
    _build_pair_table,
    _lookup_pair_table,
    _s3_roots_for_base_point,
    _semaev_decompositions,
)
from src.solvers.modular_rank import scalar_mul


CONFIG = json.loads((Path(__file__).resolve().parents[1] / "configs/ecdlp-comparison.json").read_text())


class TestInstrumentedCurve(unittest.TestCase):
    def test_exact_ar002_field_op_counts_and_point_match(self):
        curve = Curve(17, 2, 2)
        g = (5, 1)
        ic_dbl = InstrumentedCurve(curve)
        self.assertEqual(ic_dbl.add(g, g), curve.add(g, g))
        self.assertEqual(ic_dbl.counts.group_dbl, 1)
        self.assertEqual(ic_dbl.counts.field_inv, 1)
        self.assertEqual(ic_dbl.counts.field_sq, 2)
        self.assertEqual(ic_dbl.counts.field_mul, 2)
        self.assertEqual(ic_dbl.counts.field_const_mul, 2)
        self.assertEqual(ic_dbl.counts.field_add, 5)

        ic_add = InstrumentedCurve(curve)
        p2 = curve.add(g, g)
        self.assertEqual(ic_add.add(g, p2), curve.add(g, p2))
        self.assertEqual(ic_add.counts.group_add, 1)
        self.assertEqual(ic_add.counts.field_inv, 1)
        self.assertEqual(ic_add.counts.field_sq, 1)
        self.assertEqual(ic_add.counts.field_mul, 2)
        self.assertEqual(ic_add.counts.field_add, 6)

        ic_mul = InstrumentedCurve(curve)
        self.assertEqual(ic_mul.scalar_mul(11, g), scalar_mul(curve, 11, g))


class TestSemaevQuadraticAndSolvers(unittest.TestCase):
    def test_s3_roots_and_decompositions_match_pair_table(self):
        curve = Curve(17, 2, 2)
        data = verified_curve_data(curve, 19, (5, 1))
        base_xs = (0, 3, 6, 7)
        base_reps = {x: data.reps[x] for x in base_xs}

        ic = InstrumentedCurve(curve)
        table = _build_pair_table(ic, base_reps)

        for pt in data.points:
            for p1 in base_reps.values():
                for x2 in _s3_roots_for_base_point(ic, p1, pt):
                    self.assertEqual(s3(curve.p, curve.a, curve.b, p1[0], x2, pt[0]), 0)
            s_decomps = sorted(tuple(sorted(d.items())) for d in _semaev_decompositions(ic, pt, base_reps, False))
            t_decomps = sorted(tuple(sorted(d.items())) for d in _lookup_pair_table(table, pt))
            self.assertEqual(s_decomps, t_decomps)

    def test_all_three_solvers_recover_edge_scalars_and_reject_invalid_inputs(self):
        fix = CONFIG["fixtures"][0]
        curve = Curve(fix["p"], fix["a"], fix["b"])
        order = fix["order"]
        g = tuple(fix["generator"])
        data = verified_curve_data(curve, order, g)
        base_reps = {x: data.reps[x] for x in sorted(data.reps)[:5] if x != g[0]}

        ic_s = IndexCalculusSolver(curve, order, g, base_reps, mode="semaev_quadratic")
        ic_t = IndexCalculusSolver(curve, order, g, base_reps, mode="pair_table")
        pre_s = ic_s.precompute(seed=42)
        pre_t = ic_t.precompute(seed=42)
        self.assertTrue(pre_s["verified_base_logs"])
        self.assertTrue(pre_t["verified_base_logs"])

        for k in (1, 2, order - 1):
            q = scalar_mul(curve, k, g)
            rho = pollard_rho_solve(curve, order, g, q, seed=100 + k)
            s_res = ic_s.solve_target(q, seed=100 + k)
            t_res = ic_t.solve_target(q, seed=100 + k)
            self.assertEqual(rho["recovered_scalar"], k)
            self.assertEqual(s_res["recovered_scalar"], k)
            self.assertEqual(t_res["recovered_scalar"], k)

        with self.assertRaises(ValueError):
            pollard_rho_solve(curve, order - 1, g, g, seed=1)
        with self.assertRaises(ValueError):
            pollard_rho_solve(curve, order, g, None, seed=1)
        with self.assertRaises(ValueError):
            IndexCalculusSolver(curve, order, g, base_reps, mode="invalid")

    def test_paired_comparison_is_deterministic(self):
        fix = CONFIG["fixtures"][0]
        pre1, rows1 = compare_fixture(fix, CONFIG, profile=False)
        pre2, rows2 = compare_fixture(fix, CONFIG, profile=False)
        self.assertEqual(pre1, pre2)
        self.assertEqual(rows1, rows2)
        self.assertEqual(len(rows1), 3 * CONFIG["targets_per_curve"])
        self.assertTrue(all(r["verified"] for r in rows1))
