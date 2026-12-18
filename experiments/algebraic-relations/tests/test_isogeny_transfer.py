import json
import unittest
from pathlib import Path

from benchmarks.isogeny_transfer import (
    compare_iso3_to_j0_fixture,
    compare_isogeny_scaling_fixture,
    compare_j1728_fixture,
    run_isogeny_tiny_audit,
    select_aut4_base_reps,
)
from src.baselines.pollard_rho_equiv import pollard_rho_dp_solve
from src.curve.tiny import Curve
from src.solvers.endomorphism import (
    IndexCalculusAut4Solver,
    canonicalize_point,
    j1728_endomorphism_params,
)
from src.solvers.isogeny import (
    Iso3IndexCalculusSolver,
    find_rational_2_isogeny_roots,
    find_rational_3_isogeny_roots,
    iso3_pollard_rho_solve,
    iso3_to_j0_dp_aut6_solve,
    isogeny_walk_3,
    velu_2_isogeny,
    velu_3_isogeny,
    verified_subgroup_data,
    verify_dual_3_isogeny,
    verify_isogeny_homomorphism,
)
from src.solvers.modular_rank import scalar_mul


CONFIG = json.loads((Path(__file__).resolve().parents[1] / "configs/isogeny-transfer.json").read_text())


class TestJ1728Aut4(unittest.TestCase):
    def test_j1728_params_guards_and_orbits(self):
        with self.assertRaises(ValueError):
            j1728_endomorphism_params(Curve(8017, 3, 5), 7901, (2634, 3871))
        with self.assertRaises(ValueError):
            j1728_endomorphism_params(Curve(103, 0, 5), 97, (36, 38))
        with self.assertRaises(ValueError):
            j1728_endomorphism_params(Curve(11, 1, 0), 3, (0, 0))

        # Test both cofactor=2 and cofactor=4 fixtures.
        for idx in (0, 3):
            fix = CONFIG["j1728_fixtures"][idx]
            curve = Curve(fix["p"], fix["a"], fix["b"])
            order = fix["order"]
            g = tuple(fix["generator"])
            sub = verified_subgroup_data(curve, order, g, expected_cofactor=fix["cofactor"])
            self.assertEqual(sub.cofactor, fix["cofactor"])

            endo, _ = j1728_endomorphism_params(curve, order, g)
            self.assertEqual((endo.imag_unit * endo.imag_unit + 1) % curve.p, 0)
            self.assertEqual((endo.lam * endo.lam + 1) % order, 0)

            for k in (1, 7, order - 1):
                pt = scalar_mul(curve, k, g)
                orbit = {
                    pt,
                    (pt[0], curve.p - pt[1]),
                    ((-pt[0]) % curve.p, (endo.imag_unit * pt[1]) % curve.p),
                    ((-pt[0]) % curve.p, (-endo.imag_unit * pt[1]) % curve.p),
                }
                self.assertEqual(len(orbit), 4)
                canons = set()
                for member in orbit:
                    cp, u = canonicalize_point(member, curve.p, order, "aut4", endo)
                    self.assertEqual(scalar_mul(curve, u, member), cp)
                    canons.add(cp)
                self.assertEqual(len(canons), 1)

    def test_aut4_solvers_recover_edge_scalars(self):
        fix = CONFIG["j1728_fixtures"][0]  # p=229, cofactor=2, n=113
        curve = Curve(fix["p"], fix["a"], fix["b"])
        order = fix["order"]
        g = tuple(fix["generator"])
        sub = verified_subgroup_data(curve, order, g, expected_cofactor=2)
        endo, _ = j1728_endomorphism_params(curve, order, g)
        base_reps = select_aut4_base_reps(sub, endo, fix["base_size"], seed=77)
        solver = IndexCalculusAut4Solver(curve, order, g, base_reps, endo)
        pre = solver.precompute(seed=77)
        self.assertTrue(pre["verified_base_logs"])

        for k in (1, 2, order - 1):
            q = scalar_mul(curve, k, g)
            for mode in ("vanilla", "neg", "aut4"):
                res = pollard_rho_dp_solve(
                    curve, order, g, q, mode=mode, seed=40 + k,
                    endo=endo if mode == "aut4" else None,
                )
                self.assertEqual(res["recovered_scalar"], k)
            ic_res = solver.solve_target(q, seed=40 + k)
            self.assertEqual(ic_res["recovered_scalar"], k)


class TestVeluIsogenies(unittest.TestCase):
    def test_velu_2_and_3_homomorphism_and_dual(self):
        # Degree-2 isogeny on j=1728 cofactor=2 curve preserves subgroup order.
        fix2 = CONFIG["j1728_fixtures"][0]
        c2 = Curve(fix2["p"], fix2["a"], fix2["b"])
        roots2 = find_rational_2_isogeny_roots(c2)
        self.assertEqual(roots2, [0])
        cod2, phi2 = velu_2_isogeny(c2, 0)
        g2 = tuple(fix2["generator"])
        verified_subgroup_data(cod2, fix2["order"], phi2.eval_point(g2), expected_cofactor=2)

        # Exhaustive degree-3 homomorphism, dual isogeny, and S3 invariance on tiny curves.
        for fix in CONFIG["isogeny_tiny_fixtures"]:
            audit = run_isogeny_tiny_audit(fix)
            self.assertEqual(audit["invariance_checks_passed"], fix["max_base_size"])
            self.assertEqual(audit["homomorphism_pairs_checked"], fix["order"] ** 2)

        # Non-backtracking 3-isogeny walk on p=8089, n=8233 preserves order and homomorphism.
        fix_j0 = CONFIG["isogeny_to_j0_fixtures"][1]
        c_walk = Curve(fix_j0["p"], fix_j0["a"], fix_j0["b"])
        walk = isogeny_walk_3(c_walk, steps=2, first_x0=fix_j0["kernel_x"])
        self.assertEqual(walk.degree, 9)
        g_w = tuple(fix_j0["generator"])
        p_a = scalar_mul(c_walk, 7, g_w)
        p_b = scalar_mul(c_walk, 13, g_w)
        self.assertEqual(
            walk.eval_point(c_walk.add(p_a, p_b)),
            walk.codomain.add(walk.eval_point(p_a), walk.eval_point(p_b)),
        )
        verify_dual_3_isogeny(c_walk, fix_j0["kernel_x"], g_w)

    def test_isogeny_transfer_solvers_and_determinism(self):
        fix = CONFIG["isogeny_scaling_fixtures"][0]  # p=109, n=127
        curve = Curve(fix["p"], fix["a"], fix["b"])
        order = fix["order"]
        g = tuple(fix["generator"])
        x0 = fix["kernel_x"]
        self.assertIn(x0, find_rational_3_isogeny_roots(curve))

        iso_ic = Iso3IndexCalculusSolver(
            curve, order, g, base_size=fix["base_size"], mode="pair_table", seed=99, x0=x0
        )
        pre = iso_ic.precompute(seed=99)
        self.assertTrue(pre["verified_base_logs"])

        for k in (1, 5, order - 1):
            q = scalar_mul(curve, k, g)
            self.assertEqual(iso3_pollard_rho_solve(curve, order, g, q, seed=10 + k)["recovered_scalar"], k)
            self.assertEqual(iso_ic.solve_target(q, seed=10 + k)["recovered_scalar"], k)

        # Non-j0 -> j0 3-isogeny transfer into dp_aut6.
        fix_j0 = CONFIG["isogeny_to_j0_fixtures"][0]  # p=541, n=571
        cj0 = Curve(fix_j0["p"], fix_j0["a"], fix_j0["b"])
        gj0 = tuple(fix_j0["generator"])
        qj0 = scalar_mul(cj0, 173, gj0)
        res_j0 = iso3_to_j0_dp_aut6_solve(
            cj0, fix_j0["order"], gj0, qj0, seed=55, x0=fix_j0["kernel_x"]
        )
        self.assertEqual(res_j0["recovered_scalar"], 173)
        self.assertEqual(res_j0["codomain"][0], 0)

        # Determinism checks across all benchmark helpers.
        e1, a1, r1 = compare_j1728_fixture(CONFIG["j1728_fixtures"][0], CONFIG, True, False)
        e2, a2, r2 = compare_j1728_fixture(CONFIG["j1728_fixtures"][0], CONFIG, True, False)
        self.assertEqual((e1, a1, r1), (e2, a2, r2))

        d1, i1, s1 = compare_isogeny_scaling_fixture(fix, CONFIG, False)
        d2, i2, s2 = compare_isogeny_scaling_fixture(fix, CONFIG, False)
        self.assertEqual((d1, i1, s1), (d2, i2, s2))

        j1 = compare_iso3_to_j0_fixture(fix_j0, CONFIG, False)
        j2 = compare_iso3_to_j0_fixture(fix_j0, CONFIG, False)
        self.assertEqual(j1, j2)
