"""SQLite-backed experiment metadata. No cryptographic secrets or trial key material are stored."""
from __future__ import annotations

import csv
import hashlib
import json
import os
import sqlite3
import statistics
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCHEMA_VERSION = 1
STATUSES = {"planned", "running", "completed", "failed", "aborted"}
PROVENANCE = {"executed", "historical_report", "external_report"}


def json_canonical(data: Any) -> str:
    return json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def checksum(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def open_db(path: str | Path) -> sqlite3.Connection:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(str(path), timeout=30)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA busy_timeout=30000")
    return db


def initialize(db: sqlite3.Connection) -> None:
    with db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS registry_schema (
            version INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS runs (
            run_id TEXT PRIMARY KEY,
            recorded_at TEXT NOT NULL,
            study TEXT NOT NULL,
            variant TEXT NOT NULL,
            status TEXT NOT NULL CHECK (status IN ('planned','running','completed','failed','aborted')),
            provenance TEXT NOT NULL CHECK (provenance IN ('executed','historical_report','external_report')),
            source_ref TEXT,
            target_set_id TEXT,
            width_bits INTEGER CHECK(width_bits IS NULL OR width_bits > 0),
            seed TEXT,
            budget_value REAL CHECK(budget_value IS NULL OR budget_value >= 0),
            budget_unit TEXT,
            dp_bits INTEGER CHECK(dp_bits IS NULL OR dp_bits >= 0),
            memory_cap_records INTEGER CHECK(memory_cap_records IS NULL OR memory_cap_records > 0),
            backend TEXT,
            git_commit TEXT,
            git_dirty INTEGER CHECK(git_dirty IN (0,1) OR git_dirty IS NULL),
            command TEXT,
            config_json TEXT NOT NULL,
            config_sha256 TEXT NOT NULL,
            trial_count INTEGER CHECK(trial_count IS NULL OR trial_count >= 0),
            solved_count INTEGER CHECK(solved_count IS NULL OR solved_count >= 0),
            metrics_json TEXT NOT NULL,
            notes TEXT,
            CHECK(solved_count IS NULL OR trial_count IS NOT NULL),
            CHECK(solved_count IS NULL OR solved_count <= trial_count)
        );
        CREATE INDEX IF NOT EXISTS runs_study ON runs(study, width_bits, recorded_at);
        CREATE INDEX IF NOT EXISTS runs_target_set ON runs(target_set_id);
        CREATE TABLE IF NOT EXISTS artifacts (
            run_id TEXT NOT NULL REFERENCES runs(run_id) ON DELETE CASCADE,
            path TEXT NOT NULL,
            kind TEXT NOT NULL,
            sha256 TEXT NOT NULL,
            size_bytes INTEGER NOT NULL,
            PRIMARY KEY(run_id, path)
        );
        CREATE TABLE IF NOT EXISTS trials (
            run_id TEXT NOT NULL REFERENCES runs(run_id) ON DELETE CASCADE,
            trial_id TEXT NOT NULL,
            solved INTEGER NOT NULL CHECK(solved IN (0,1)),
            total_ops REAL,
            elapsed_ms REAL,
            PRIMARY KEY(run_id, trial_id)
        );
        CREATE INDEX IF NOT EXISTS trials_run ON trials(run_id);
        """)
        found = [r["version"] for r in db.execute("SELECT version FROM registry_schema").fetchall()]
        if not found:
            db.execute("INSERT INTO registry_schema(version) VALUES (?)", (SCHEMA_VERSION,))
        elif found != [SCHEMA_VERSION]:
            raise RuntimeError(f"Incompatible registry schema: {found}; expected {SCHEMA_VERSION}")


def check_initialized(db: sqlite3.Connection) -> None:
    try:
        row = db.execute("SELECT version FROM registry_schema").fetchone()
    except sqlite3.OperationalError as exc:
        raise ValueError("Database is not initialized; run 'init' first") from exc
    if row is None or row[0] != SCHEMA_VERSION:
        raise ValueError(f"Unknown registry schema version: {row[0] if row else None}")


def parse_bool(value: str) -> int:
    v = value.strip().lower()
    if v in {"1", "true", "t", "yes", "y", "success", "solved", "verified"}:
        return 1
    if v in {"0", "false", "f", "no", "n", "fail", "failed", "unsolved", "timeout"}:
        return 0
    raise ValueError(f"Invalid solved value: {value!r}")


def parse_nonnegative_float(value: str | None, label: str) -> float | None:
    if value is None or str(value).strip() == "":
        return None
    n = float(value)
    if not (float("-inf") < n < float("inf")) or n < 0:
        raise ValueError(f"{label} must be a finite nonnegative number")
    return n


def load_trials(path: Path, *, id_col: str, solved_col: str, ops_col: str | None = None,
                ms_col: str | None = None, variant_col: str | None = None,
                filter_variant: str | None = None) -> list[tuple[str, int, float | None, float | None]]:
    if filter_variant is not None and variant_col is None:
        raise ValueError("--filter-variant requires --variant-col")
    results = []
    seen = set()
    with path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        required = [id_col, solved_col] + ([ops_col] if ops_col else []) + ([ms_col] if ms_col else []) + ([variant_col] if variant_col else [])
        if not reader.fieldnames or any(key not in reader.fieldnames for key in required):
            raise ValueError(f"CSV missing required columns {required}; found {reader.fieldnames}")
        for line, row in enumerate(reader, start=2):
            if filter_variant is not None and row[variant_col] != filter_variant:
                continue
            trial_id = (row[id_col] or "").strip()
            if not trial_id or trial_id in seen:
                raise ValueError(f"CSV line {line}: missing/duplicate trial ID {trial_id!r}")
            seen.add(trial_id)
            try:
                solved = parse_bool(row[solved_col] or "")
                ops = parse_nonnegative_float(row[ops_col], "operations") if ops_col else None
                ms = parse_nonnegative_float(row[ms_col], "elapsed_ms") if ms_col else None
            except (ValueError, TypeError) as exc:
                raise ValueError(f"CSV line {line}: {exc}") from exc
            results.append((trial_id, solved, ops, ms))
    if not results:
        raise ValueError("CSV selection produced zero trial rows")
    return results


def summarize_trials(trials: list[tuple[str, int, float | None, float | None]]) -> dict:
    successes = [t for t in trials if t[1] == 1]
    all_ops = [t[2] for t in trials if t[2] is not None]
    successful_ops = [t[2] for t in successes if t[2] is not None]
    successful_ms = [t[3] for t in successes if t[3] is not None]
    metrics = {"success_rate": len(successes) / len(trials), "ops_metric_boundary": "total_ops_as_supplied"}
    # Never label failure-censored averages as expected successful-solve cost.
    if all_ops:
        metrics["mean_ops_all_runs_including_failures"] = statistics.fmean(all_ops)
        metrics["ops_observed_rows"] = len(all_ops)
    if successful_ops:
        metrics["mean_ops_success_only"] = statistics.fmean(successful_ops)
        metrics["median_ops_success_only"] = statistics.median(successful_ops)
    if successful_ms:
        metrics["median_ms_success_only"] = statistics.median(successful_ms)
    return metrics


def artifact_entry(path: str | Path, *, kind: str, root: Path) -> tuple[str, str, str, int]:
    p = Path(path).expanduser().resolve(strict=True)
    if not p.is_file():
        raise ValueError(f"Artifact is not a file: {p}")
    try:
        display_path = str(p.relative_to(root.resolve()))
    except ValueError:
        display_path = str(p)
    return display_path, kind, checksum(p), p.stat().st_size


def register(db: sqlite3.Connection, record: dict[str, Any], *, root: Path,
             artifacts: list[tuple[str, str]] | None = None,
             trials: list[tuple[str, int, float | None, float | None]] | None = None) -> str:
    check_initialized(db)
    run_id = record.get("run_id") or str(uuid.uuid4())
    if not isinstance(run_id, str) or not run_id or len(run_id) > 128:
        raise ValueError("Invalid run_id")
    study, variant = record.get("study"), record.get("variant")
    if not isinstance(study, str) or not study.strip() or not isinstance(variant, str) or not variant.strip():
        raise ValueError("study and variant are required")
    status = record.get("status", "completed")
    provenance = record.get("provenance", "executed")
    if status not in STATUSES or provenance not in PROVENANCE:
        raise ValueError("Invalid status or provenance")
    config = record.get("config", {})
    if not isinstance(config, dict):
        raise ValueError("config must be a JSON object")
    cfg = json_canonical(config)
    config_hash = hashlib.sha256(cfg.encode("utf-8")).hexdigest()
    trial_count, solved_count = record.get("trial_count"), record.get("solved_count")
    if trials is not None:
        if trial_count is not None or solved_count is not None:
            raise ValueError("Do not provide summary counts when importing trial-level CSV")
        trial_count = len(trials)
        solved_count = sum(x[1] for x in trials)
    for v, name in [(trial_count, "trial_count"), (solved_count, "solved_count")]:
        if v is not None and (type(v) is not int or v < 0):
            raise ValueError(f"{name} must be a nonnegative integer")
    if solved_count is not None and (trial_count is None or solved_count > trial_count):
        raise ValueError("solved_count cannot exceed trial_count")
    metrics = dict(record.get("metrics") or {})
    if trials is not None:
        metrics.update(summarize_trials(trials))
    if trial_count is not None and solved_count is not None:
        metrics["success_rate"] = solved_count / trial_count if trial_count else None
    for key in ("width_bits", "dp_bits", "memory_cap_records"):
        v = record.get(key)
        if v is not None and (type(v) is not int or v < (0 if key == "dp_bits" else 1)):
            raise ValueError(f"Invalid {key}")
    budget = record.get("budget_value")
    if budget is not None:
        budget = parse_nonnegative_float(budget, "budget_value")
        if not record.get("budget_unit"):
            raise ValueError("budget_unit is required when budget_value is set")
    art_rows = [artifact_entry(path, kind=kind, root=root) for path, kind in (artifacts or [])]
    if len(set(x[0] for x in art_rows)) != len(art_rows):
        raise ValueError("Duplicate artifact paths")
    values = (
        run_id, datetime.now(timezone.utc).isoformat(), study, variant, status, provenance,
        record.get("source_ref"), record.get("target_set_id"), record.get("width_bits"),
        str(record["seed"]) if record.get("seed") is not None else None,
        budget, record.get("budget_unit"), record.get("dp_bits"), record.get("memory_cap_records"),
        record.get("backend"), record.get("git_commit"), record.get("git_dirty"),
        record.get("command"), cfg, config_hash, trial_count, solved_count,
        json_canonical(metrics), record.get("notes")
    )
    with db:
        db.execute("""
            INSERT INTO runs (
                run_id, recorded_at, study, variant, status, provenance, source_ref,
                target_set_id, width_bits, seed, budget_value, budget_unit, dp_bits,
                memory_cap_records, backend, git_commit, git_dirty, command,
                config_json, config_sha256, trial_count, solved_count, metrics_json, notes
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, values)
        if trials is not None:
            db.executemany("INSERT INTO trials(run_id, trial_id, solved, total_ops, elapsed_ms) VALUES (?,?,?,?,?)",
                           [(run_id, *trial) for trial in trials])
        db.executemany("INSERT INTO artifacts(run_id, path, kind, sha256, size_bytes) VALUES (?,?,?,?,?)",
                       [(run_id, *art) for art in art_rows])
    return run_id


def get_run(db: sqlite3.Connection, run_id: str) -> dict:
    check_initialized(db)
    row = db.execute("SELECT * FROM runs WHERE run_id=?", (run_id,)).fetchone()
    if row is None:
        raise ValueError(f"Unknown run: {run_id}")
    result = dict(row)
    result["config"] = json.loads(result.pop("config_json"))
    result["metrics"] = json.loads(result.pop("metrics_json"))
    result["artifacts"] = [dict(x) for x in db.execute(
        "SELECT path, kind, sha256, size_bytes FROM artifacts WHERE run_id=? ORDER BY path", (run_id,))]
    result["trial_rows"] = db.execute("SELECT COUNT(*) FROM trials WHERE run_id=?", (run_id,)).fetchone()[0]
    return result


def list_runs(db: sqlite3.Connection, *, study: str | None = None) -> list[dict]:
    check_initialized(db)
    where = "WHERE study=?" if study else ""
    rows = db.execute(f"SELECT run_id, recorded_at, study, variant, status, provenance, width_bits, target_set_id, trial_count, solved_count FROM runs {where} ORDER BY recorded_at DESC, run_id",
                      (study,) if study else ()).fetchall()
    return [dict(r) for r in rows]


def compare(db: sqlite3.Connection, a_id: str, b_id: str) -> dict:
    a, b = get_run(db, a_id), get_run(db, b_id)
    if a["width_bits"] is None or a["width_bits"] != b["width_bits"]:
        raise ValueError("Incompatible or missing width_bits; cannot compare")
    if not a["target_set_id"] or a["target_set_id"] != b["target_set_id"]:
        raise ValueError("Different/missing target_set_id; matched comparison prohibited")
    if a["trial_count"] is None or b["trial_count"] is None or a["trial_count"] != b["trial_count"]:
        raise ValueError("Trial counts missing/mismatched; comparison prohibited")
    if a["solved_count"] is None or b["solved_count"] is None:
        raise ValueError("Missing solved counts")
    warnings = []
    for field in ("budget_value", "budget_unit", "dp_bits", "memory_cap_records", "backend"):
        if a[field] != b[field]:
            warnings.append(f"{field} differs: {a[field]!r} vs {b[field]!r}")
    result = {
        "a": a_id, "b": b_id, "width_bits": a["width_bits"],
        "target_set_id": a["target_set_id"], "n": a["trial_count"],
        "a_solved": a["solved_count"], "b_solved": b["solved_count"],
        "delta_success_rate_b_minus_a": (b["solved_count"]-a["solved_count"])/a["trial_count"],
        "warnings": warnings,
        "interpretation": "Raw difference only. Do not infer statistical significance or performance at larger widths."
    }
    at = {r["trial_id"]: r for r in db.execute("SELECT * FROM trials WHERE run_id=?", (a_id,))}
    bt = {r["trial_id"]: r for r in db.execute("SELECT * FROM trials WHERE run_id=?", (b_id,))}
    if len(at) == a["trial_count"] and len(bt) == b["trial_count"] and at.keys() == bt.keys():
        result["paired"] = {
            "a_only_solved": sum(at[i]["solved"] and not bt[i]["solved"] for i in at),
            "b_only_solved": sum(bt[i]["solved"] and not at[i]["solved"] for i in at),
            "both_solved": sum(at[i]["solved"] and bt[i]["solved"] for i in at),
        }
        shared_ops = [(at[i]["total_ops"], bt[i]["total_ops"]) for i in at if at[i]["solved"] and bt[i]["solved"]
                      and at[i]["total_ops"] is not None and bt[i]["total_ops"] is not None]
        if shared_ops:
            result["paired"]["mean_ops_saved_a_minus_b_among_joint_successes"] = statistics.fmean(x-y for x,y in shared_ops)
            result["paired"]["joint_success_ops_pairs"] = len(shared_ops)
    else:
        result["warnings"].append("No exactly matching per-trial IDs; summary-only comparison, not a paired statistical test")
    if a["provenance"] != "executed" or b["provenance"] != "executed":
        result["warnings"].append("One or both results transcribed from a report, not re-executed in this environment")
    return result


def verify(db: sqlite3.Connection, *, root: Path, run_id: str | None = None) -> dict:
    check_initialized(db)
    rows = db.execute("SELECT run_id, path, sha256, size_bytes FROM artifacts" + (" WHERE run_id=?" if run_id else ""),
                      (run_id,) if run_id else ()).fetchall()
    problems = []
    for row in rows:
        p = Path(row["path"])
        if not p.is_absolute():
            p = root / p
        if not p.is_file():
            problems.append({"run_id": row["run_id"], "path": row["path"], "error": "missing"})
        elif p.stat().st_size != row["size_bytes"] or checksum(p) != row["sha256"]:
            problems.append({"run_id": row["run_id"], "path": row["path"], "error": "modified"})
    bad_configs = []
    for row in db.execute("SELECT run_id,config_json,config_sha256 FROM runs"):
        if hashlib.sha256(row["config_json"].encode()).hexdigest() != row["config_sha256"]:
            bad_configs.append(row["run_id"])
    return {"ok": not problems and not bad_configs, "artifacts_checked": len(rows),
            "artifact_problems": problems, "config_hash_errors": bad_configs}


def seed_historical(db: sqlite3.Connection, *, catalog: Path, root: Path) -> dict:
    data = json.loads(catalog.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("Catalog must contain an array")
    added, skipped = [], []
    for record in data:
        if record.get("provenance") != "historical_report":
            raise ValueError("Historical catalog must be labeled historical_report")
        if db.execute("SELECT 1 FROM runs WHERE run_id=?", (record["run_id"],)).fetchone():
            skipped.append(record["run_id"])
            continue
        added.append(register(db, record, root=root))
    return {"added": added, "already_present": skipped}


def finish_run(db: sqlite3.Connection, run_id: str, *, root: Path,
               status: str = "completed",
               artifacts: list[tuple[str, str]] | None = None,
               trials: list[tuple[str, int, float | None, float | None]] | None = None,
               notes: str | None = None) -> dict:
    """Finalize a previously planned/running run without changing its immutable config."""
    check_initialized(db)
    if status not in {"completed", "failed", "aborted"}:
        raise ValueError("finish status must be completed, failed or aborted")
    old = get_run(db, run_id)
    if old["status"] not in {"planned", "running"}:
        raise ValueError(f"Cannot finish run in terminal status {old['status']}")
    if old["provenance"] != "executed":
        raise ValueError("Historical or external reports cannot be finalized as local executions")
    if old["trial_rows"]:
        raise ValueError("Run already has trial rows")
    if trials is not None and old["trial_count"] is not None:
        raise ValueError("Cannot attach trials to an already summarized run")
    new_trial_count = len(trials) if trials is not None else old["trial_count"]
    new_solved_count = sum(x[1] for x in trials) if trials is not None else old["solved_count"]
    metrics = dict(old["metrics"])
    if trials is not None:
        metrics.update(summarize_trials(trials))
    if new_trial_count is not None and new_solved_count is not None:
        metrics["success_rate"] = new_solved_count / new_trial_count if new_trial_count else None
    rows = [artifact_entry(path, kind=kind, root=root) for path, kind in (artifacts or [])]
    if len(set(x[0] for x in rows)) != len(rows):
        raise ValueError("Duplicate artifact paths")
    with db:
        db.execute("""UPDATE runs SET status=?, trial_count=?, solved_count=?, metrics_json=?, notes=?
                      WHERE run_id=?""", (status, new_trial_count, new_solved_count,
                                           json_canonical(metrics), notes if notes is not None else old["notes"], run_id))
        if trials:
            db.executemany("INSERT INTO trials(run_id,trial_id,solved,total_ops,elapsed_ms) VALUES (?,?,?,?,?)",
                           [(run_id, *trial) for trial in trials])
        if rows:
            db.executemany("INSERT INTO artifacts(run_id,path,kind,sha256,size_bytes) VALUES (?,?,?,?,?)",
                           [(run_id, *item) for item in rows])
    return get_run(db, run_id)
