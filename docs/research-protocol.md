# Mathematical research workflow (MW)

Status: P2 integrated program under the 2026-12-13 operator directive (reconciling the 2026-11-26 priority override and 2026-11-25 Riemann study directive). Source: [architecture handoff]([engine issue 4, private]). MW acceptance gates (MW-001A through MW-006) remain binding and are exercised on substantive research pilots (beginning with EF-COMPAT-001 / EF-001) rather than blocking active mathematical research. Existing scope and verification rules remain binding.

## Upstream patterns
- [Open Math Harness](https://github.com/openmathmodel/open-math-harness): shared research board, isolated workspaces, persistent proof candidates, capability boundaries. Do not depend on its managed deployment.
- [ProofCouncil](https://github.com/eth-sri/proof-council): configurable author/critic DAG, traces, resumability, cost accounting. Pilot local subscription-only mode only after checking configuration and no paid fallback.
- [LEAP](https://github.com/google-deepmind/superhuman/tree/main/leap): OR goal, AND decomposition, checked composition, alternate strategies.
- [Lean Blueprint](https://github.com/PatrickMassot/leanblueprint): readable dependency documentation. Coordinate elaborated theorem indexing with issue #2.

## Session contract
1. Read AGENTS, this protocol, PROJECT_CONFIG, roadmap, newest session log and decisions. Inspect local status and upstream; never overwrite other work.
2. Select first unblocked MW assignment. Recover its frozen statement, graph, evidence and last handoff. Claim it before modifying shared state; until a lease tool exists, use a recorded manager claim and run one session at a time.
3. Separate problem statement, hypothesis, candidate proof, experiments and referee verdict. Freeze scope, assumptions, source pins, resource cap and acceptance gates before testing.
4. Record distinct proof alternatives and their required subgoals. An AND route closes only when all premises and the composition are checked. Failed approaches do not refute a claim.
5. Search for counterexamples and prior art. Use exact synthetic controls and independent oracle. Retain failures and timeouts.
6. Formal promotion requires original-statement alignment, strict Lean audit and reviewed dependency/axiom closure. Never label empirical evidence as a proof. Novelty is a separate verdict.
7. Record changed paths, evidence hashes, toolchain, verification commands, limitations and next task. Manager commits hub changes; route work stays in route directories. No paid API, GPU or toolchain changes without approval.

## Evidence discipline
Added 2026-12-17. These rules extend steps 5 and 6 above. They add no new files, gates or priorities.

1. Claim-level status. Each significant claim carries its own status: the `cert-receipt` statuses for Lean results (`KERNEL_VERIFIED`, `DUAL_KERNEL_VERIFIED`), otherwise `REPLICATED` (independently recomputed), `SOURCE_CHECKED` (read in the primary source, URL and version recorded), `CONDITIONAL` (assumptions named), `CONJECTURED`, `REFUTED` or `UNVERIFIED`. Evidence for one claim never promotes another. A constant or statement copied from a note stays `UNVERIFIED` until it is checked against its source or its data.
2. Prior art first. Before proposing a method, theorem or direction, search the literature and the formalization libraries, and record one of: already known, known but not formally verified, partly reproduced, new. Rediscovery is not novelty.
3. Fresh-eyes review before promotion. A result that would change a gate, a roadmap status or a public claim is reviewed by a reader who receives the statement, the sources and the evidence but not the author's reasoning, and whose task is to find why it is wrong. A check that cannot fail (code that reuses its own output) is not evidence.
4. No premature closure. After a significant result, name the strongest remaining open question, say whether existing evidence constrains it, and whether one bounded experiment or formalization could settle it. Stop when returns diminish or cost exceeds the claim's value. Finishing an assigned task does not prove a direction is exhausted, and it does not widen scope without manager approval.

## Priority queue and gates
| ID | Deliverable | Acceptance |
| --- | --- | --- |
| MW-001A | Problem capsule, versioned schema, graph validator, AC-001 pilot | Validates real existing evidence references; rejects cycles, missing nodes and invalid promotion; tests pass |
| MW-001B | Manual claims, attempt records, independent review and handoff | Duplicate claims rejected; interrupted session can recover; one pilot independently reviewed |
| MW-002 | Local Lean LSP/premise search and ProofCouncil evaluation | Pinned versions, mock and known-answer smoke, no paid fallback; no change to hub Lean |
| MW-003 | Elaborated theorem registry | Coordinate issue #2; fully qualified types, imports, axioms and dependency provenance verified |
| MW-004 | Proof DAG progression and reusable lemmas | Checked composition, deterministic resume, no prose-only acceptance |
| MW-005 | Controlled workflow comparison | Frozen 24 synthetic known-answer/false/underspecified targets; matched budgets, false acceptances, time, cost and reproducibility reported |
| MW-006 | Public collaboration preparation | Licensing and secret audit, clean examples, contribution docs and CI; no visibility change without explicit instruction |

Core gate to resume routine route work: MW-001A through MW-005 accepted and reviewed by manager, or operator changes priority. MW-006 does not authorize public release. Blocked assignments require documented blockers; choose next independent MW item rather than silently returning to route work.

## Layout
Additive: research/problems/<ID>/ (statement, problem metadata, graph, attempts, review, result); schemas/; workflows/; tools/research/; tests. Use existing experiment_registry and CalcTheory proofs as authoritative sources. Raw private transcripts, credentials and generated scratch stay outside tracked files. No bulk migration; AC-001 is a reference-only pilot first. Existing AC-001D and all other route work preserved but deprioritized.

## Current checkpoint (updated 2026-12-13)
Local Node 22.22.1 replay verified on 2026-12-13: `node --test tools/research/*.test.mjs` passed 159/159 tests across 11 suites (0 failures, including 8 P1 `cert-receipt/v1` fail-closed tests and 2 live MW-003 Lean theorem-exporter integration tests); `node tools/research/validate.mjs` and `node tools/research/verify-evidence.mjs` passed against live local git objects on both `AC-001` and the new real pilot capsule `research/problems/EF-001/problem.json`; MW-001A independent Draft 2020-12 schema parity verified 18/18 via `python3 tools/research/schema-parity-test.py`; MW-003 bounded local Lean theorem exporter (`tools/research/export_calc_theorems.lean` + `tools/research/mw003-export.mjs`) verified live on all 5 `CalcTheory` modules (96 declarations, 32/32 statement-proof `SAME_EXPORT` bindings, 0 unexpected axioms, feeding `registry-interchange.mjs`); six locally replayed `KERNEL_VERIFIED` receipts `research/problems/EF-001/receipts/ef-compat-001-{a2,b1,b2,b3,c2,c3}.json` (EF-COMPAT-001 Gate G1, 8/8) validated against `schemas/cert-receipt-v1.schema.json` by both validators. Executable anti-staleness snapshot added at `scripts/calc-state-snapshot`. Remaining open gates: MW-001A formal manager acceptance; MW-001B independent cold review of a real pilot; MW-002 real Lean LSP/premise discovery and ProofCouncil runtime check; MW-003 issue #2 registry review; MW-004 checked Lean proof receipts and persistent DAG resume; MW-005 held-out live controlled comparison; MW-006 full release audit (all release gates open; `Desalzes/Calc_Theory` remains private). See newest `SESSION_LOG.md` for live status.
