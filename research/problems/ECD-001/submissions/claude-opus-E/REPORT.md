# ECD-001 assignment E: the supplementary Lean checks, built and mapped

Submission for assignment E of [ECD-001](../../CAPSULE.md). Run on 2026-12-19 by an AI session
(Claude Opus 5). Assignment E asks for a sequential build of the supplementary Lean checks in the
pinned toolchain in isolation, a map from each theorem to the mathematical claim it supports, and a
statement of whether each connects to the concrete algorithm or only to generic tape-rate implications.

## Headline

The supplement builds and its axiom audit is clean, and **it does not reach the concrete algorithm**.
Everything it proves is an implication whose antecedent carries the algorithmic content. The upstream
author says so himself, in the README and in the checker's own pass message:

> PASS  The clock assumes the cost bounds. Tape locality assumes the head stays in the window.

Nothing here should be read as evidence for Theorem 1.2.

## What was built

Sources were frozen earlier the same day from release `ec-dlog-sqrt12-v1` at commit
`90fe9f2b74a83b6138af0063688356711ea81b78`; all four hashed assets matched the upstream
`SHA256SUMS.txt` and the tag resolves to that commit ([logs/asset-hash-comparison.txt](logs/asset-hash-comparison.txt)).

The supplement has no lakefile, so a host project pinned to Mathlib
`5450b53e5ddc75d46418fabb605edbf36bd0beb6` on Lean `v4.30.0-rc2` was built and its package directory
handed to the upstream checker, as the README directs:

```
python3 -IBS check_rate.py <packages> --audit-all --fresh
```

Exit 0, 3 min 28 s, 2.88 GB peak, inside a cage with `MemoryMax=9G` and `MemorySwapMax=0` that did not
intervene. The checker verified the Mathlib revision against its own hardcoded value, and every figure
it printed matched the author's recorded run byte for byte:

| Item | This run | Upstream `lean-verification.txt` |
| --- | --- | --- |
| `ECIdentity.Rate` SHA-256 | `243b1c8a…` | `243b1c8a…` |
| `RateSqrtTwelve` SHA-256 | `1971a844…` | `1971a844…` |
| `LocalTape` SHA-256 | `9f3f1af9…` | `9f3f1af9…` |
| Lean build commit | `3dc1a088…` | `3dc1a088…` |
| Audit counts | 211 / 101 / 73 | 211 / 101 / 73 |

All 17 named declarations report exactly `[propext, Classical.choice, Quot.sound]`; zero `sorryAx`. All
four replay stages passed, including the `--fresh` replay from an empty environment, and `leanchecker`
ran over the result.

**Not built:** the optional `AgainstV1` interface comparison, which needs compiled objects of the
separate `ec-dlog-lean-v1` specification. Its two declarations are unverified here. Reading the source
shows `halts_at_v1` is `Iff.rfl`, a definitional equality, and `rate_at_v1` is `exact_clock` restated
against the published predicate, so neither adds mathematical content beyond definitional agreement.
The file's own docstring says as much: "Neither the correctness nor the running time of a concrete
solver is assumed to follow from a definitional equality."

## Theorem-to-claim map

The crux is the structure `Schedule n C time G S N L S₀`, a Prop bundling seven hypotheses: `base`
(`4 ≤ C`) and bounds on global operations, global space, recursive calls, local operations, local space
and elapsed time. **Everything about the cost of an actual machine lives in that antecedent, and none of
it is proved in Lean.**

### `RateSqrtTwelve` (10 named declarations)

| Declaration | Claim it supports | Reaches the algorithm? |
| --- | --- | --- |
| `dimension`, `access`, `grouped_limit` | arithmetic of the cost expression: dimension bookkeeping, coefficient-access charge, limit of the grouped product | no, pure arithmetic of a formula |
| `Charges.total_le` | the per-charge bounds sum to the displayed total | no, an inequality between expressions |
| `Schedule.total_le` | **given** the seven `Schedule` hypotheses, `time ≤ total (5C) n` | no, the hypotheses are the content |
| `from_count`, `field_limit` | `log(total C (bits q)) / lScale q → √12`, the rate of the cost expression itself | no, a limit of a formula |
| `optimum` | `Optimal (profile 6 (1/2) 10) √12 √12`, the parameter profile's optimum is √12 | no, real analysis on a supplied profile |
| `below_four` | `√12 < 4`, feeding `Schedule.base` | no, a numeric fact |
| `exact_clock` | **given** the cost bounds eventually, the clock bounds the running time and has rate √12 | no, the principal conditional |

### `LocalTape` (7 named declarations)

Every one takes a head-position hypothesis (`Reads M a n W`, or `∀ i < n, position M a i ≤ 0`).

| Declaration | Claim it supports | Reaches the algorithm? |
| --- | --- | --- |
| `local_run`, `local_prefix` | a TM0 run is unchanged when the tape outside the visited window is rewritten | no, conditional on the window hypothesis |
| `local_halt` | the same, with the halt test also inside the window | no, same condition |
| `replay`, `return_home` | the run replays in a rewritten frame, returning the head home | no, same condition |
| `left_return`, `buffer_return` | the leftward and zero-length-buffer cases of the same locality argument | no, same condition |

### `AgainstV1` (2 declarations, not built here)

| Declaration | Claim it supports | Reaches the algorithm? |
| --- | --- | --- |
| `rate_at_v1` | the clock meets the archived `rate` predicate, under the same cost hypotheses | no, `exact_clock` restated |
| `halts_at_v1` | the halt expression is definitionally the published one (`Iff.rfl`) | no, definitional only |

**Answer to the capsule's question:** all 19 declarations connect to generic rate arithmetic and generic
tape-rate implications. None connects to the concrete algorithm. The two gaps the author names,
a bound on the addresses visited and the five size-and-operation bounds with the scan inequality, are
exactly the load-bearing steps, and they rest on the paper's Section 10 prose, not on Lean.

## Negative controls

Two faults were planted, each the only change in a scratch copy.

**Control 1, `below_four` replaced by `sorry`** ([control-1-below_four.diff](control-1-below_four.diff)).
The audit reported `sorryAx` for `below_four` and for nothing else; `exact_clock` stayed on the three
standard axioms, which shows `below_four` is not on its dependency path. The upstream checker rejected
the tree, exit 1, with `error: declaration uses `sorry`` ([logs/control_checker.log](logs/control_checker.log)).

**Control 2, the proof of `Schedule.total_le` replaced by `sorry`**
([control-2-schedule_total_le.diff](control-2-schedule_total_le.diff)). `sorryAx` appeared on
`Schedule.total_le` **and propagated to `exact_clock`**, while the other eight declarations were
unaffected ([logs/control2_audit.log](logs/control2_audit.log)). This is the control that matters: it
shows the audit detects an unproved step on the main theorem's actual dependency chain.

A finding from control 1: the checker printed the altered `RateSqrtTwelve` digest
(`010f455c…` instead of `1971a844…`) and did **not** reject on it. The enforced source digest covers
only the copied `ECIdentity.Rate` module; what caught the planted `sorry` was `-DwarningAsError=true`.
The README's "enforces the source digest" should be read narrowly.

## Claim-level status

| Claim | Status | Evidence |
| --- | --- | --- |
| The supplement builds on the pinned toolchain and Mathlib | `REPLICATED` | `logs/checker.log`, exit 0 |
| Its 17 named declarations depend only on the three standard axioms | `KERNEL_VERIFIED` (this environment) | same, receipt [`ECD-001-E`](../../receipts/ecd-001-e.json) |
| The author's recorded hashes, Lean commit and audit counts | `REPLICATED` | table above |
| The audit detects a planted unproved step on `exact_clock`'s chain | `REPLICATED` | control 2 |
| The checked statements are conditional implications, not the algorithm's cost | `VERIFIED` (by reading the statements) | map above |
| `Schedule`'s seven cost hypotheses | `NOT_TESTED` | not proved in Lean, by the author's own account |
| The head-position bound `LocalTape` assumes | `NOT_TESTED` | same |
| Theorem 1.2 (`L_q[1/2, √12]` for the ECDLP) | `NOT_TESTED` | nothing here bears on it |
| `AgainstV1`'s two declarations | `NOT_TESTED` | needs the v1 objects, not built |

## Limitations

- This attests the named environment only: Lean `v4.30.0-rc2`, Mathlib `5450b53e`, that commit, one
  x86-64 Linux host. Mathlib came from the upstream cache, so those binaries are trusted as distributed.
- A same-project AI replay on the maintainer's machine, level 1 to 2 of `docs/research-standards.md`.
  Not an outside review, not a human or other-family replay.
- The upstream checker is the author's own script; running it reproduces his procedure rather than
  independently designing one. The axiom output was also produced directly with `lean` for the controls,
  which does not depend on his script.
- Per the capsule's gates, nothing from upstream entered this repository or git, no real-curve or key
  experiment was run, and this report states no attack feasibility.
- Committed logs are sanitised copies with the home directory written `<home>`; hashes in
  [logs.sha256](logs.sha256).

## Files

- [`../../receipts/ecd-001-e.json`](../../receipts/ecd-001-e.json), receipt `ECD-001-E`, validating with
  `node tools/research/cert-receipt.mjs`. Its statement summary leads with what is **not** certified: the
  level attaches to the named conditional implication, not to Theorem 1.2.
- `logs/` the checker run, both control runs and the frozen-asset hashes, sanitised, with `logs.sha256`
- the two planted-fault diffs
