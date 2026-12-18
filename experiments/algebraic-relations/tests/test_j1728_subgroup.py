import json
import unittest
from pathlib import Path

from benchmarks.j1728_subgroup_comparison import compare_fixture
from src.curve.tiny import Curve
from src.solvers.endomorphism import canonicalize_point, j1728_endomorphism_params
from src.solvers.j1728_subgroup import verified_subgroup_data
from src.solvers.modular_rank import scalar_mul

CONFIG = json.loads((Path(__file__).resolve().parents[1] / "configs/j1728-subgroup.json").read_text())


class TestJ1728Subgroup(unittest.TestCase):
    def test_j1728_family_restrictions_and_eigenvalue(self):
        # Non-j=1728 (b != 0) rejected.
        with self.assertRaisesRegex(ValueError, "b == 0"):
            j1728_endomorphism_params(Curve(101, 2, 1), 41, (70, 89))
        # p == 3 (mod 4) rejected.
        with self.assertRaisesRegex(ValueError, "p == 1"):
            j1728_endomorphism_params(Curve(103, 2, 0), 104, (0, 0))
        # Non-subgroup point (cofactor element (0, 0) of order 2) rejected.
        with self.assertRaisesRegex(ValueError, "subgroup order"):
            j1728_endomorphism_params(Curve(101, 2, 0), 41, (0, 0))

        for fixture in CONFIG["fixtures"][:3]:
            c = Curve(fixture["p"], fixture["a"], fixture["b"])
            q = fixture["subgroup_order"]
            g = tuple(fixture["generator"])
            endo, _ = j1728_endomorphism_params(c, q, g)
            self.assertEqual((endo.i_fp * endo.i_fp) % c.p, c.p - 1)
            self.assertEqual((endo.lam * endo.lam) % q, q - 1)
            psi_g = ((-g[0]) % c.p, (endo.i_fp * g[1]) % c.p)
            self.assertEqual(scalar_mul(c, endo.lam, g), psi_g)
            # Every orbit has size 4 and shares one canonical rep.
            orbit = [g, psi_g, (g[0], (-g[1]) % c.p), (psi_g[0], (-psi_g[1]) % c.p)]
            reps = {canonicalize_point(pt, c.p, q, "aut4", endo)[0] for pt in orbit}
            self.assertEqual(len(reps), 1)
            for pt in orbit:
                cp, u = canonicalize_point(pt, c.p, q, "aut4", endo)
                self.assertEqual(scalar_mul(c, u, pt), cp)

    def test_cofactor_subgroup_order_and_solvers_on_smallest_fixtures(self):
        for fixture in CONFIG["fixtures"][:2]:
            c = Curve(fixture["p"], fixture["a"], fixture["b"])
            sg = verified_subgroup_data(
                c, fixture["full_order"], fixture["cofactor"], fixture["subgroup_order"], tuple(fixture["generator"])
            )
            self.assertEqual(len(sg["points"]), fixture["subgroup_order"] - 1)
            # Confirm 2-torsion point (0, 0) is excluded from the odd-order subgroup.
            self.assertNotIn((0, 0), sg["points"])
            bundle = compare_fixture(fixture, CONFIG, profile=False)
            self.assertEqual(len(bundle["rows"]), CONFIG["targets_per_curve"] * 4)
            self.assertTrue(all(r["verified"] for r in bundle["rows"]))
            self.assertTrue(all(r["recovered_scalar"] == r["true_scalar"] for r in bundle["rows"]))
