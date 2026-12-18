# Capsule standard

A capsule is one bounded mathematical question with its sources, assignments, required artifacts and
gates, written so that a contributor or an agent can take one assignment without reading the rest of
the repository. This is Dingbat's counterpart to Wingnut's challenge capsule, adapted to mathematics:
there is no score, and acceptance is a referee's and maintainer's call under `GOVERNANCE.md`.

Capsules live in `research/problems/<ID>/`. The layout is additive to the existing MW problem
capsules (`schemas/problem-v1.schema.json`); nothing already there moves.

## Layout

```
research/problems/<ID>/
  problem.json        existing problem-v1 capsule: frozen statement, pinned evidence, proof graph, next
  CAPSULE.md          this standard's human-readable face (sections below)
  receipts/           cert-receipt/v1 receipts for kernel-checked results
  reviews/            referee reports, <date>-<handle>.md
  submissions/        one directory per submission, <handle>-<assignment>/
```

`problem.json` stays the machine-readable truth; `CAPSULE.md` must agree with it, and the
maintainer updates both together. IDs keep the route prefix already in use (`EF-`, `AC-`, `ISP-`,
`ECD-`) followed by a three-digit number.

## CAPSULE.md sections

1. **Research question.** The exact statement, with every definition and assumption, in words a
   referee can check against `problem.json`'s `statement.text`. Say what is not being asked.
2. **Source material.** Paper and version, repositories with commit pins, existing proofs and related
   results, known discrepancies. Each entry carries a status (`SOURCE_CHECKED`, `UNVERIFIED`) and a
   path to the repository note that checked it.
3. **Assignments.** Lettered, bounded, independently executable. Typical kinds: proof reconstruction,
   counterexample search, computational reproduction, Lean formalization, prior-art investigation,
   complexity or constant quantification, independent replay of an existing receipt. Each names its
   resource bound (memory, wall time, toolchain) and what "done" looks like.
4. **Required artifacts.** Per assignment: scripts that rerun from a clean checkout, the candidate
   proof or counterexample or result table, the negative control and its run, source citations, a
   `REPORT.md` with claim-level statuses and limitations, and for Lean work the `#print axioms`
   output and a `cert-receipt/v1` receipt.
5. **Acceptance gates.** The machine gates from `GOVERNANCE.md` plus anything capsule-specific
   (a toolchain pin, a statement-alignment check against a named declaration, an exact-arithmetic
   requirement). Then the referee report and the maintainer's classification.
6. **Result and classification.** Filled by the maintainer. Evidence, formal, review and novelty axes
   stated separately (`GOVERNANCE.md`), with the evidence each rests on. Negative results and
   superseded attempts stay listed.

## Rules

- A capsule asks one question. If an assignment grows a second question, it becomes a new capsule.
- Sources are pinned, never paraphrased from memory. An unreachable source stays `UNVERIFIED`.
- Every assignment can fail. One that cannot (it checks code against its own output) is not an
  assignment.
- No capsule may require real keys, wallets, transactions or anything outside the synthetic
  known-answer rail in `AGENTS.md`.
- Resource bounds are honest about this machine: Lean replays that need more than a few gigabytes say
  so, and sequential Lean builds stay sequential.
- Cutting a capsule from a research program does not change that program's priority or move its
  authoritative evidence. The capsule cites the evidence where it lives.

## Checking a capsule

```bash
node tools/research/validate.mjs research/problems/<ID>/problem.json
node tools/research/verify-evidence.mjs research/problems/<ID>/problem.json
```

Both must pass before a capsule is listed in `README.md`. Neither is a mathematical verification.
