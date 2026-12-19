# EF-001: explicit-formula three-way certificate compatibility

Capsule face for the existing MW problem capsule `problem.json` (EF-COMPAT-001 / EF-001A). The
authoritative evidence lives in `experiments/EF-COMPAT-001/` on branch `research/ef-compat-001` and
in the eight `KERNEL_VERIFIED` receipts under `receipts/` (six for gate G1, two for the G2 joint fixtures). This file adds assignments; it moves nothing.

## 1. Research question

Given the 29 height-100 certified nontrivial zeros of the Riemann zeta function (simple, on
`Re(s) = 1/2`, `0 < Im(rho) <= 100`) and the even test function `k_a(u) = (1 - u^2/a^2)^3` on
`|u| <= a` with `a = 1/2` (Fourier transform `h_a`), produce a kernel-checked Lean proof, standard
axioms only, of explicit rational bounds `L_100 <= S_100 <= U_100` on the finite weighted zero sum
`S_100`, composed through proved semantic bridges with zeta23's Weil explicit formula.

Definition of `S_100` (added 2026-12-17 on referee request): the sum over the 29 zeros with positive
ordinate `gamma_k`, each counted once (multiplicity one), of `h_a(gamma_k)`, with no `1/(2 pi)` factor;
the sum over all 58 zeros including conjugates is twice this because `h_a` is even.

Known statement gap (2026-12-17): the kernel-checked `IntervalBridge` of G3 is stated at `a = 4/5`,
not the frozen statement's `a = 1/2`; the Lean worktree's `STATUS.md` says the roadmap's own test
function is not yet proved. "G3 passed" therefore certifies a neighbouring statement, and aligning the
two is assignment C's first item. The transform is `Zeta23.paperFT` (the name `Zeta23.EF.paperFT` in
older notes does not exist).

Not asked: anything about the Riemann hypothesis, zeros above height 100, or new zero certification.

## 2. Source material

| Source | Pin | Status | Checked in |
| --- | --- | --- | --- |
| zeta23 (formal Weil explicit formula) | `experiments/EF-COMPAT-001/sources.lock.json` on `research/ef-compat-001` | `SOURCE_CHECKED` | reposcert inventory (held back from this release; no longer pinned as evidence) |
| LeanCert (kernel-only interval arithmetic), `v4.36.0` | same lock file | `SOURCE_CHECKED` | same |
| zeta-lab `RHHeight100` (29 certified brackets, width `1/100`) | same lock file | `SOURCE_CHECKED`, bracket widths replayed 2026-12-17 | `docs/roadmap.md` P0 row |
| Gates G1 to G3 | commits `8efed8f`, `c999970`, `0e5b983` on `origin/research/ef-compat-001` | G1 `KERNEL_VERIFIED` (six receipts); G2.1 and G2.3 joint fixtures `KERNEL_VERIFIED` (two receipts, `ef-compat-001-g21` and `-g23`, level 1: engine replays by the same project); G3 bridges 1 to 3 recorded as proved in the engine at `a = 4/5`, gates not closed, no G3 receipt | `experiments/EF-COMPAT-001/STATUS.md`, `SESSION_LOG.md` |
| Independent replay gates | [issue #11]([engine issue 11, private]) | open | |

## 3. Assignments

- **A. Independent replay of G2 and G3.** On a clean checkout of `research/ef-compat-001` in the
  unified `v4.35.0-rc2` / Mathlib `065356127b1d` environment, rebuild `OrdinateIntervals`,
  `FourierConvention` and `IntervalBridge`; record exit codes, log hashes, `#print axioms` for every
  theorem, and emit one `cert-receipt/v1` receipt per module. Bound: sequential Lean build, peak
  memory near 7 GiB for `IntervalBridgeData`, 1 to 2 hours. Done when every receipt validates and the
  statement hashes match the branch.
- **B. EF-001A exact-rational cross-check.** Independently of Lean, compute `S_100` under the 29
  bracket and simplicity assumptions with exact rational arithmetic (stdlib `fractions` only) and
  compare with the session-log estimate (between `-0.00027` and `-0.00013`). Include a negative
  control: perturb one bracket by `1/100` and show the result moves out of the stated range. Bound:
  one core, minutes. Done when the script, output and control run are in the submission.
- **C. Statement alignment review.** Read `problem.json`'s frozen statement against the Lean
  declarations of the three G3 modules and say, declaration by declaration, whether each is a theorem
  about the actual zeros or about a representative, and what assumption carries each gap. Done when the
  table covers every exported theorem.
- **D. Prior art.** For the EF-001A finite weighted sum itself: is a kernel-checked bound of this kind
  already in `Garald1/RSBounds`, `teal-sea/zeta-lab` or Mathlib? Record known, known-not-formalized,
  partly reproduced or new, with the exact declarations compared.

## 4. Required artifacts

Per `docs/capsule-standard.md` section 4. For A: receipts under `receipts/`, build logs with hashes,
the exact commands. For B: script, output, control run, `REPORT.md`. For C and D: `REPORT.md` with a
table and the pinned declarations.

## 5. Acceptance gates

Machine gates from `GOVERNANCE.md`. Capsule-specific: Lean work stays on the pinned toolchain of
`research/ef-compat-001`, not the hub's; no `native_decide`; receipts validate with
`node tools/research/cert-receipt.mjs`. Then referee report and maintainer classification.

## 6. Result and classification

| Axis | Value | Evidence |
| --- | --- | --- |
| Problem status | `EMPIRICAL` (from `problem.json`) | G1 receipts; G2 and G3 bridges 1 to 3 recorded as proved in the engine at `a = 4/5` (see section 1), gates not closed, not replayed by any independent party |
| Formal | `KERNEL_VERIFIED` for G1 nodes A2, B1 to B3, C2, C3 | `receipts/ef-compat-001-*.json` |
| Review | `INDEPENDENTLY_REVIEWED` for assignment B (a separate AI run of the same model family, no human referee; classified by the maintainer's session; below level 3 of `docs/research-standards.md` until a human or other-family replay) | `reviews/2026-12-17-claude-sonnet-referee-B.md` |
| Novelty | `UNASSESSED` | assignment D |

### Assignment B: accepted as CONDITIONAL (2026-12-17)

Submission `submissions/claude-sonnet-B/`: exact-rational enclosure, positive ordinates, `a = 1/2`,
`S_100` in `[-131948290213/500000000000000, -71963874927/500000000000000]` (about `-0.000264` to
`-0.000144`), outward-rounded to `1/10^15`. Conditional on the 29 upstream brackets each holding one
simple zero on `Re s = 1/2` and no other zero with `0 < Im <= 100` (assignment A replays those
theorems). Referee: rerun matched byte for byte; derivative constant `1/320`, whole-bracket remainder,
series tail at `z` near `98.8` and per-bracket containment checked independently; the enclosure is
within about `9e-8` of the tightest possible given the bracket width. Lies inside the 2026-12-14
session-log estimate. Extra: at `a = 4/5` the same method gives `[0.003735886, 0.003766228]`, inside
the Lean-proved range `[0.003688227, 0.003814122]`. Weaknesses recorded: the controls are weaker than
the result (one-bracket shift leaves the stated range for only 3 of 29 brackets; planted errors
exercised only the `k = 0` series). Credit: Reproduction (contributor), Review (referee), in
`results/contribution-ledger.json`.

Superseded: branch `research/ef-g3-ordinate-bridge-2026-12-16` does not compile (`sorryAx`).
