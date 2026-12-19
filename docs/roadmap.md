# Research programs and status

This is Dingbat's living status page: the table below, the next steps, and a dated status log at the end.
The table was written on 2026-12-18, at the time of migration; later changes are in the status log. "Recorded" means the private engine's ledger says it
happened and nobody outside has replayed it; "replayed here" means the migration ran it from this tree
(commands in [reproducing.md](reproducing.md)). Definitions: [research-standards.md](research-standards.md).

| Program | Question | Migrated | Where it stands |
| --- | --- | --- | --- |
| P0 | Can three independent Lean developments (Anthropic's `zeta-23-lean` Weil explicit formula, `LeanCert` interval arithmetic, `zeta-lab` certified zero data) be composed into one kernel-checked certificate? (EF-COMPAT-001) | `experiments/EF-COMPAT-001`, capsule `research/problems/EF-001`, six receipts, logs | Recorded in the engine: gate G1 (8 of 8) with six `KERNEL_VERIFIED` receipts. For G2 and G3 the engine's own `STATUS.md` reports bridges 1 to 3 as proved at `a = 4/5`, not at the frozen `a = 1/2`, and leaves closing the gates to the management session; no G2 or G3 receipt exists here, only unreceipted logs. Assignment B (exact-rational enclosure of the finite zero sum) was accepted `CONDITIONAL` after a referee report. **Not replayed independently, and not replayed here:** the heaviest module needs about 7 GiB. An older G3 approach (16 Dec) does not compile (`sorryAx`) and is staged only. |
| P1 | Reusable certificate receipts | `schemas/`, `tools/research/cert-receipt.mjs`, `research/receipt-v2-examples/` | v1 validator and tests: replayed here, passing. v2 (dual kernel, trusted-runner list, challenge manifest) is a **draft**: it passed a second-reader review inside the engine and its fixes were applied; no external review yet. Receipts attest the named environment only. |
| P2 | Capsule, proof DAG, coordination and benchmark tooling (MW gates) | `tools/research/`, `workflows/`, `research/benchmarks/` | Replayed here: all tests pass except two held tests of the Lean exporter (bound to the engine layout). Formal manager acceptance, cold review and the release audit gates are open. |
| P3 | Exact-rational Weil-form checks (EF-002 to EF-010) | `experiments/weil/` | The EF-003 step 3a verifier (exact `LDL^T`, Sylvester inertia, Lemma 3.2 bound, receipt emission) is replayed here: 20 of 20 tests pass. Numerical instrument checks are exploratory. |
| P4 | Reproduce the invariant-subspace result (`arXiv:2612.12033`, ISP-LP) | capsule `ISP-001`, static audit note | A static audit of the pinned upstream was done. The build and axiom replay were run here on 2026-12-19 (assignment A): `lake build Solution` and `lake env lean Audit.lean` at the pinned commit on `v4.34.1` both exit 0, and all eight exported theorems report only the three standard axioms, with a planted-`sorry` control that the audit caught. That is a same-project AI replay (level 1 to 2), not an outside review; whether the Lean statements match the paper's abstract (assignment B) is still untested. Newer work sits uncommitted in the engine and is not migrated. |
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

1. Fix or retire the two held tests of the Lean exporter that assume the engine's layout.
2. Review the MW gates (MW-001A to MW-005) against their acceptance columns in
   [research-protocol.md](research-protocol.md) and record each as accepted or open here.

## Status log

Newest first. One dated line per change of status, with the pull request or commit.

- 2026-12-19: ISP-001 assignment A was run: the pinned ISP-LP tree builds on `v4.34.1` with the pinned Mathlib (8938 modules, exit 0, 7.13 GB peak) and all eight exported theorems depend only on `propext`, `Classical.choice`, `Quot.sound`; receipt `ISP-LP-001-A`, negative control included (#4). The P4 Lean build is no longer unrun; statement alignment stays open.
- 2026-12-19: every capsule evidence pin now resolves in this tree: ISP-001 and EF-001 STATUS.md were re-pinned, EF-001's three pins to held-back survey files were dropped (statement source is now `experiments/EF-COMPAT-001/STATUS.md`), and the evidence exemption in [GOVERNANCE.md](../GOVERNANCE.md) was removed.
- 2026-12-19: Dingbat became the home for open work, with its status kept here and its decisions in
  [DECISIONS.md](../DECISIONS.md); the research protocol was adapted from the engine's.
- 2026-12-18: seeded from the private engine and made public after the release audit.
