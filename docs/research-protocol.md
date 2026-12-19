# Mathematical research workflow (MW)

Status: Dingbat's working protocol. It was carried over from the private research engine on 2026-12-18 and adapted on 2026-12-19, when Dingbat became the home for open work ([DECISIONS.md](../DECISIONS.md)). The MW acceptance gates below (MW-001A to MW-006) remain binding and are exercised on real research capsules, starting with EF-001, rather than blocking research. The scope rails in [AGENTS.md](../AGENTS.md) and the verification rules remain binding.

## Upstream patterns
- [Open Math Harness](https://github.com/openmathmodel/open-math-harness): shared research board, isolated workspaces, persistent proof candidates, capability boundaries. Do not depend on its managed deployment.
- [ProofCouncil](https://github.com/eth-sri/proof-council): configurable author/critic DAG, traces, resumability, cost accounting. Pilot local subscription-only mode only after checking configuration and no paid fallback.
- [LEAP](https://github.com/google-deepmind/superhuman/tree/main/leap): OR goal, AND decomposition, checked composition, alternate strategies.
- [Lean Blueprint](https://github.com/PatrickMassot/leanblueprint): readable dependency documentation. Elaborated theorem indexing is MW-003 below.

## Session contract
1. Read [AGENTS.md](../AGENTS.md), this protocol, the [roadmap](roadmap.md) (status and next steps) and the newest entries of [DECISIONS.md](../DECISIONS.md). Inspect local status, open pull requests and upstream; never overwrite other work.
2. Select first unblocked MW assignment. Recover its frozen statement, graph, evidence and last handoff. Claim it before modifying shared state: until a lease tool exists, open a draft pull request or an issue naming the assignment, and keep to one claim per assignment.
3. Separate problem statement, hypothesis, candidate proof, experiments and referee verdict. Freeze scope, assumptions, source pins, resource cap and acceptance gates before testing.
4. Record distinct proof alternatives and their required subgoals. An AND route closes only when all premises and the composition are checked. Failed approaches do not refute a claim.
5. Search for counterexamples and prior art. Use exact synthetic controls and independent oracle. Retain failures and timeouts.
6. Formal promotion requires original-statement alignment, strict Lean audit and reviewed dependency/axiom closure. Never label empirical evidence as a proof. Novelty is a separate verdict.
7. Record changed paths, evidence hashes, toolchain, verification commands, limitations and next task. Submissions stay in their capsule's submission directory and arrive by pull request; a maintainer merges and classifies them ([GOVERNANCE.md](../GOVERNANCE.md)). Add a dated line to the roadmap's status log when a status changes. No paid API, GPU or toolchain changes without a maintainer's approval.

## Evidence discipline
Added 2026-12-17. These rules extend steps 5 and 6 above. They add no new files, gates or priorities.

1. Claim-level status. Each significant claim carries its own status: the `cert-receipt` statuses for Lean results (`KERNEL_VERIFIED`, `DUAL_KERNEL_VERIFIED`), otherwise `REPLICATED` (independently recomputed), `SOURCE_CHECKED` (read in the primary source, URL and version recorded), `CONDITIONAL` (assumptions named), `CONJECTURED`, `REFUTED` or `UNVERIFIED`. Evidence for one claim never promotes another. A constant or statement copied from a note stays `UNVERIFIED` until it is checked against its source or its data.
2. Prior art first. Before proposing a method, theorem or direction, search the literature and the formalization libraries, and record one of: already known, known but not formally verified, partly reproduced, new. Rediscovery is not novelty.
3. Fresh-eyes review before promotion. A result that would change a gate, a roadmap status or a public claim is reviewed by a reader who receives the statement, the sources and the evidence but not the author's reasoning, and whose task is to find why it is wrong. A check that cannot fail (code that reuses its own output) is not evidence.
4. No premature closure. After a significant result, name the strongest remaining open question, say whether existing evidence constrains it, and whether one bounded experiment or formalization could settle it. Stop when returns diminish or cost exceeds the claim's value. Finishing an assigned task does not prove a direction is exhausted, and it does not widen scope without a maintainer's approval.

## Priority queue and gates
| ID | Deliverable | Acceptance |
| --- | --- | --- |
| MW-001A | Problem capsule, versioned schema, graph validator, AC-001 pilot | Validates real existing evidence references; rejects cycles, missing nodes and invalid promotion; tests pass |
| MW-001B | Manual claims, attempt records, independent review and handoff | Duplicate claims rejected; interrupted session can recover; one pilot independently reviewed |
| MW-002 | Local Lean LSP/premise search and ProofCouncil evaluation | Pinned versions, mock and known-answer smoke, no paid fallback; no change to the Lean project in `formal/calc-theory/` |
| MW-003 | Elaborated theorem registry | Fully qualified types, imports, axioms and dependency provenance verified |
| MW-004 | Proof DAG progression and reusable lemmas | Checked composition, deterministic resume, no prose-only acceptance |
| MW-005 | Controlled workflow comparison | Frozen 24 synthetic known-answer/false/underspecified targets; matched budgets, false acceptances, time, cost and reproducibility reported |
| MW-006 | Public collaboration preparation | Licensing and secret audit, clean examples, contribution docs and CI. Done for the release: the repository went public on 2026-12-18. Keep these checks passing for every later change |

MW-001A through MW-005 are accepted when a maintainer has reviewed each one against its acceptance column; the roadmap records which are open. Blocked assignments need a documented blocker; pick the next independent item rather than leaving the blocker silent.

## Layout
Additive: research/problems/<ID>/ (statement, problem metadata, graph, attempts, review, result); schemas/; workflows/; tools/research/; tests. Use `tools/experiment_registry/` and the proofs in `formal/calc-theory/` as authoritative sources. Raw private transcripts, credentials and generated scratch stay outside tracked files. AC-001 is a reference-only pilot.

## History

The engine's checkpoint of 2026-12-13 (test counts, exporter runs, open gates) is in this file's git history; [provenance.md](provenance.md) says what the migrated evidence can and cannot prove. Current status is in the [roadmap](roadmap.md).
