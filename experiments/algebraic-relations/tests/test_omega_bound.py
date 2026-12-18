import json
import unittest
from pathlib import Path

from benchmarks.omega_bound import bound_rows, elimination_bound, summarize
from src.curve.ops import OpCounters

ROOT = Path(__file__).resolve().parents[1]


class OmegaBoundTest(unittest.TestCase):
    def test_elimination_bound_formula(self):
        self.assertEqual(elimination_bound(10, 10, 3.0), 1000)
        self.assertEqual(elimination_bound(4, 9, 2.0), 36)
        self.assertEqual(elimination_bound(9, 4, 3.0), 4 * 4 * 9)
        self.assertAlmostEqual(elimination_bound(16, 16, 2.25), 16**2.25)

    def test_linalg_ops_excluded_from_total_field_ops(self):
        counts = OpCounters(field_mul=5, linalg_ops=1_000)
        self.assertEqual(counts.total_field_ops, 5)

    def test_ar020_bound_beats_mitm_at_every_omega(self):
        path = ROOT / "results" / "macaulay-sym-summary.jsonl"
        records = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
        rows = bound_rows(records)
        self.assertGreaterEqual(len(rows), 20)
        summary = summarize(rows, m_min=6)
        for p in ("107", "541"):
            s = summary["per_prime"][p]
            self.assertEqual(s["m_range"], [6, 13])
            for w in ("2.25", "2"):
                self.assertGreater(s["min_ratio"][w], 1.0)
                self.assertGreater(s["ratio_slope_in_m"][w], 2.0)


if __name__ == "__main__":
    unittest.main()
