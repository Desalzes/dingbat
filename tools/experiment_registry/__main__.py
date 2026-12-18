"""CLI entrypoint: python -m experiment_registry --help"""
from __future__ import annotations

import argparse
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

from . import __version__
from .core import (compare, finish_run, get_run, initialize, list_runs, load_trials,
                   open_db, register, seed_historical, verify)


def git_metadata(root: Path) -> tuple[str | None, int | None]:
    try:
        result = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"],
                                capture_output=True, text=True, timeout=5)
        if result.returncode:
            return None, None
        status = subprocess.run(["git", "-C", str(root), "status", "--porcelain", "--untracked-files=no"],
                                capture_output=True, text=True, timeout=5)
        return result.stdout.strip(), int(bool(status.stdout.strip())) if status.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None, None


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="BTC collision experiment registry (local SQLite; no secrets stored)")
    p.add_argument("--db", default="experiments/registry.sqlite", help="SQLite registry database (relative to --root)")
    p.add_argument("--root", default=".", help="Project root for artifact paths and git metadata")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init", help="Create registry database; safe to rerun")
    s = sub.add_parser("seed-history", help="Load transcribed Phase 4 report summaries (not fresh executions)")
    s.add_argument("--catalog", default=str(Path(__file__).parent / "catalog" / "phase4_historical.json"))
    s = sub.add_parser("register", help="Register one run, optionally importing per-trial data")
    s.add_argument("--run-id")
    s.add_argument("--study", required=True)
    s.add_argument("--variant", required=True)
    s.add_argument("--status", choices=["planned", "running", "completed", "failed", "aborted"], default="completed")
    s.add_argument("--provenance", choices=["executed", "historical_report", "external_report"], default="executed")
    s.add_argument("--source-ref")
    s.add_argument("--target-set-id", help="Required for meaningful cross-run comparisons")
    s.add_argument("--width-bits", type=int)
    s.add_argument("--seed")
    s.add_argument("--budget-value", type=float)
    s.add_argument("--budget-unit", help="e.g. total_group_ops, walk_steps")
    s.add_argument("--dp-bits", type=int)
    s.add_argument("--memory-cap-records", type=int)
    s.add_argument("--backend", help="e.g. python-secp256k1, libsecp256k1-c, cuda")
    s.add_argument("--command", help="Exact experiment command if available")
    s.add_argument("--config-file", help="JSON config with full algorithm / seed / environment details")
    s.add_argument("--trial-count", type=int, help="Summary-only registration; mutually exclusive with CSV")
    s.add_argument("--solved-count", type=int, help="Summary-only registration; mutually exclusive with CSV")
    s.add_argument("--trials-csv", help="Source CSV to hash and ingest selected nonsecret columns")
    s.add_argument("--trial-id-col", default="trial_id")
    s.add_argument("--solved-col", default="solved")
    s.add_argument("--ops-col", help="Column with total group operations, if present")
    s.add_argument("--ms-col", help="Column with elapsed milliseconds, if present")
    s.add_argument("--variant-col", help="CSV column containing variant names")
    s.add_argument("--filter-variant", help="Only select CSV rows matching this variant")
    s.add_argument("--artifact", action="append", default=[], metavar="KIND=PATH", help="Attach another existing file by hash")
    s.add_argument("--notes")
    s = sub.add_parser("finish", help="Finalize a planned/running run, optionally attaching trial CSV")
    s.add_argument("run_id")
    s.add_argument("--status", choices=["completed", "failed", "aborted"], default="completed")
    s.add_argument("--trials-csv")
    s.add_argument("--trial-id-col", default="trial_id")
    s.add_argument("--solved-col", default="solved")
    s.add_argument("--ops-col")
    s.add_argument("--ms-col")
    s.add_argument("--variant-col")
    s.add_argument("--filter-variant")
    s.add_argument("--artifact", action="append", default=[], metavar="KIND=PATH")
    s.add_argument("--notes")
    s = sub.add_parser("list", help="List recorded experiments")
    s.add_argument("--study")
    s = sub.add_parser("show", help="Get full metadata for a run")
    s.add_argument("run_id")
    s = sub.add_parser("compare", help="Compare matching target sets and workload constraints")
    s.add_argument("run_a")
    s.add_argument("run_b")
    s = sub.add_parser("verify", help="Rehash registered artifact files and configuration records")
    s.add_argument("--run-id")
    s = sub.add_parser("export", help="Export all metadata as JSON; no secret scalar material")
    s.add_argument("--output", help="File destination; stdout if omitted")
    s = sub.add_parser("report", help="Generate an overview Markdown table")
    s.add_argument("--output", help="File destination; stdout if omitted")
    return p


def md_cell(x: object) -> str:
    return str(x if x is not None else "—").replace("|", "\\|").replace("\n", " ")


def build_report(db) -> str:
    data = list_runs(db)
    lines = ["# BTC collision research — experiment registry", "",
             "*Generated from local registry metadata. Historical-report rows are transcriptions, not re-executions.*", "",
             "| Run ID | Study | Variant | Width | Solved / trials | Provenance | Target set |",
             "|---|---|---|---:|---:|---|---|"]
    for row in data:
        solved = f'{row["solved_count"]}/{row["trial_count"]}' if row["trial_count"] is not None and row["solved_count"] is not None else "—"
        lines.append("| " + " | ".join(md_cell(x) for x in [
            row["run_id"], row["study"], row["variant"], row["width_bits"], solved,
            row["provenance"], row["target_set_id"]]) + " |")
    lines.extend(["", "Compare only matching target sets, interval widths and equivalent budgets.",
                  "Different implementations and resource policies may invalidate causal inferences.", ""])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    root = Path(args.root).expanduser().resolve()
    db_path = Path(args.db).expanduser()
    if not db_path.is_absolute():
        db_path = root / db_path
    try:
        db = open_db(db_path)
        try:
            if args.cmd == "init":
                initialize(db)
                print(json.dumps({"ok": True, "db": str(db_path)}))
                return 0
            # Avoid implicitly creating a schema for other commands.
            from .core import check_initialized
            check_initialized(db)
            if args.cmd == "seed-history":
                output = seed_historical(db, catalog=Path(args.catalog), root=root)
            elif args.cmd in {"register", "finish"}:
                def resolve_project_path(value: str) -> Path:
                    p = Path(value).expanduser()
                    return p if p.is_absolute() else root / p

                config = (json.loads(resolve_project_path(args.config_file).read_text(encoding="utf-8"))
                          if args.cmd == "register" and args.config_file else {})
                git_commit, git_dirty = git_metadata(root)
                if args.cmd == "register":
                    record = {key: getattr(args, key) for key in (
                        "run_id", "study", "variant", "status", "provenance", "source_ref",
                        "target_set_id", "width_bits", "seed", "budget_value", "budget_unit",
                        "dp_bits", "memory_cap_records", "backend", "command", "trial_count",
                        "solved_count", "notes")}
                    record.update(config=config, git_commit=git_commit, git_dirty=git_dirty)
                artifacts = []
                for spec in args.artifact:
                    if "=" not in spec:
                        raise ValueError("--artifact must be KIND=PATH")
                    kind, path = spec.split("=", 1)
                    if not kind.strip() or not path.strip():
                        raise ValueError("--artifact requires nonempty kind and path")
                    artifacts.append((str(resolve_project_path(path)), kind))
                trials = None
                if args.trials_csv:
                    trial_path = resolve_project_path(args.trials_csv)
                    trials = load_trials(trial_path, id_col=args.trial_id_col,
                                         solved_col=args.solved_col, ops_col=args.ops_col,
                                         ms_col=args.ms_col, variant_col=args.variant_col,
                                         filter_variant=args.filter_variant)
                    artifacts.append((str(trial_path), "raw-trials-csv"))
                if args.cmd == "register":
                    if args.config_file:
                        artifacts.append((str(resolve_project_path(args.config_file)), "config-json"))
                    run_id = register(db, record, root=root, artifacts=artifacts, trials=trials)
                    output = {"created_run_id": run_id, "record": get_run(db, run_id)}
                else:
                    output = {"finalized_run_id": args.run_id,
                              "record": finish_run(db, args.run_id, root=root, status=args.status,
                                                   artifacts=artifacts, trials=trials, notes=args.notes)}
            elif args.cmd == "list":
                output = list_runs(db, study=args.study)
            elif args.cmd == "show":
                output = get_run(db, args.run_id)
            elif args.cmd == "compare":
                output = compare(db, args.run_a, args.run_b)
            elif args.cmd == "verify":
                output = verify(db, root=root, run_id=args.run_id)
                print(json.dumps(output, indent=2))
                return 0 if output["ok"] else 2
            elif args.cmd == "export":
                output = [get_run(db, x["run_id"]) for x in list_runs(db)]
            elif args.cmd == "report":
                output = build_report(db)
                if args.output:
                    p = Path(args.output)
                    p.parent.mkdir(parents=True, exist_ok=True)
                    p.write_text(output, encoding="utf-8")
                    print(json.dumps({"report": str(p), "runs": len(list_runs(db))}))
                else:
                    print(output)
                return 0
            else:
                raise ValueError(f"Unrecognized command: {args.cmd}")
            serialized = json.dumps(output, indent=2, ensure_ascii=False, allow_nan=False)
            if args.cmd == "export" and args.output:
                p = Path(args.output)
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(serialized + "\n", encoding="utf-8")
                print(json.dumps({"export": str(p), "runs": len(output)}))
            else:
                print(serialized)
            return 0
        finally:
            db.close()
    except (ValueError, OSError, json.JSONDecodeError, sqlite3.IntegrityError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
