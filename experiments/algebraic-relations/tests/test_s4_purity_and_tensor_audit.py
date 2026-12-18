import random
import unittest

from src.curve.tiny import Curve
from src.relations.rank_validation import select_bases, verified_curve_data
from src.relations.s4_purity import s4_purity_audit_curve, s4_purity_audit_primes
from src.solvers.endomorphism import j0_endomorphism_params
from src.solvers.tensor_contraction import boolean_anf_stats, boolean_s3_matrix_stats
from src.solvers.tensor_null_audit import (
    audit_aut6_corank_mechanism,
    audit_tensor_null_models,
    close_under_aut6,
    fast_boolean_anf_stats,
    gf2_left_kernel_basis,
    s3_linking_matrix_details,
    verify_gf2_kernel_basis,
    verify_planted_aut6_corank,
)


class TestS4PurityAudit(unittest.TestCase):
    def test_exhaustive_p5_p7_curves_and_degree_drop_exactness(self):
        curve_rows, summary_rows = s4_purity_audit_primes(primes=(5, 7), full_grid_max_p=7)
        self.assertEqual(len(curve_rows), 62)
        self.assertEqual(sum(r["curves"] for r in summary_rows), 62)
        for row in curve_rows:
            self.assertEqual(
                row["s4_zeros"] - row["sylvester_zeros"],
                row["infinite_only_degdrop_zeros"],
            )
            self.assertEqual(row["affine_2torsion_unwitnessed"], 0)
            if row["two_torsion_order"] == 1:
                self.assertEqual(row["s4_nonrat_3coords"], 0)
                self.assertEqual(row["s4_nonrat_4distinct"], 0)
                self.assertEqual(row["sylv_nonrat_3coords"], 0)
                self.assertEqual(row["sylv_nonrat_4distinct"], 0)

    def test_ar007_t1_and_t4_fixtures(self):
        # Prime-order t=1 curve over F_11: all nonrational y_T != 0 zeros are pair cancellations.
        r11 = s4_purity_audit_curve(Curve(11, 1, 6), verify_full_grid=True)
        self.assertEqual(r11["two_torsion_order"], 1)
        self.assertEqual(r11["s4_zeros"], 1261)
        self.assertEqual(r11["sylvester_zeros"], 1151)
        self.assertEqual(r11["infinite_only_degdrop_zeros"], 110)
        self.assertEqual(r11["y_nz_s4_total"], 786)
        self.assertEqual(r11["s4_pure_rational"], 696)
        self.assertEqual(r11["s4_pair_cancel"], 90)
        self.assertEqual(r11["s4_nonrat_3coords"], 0)
        self.assertEqual(r11["s4_nonrat_4distinct"], 0)
        self.assertEqual(r11["sylv_pair_cancel"], 60)

        # t=4 curve over F_7: admits genuine 4-distinct-coordinate mixed-twist zeros via R_2 in E[2](F_p).
        r7 = s4_purity_audit_curve(Curve(7, 6, 0), verify_full_grid=True)
        self.assertEqual(r7["two_torsion_order"], 4)
        self.assertEqual(r7["s4_zeros"], 349)
        self.assertEqual(r7["y_nz_s4_total"], 110)
        self.assertEqual(r7["s4_nonrat_4distinct"], 12)
        self.assertEqual(r7["sylv_nonrat_4distinct"], 12)
        self.assertEqual(r7["affine_2torsion_unwitnessed"], 0)


class TestTensorNullAudit(unittest.TestCase):
    def test_fast_anf_matches_mobius_reference(self):
        rng = random.Random(20261117)
        for bits in (4, 7, 10, 11):
            truth = [rng.randrange(2) for _ in range(1 << bits)]
            tmask = sum(v << i for i, v in enumerate(truth))
            self.assertEqual(fast_boolean_anf_stats(tmask, bits), boolean_anf_stats(truth, bits))
        with self.assertRaises(ValueError):
            fast_boolean_anf_stats(-1, 4)

    def test_gf2_kernel_and_n571_aut6_closed_witness(self):
        rows = [0b101, 0b011, 0b110, 0b101]
        kernel = gf2_left_kernel_basis(rows)
        self.assertEqual(len(kernel), 2)
        self.assertTrue(verify_gf2_kernel_basis(rows, kernel))

        # Exact AR-019 n=571 Aut6-closed tensor has rank 72 / 78 (corank 6) with verified kernel.
        curve = Curve(541, 0, 2)
        order = 571
        gen = (180, 217)
        cd = verified_curve_data(curve, order, gen)
        endo, _ = j0_endomorphism_params(curve, order, gen)
        from benchmarks.endomorphism_comparison import select_aut6_base_reps

        reps = list(select_aut6_base_reps(cd, endo, 4, 20261117 + order + 4).keys())
        closed = close_under_aut6(reps, endo, curve.p)
        details = s3_linking_matrix_details(curve, closed)
        self.assertEqual(details["pair_count"], 78)
        self.assertEqual(details["gf2_rank"], 72)
        self.assertEqual(details["corank"], 6)
        self.assertEqual(details["gf2_rank"], boolean_s3_matrix_stats(curve, closed)["gf2_rank"])

        planted = verify_planted_aut6_corank(curve, order, gen, endo)
        self.assertEqual(planted["corank"], 3)
        self.assertTrue(planted["kernel_verified"])

        sweep = audit_aut6_corank_mechanism(curve, order, gen, cd, endo, 4, list(range(20)))
        self.assertEqual(sweep["non_mult3_coranks"], 0)
        self.assertGreater(sweep["nonzero_corank_seeds"], 0)

    def test_null_model_determinism_and_guards(self):
        curve = Curve(107, 5, 2)
        cd = verified_curve_data(curve, 103, (32, 9))
        xs = select_bases(cd, 4, 20261117 + 103 + 4)["random_no_g"]
        r1 = audit_tensor_null_models(curve, xs, num_trials=20, seed=12345)
        r2 = audit_tensor_null_models(curve, xs, num_trials=20, seed=12345)
        self.assertEqual(r1, r2)
        self.assertEqual(r1["obs_gf2_rank"], 10)
        with self.assertRaises(ValueError):
            audit_tensor_null_models(curve, xs, num_trials=1, seed=12345)


if __name__ == "__main__":
    unittest.main()
