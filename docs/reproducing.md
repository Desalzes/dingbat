# Reproducing results

What was actually run on 2026-12-18 on an Ubuntu workstation (Node 22.22.1, Python 3.14, gcc 15.2,
Lean `v4.36.0` via elan, Mathlib pinned in `formal/calc-theory/lake-manifest.json`). Anything not
listed here was not re-run by the migration.

## Prerequisites

Node 22; Python 3 with `jsonschema pytest numpy`; gcc and g++ for the native extensions; elan
(`https://github.com/leanprover/elan`) for Lean. About 8 GB free disk for the Lean cache.

## Commands and recorded outcomes

| Command | Outcome on 2026-12-18 |
| --- | --- |
| `bash scripts/check.sh` | OK, about 5 s: 188 Node tests pass, JSON schema parity 20 of 20, registry tests 17 of 17, four capsules structurally valid, six v1 receipts valid |
| `bash scripts/check.sh --experiments` | OK, about 2 min: `bochum-btn` 9, `weil/weil_instrument` 20, `algebraic-relations` 128 (+676 subtests), `extfield-ecdl` 1, `interval-precomp` 21, `herd-design` 47 tests pass |
| `cd formal/calc-theory && lake exe cache get && bash scripts/lean-check` | OK in a fresh directory: `lake build`, strict audit "21 proved, 0 open, 87 declarations checked", audit fixtures 9 of 9 |
| `ramanujan` Python tests (`cd research/ramanujan/experiments && python3 -m pytest`) | 8 pass |

Memory: the Lean build stays under 5 GB; the Python experiment suites stay under 4 GB.

## Not run

- EF-COMPAT-001 replays (`experiments/EF-COMPAT-001/scripts/`): they need the pinned third-party
  Lean projects and up to about 7 GiB for the heaviest module. The receipts and their logs are
  migrated; the six receipts' `log_sha256` values match the migrated (sanitised) logs because the receipts were re-pinned, see [provenance.md](provenance.md). The receipts are level 1 evidence (engine, same-session replays); their commit and replay-command fields cannot be resolved here.
- `experiments/d1-activation-audit/audit.py`: reads a clone of `openai/math` at the commit in
  `THIRD_PARTY.md`; clone it next to the repository first.
- ISP-LP Lean build, Weil numerical zeros at full height, and the staged material.

## Known gaps in the reproduction story

- The C extension build commands were not recorded by the original project. `scripts/build-native.sh`
  holds the plain `gcc`/`g++ -O2 -shared -fPIC` commands that worked; compiler flags may differ from
  the originals, so timings are not comparable with old logs.
- `verify-evidence.mjs` without `--worktree` needs the private engine's commits; use `--worktree`.
  Five evidence pins do not pass: in EF-001 three name files that are not in this repository (two under
  their old `research_notes/` path, and the RH survey, held back from this release) and one
  (`experiments/EF-COMPAT-001/STATUS.md` at an older commit) is an evidence mismatch because the
  migrated file was rewritten; in ISP-001 one pin is unavailable. They are reported, not hidden.
- `tools/research/mw003-export*` (Lean theorem exporter) is not migrated: it is bound to the engine
  layout and the removed module.
