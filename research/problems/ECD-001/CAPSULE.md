# ECD-001: dependency map and constant audit of the ECDLP L[1/2, sqrt(12)] preprint

## 1. Research question

Kaiyi Zhang's preprint *Elliptic Curve Discrete Logarithms in L[1/2] Time* (dated 16 December 2026,
released 15 December 2026 as `ec-dlog-sqrt12-v1`) states Theorem 1.2: a deterministic single-tape
algorithm solves the elliptic-curve discrete logarithm over `F_q` in worst-case time
`L_q[1/2, sqrt(12)]`. The author's README says the work is primarily AI-generated and that no part
has yet been both checked and understood by a human.

The capsule asks three things, each with its own status: which results Theorem 1.2 depends on and
how each stands; whether the displayed cost expression reduces to `L_q[1/2, sqrt(12)]` once every
single-tape charge (preprocessing, head travel, coefficient accesses, precision, recursion, storage,
cleanup) is included; and what the bound is worth at concrete `q` with every constant explicit.

Not asked: Theorem 1.1 (a different algorithm with an unspecified constant and its own Lean release
`ec-dlog-lean-v1`); any work on real curves, keys or wallets; any statement about Bitcoin beyond what
the quantification establishes.

## 2. Source material

| Source | Pin | Status | Checked in |
| --- | --- | --- | --- |
| Upstream repository and release | `kzoacn/math`, tag `ec-dlog-sqrt12-v1`, commit `90fe9f2b74a83b6138af0063688356711ea81b78` | `SOURCE_CHECKED` (metadata, tree, assets listed; nothing downloaded or hashed here) | `research_notes/ecdlp-lhalf-sqrt12-intake-2026-12-15.md` |
| Theorem 1.1 vs 1.2 distinction | README and proof guide | `SOURCE_CHECKED` | same, "What is claimed" |
| Seven groups of numerical checks | upstream README | `UNVERIFIED` (author's description; README says they are not a working implementation) | same |
| Method precedent | Dias and Lima constant extraction reproduced for OpenAI's Theorem D.1 | `REPLICATED` | `research_notes/dias-lima-constants-audit-2026-12-17.md` |

## 3. Assignments

- **A. Source freeze.** Fetch the commit and tag, every release asset, the TeX source, the proof-checks
  archive and the Lean files. Record commit, tag object, asset IDs, sizes and SHA-256 digests in a
  manifest; compare with the repository's `SHA256SUMS.txt` and report mismatches. Store originals
  read-only outside the hub's Lean project and outside git. Bound: network and disk only. Done when the
  manifest is complete and every discrepancy is listed.
- **B. Dependency map.** From the TeX source, build the graph of every lemma, proposition, equation and
  appendix result Theorem 1.2 needs. Give each node a status: `VERIFIED` (re-derived here),
  `PARTIALLY_VERIFIED`, `CLAIMED`, `CONTRADICTED`, `NOT_TESTED`. Flag circularity, hidden nonuniform
  advice and model mismatch. Done when every node on the path to Theorem 1.2 has a status.
- **C. Independent complexity derivation.** Re-derive the single-tape cost from the paper's algorithm
  with all charges explicit, and check the step from the displayed `(Y, n, d, D_*)` expression to
  `L_q[1/2, sqrt(12)]`, including rounding and lower-order factors. Negative control: show the
  derivation detects a deliberately dropped charge (for instance omit head travel and show the exponent
  constant changes). Done when the derivation either reproduces the constant or names the step that
  fails.
- **D. Concrete quantification.** Using C's constants, evaluate the bound at named `q` (including
  256-bit) and compare with Pollard rho's `O(sqrt(n))` group operations, following the method of the
  Dias-Lima audit. State sensitivity to each hidden constant. Do not invent constants that C did not
  establish. Done when the table and sensitivity analysis exist, with a plain statement of what they do
  and do not imply.
- **E. Lean supplements.** Build the supplementary Lean checks in the pinned toolchain in isolation;
  map each theorem to the mathematical claim it supports and say whether it connects to the concrete
  algorithm or only to generic tape-rate implications. Emit receipts. Bound: sequential Lean build.

## 4. Required artifacts

Per `docs/capsule-standard.md` section 4. A: manifest. B: dependency graph (JSON or DOT) and claim
ledger. C: derivation document and control. D: table and sensitivity analysis. E: receipts and axiom
output. Every assignment ends with a `REPORT.md` carrying claim-level statuses and limitations.

## 5. Acceptance gates

Machine gates from `GOVERNANCE.md`. Capsule-specific: no upstream file enters `CalcTheory/` or git;
no real-curve or key experiments; D may not state attack feasibility; every constant traces to a
step in C or is marked `UNVERIFIED`. Then referee report and maintainer classification.

## 6. Result and classification

| Axis | Value | Evidence |
| --- | --- | --- |
| Problem status | `CONJECTURED` | intake only; author's claims pending independent review |
| Formal | none | |
| Review | none | |
| Novelty | `UNASSESSED` | |
