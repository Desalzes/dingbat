import json
import random
import unittest
from pathlib import Path

from benchmarks.positive_control import compare_fixture, control_record, verdict_record
from src.curve.ops import OpCounters
from src.curve.tiny import Curve
from src.curves.cm_anomalous import (
    NotAnomalous,
    anomalous_curve,
    anomalous_prime_at_least,
    is_prime,
    sqrt_mod,
    verify_anomalous_order,
)
from src.solvers.modular_rank import scalar_mul
from src.solvers.smart_anomalous import (
    P2_WEIGHTS,
    P2Arith,
    formal_log_digit,
    hensel_lift_point,
    smart_anomalous_solve,
)


CONFIG = json.loads((Path(__file__).resolve().parents[1] / "configs/positive-control.json").read_text())


def _trial_prime(n: int) -> bool:
    return n >= 2 and all(n % d for d in range(2, int(n ** 0.5) + 1))


class TestAnomalousCurves(unittest.TestCase):
    def test_primality_matches_trial_division(self):
        for n in range(0, 3000):
            self.assertEqual(is_prime(n), _trial_prime(n), n)

    def test_norm_form_primes(self):
        self.assertEqual(anomalous_prime_at_least(7), (7, 3))
        self.assertEqual(anomalous_prime_at_least(1000), (1657, 47))
        self.assertEqual(anomalous_prime_at_least(7901), (8269, 105))
        for lower in (10, 100, 10_000, 1 << 20, 1 << 30):
            p, v = anomalous_prime_at_least(lower)
            self.assertTrue(is_prime(p) and p >= lower and v % 2 == 1)
            self.assertEqual(4 * p, 1 + 3 * v * v)

    def test_sqrt_mod(self):
        for p in (7, 19, 37, 1657, 8269):
            for a in range(p):
                r = sqrt_mod(a, p)
                if r is None:
                    self.assertNotEqual(pow(a, (p - 1) // 2, p), 1)
                else:
                    self.assertEqual(r * r % p, a)

    def test_explicit_count_equals_p(self):
        for p in (7, 19, 37, 127, 271, 1657):
            curve, gen, proof = anomalous_curve(p)
            self.assertEqual(curve.a, 0)
            self.assertEqual(len(curve.affine_points()) + 1, p)
            self.assertEqual(proof["explicit_count"], p)
            self.assertIsNone(scalar_mul(curve, p, gen))
            self.assertEqual(curve.rhs(gen[0]), gen[1] * gen[1] % p)

    def test_other_twists_rejected(self):
        p = 1657
        anomalous, _, _ = anomalous_curve(p)
        rejected = 0
        for b in range(1, 40):
            curve = Curve(p, 0, b)
            if len(curve.affine_points()) + 1 == p:
                continue
            with self.assertRaises(NotAnomalous):
                verify_anomalous_order(curve)
            rejected += 1
        self.assertGreater(rejected, 0)
        self.assertEqual(len(anomalous.affine_points()) + 1, p)

    def test_config_fixtures_are_anomalous(self):
        for fix in CONFIG["fixtures"]:
            self.assertEqual(fix["order"], fix["p"])
            self.assertEqual(4 * fix["p"], 1 + 3 * fix["v"] ** 2)
            curve = Curve(fix["p"], fix["a"], fix["b"])
            gen = tuple(fix["generator"])
            self.assertEqual(curve.rhs(gen[0]), gen[1] ** 2 % fix["p"])
            self.assertIsNone(scalar_mul(curve, fix["p"], gen))


class TestSmartAnomalous(unittest.TestCase):
    def test_hensel_lift_lands_on_lifted_curve(self):
        p = 1657
        curve, gen, _ = anomalous_curve(p)
        ar = P2Arith(p)
        for b2 in (curve.b, curve.b + p * 5):
            x, y = hensel_lift_point(ar, 0, b2, gen)
            self.assertEqual((x, y % p), gen)
            self.assertEqual(y * y % (p * p), (x ** 3 + b2) % (p * p))

    def test_integer_lift_is_canonical(self):
        # The CM curve y^2 = x^3 + b lifted with the same b is the canonical lift, so p * P~ lies in
        # E2 for every point and the leading digit is 0; the solver has to re-lift the curve.
        p = 1657
        curve, gen, _ = anomalous_curve(p)
        ar = P2Arith(p)
        for k in range(1, 6):
            digit, _ = formal_log_digit(ar, 0, curve.b, scalar_mul(curve, k, gen))
            self.assertEqual(digit, 0)
        # Moving only b keeps j = 0, so the lift still has CM by Z[zeta_3] and stays canonical.
        digit, _ = formal_log_digit(ar, 0, curve.b + p * 3, gen)
        self.assertEqual(digit, 0)
        # Moving a (so j != 0 mod p^2) leaves the canonical lift and the digit becomes usable.
        digit, _ = formal_log_digit(ar, p * 3, curve.b, gen)
        self.assertNotEqual(digit, 0)

    def test_recovers_every_log_on_small_curves(self):
        for p in (7, 19, 37, 127):
            curve, gen, _ = anomalous_curve(p)
            for k in range(1, p):
                res = smart_anomalous_solve(curve, p, gen, scalar_mul(curve, k, gen), seed=20261117)
                self.assertEqual(res["recovered_scalar"], k)
                self.assertTrue(res["verified"])
                self.assertEqual(scalar_mul(curve, res["recovered_scalar"], gen), scalar_mul(curve, k, gen))

    def test_recovers_seeded_logs_on_config_fixtures(self):
        rng = random.Random(20261117)
        for fix in CONFIG["fixtures"]:
            p = fix["p"]
            curve = Curve(p, fix["a"], fix["b"])
            gen = tuple(fix["generator"])
            for k in (1, p - 1, rng.randrange(2, p - 1), rng.randrange(2, p - 1)):
                target = scalar_mul(curve, k, gen)
                res = smart_anomalous_solve(curve, p, gen, target, seed=20261117)
                self.assertEqual(res["recovered_scalar"], k, (p, k))
                self.assertEqual(scalar_mul(curve, res["recovered_scalar"], gen), target)
                self.assertEqual(res["retries"], 0)

    def test_non_anomalous_control_curves_rejected(self):
        # Route fixture with #E = 7901 != p = 8017 (AR-016 ladder).
        curve = Curve(8017, 3, 5)
        gen = (2634, 3871)
        with self.assertRaises(NotAnomalous):
            smart_anomalous_solve(curve, 7901, gen, scalar_mul(curve, 5, gen), seed=1)
        with self.assertRaises(NotAnomalous):
            smart_anomalous_solve(curve, 8017, gen, scalar_mul(curve, 5, gen), seed=1)
        # A non-anomalous sextic twist over an anomalous prime, with the wrong order claimed.
        p = 1657
        anomalous, _, _ = anomalous_curve(p)
        twist = next(Curve(p, 0, b) for b in range(1, p) if len(Curve(p, 0, b).affine_points()) + 1 != p)
        x = next(x for x in range(1, p) if sqrt_mod(twist.rhs(x), p) is not None and twist.rhs(x))
        gen = (x, sqrt_mod(twist.rhs(x), p))
        self.assertIsNotNone(scalar_mul(twist, 3, gen))
        self.assertIsNotNone(scalar_mul(twist, p, gen))
        with self.assertRaises(NotAnomalous):
            smart_anomalous_solve(twist, p, gen, scalar_mul(twist, 3, gen), seed=1)
        # Direct check of the lift with the wrong curve: (p - 1) P~ does not reduce to -P.
        with self.assertRaises(NotAnomalous):
            formal_log_digit(P2Arith(p), 0, twist.b, gen)
        for ctl in CONFIG["controls"]:
            rec = control_record(ctl)
            self.assertFalse(rec["applicable"])
            self.assertEqual(rec["error"], "NotAnomalous")

    def test_accounting_weights_and_split(self):
        p = 8269
        curve, gen, _ = anomalous_curve(p)
        res = smart_anomalous_solve(curve, p, gen, scalar_mul(curve, 1234, gen), seed=20261117)
        weighted = OpCounters()
        for op, count in res["p2_raw_total"].items():
            for name, weight in P2_WEIGHTS[op].items():
                setattr(weighted, name, getattr(weighted, name) + weight * count)
        total = res["total_counts"]
        # Everything beyond the weighted mod-p^2 charges is direct digit work (Hensel, division).
        for name in ("field_sq",):
            self.assertEqual(total[name], getattr(weighted, name))
        self.assertGreaterEqual(total["field_mul"], weighted.field_mul)
        self.assertGreaterEqual(total["field_inv"], weighted.field_inv)
        self.assertGreaterEqual(total["field_add"], weighted.field_add)
        for name in ("field_add", "field_mul", "field_sq", "field_inv", "total_field_ops"):
            self.assertEqual(total[name], res["setup_counts"][name] + res["search_counts"][name])
        self.assertEqual(total["field_const_mul"], 0)
        self.assertEqual(total["total_group_ops"], 0)
        self.assertEqual(res["lift_retries"], 1)
        self.assertLessEqual(res["work_units"], 2 * p.bit_length())


class TestPositiveControlBenchmark(unittest.TestCase):
    def test_compare_fixture_small(self):
        fixture = CONFIG["fixtures"][0]
        rows = compare_fixture(fixture, CONFIG)
        solvers = {r["solver"] for r in rows}
        self.assertEqual(solvers, {"pollard_rho", "smart_anomalous"})
        self.assertEqual(len(rows), 2 * CONFIG["targets_per_curve"])
        curve = Curve(fixture["p"], fixture["a"], fixture["b"])
        gen = tuple(fixture["generator"])
        for row in rows:
            self.assertTrue(row["verified"])
            self.assertEqual(row["recovered_scalar"], row["true_scalar"])
            self.assertEqual(scalar_mul(curve, row["recovered_scalar"], gen), tuple(row["target"]))
            self.assertEqual(row["total_field_ops"], row["setup_field_ops"] + row["query_field_ops"])

    def test_verdict_rule(self):
        slopes = [dict(kind="slope", solver="smart_anomalous", search_field_ops_slope=0.05),
                  dict(kind="slope", solver="pollard_rho", search_field_ops_slope=0.45)]
        summaries = [dict(order=8269, solver="smart_anomalous", total_field_ops_mean=2000.0, vs_rho_total_ratio=0.5),
                     dict(order=8269, solver="pollard_rho", total_field_ops_mean=4000.0)]
        self.assertTrue(verdict_record(slopes, [], summaries, 7901)["harness_pass"])
        slopes[0]["search_field_ops_slope"] = 0.2
        self.assertFalse(verdict_record(slopes, [], summaries, 7901)["harness_pass"])
        slopes[0]["search_field_ops_slope"] = 0.05
        summaries[0]["vs_rho_total_ratio"] = 1.5
        self.assertFalse(verdict_record(slopes, [], summaries, 7901)["harness_pass"])


if __name__ == "__main__":
    unittest.main()
