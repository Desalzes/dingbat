import itertools
import json
import unittest
from pathlib import Path

from benchmarks.tensor_comparison import compare_fixture
from src.algebra.semaev import s3
from src.curve.tiny import Curve
from src.relations.rank_validation import verified_curve_data
from src.solvers.modular_rank import scalar_mul
from src.solvers.tensor_contraction import (
    TensorContraction3PtSolver,
    _s3_poly_coeffs,
    boolean_anf_stats,
    boolean_s3_matrix_stats,
    s4_sylvester_resultant,
)


CONFIG = json.loads((Path(__file__).resolve().parents[1] / "configs/tensor-contraction.json").read_text())


def _poly_trim(coeffs: list[int], p: int) -> list[int]:
    trimmed = [c % p for c in coeffs]
    while trimmed and trimmed[-1] == 0:
        trimmed.pop()
    return trimmed


def _poly_gcd_deg(f: list[int], g: list[int], p: int) -> int:
    a = _poly_trim(f, p)
    b = _poly_trim(g, p)
    while b:
        inv_lead = pow(b[-1], -1, p)
        while len(a) >= len(b):
            shift = len(a) - len(b)
            factor = (a[-1] * inv_lead) % p
            for idx, coef in enumerate(b):
                a[shift + idx] = (a[shift + idx] - factor * coef) % p
            a = _poly_trim(a, p)
        a, b = b, a
    return len(a) - 1 if a else -1


def _eval_anf(anf_table: list[int], num_bits: int, z: int) -> int:
    val = 0
    for mask, coef in enumerate(anf_table):
        if coef and (mask & z) == mask:
            val ^= 1
    return val


class TestTensorContraction(unittest.TestCase):
    def test_s4_sylvester_resultant_matches_poly_gcd_oracle(self):
        for p, a, b in ((5, 1, 1), (7, 1, 3), (7, 0, 2)):
            for x1, x2, x3, x4 in itertools.product(range(p), repeat=4):
                a1, b1, c1 = _s3_poly_coeffs(p, a, b, x1, x2)
                a2, b2, c2 = _s3_poly_coeffs(p, a, b, x3, x4)
                has_common_root = _poly_gcd_deg([c1, b1, a1], [c2, b2, a2], p) >= 1
                res = s4_sylvester_resultant(p, a, b, x1, x2, x3, x4)
                self.assertEqual(res == 0, has_common_root, msg=f"{p=} {x1,x2,x3,x4}")

        curve = Curve(7, 1, 3)
        pts = curve.affine_points()
        for p1 in pts:
            for p2 in pts:
                s12 = curve.add(p1, p2)
                if s12 is None:
                    continue
                for p3 in pts:
                    p4 = curve.add(s12, p3)
                    if p4 is None:
                        continue
                    # P1 + P2 + P3 + (-P4) == O with linking point -(P1 + P2)
                    self.assertEqual(
                        s4_sylvester_resultant(7, 1, 3, p1[0], p2[0], p3[0], p4[0]),
                        0,
                    )

    def test_boolean_s3_matrix_stats_and_anf_roundtrip(self):
        curve = Curve(11, 1, 6)
        data = verified_curve_data(curve, 13, (2, 4))
        xs = tuple(sorted(data.reps)[:4])
        stats = boolean_s3_matrix_stats(curve, xs)

        expected_unordered = 0
        active_xs = set()
        for i in range(len(xs)):
            for j in range(i, len(xs)):
                for lx in range(curve.p):
                    if s3(curve.p, curve.a, curve.b, xs[i], xs[j], lx) == 0:
                        expected_unordered += 1
                        active_xs.add(lx)
        self.assertEqual(stats["tensor_ones"], expected_unordered)
        self.assertEqual(stats["active_linking_coords"], len(active_xs))
        self.assertLessEqual(stats["gf2_rank"], stats["active_linking_coords"])
        self.assertLessEqual(stats["gf2_rank"], stats["pair_count"])
        self.assertGreaterEqual(stats["anf_max_degree"], 1)

        bits = 4
        truth = [1 if x in active_xs and x < curve.p else 0 for x in range(1 << bits)]
        anf = list(truth)
        for bit in range(bits):
            step = 1 << bit
            for mask in range(1 << bits):
                if mask & step:
                    anf[mask] ^= anf[mask ^ step]
        deg, mons = boolean_anf_stats(truth, bits)
        self.assertEqual((deg, mons), (stats["anf_max_degree"], stats["anf_monomials"]))
        for z in range(1 << bits):
            self.assertEqual(_eval_anf(anf, bits, z), truth[z])

    def test_tensor_3pt_solver_edge_scalars_and_guards(self):
        for idx in (0, 2):
            fix = CONFIG["fixtures"][idx]
            curve = Curve(fix["p"], fix["a"], fix["b"])
            order = fix["order"]
            g = tuple(fix["generator"])
            data = verified_curve_data(curve, order, g)
            base_reps = {x: data.reps[x] for x in sorted(data.reps)[: fix["base_size"]]}

            solver = TensorContraction3PtSolver(curve, order, g, base_reps)
            pre = solver.precompute(seed=42)
            self.assertTrue(pre["verified_base_logs"])
            for k in (1, 2, order - 1):
                q = scalar_mul(curve, k, g)
                res = solver.solve_target(q, seed=100 + k)
                self.assertEqual(res["recovered_scalar"], k)
                self.assertTrue(res["verified"])

        with self.assertRaises(ValueError):
            TensorContraction3PtSolver(Curve(11, 1, 6), 12, (2, 4), {2: (2, 4)})
        with self.assertRaises(ValueError):
            TensorContraction3PtSolver(Curve(11, 1, 6), 13, (2, 4), {})

    def test_tensor_comparison_determinism(self):
        fix = CONFIG["fixtures"][0]
        pre1, rows1 = compare_fixture(fix, CONFIG, profile=False)
        pre2, rows2 = compare_fixture(fix, CONFIG, profile=False)
        self.assertEqual(pre1, pre2)
        self.assertEqual(rows1, rows2)
        self.assertEqual(len(rows1), 2 * CONFIG["targets_per_curve"])
        self.assertTrue(all(r["verified"] for r in rows1))
