import json
import unittest
from pathlib import Path

from benchmarks.boolean_tensor_audit import audit_circuit_treewidth, compare_fixture
from src.algebra.semaev import s3
from src.curve.tiny import Curve
from src.solvers.boolean_tensor import (
    Tensor3PointSolver,
    build_add_mod_p_circuit,
    build_mul_mod_p_circuit,
    build_s3_slice_circuit,
    contract_boolean_tensor,
)
from src.solvers.modular_rank import scalar_mul

CONFIG = json.loads((Path(__file__).resolve().parents[1] / "configs/ecdlp-comparison.json").read_text())


class TestBooleanTensor(unittest.TestCase):
    def test_boolean_circuits_match_modular_arithmetic_and_s3(self):
        for p in (5, 11):
            w = p.bit_length()
            add_circ, axs, ays, aout = build_add_mod_p_circuit(p)
            mul_circ, mxs, mys, mout = build_mul_mod_p_circuit(p)
            s3_circ, sx1, sx2, sz = build_s3_slice_circuit(p, 1, 2, 1)
            for x in range(p):
                for y in range(p):
                    add_vals = add_circ.evaluate(
                        {**{axs[i]: (x >> i) & 1 for i in range(w)},
                         **{ays[i]: (y >> i) & 1 for i in range(w)}}
                    )
                    self.assertEqual(sum(add_vals[aout[i]] << i for i in range(w)), (x + y) % p)

                    mul_vals = mul_circ.evaluate(
                        {**{mxs[i]: (x >> i) & 1 for i in range(w)},
                         **{mys[i]: (y >> i) & 1 for i in range(w)}}
                    )
                    self.assertEqual(sum(mul_vals[mout[i]] << i for i in range(w)), (x * y) % p)

                    s3_vals = s3_circ.evaluate(
                        {**{sx1[i]: (x >> i) & 1 for i in range(w)},
                         **{sx2[i]: (y >> i) & 1 for i in range(w)}}
                    )
                    self.assertEqual(s3_vals[sz], int(s3(p, 1, 2, x, y, 1) == 0))

    def test_exact_tensor_contraction_on_p5_matches_s3_zeros(self):
        circ, x1, x2, z = build_s3_slice_circuit(5, 0, 1, 2)
        rows, info = contract_boolean_tensor(circ, [z], [*x1, *x2], pinned={z: 1})
        got = {
            (sum(r[i] << i for i in range(3)), sum(r[3 + i] << i for i in range(3)))
            for r in rows
        }
        got_fp = {(a, b) for a, b in got if a < 5 and b < 5}
        expected_fp = {(a, b) for a in range(5) for b in range(5) if s3(5, 0, 1, a, b, 2) == 0}
        self.assertEqual(got_fp, expected_fp)
        self.assertGreater(info["peak_table_rows"], 0)

    def test_treewidth_grows_linearly_for_mul_and_s3_unlike_add(self):
        rows = audit_circuit_treewidth((5, 11, 17, 31))
        add_tw = [r["treewidth"] for r in rows if r["circuit"] == "add_mod_p"]
        mul_tw = [r["treewidth"] for r in rows if r["circuit"] == "mul_mod_p"]
        s3_tw = [r["treewidth"] for r in rows if r["circuit"] == "s3_zero_slice"]
        self.assertLessEqual(max(add_tw), 8)
        self.assertGreater(mul_tw[-1], mul_tw[0])
        self.assertGreater(s3_tw[-1], s3_tw[0])
        # Contraction peak 2^tw exceeds p^2 brute force for S3 at every tested prime.
        for r in rows:
            if r["circuit"] == "s3_zero_slice":
                self.assertGreater(r["peak_tensor_entries"], r["p"] ** 2)

    def test_tensor3_solver_recovers_verified_logs(self):
        out = compare_fixture(CONFIG["fixtures"][0], CONFIG, profile=False)
        self.assertEqual(len(out["precomputes"]), 2)
        self.assertTrue(all(r["verified"] for r in out["queries"]))
        # Reject non-prime orders cleanly.
        with self.assertRaises(ValueError):
            Tensor3PointSolver(Curve(7, -1, 0), 8, (0, 0), {0: (0, 0)})
        # Verify scalar_mul check on recovered target scalar.
        c = Curve(CONFIG["fixtures"][0]["p"], CONFIG["fixtures"][0]["a"], CONFIG["fixtures"][0]["b"])
        g = tuple(CONFIG["fixtures"][0]["generator"])
        for r in out["queries"]:
            self.assertEqual(scalar_mul(c, r["recovered_scalar"], g), scalar_mul(c, r["true_scalar"], g))
