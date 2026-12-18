"""Tests for CM j=0 prime-order curve verification, batched Montgomery inversion, and SOTA-style aut6 walks."""
import json
from pathlib import Path
import random
import unittest

from benchmarks.modest_control_sota_aut6 import compare_fixture, control_record
from src.curve.ops import InstrumentedCurve
from src.curve.tiny import Curve
from src.curves.cm_j0 import NotPrimeOrderJ0, find_j0_prime_order_curve, verify_j0_prime_order
from src.solvers.endomorphism import canonicalize_point, j0_endomorphism_params
from src.solvers.modular_rank import scalar_mul
from src.solvers.sota_aut6 import (
    _build_incremental_basis,
    batch_affine_add,
    batch_aut6_lookahead_step,
    fermat_inv_mul_cost,
    mul_equiv_ops,
    sota_aut6_solve,
)


class TestJ0PrimeOrderCurves(unittest.TestCase):
    def test_config_fixtures_and_controls(self):
        cfg = json.loads(Path("configs/modest-control-sota-aut6.json").read_text())
        for fixture in cfg["fixtures"]:
            curve = Curve(fixture["p"], fixture["a"], fixture["b"])
            gen = tuple(fixture["generator"])
            proof = verify_j0_prime_order(curve, fixture["order"], gen, seed=cfg["seed"])
            self.assertEqual(proof["order"], fixture["order"])
            if fixture["p"] < 5000:
                self.assertEqual(proof["explicit_count"], fixture["order"])

        for control in cfg["controls"]:
            rec = control_record(control)
            self.assertFalse(rec["applicable"])

    def test_find_and_reject_invalid_j0_curves(self):
        curve, order, gen, proof = find_j0_prime_order_curve(200, seed=7)
        self.assertEqual(curve.a, 0)
        self.assertEqual(curve.p % 3, 1)
        self.assertEqual(proof["explicit_count"], order)
        with self.assertRaises(NotPrimeOrderJ0):
            verify_j0_prime_order(Curve(8017, 3, 5), 7901, (2634, 3871))
        with self.assertRaises(NotPrimeOrderJ0):
            verify_j0_prime_order(Curve(8269, 0, 1), 8269, (2, 3))


class TestSotaAut6Primitives(unittest.TestCase):
    def setUp(self):
        self.curve = Curve(541, 0, 2)
        self.order = 571
        self.gen = (180, 217)
        self.endo, _ = j0_endomorphism_params(self.curve, self.order, self.gen)

    def test_batch_affine_add_matches_sequential_and_counts(self):
        pts = [scalar_mul(self.curve, k, self.gen) for k in range(1, 20)]
        pairs = [
            (pts[0], pts[1]),
            (pts[2], pts[3]),
            (pts[4], pts[4]),  # doubling fallback
            (pts[5], (pts[5][0], (-pts[5][1]) % self.curve.p)),  # inverse -> None
            (None, pts[6]),
            (pts[7], pts[8]),
        ]
        ic = InstrumentedCurve(self.curve)
        got = batch_affine_add(ic, pairs)
        expected = [self.curve.add(l, r) for l, r in pairs]
        self.assertEqual(got, expected)

        # Pure distinct-x batch of size k=4 uses exactly 1 field_inv and 3*(k-1) extra muls.
        distinct_pairs = [(pts[0], pts[1]), (pts[2], pts[3]), (pts[4], pts[5]), (pts[6], pts[7])]
        ic_batch = InstrumentedCurve(self.curve)
        got_distinct = batch_affine_add(ic_batch, distinct_pairs)
        self.assertEqual(got_distinct, [self.curve.add(l, r) for l, r in distinct_pairs])
        self.assertEqual(ic_batch.counts.field_inv, 1)
        self.assertEqual(ic_batch.counts.field_mul, 2 * 4 + 3 * 3)
        self.assertEqual(ic_batch.counts.field_sq, 4)
        self.assertEqual(ic_batch.counts.field_add, 6 * 4)

    def test_incremental_basis_invariant(self):
        q = scalar_mul(self.curve, 123, self.gen)
        assert q is not None
        ic = InstrumentedCurve(self.curve)
        rng = random.Random(42)
        step_pts, step_a, step_b = _build_incremental_basis(
            ic, self.order, self.gen, q, rng, branches=16
        )
        self.assertEqual(len(step_pts), 16)
        for pt, a, b in zip(step_pts, step_a, step_b):
            expected = self.curve.add(scalar_mul(self.curve, a, self.gen), scalar_mul(self.curve, b, q))
            self.assertEqual(pt, expected)

    def test_batch_aut6_lookahead_matches_direct_canonical_min(self):
        rng = random.Random(99)
        walkers = []
        for _ in range(6):
            p1 = scalar_mul(self.curve, rng.randrange(1, self.order), self.gen)
            p2 = scalar_mul(self.curve, rng.randrange(1, self.order), self.gen)
            cp1, _ = canonicalize_point(p1, self.curve.p, self.order, "aut6", self.endo)
            assert cp1 is not None and p2 is not None
            walkers.append((cp1, p2))

        ic = InstrumentedCurve(self.curve)
        outcomes = batch_aut6_lookahead_step(ic, walkers, self.endo, self.order)
        for (cp, step_pt), (ncp, nu, sign) in zip(walkers, outcomes):
            plus = self.curve.add(cp, step_pt)
            minus = self.curve.add(cp, (step_pt[0], (-step_pt[1]) % self.curve.p))
            cp_p, u_p = canonicalize_point(plus, self.curve.p, self.order, "aut6", self.endo)
            cp_m, u_m = canonicalize_point(minus, self.curve.p, self.order, "aut6", self.endo)
            if cp_p is None:
                exp = (None, 1, 1)
            elif cp_m is None or cp_p[0] <= cp_m[0]:
                exp = (cp_p, u_p, 1)
            else:
                exp = (cp_m, u_m, -1)
            self.assertEqual((ncp, nu, sign), exp)
            chosen_pt = plus if sign == 1 else minus
            self.assertEqual(ncp, scalar_mul(self.curve, nu, chosen_pt))

    def test_fermat_inv_cost_and_mul_equiv(self):
        self.assertEqual(fermat_inv_mul_cost(5), 2)   # exp=3: 1 sq + 1 mul
        self.assertEqual(fermat_inv_mul_cost(11), 4)  # exp=9: 3 sq + 1 mul
        ic = InstrumentedCurve(self.curve)
        ic.counts.field_inv = 2
        ic.counts.field_mul = 5
        ic.counts.field_sq = 3
        self.assertEqual(mul_equiv_ops(ic.counts, 541), 5 + 3 + 2 * fermat_inv_mul_cost(541))


class TestSotaAut6Solvers(unittest.TestCase):
    def test_recovers_edge_and_seeded_scalars_with_guards(self):
        for p, b, order, gen in [(541, 2, 571, (180, 217)), (8011, 14, 8191, (2652, 2483))]:
            curve = Curve(p, 0, b)
            endo, _ = j0_endomorphism_params(curve, order, gen)
            for k in (1, order - 1, 37, order // 2):
                target = scalar_mul(curve, k, gen)
                assert target is not None
                for variant in ("sota_dp_aut6", "sota_plus_aut6"):
                    res = sota_aut6_solve(
                        curve, order, gen, target, endo, seed=20261117 + k, variant=variant
                    )
                    self.assertTrue(res["verified"])
                    self.assertEqual(res["recovered_scalar"], k)
                    self.assertEqual(res["mul_equiv_total"], res["mul_equiv_setup"] + res["mul_equiv_search"])

        curve = Curve(541, 0, 2)
        endo, _ = j0_endomorphism_params(curve, 571, (180, 217))
        with self.assertRaises(ValueError):
            sota_aut6_solve(curve, 571, (180, 217), None, endo, seed=1)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            sota_aut6_solve(Curve(8017, 3, 5), 7901, (2634, 3871), (1, 1), endo, seed=1)

    def test_benchmark_fixture_determinism(self):
        cfg = json.loads(Path("configs/modest-control-sota-aut6.json").read_text())
        mini_cfg = dict(cfg, targets_per_curve=4)
        e1, rows1 = compare_fixture(cfg["fixtures"][0], mini_cfg, profile=False)
        e2, rows2 = compare_fixture(cfg["fixtures"][0], mini_cfg, profile=False)
        self.assertEqual(e1, e2)
        self.assertEqual(rows1, rows2)


if __name__ == "__main__":
    unittest.main()
