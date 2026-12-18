"""Unit tests for AR-019 coordinate/isogeny S3 audits and TensorContraction3PtAut6Solver."""
import unittest

from benchmarks.endomorphism_comparison import select_aut6_base_reps
from src.curve.tiny import Curve
from src.relations.rank_validation import verified_curve_data
from src.solvers.endomorphism import j0_endomorphism_params
from src.solvers.isogeny import verified_subgroup_data
from src.solvers.modular_rank import scalar_mul
from src.solvers.tensor_contraction import (
    TensorContraction3PtAut6Solver,
    _roots_from_poly_coeffs,
    _roots_in_fp,
    _s3_edwards_poly_coeffs,
    _s3_montgomery_poly_coeffs,
    montgomery_params,
    s3_coordinate_matrix_stats,
)


class TensorAut6Tests(unittest.TestCase):
    def test_montgomery_and_edwards_s3_match_weierstrass(self):
        curve = Curve(2081, 2, 0)
        p = curve.p
        sub = verified_subgroup_data(curve, 541, (1168, 829), expected_cofactor=4)
        mont_a, alpha, inv_alpha = montgomery_params(curve, 0)
        sqrt_table = {(y * y) % p: y for y in range(p)}

        pts = sub.orbit_points[:6]
        for p1 in pts:
            for p2 in pts:
                w_roots = set(_roots_in_fp(p, curve.a, curve.b, p1[0], p2[0], sqrt_table))
                u1 = (p1[0] * inv_alpha) % p
                u2 = (p2[0] * inv_alpha) % p
                m_roots = {
                    (alpha * u) % p
                    for u in _roots_from_poly_coeffs(
                        p, *_s3_montgomery_poly_coeffs(p, mont_a, u1, u2), sqrt_table
                    )
                }
                self.assertEqual(w_roots, m_roots)

                v1 = ((u1 - 1) * pow((u1 + 1) % p, -1, p)) % p
                v2 = ((u2 - 1) * pow((u2 + 1) % p, -1, p)) % p
                e_roots = {
                    (alpha * ((1 + v) * pow((1 - v) % p, -1, p))) % p
                    for v in _roots_from_poly_coeffs(
                        p, *_s3_edwards_poly_coeffs(p, mont_a, v1, v2), sqrt_table
                    )
                    if v != 1
                }
                self.assertEqual(w_roots, e_roots)

    def test_s3_coordinate_matrix_stats_all_modes(self):
        curve = Curve(2081, 2, 0)
        sub = verified_subgroup_data(curve, 541, (1168, 829), expected_cofactor=4)
        _, _, inv_alpha = montgomery_params(curve, 0)
        base_points = [
            pt for pt in list(sub.reps.values())[:6] if (pt[0] * inv_alpha) % curve.p != curve.p - 1
        ][:5]

        for mode in ("weierstrass", "two_isogeny", "montgomery", "edwards"):
            stats = s3_coordinate_matrix_stats(curve, base_points, coord_mode=mode, x0=0)
            self.assertEqual(stats["gf2_rank"], stats["pair_count"])
            self.assertGreaterEqual(stats["anf_max_degree"], stats["anf_bits"] - 1)

    def test_tensor_3pt_aut6_solver_recovers_verified_scalars(self):
        for p, b, order, gen, m in (
            (103, 5, 97, (36, 38), 3),
            (541, 2, 571, (180, 217), 4),
        ):
            curve = Curve(p, 0, b)
            cd = verified_curve_data(curve, order, gen)
            endo, _ = j0_endomorphism_params(curve, order, gen)
            base_reps = select_aut6_base_reps(cd, endo, m, seed=20261117 + order)
            solver = TensorContraction3PtAut6Solver(curve, order, gen, base_reps, endo)
            pre = solver.precompute(seed=20261117 + order)
            self.assertTrue(pre["verified_base_logs"])
            self.assertEqual(pre["mode"], "tensor_3pt_aut6")
            for k in (11, 37, order - 5):
                target = scalar_mul(curve, k, gen)
                res = solver.solve_target(target, seed=900 + k)
                self.assertTrue(res["verified"])
                self.assertEqual(res["recovered_scalar"], k)


if __name__ == "__main__":
    unittest.main()
