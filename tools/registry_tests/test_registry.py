import csv
import hashlib
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from experiment_registry.core import (
    artifact_entry, check_initialized, compare, finish_run, get_run, initialize, json_canonical,
    list_runs, load_trials, open_db, register, seed_historical, verify,
)


class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.db = open_db(self.root / "experiments" / "registry.sqlite")
        self.addCleanup(self.db.close)
        initialize(self.db)
        self.base = dict(study="phase5", variant="2/mixed", width_bits=16,
                         target_set_id="holdout-A", budget_value=6500,
                         budget_unit="total_group_ops", memory_cap_records=128,
                         dp_bits=2, backend="python-secp256k1", config={"x": 2, "a": [1, 2]})

    def test_init_idempotent(self):
        initialize(self.db)
        self.assertEqual(self.db.execute("SELECT version FROM registry_schema").fetchone()[0], 1)

    def test_canonical_json_hash_order(self):
        self.assertEqual(json_canonical({"b": 1, "a": 2}), json_canonical({"a": 2, "b": 1}))

    def test_summary_register(self):
        rec = {**self.base, "run_id": "r1", "trial_count": 100, "solved_count": 75}
        self.assertEqual(register(self.db, rec, root=self.root), "r1")
        run = get_run(self.db, "r1")
        self.assertEqual(run["metrics"]["success_rate"], .75)
        self.assertEqual(run["config"]["x"], 2)
        self.assertEqual(len(run["config_sha256"]), 64)

    def test_duplicate_run_atomic(self):
        rec = {**self.base, "run_id": "same"}
        register(self.db, rec, root=self.root)
        with self.assertRaises(sqlite3.IntegrityError):
            register(self.db, rec, root=self.root)
        self.assertEqual(len(list_runs(self.db)), 1)

    def test_bad_counts_rejected(self):
        with self.assertRaises(ValueError):
            register(self.db, {**self.base, "trial_count": 5, "solved_count": 6}, root=self.root)
        with self.assertRaises(ValueError):
            register(self.db, {**self.base, "trial_count": True}, root=self.root)

    def test_csv_import_filtered_and_no_secrets_in_trial_db(self):
        csv_path = self.root / "run.csv"
        with csv_path.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["trial_id", "variant", "solved", "ops", "secret"])
            w.writeheader()
            w.writerow(dict(trial_id="a", variant="3W", solved="true", ops="140", secret="sensitive-secret"))
            w.writerow(dict(trial_id="b", variant="3W", solved="false", ops="200", secret="sensitive-secret"))
            w.writerow(dict(trial_id="a", variant="2W", solved="false", ops="300", secret="other-secret"))
        trials = load_trials(csv_path, id_col="trial_id", solved_col="solved", ops_col="ops",
                             variant_col="variant", filter_variant="3W")
        rec = {**self.base, "run_id": "csv1"}
        register(self.db, rec, root=self.root, artifacts=[(str(csv_path), "raw-trials-csv")], trials=trials)
        r = get_run(self.db, "csv1")
        self.assertEqual((r["trial_count"], r["solved_count"], r["trial_rows"]), (2, 1, 2))
        self.assertEqual(r["metrics"]["mean_ops_success_only"], 140)
        self.assertEqual(r["metrics"]["mean_ops_all_runs_including_failures"], 170)
        self.assertNotIn("sensitive-secret", str(self.db.execute("SELECT * FROM trials").fetchall()))
        self.assertTrue(verify(self.db, root=self.root)["ok"])
        csv_path.write_text("tampered")
        self.assertEqual(verify(self.db, root=self.root)["artifact_problems"][0]["error"], "modified")

    def test_invalid_csv_value(self):
        path = self.root / "x.csv"
        path.write_text("trial_id,solved,ops\na,maybe,12\n")
        with self.assertRaisesRegex(ValueError, "line 2"):
            load_trials(path, id_col="trial_id", solved_col="solved", ops_col="ops")

    def test_duplicate_trial_id(self):
        path = self.root / "x.csv"
        path.write_text("trial_id,solved\na,1\na,0\n")
        with self.assertRaisesRegex(ValueError, "duplicate"):
            load_trials(path, id_col="trial_id", solved_col="solved")

    def test_nan_rejected(self):
        path = self.root / "x.csv"
        path.write_text("trial_id,solved,ops\na,1,nan\n")
        with self.assertRaisesRegex(ValueError, "finite"):
            load_trials(path, id_col="trial_id", solved_col="solved", ops_col="ops")

    def test_no_summary_counts_with_trials(self):
        with self.assertRaisesRegex(ValueError, "summary counts"):
            register(self.db, {**self.base, "trial_count": 1}, root=self.root, trials=[("x",1,1,1)])

    def test_compare_requirements(self):
        register(self.db, {**self.base, "run_id": "a", "trial_count": 10, "solved_count": 8}, root=self.root)
        register(self.db, {**self.base, "run_id": "b", "variant": "3W", "trial_count": 10, "solved_count": 10}, root=self.root)
        c = compare(self.db, "a", "b")
        self.assertAlmostEqual(c["delta_success_rate_b_minus_a"], .2)
        self.assertIn("summary-only", " ".join(c["warnings"]))
        register(self.db, {**self.base, "run_id": "wrong", "target_set_id": "other",
                           "trial_count": 10, "solved_count": 10}, root=self.root)
        with self.assertRaisesRegex(ValueError, "target_set_id"):
            compare(self.db, "a", "wrong")

    def test_paired_comparison(self):
        a = [("a", 1, 100, 1.0), ("b", 0, 120, 2.0), ("c", 1, 140, 3.0)]
        b = [("a", 1, 80, 1.0), ("b", 1, 115, 2.0), ("c", 1, 90, 3.0)]
        register(self.db, {**self.base, "run_id": "a"}, root=self.root, trials=a)
        register(self.db, {**self.base, "run_id": "b", "variant": "3W"}, root=self.root, trials=b)
        c = compare(self.db, "a", "b")
        self.assertEqual(c["paired"]["b_only_solved"], 1)
        self.assertEqual(c["paired"]["a_only_solved"], 0)
        self.assertAlmostEqual(c["paired"]["mean_ops_saved_a_minus_b_among_joint_successes"], 35)

    def test_missing_file(self):
        p = self.root / "artifact.txt"
        p.write_text("report")
        register(self.db, {**self.base, "run_id": "r"}, root=self.root, artifacts=[(p, "report")])
        p.unlink()
        self.assertFalse(verify(self.db, root=self.root)["ok"])

    def test_corrupt_config_hash(self):
        register(self.db, {**self.base, "run_id": "r"}, root=self.root)
        with self.db:
            self.db.execute("UPDATE runs SET config_sha256='bad' WHERE run_id='r'")
        self.assertEqual(verify(self.db, root=self.root)["config_hash_errors"], ["r"])

    def test_finish_run(self):
        register(self.db, {**self.base, "run_id": "working", "status": "running"}, root=self.root)
        data = [("trial-01", 1, 21, 0.3), ("trial-02", 0, 30, 0.5)]
        result = finish_run(self.db, "working", root=self.root, trials=data)
        self.assertEqual(result["status"], "completed")
        self.assertEqual((result["trial_count"], result["solved_count"]), (2, 1))
        with self.assertRaisesRegex(ValueError, "terminal status"):
            finish_run(self.db, "working", root=self.root)

    def test_finish_cannot_convert_historical_to_executed(self):
        rec = {**self.base, "run_id": "hist", "status": "planned", "provenance": "historical_report"}
        register(self.db, rec, root=self.root)
        with self.assertRaisesRegex(ValueError, "Historical"):
            finish_run(self.db, "hist", root=self.root)

    def test_catalog_seed_idempotency(self):
        catalog = Path(__file__).parent.parent / "experiment_registry" / "catalog" / "phase4_historical.json"
        seeded = seed_historical(self.db, catalog=catalog, root=self.root)
        self.assertEqual(len(seeded["added"]), 8)
        self.assertEqual(len(seed_historical(self.db, catalog=catalog, root=self.root)["already_present"]), 8)
        x = compare(self.db, "hist-p4-12-2mixed", "hist-p4-12-3wmixed")
        self.assertAlmostEqual(x["delta_success_rate_b_minus_a"], .10)
        self.assertEqual(x["n"], 500)
        self.assertEqual(get_run(self.db, "hist-p4-16-4even")["solved_count"], 220)


if __name__ == "__main__":
    unittest.main()
