# ISP-001: isolated kernel replay of the ISP-LP formalization

## 1. Research question

Does the pinned Lean 4 formalization `DaidipyaMathur/ISP-LP` (commit
`8412216e82c9f065ce9e0a5c9c1fd1cf2d9f6d03`) of *Bounded Linear Operators Without Non-Trivial
Closed Invariant Subspaces on L^p(N x [0,1), C) for 1 < p < infinity* (`arXiv:2612.12033v1`,
Mathur and Gupta) build on Lean `v4.34.1`, depend only on the standard axioms `propext`,
`Classical.choice`, `Quot.sound`, and export statements that match the paper's abstract without
vacuity?

Not asked: whether the theorem is new (it generalizes Anthropic's 2026 `l^2` counterexample, which
the repository's `NOTICE` records), whether the paper's prose proof is correct independently of the
Lean proof, or anything about other `p` ranges.

## 2. Source material

| Source | Pin | Status | Checked in |
| --- | --- | --- | --- |
| Paper | `arXiv:2612.12033v1`, submitted 2026-12-07 | `SOURCE_CHECKED` (metadata and abstract) | `research_notes/p4-isp-lp-static-audit-2026-12.md` section 1 |
| Repository | `8412216e82c9f065ce9e0a5c9c1fd1cf2d9f6d03`, `leanprover/lean4:v4.34.1`, Mathlib `d13f23b723b8a846827a245b89c10fc7d3f11612`, Apache-2.0 | `SOURCE_CHECKED` (shallow clone, 18 files, 7,282 lines) | same, section 2 |
| Static hygiene scan | 0 hits for `sorry`, `axiom`, `native_decide`, `unsafe` and friends outside the unimported `Challenge.lean` stub | `SOURCE_CHECKED`, static only | same, section 3 |
| Upstream CI claim | `#print axioms` equals the three standard axioms | `UNVERIFIED` (author's CI, not run here) | same, section 3 |

## 3. Assignments

- **A. Isolated build and axiom audit.** In a directory outside the hub's Lean project, at the pinned
  commit: `lake exe cache get && lake build Solution && lake env lean Audit.lean`. Record versions,
  commands, exit codes, wall time, peak memory, log SHA-256, and the exact `#print axioms` output for
  each of the eight exported theorems. Emit one `cert-receipt/v1` receipt. Negative control: insert
  `sorry` into one lemma in a scratch copy and show the audit reports `sorryAx`. Bound: sequential
  Lean build, after the P0 build slot is free; expect a Mathlib cache download and under 16 GiB.
  Done when the receipt validates and the control run is recorded.
- **B. Statement-to-abstract alignment.** Without running the build, read `Statement.lean` lines 18
  to 63 and the eight `Solution.*` theorems; state for each whether it matches the abstract, what
  hypotheses it carries, and whether the non-vacuity guards exclude the trivial operator and the
  trivial space. Done when the table covers all eight.
- **C. Prior art.** Compare with the Anthropic `l^2` construction the `NOTICE` cites and with Mathlib:
  what in `Minimal/EmbedLp.lean` (2,782 lines) is new relative to them? Record known,
  known-not-formalized, partly reproduced or new, by file.

## 4. Required artifacts

Per `docs/capsule-standard.md` section 4. A: receipt under `receipts/`, logs with hashes, control run,
`REPORT.md`. B and C: `REPORT.md` with the table and pinned declarations.

## 5. Acceptance gates

Machine gates from `GOVERNANCE.md`. Capsule-specific: the build runs on `v4.34.1`, never the hub's
toolchain; upstream files are not imported into `CalcTheory/`; the receipt names the upstream commit.
Then referee report and maintainer classification.

## 6. Result and classification

| Axis | Value | Evidence |
| --- | --- | --- |
| Problem status | `CONJECTURED` | static inspection only; nothing built here |
| Formal | none | |
| Review | none | |
| Novelty | `KNOWN_NOT_INDEPENDENTLY_VERIFIED` | author-reported Lean verification; generalizes a cited prior construction |
