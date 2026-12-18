import json
import unittest
from pathlib import Path

from benchmarks.endomorphism_comparison import compare_fixture, select_aut6_base_reps
from src.baselines.pollard_rho_equiv import pollard_rho_dp_solve
from src.curve.tiny import Curve
from src.relations.rank_validation import verified_curve_data
from src.solvers.endomorphism import (
    IndexCalculusAut6Solver,
    canonicalize_point,
    j0_endomorphism_params,
    tonelli_shanks,
)
from src.solvers.modular_rank import scalar_mul


CONFIG = json.loads((Path(__file__).resolve().parents[1] / "configs/endomorphism.json").read_text())


class TestEndomorphism(unittest.TestCase):
    def test_tonelli_shanks_and_family_guards(self):
        for mod in (97, 571, 1951, 8191):
            r = tonelli_shanks(-3, mod)
            self.assertEqual((r * r + 3) % mod, 0)
        with self.assertRaises(ValueError):
            j0_endomorphism_params(Curve(8017, 3, 5), 7901, (2634, 3871))
        with self.assertRaises(ValueError):
            j0_endomorphism_params(Curve(11, 0, 2), 12, (2, 1))

    def test_aut6_orbits_and_eigenvalues(self):
        fix = CONFIG["j0_fixtures"][1]  # p=541, n=571
        curve = Curve(fix["p"], fix["a"], fix["b"])
        order = fix["order"]
        g = tuple(fix["generator"])
        endo, _ = j0_endomorphism_params(curve, order, g)
        self.assertEqual(pow(endo.omega, 3, curve.p), 1)
        self.assertNotEqual(endo.omega, 1)
        self.assertEqual((endo.lam**2 + endo.lam + 1) % order, 0)

        for k in (1, 7, 42, order - 1):
            pt = scalar_mul(curve, k, g)
            orbit = {
                pt,
                (pt[0], curve.p - pt[1]),
                ((endo.omega * pt[0]) % curve.p, pt[1]),
                ((endo.omega * pt[0]) % curve.p, curve.p - pt[1]),
                ((endo.omega**2 * pt[0]) % curve.p, pt[1]),
                ((endo.omega**2 * pt[0]) % curve.p, curve.p - pt[1]),
            }
            self.assertEqual(len(orbit), 6)
            canons = set()
            for member in orbit:
                cp, u = canonicalize_point(member, curve.p, order, "aut6", endo)
                self.assertEqual(scalar_mul(curve, u, member), cp)
                canons.add(cp)
            self.assertEqual(len(canons), 1)

    def test_all_equivalence_solvers_recover_edge_scalars(self):
        fix = CONFIG["j0_fixtures"][0]  # p=103, n=97
        curve = Curve(fix["p"], fix["a"], fix["b"])
        order = fix["order"]
        g = tuple(fix["generator"])
        data = verified_curve_data(curve, order, g)
        endo, _ = j0_endomorphism_params(curve, order, g)
        base_reps = select_aut6_base_reps(data, endo, fix["base_size"], seed=123)
        ic_aut6 = IndexCalculusAut6Solver(curve, order, g, base_reps, endo)
        pre = ic_aut6.precompute(seed=123)
        self.assertTrue(pre["verified_base_logs"])

        for k in (1, 2, order - 1):
            q = scalar_mul(curve, k, g)
            for mode in ("vanilla", "neg", "aut6"):
                res = pollard_rho_dp_solve(
                    curve, order, g, q, mode=mode, seed=50 + k,
                    endo=endo if mode == "aut6" else None,
                )
                self.assertEqual(res["recovered_scalar"], k)
            ic_res = ic_aut6.solve_target(q, seed=50 + k)
            self.assertEqual(ic_res["recovered_scalar"], k)

    def test_benchmark_determinism_on_j0_and_general_control(self):
        fix_j0 = CONFIG["j0_fixtures"][0]
        e1, a1, r1 = compare_fixture(fix_j0, CONFIG, is_j0=True, profile=False)
        e2, a2, r2 = compare_fixture(fix_j0, CONFIG, is_j0=True, profile=False)
        self.assertEqual((e1, a1, r1), (e2, a2, r2))
        self.assertEqual(len(r1), 4 * CONFIG["targets_per_curve"])
        self.assertTrue(all(r["verified"] for r in r1))

        fix_gen = CONFIG["general_controls"][0]
        eg, ag, rg = compare_fixture(fix_gen, CONFIG, is_j0=False, profile=False)
        self.assertIsNone(eg)
        self.assertIsNone(ag)
        self.assertEqual(len(rg), 2 * CONFIG["targets_per_curve"])
        self.assertTrue(all(r["verified"] for r in rg))
