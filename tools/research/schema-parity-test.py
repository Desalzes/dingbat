#!/usr/bin/env python3
"""MW-001A independent Draft 2020-12 JSON Schema parity test.

Validates schemas/problem-v1.schema.json against Draft 2020-12, checks every
tracked problem capsule under research/problems/*/problem.json, and runs
negative-control mutations to verify parity between jsonschema (Draft 2020-12)
and tools/research/validate.mjs.
"""
from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from jsonschema import Draft202012Validator

REPO_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = REPO_ROOT / "schemas" / "problem-v1.schema.json"
VALIDATE_MJS = REPO_ROOT / "tools" / "research" / "validate.mjs"
PROBLEMS_DIR = REPO_ROOT / "research" / "problems"


def run_node_validate(payload: dict) -> tuple[bool, str]:
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tf:
        json.dump(payload, tf)
        temp_path = Path(tf.name)
    try:
        proc = subprocess.run(
            ["node", str(VALIDATE_MJS), str(temp_path)],
            capture_output=True,
            text=True,
            check=False,
        )
        return proc.returncode == 0, (proc.stdout + proc.stderr).strip()
    finally:
        temp_path.unlink(missing_ok=True)


def run_schema_validate(validator: Draft202012Validator, payload: dict) -> tuple[bool, list[str]]:
    errs = [f"{'/'.join(str(p) for p in e.absolute_path)}: {e.message}" for e in validator.iter_errors(payload)]
    return len(errs) == 0, errs


def main() -> int:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)

    capsules = sorted(PROBLEMS_DIR.glob("*/problem.json"))
    if not capsules:
        print("FAIL: no problem capsules found", file=sys.stderr)
        return 1

    failures: list[str] = []
    checked = 0

    for path in capsules:
        data = json.loads(path.read_text(encoding="utf-8"))
        ok_py, errs_py = run_schema_validate(validator, data)
        ok_js, msg_js = run_node_validate(data)
        checked += 1
        if not ok_py or not ok_js:
            failures.append(f"capsule {path.relative_to(REPO_ROOT)}: py={ok_py} ({errs_py}) js={ok_js} ({msg_js})")
        else:
            print(f"PASS capsule: {path.relative_to(REPO_ROOT)} (Draft 2020-12 + validate.mjs)")

    base = json.loads(capsules[0].read_text(encoding="utf-8"))

    # Schema-level negative controls: both Draft 2020-12 and validate.mjs must reject.
    schema_negatives: list[tuple[str, dict]] = []

    def add_neg(name: str, mutator) -> None:
        m = copy.deepcopy(base)
        mutator(m)
        schema_negatives.append((name, m))

    add_neg("wrong_schema_version", lambda d: d.__setitem__("schema_version", 2))
    add_neg("bad_problem_id", lambda d: d.__setitem__("id", "bad-id"))
    add_neg("bad_status_enum", lambda d: d.__setitem__("status", "PROVED_BY_VIBES"))
    add_neg("empty_title", lambda d: d.__setitem__("title", ""))
    add_neg("missing_scope", lambda d: d.pop("scope"))
    add_neg("bad_source_commit_sha", lambda d: d["statement"].__setitem__("source_commit", "not-a-sha"))
    add_neg("path_traversal_evidence", lambda d: d["evidence"][0].__setitem__("path", "../secret.txt"))
    add_neg("absolute_evidence_path", lambda d: d["evidence"][0].__setitem__("path", "/etc/passwd"))
    add_neg("empty_evidence_list", lambda d: d.__setitem__("evidence", []))
    add_neg("non_bool_replayed", lambda d: d["evidence"][0].__setitem__("replayed", "yes"))
    add_neg("bad_node_kind", lambda d: d["graph"]["nodes"][0].__setitem__("kind", "XOR"))
    add_neg("bad_node_status", lambda d: d["graph"]["nodes"][0].__setitem__("status", "DONE"))
    add_neg("empty_nodes", lambda d: d["graph"].__setitem__("nodes", []))
    add_neg("bad_statement_status", lambda d: d["statement"].__setitem__("status", "UNKNOWN"))

    for name, payload in schema_negatives:
        ok_py, _ = run_schema_validate(validator, payload)
        ok_js, _ = run_node_validate(payload)
        checked += 1
        if ok_py or ok_js:
            failures.append(f"negative {name}: expected both reject, got py={ok_py} js={ok_js}")
        else:
            print(f"PASS negative parity: {name} (both rejected)")

    # Semantic-only negative controls: valid Draft 2020-12 shape, rejected by validate.mjs graph/promotion checks.
    semantic_negatives: list[tuple[str, dict]] = []

    def add_sem(name: str, mutator) -> None:
        m = copy.deepcopy(base)
        mutator(m)
        semantic_negatives.append((name, m))

    def make_cycle(d: dict) -> None:
        root_id = d["graph"]["root"]
        for node in d["graph"]["nodes"]:
            if node["id"] == root_id:
                node["children"] = [root_id]

    add_sem("self_cycle_graph", make_cycle)
    add_sem(
        "premature_formal_verified",
        lambda d: (
            d.__setitem__("status", "FORMAL_VERIFIED"),
            d["statement"].__setitem__("status", "FROZEN_PENDING_ALIGNMENT"),
        ),
    )

    for name, payload in semantic_negatives:
        ok_py, errs_py = run_schema_validate(validator, payload)
        ok_js, _ = run_node_validate(payload)
        checked += 1
        if not ok_py or ok_js:
            failures.append(f"semantic {name}: expected py=True js=False, got py={ok_py} ({errs_py}) js={ok_js}")
        else:
            print(f"PASS semantic layer: {name} (schema ok, validate.mjs rejected)")

    if failures:
        print(f"FAIL ({len(failures)}/{checked}):", file=sys.stderr)
        for f in failures:
            print(f"  - {f}", file=sys.stderr)
        return 1

    print(f"OK: {checked}/{checked} Draft 2020-12 schema parity and semantic checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
