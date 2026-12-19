# Research programs and status

This is Dingbat's living status page: the table below, the next steps, and a dated status log at the end.
The table was written on 2026-12-18, at the time of migration; later changes are in the status log. "Recorded" means the private engine's ledger says it
happened and nobody outside has replayed it; "replayed here" means the migration ran it from this tree
(commands in [reproducing.md](reproducing.md)). Definitions: [research-standards.md](research-standards.md).

| Program | Question | Migrated | Where it stands |
| --- | --- | --- | --- |
| P0 | Can three independent Lean developments (Anthropic's `zeta-23-lean` Weil explicit formula, `LeanCert` interval arithmetic, `zeta-lab` certified zero data) be composed into one kernel-checked certificate? (EF-COMPAT-001) | `experiments/EF-COMPAT-001`, capsule `research/problems/EF-001`, eleven receipts, logs | Recorded in the engine: gate G1 (8 of 8) with six `KERNEL_VERIFIED` receipts, plus two receipts for the G2 joint fixtures (G2.1 and G2.3, engine replays by the same project). For G3 the engine's own `STATUS.md` reports bridges 1 to 3 as proved at `a = 4/5`, not at the frozen `a = 1/2`, and leaves closing the gates to the management session; three G3 receipts (G3.1, G3.2, G3.3c) now come from a replay run here. Assignment B (exact-rational enclosure of the finite zero sum) was accepted `CONDITIONAL` after a referee report. **Replayed here on 2026-12-19, not replayed independently:** assignment A rebuilt the whole pinned environment from source on one host (102 + 79 + 135 modules to the recorded 316, then the five bridges, all exit 0) and reproduced the recorded axiom output line for line, with peaks within 0.2 percent; the heaviest module needs about 7 GiB. That is a same-project replay (level 1 to 2), so the independent-replay gate stays open, and because the bridge is stated at `a = 4/5` the frozen statement is still unproved. An older G3 approach (16 Dec) does not compile (`sorryAx`) and is staged only. |
| P1 | Reusable certificate receipts | `schemas/`, `tools/research/cert-receipt.mjs`, `research/receipt-v2-examples/` | v1 validator and tests: replayed here, passing. v2 (dual kernel, trusted-runner list, challenge manifest) is a **draft**: it passed a second-reader review inside the engine and its fixes were applied; no external review yet. Receipts attest the named environment only. |
| P2 | Capsule, proof DAG, coordination and benchmark tooling (MW gates) | `tools/research/`, `workflows/`, `research/benchmarks/` | Replayed here: all 188 Node tests pass (the Lean theorem exporter and its two tests were not migrated; see [reproducing.md](reproducing.md)). Formal manager acceptance, cold review and the release audit gates are open. |
| P3 | Exact-rational Weil-form checks (EF-002 to EF-010) | `experiments/weil/` | The EF-003 step 3a verifier (exact `LDL^T`, Sylvester inertia, Lemma 3.2 bound, receipt emission) is replayed here: 20 of 20 tests pass. Numerical instrument checks are exploratory. |
| P4 | Reproduce the invariant-subspace result (`arXiv:2612.12033`, ISP-LP) | capsule `ISP-001`, static audit note | A static audit of the pinned upstream was done; the Lean build and axiom replay have not been run. No newer ISP-001 work exists outside this tree. |
| P5 | ECDLP, tensor, algebraic and matrix-multiplication frontier | `experiments/*`, capsules `ECD-001` and `AC-001`, audit notes under `research/notes/` | Synthetic known-answer measurements and source audits (Theorem D.1 activation audit, `L[1/2, sqrt(12)]` constant extraction, Anthropic ETH counting audit, Kangaroo-family studies, Boolean tensor networks, algebraic relations). Tests of these experiments pass here. Measurements are not proofs, and source audits do not establish that the sources are correct. |

## Other tracks

- Riemann-hypothesis source study (`research/riemann-study/`): summaries of published AI attempts. Reader notes, not verification of the papers.
- Lean invariants (`formal/calc-theory/`): replayed here from a fresh directory: strict audit "21 proved, 0 open, 87 declarations", 9 of 9 audit fixtures.
- Ramanujan continued-fraction experiments (`research/ramanujan/`): Python reproductions pass their tests; the Lean Apery file is staged.

## Not migrated (and why)

Interval discrete-log algorithm library and the Lean puzzle-route statements are staged for a decision;
agent instructions, session history and GPU scheduling are private; third-party clones are cited by
pin ([THIRD_PARTY.md](../THIRD_PARTY.md)). This list is intentionally short and non-specific about
private infrastructure.

## Open questions people can take

Each capsule's `CAPSULE.md` lists bounded assignments. Good first picks: reproduce EF-001 assignment A
(replay the 29 bracket theorems), referee EF-001 assignment B again with fresh eyes, run the ISP-001 Lean
build and axiom audit, or derive the `L[1/2, c]` constant for ECD-001.

## Next steps

Repository upkeep, in order. Research assignments are in each capsule's `CAPSULE.md`.

1. Review the MW gates (MW-001A to MW-005) against their acceptance columns in
   [research-protocol.md](research-protocol.md) and record each as accepted or open here.

## Status log

Newest first. One dated line per change of status, with the pull request or commit.

- 2026-12-19: ECD-001 sources were frozen (all four hashed release assets match the upstream `SHA256SUMS.txt`, tag resolves to the pinned commit) and assignment E's supplementary Lean checks were built in isolation on Lean `v4.30.0-rc2` with the pinned Mathlib: exit 0, all 17 named declarations on the three standard axioms, reproducing the author's recorded source hashes, Lean commit and audit counts, with two planted-`sorry` controls (one propagating to the main theorem). The checks are conditional implications about a cost expression and about tape locality; none reaches the concrete algorithm, so nothing here bears on Theorem 1.2.
- 2026-12-19: EF-001 assignment A was replayed from a clean checkout: the pinned environment was rebuilt from source to the recorded 316 modules and the five bridge modules recompiled, every stage exit 0, and all 30 audited declarations reproduced the recorded `[propext, Classical.choice, Quot.sound]` output line for line; receipts `EF-COMPAT-001-G31`, `-G32`, `-G33C`. Two notes on the recorded procedure: the documented 5 GiB per-module cage is not enforced (the heavy module peaked at 6.72 GiB uncaged), and the bridge log hashes in the engine's `STATUS.md` match no log committed here because the migrated copies were sanitised. G3 is still not closed for the frozen `a = 1/2` statement, and the independent-replay gate stays open.
- 2026-12-19: added the EF-001 G2.1 and G2.3 receipts (copied from the engine on the operator's word; `KERNEL_VERIFIED`, level 1). The capsule, this page and the provenance notes now count eight receipts.
- 2026-12-19: checked the engine for newer invariant-subspace work: its `experiments/ISP-LP-001/` holds only a clone of the upstream project (already pinned in [THIRD_PARTY.md](../THIRD_PARTY.md)) and empty folders, so there is nothing to migrate.
- 2026-12-19: retired the two held Lean exporter tests: the exporter (`tools/research/mw003-export*`) and its tests were never migrated into this tree, so nothing here assumes the engine layout; `node --test tools/research/*.test.mjs` passes 188 of 188.
- 2026-12-19: every capsule evidence pin now resolves in this tree: ISP-001 and EF-001 STATUS.md were re-pinned, EF-001's three pins to held-back survey files were dropped (statement source is now `experiments/EF-COMPAT-001/STATUS.md`), and the evidence exemption in [GOVERNANCE.md](../GOVERNANCE.md) was removed.
- 2026-12-19: Dingbat became the home for open work, with its status kept here and its decisions in
  [DECISIONS.md](../DECISIONS.md); the research protocol was adapted from the engine's.
- 2026-12-18: seeded from the private engine and made public after the release audit.
