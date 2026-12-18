# BTC collision experiment registry

A drop-in, **standard-library Python + SQLite** experiment registry for `Calc_Theory` and its Kangaroo-N / multi-walker collision research. It does **not** run cryptographic attacks, change existing algorithms, or store recovered private-key scalars.

## Installation in the existing project

Unzip the archive anywhere on your computer. Then run the **non-destructive installer** from inside the extracted `btc_collision_registry` directory:

```bash
python3 install.py <engine-checkout>
cd <engine-checkout>
python3 -m experiment_registry list
python3 -m experiment_registry compare hist-p4-12-2mixed hist-p4-12-3wmixed
```

The installer refuses to overwrite an existing `experiment_registry/` package or registry database. It copies code, isolated tests (`registry_tests/`), documentation (`docs/experiment-registry-setup.md`), initializes the SQLite database, seeds historical records, creates `experiments/registry-report.md`, and appends database ignore rules to `.gitignore`.

Alternatively, manually copy just the `experiment_registry/` folder to the project root, then run:

```bash
python3 -m experiment_registry init
python3 -m experiment_registry seed-history
python3 -m experiment_registry report --output experiments/registry-report.md
```

The `seed-history` action imports **8 summary-only, historically reported** strict-budget Phase 4 rows (two widths × four variants). It does not imply the original CSVs or the solver have been re-executed here. It is idempotent.

Add to your root `.gitignore` (optional; decide if you want the generated report tracked):

```
experiments/registry.sqlite
experiments/registry.sqlite-shm
experiments/registry.sqlite-wal
```

## Add an actual run

1. Use a configuration JSON file with **all relevant algorithm parameters** (walkers, jump table, parity, centering, version, measurement boundary). Never put private keys or seed phrases in the registry.
2. Give every fixed target set a consistent `--target-set-id`. Different target sets must have different IDs. Set the same target ID across variants only when they were evaluated on exactly the same known-answer targets.
3. Register a completed run using the CSV and **explicit column mapping**. The registry only imports selected trial ID, solved state, total operations and milliseconds; it hashes the raw CSV without copying it into the database.

```bash
python -m experiment_registry register \
  --study phase5-native-comparison --variant 3W/mixed \
  --width-bits 20 --target-set-id phase5-heldout-0001 --seed 84921 \
  --budget-value 100000 --budget-unit total_group_ops \
  --memory-cap-records 4096 --dp-bits 4 --backend native-c \
  --config-file experiments/configs/3w-mixed-20bit.json \
  --trials-csv experiments/results/3w-mixed-20bit.csv \
  --trial-id-col trial_id --solved-col solved \
  --ops-col total_group_ops --ms-col elapsed_ms \
  --artifact report=experiments/results/3w-mixed-notes.md \
  --notes "Held-out synthetic target run"
```

Example CSV:

```
trial_id,solved,total_group_ops,elapsed_ms
trial-0001,true,1032,13.7
trial-0002,false,100000,250.4
```

If one CSV contains multiple variants, include `--variant-col variant --filter-variant '3W/mixed'` so trial IDs are unique within the run.

For a historical dataset that only has aggregate counts, instead use `--trial-count`, `--solved-count`, `--provenance historical_report`, and `--source-ref` to identify the evidence. Do not label transcribed summaries as executed runs.

## Registry commands

| Command | Function |
|---|---|
| `init` | Create/verify SQLite schema (idempotent) |
| `seed-history` | Import eight report-derived Phase 4 summary records |
| `register` | Register metadata, statistics, optional CSV rows, artifact hashes |
| `finish RUN_ID` | Finalize a planned/running run with CSV and artifact hashes; config is immutable |
| `list [--study S]` | List runs (includes provenance and target set) |
| `show RUN_ID` | Inspect configuration and recorded metrics |
| `compare RUN_A RUN_B` | Require matching target set, width and trial count; warn about resource differences; compute paired outcomes if IDs match |
| `verify [--run-id ID]` | Recompute file SHA-256 hashes; detect missing/modified artifacts and configuration corruption |
| `export [--output PATH]` | Export nonsecret metadata JSON |
| `report [--output PATH]` | Generate human-readable Markdown registry view |

By default the database lives at `experiments/registry.sqlite` relative to `--root .`. Shared filesystem and WAL locks are managed by SQLite. This is a single-machine registry; it is **not** a distributed run coordinator.

## Measurement integrity

- **Success rate and cost must be considered separately.** Mean operations across failed, budget-exhausted runs are not interpreted as expected successful-solve work. The CSV importer explicitly labels unconditional and success-only values.
- Matched comparisons require identical `target_set_id`, width and number of trials. Budget, DP and memory settings produce warnings if different; review these warnings before interpreting differences. Use per-trial IDs for actual paired comparisons.
- The catalog is a *manual backfill of the saved Phase 4 report*, not independently reproduced results. Its IDs are prefixed `hist-` and provenance is `historical_report`.
- Same-name variant and identical configuration hash do not guarantee duplicated experiments: check run IDs and test seeds. Configuration hashes are content SHA-256, not a proof of reproducibility.
- Raw results may contain sensitive scalar material. The registry stores file *paths and SHA-256* only for artifacts, and selected nonsecret values for trial rows. Avoid publishing files, DBs, or exports without reviewing them.
- Artifact hashes do not establish authentic execution, only file integrity relative to recording. Git metadata is auto-detected for newly registered runs, but a `git_dirty` flag does not snapshot uncommitted code.

## Testing

From the extracted package:

```bash
python3 -m unittest discover -s tests -p test_registry.py -v
```

Or after running the installer, from your project root:

```bash
python3 -m unittest discover -s registry_tests -p test_registry.py -v
```

For a two-stage run lifecycle, use `register --status running` with the configuration, then `finish RUN_ID --trials-csv ...` with the same explicit column mappings after the benchmark completes. The registry is intentionally separate from existing solver modules, so it can be installed without rewriting the original experiments. Later, a two-line post-run hook can call `register(...)` from existing benchmark entrypoints after their result files are finalized.

## Environment and limitations

Requires Python **3.10+** and SQLite (bundled with ordinary CPython). No pip packages, GPU, network requests, private keys or daemon process required. Existing experiments are **not** discovered automatically: register their existing CSVs explicitly once their actual column mappings are known. The Phase 4 seed is a historical, summary-only exception. Automatic post-run registration from existing solver entrypoints requires a small integration change after the original benchmark scripts are accessible.
