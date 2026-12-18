# ECDLP frontier intake — 2026-12-06

Status: literature/repository documentation review; no code imported, executed or proof replayed. Operator request: research new ECC/DLP sources and identify reusable ideas. The private Calc Theory hub is canonical; existing MW adoption priority and synthetic-only scope remain in force. No changes to existing experimental verdicts.

## Relevance register

| Priority | Source | Evidence and relevance | Disposition |
|---|---|---|---|
| P0 | [fast-ecdlp](https://github.com/kaarelkaarelson/fast-ecdlp) | [Verification](https://github.com/kaarelkaarelson/fast-ecdlp/blob/main/VERIFICATION.md), [claims](https://github.com/kaarelkaarelson/fast-ecdlp/blob/main/docs/CLAIMS.md), [reproduction](https://github.com/kaarelkaarelson/fast-ecdlp/blob/main/docs/REPRODUCE.md). Upstream reports standard-axiom and second-kernel checks for a selected theorem; broader results remain paper-level or conditional. | Isolated read-only reference after license and pin review; adopt statement comparison, proof scope inventory and reproducibility receipts for MW-003/004. |
| P0 | [KeyAIGit/ecdlp-lean-verification](https://github.com/KeyAIGit/ecdlp-lean-verification) | [Barriers](https://github.com/KeyAIGit/ecdlp-lean-verification/blob/main/BARRIERS.md), [verified inventory](https://github.com/KeyAIGit/ecdlp-lean-verification/blob/main/VERIFIED.md), [trust report](https://github.com/KeyAIGit/ecdlp-lean-verification/blob/main/TRUST_REPORT.md). Reports Mathlib group-law bridges and S3/S4 formalization, explicit scope distinctions and upstream dedup scanner. | Compare statement types and assumptions with our S3 count publication draft; reuse proof auditing and upstream search patterns, not unreviewed code. |
| P0 | [rohanarun/subexponential-ecdl-hillclimb](https://github.com/rohanarun/subexponential-ecdl-hillclimb) | [Roadmap](https://github.com/rohanarun/subexponential-ecdl-hillclimb/blob/main/docs/roadmap.md), [nonclaims](https://github.com/rohanarun/subexponential-ecdl-hillclimb/blob/main/docs/non-claims.md). Claim-level DAG, explicit evidence stages, CI guards and negative verdicts. | Adapt research workflow concepts to MW-001B/004 and AVO; no solver integration. |
| P1 | [bochum-crypto/subexponential-ecdl](https://github.com/bochum-crypto/subexponential-ecdl) | Existing reference clone and prior review already recorded in roadmap. [Galbraith commentary](https://ellipticnews.wordpress.com/2026/10/29/subexponential-time-elliptic-curve-discrete-logarithms/). | Compare new manuscript versions with existing notes; avoid repeating prior work. |
| P1 | [openai/math](https://github.com/openai/math), [family 378](https://github.com/openai/math/blob/main/lean/docs/378.md) | Existing reference clone; precise formal scope of SAT counting theorem is more relevant than press claims. | Check changes since recorded pin; maintain explicit assumptions and model-of-computation labels in AC-001/MW. |
| P1 | [unaltuzun/exponential-time-hypothesis-verify](https://github.com/unaltuzun/exponential-time-hypothesis-verify) | Reports independent kernel-level reproduction at upstream pin 7ef5c0c and arithmetic reconstruction. | Compare trust receipts and independent verification procedures with MW-003/005. |
| P1 | [ArtificialZeng/openai-math-audit](https://github.com/ArtificialZeng/openai-math-audit), [kusasyu36/openai-math-audit](https://github.com/kusasyu36/openai-math-audit) | Independent audits distinguish verified, inconclusive and not checkable finite claims; latter includes Lean work. | Borrow verdict taxonomy and clean-room oracle design for MW-005, retaining inconclusive outcomes. |
| P1 | [Prove2Me formalization mission](https://prove2.me/missions/A_Deterministic_Subexponential-time_Algorithm_for_the_Discrete_Logarithm_Problem) | Tracks conditional statements and formalization tasks. | Reference for dependency tracking, not evidence of a completed proof. |
| P2 | [isogeny-labs/crypto](https://github.com/isogeny-labs/crypto), [related cryptanalysis repository](https://github.com/isogeny-labs/cryptanalysis) | Repository documentation describes benchmark and certificate methodology. | Reference only for provenance and synthetic known-answer verification conventions; do not import attack modules or connect to external targets. |
| P2 | [opcastil11/secp256k1](https://github.com/opcastil11/secp256k1), [decanus/canary](https://github.com/decanus/canary) | Public research and toy-curve monitoring projects identified. Documentation-level review only. | Park; no demonstrated improvement relevant to MW. |

## Papers and caution

- [Liu, Zhang, Ren, IACR 2026/3020](https://eprint.iacr.org/2026/3020): conditional deterministic subexponential result under a tensor-contraction construction. Not a practical break or proof of an applicable finite-size speedup.
- [Critical follow-up, 2026/3145](https://opencryptology.org/2026/3145): argues the stated parameter regime has an extraordinarily remote crossover. Treat as a published claim to audit, not an independently established numerical threshold.
- The fast-ecdlp claims matrix likewise explicitly excludes deployed-curve performance claims. A formalized asymptotic theorem, a complete algorithm theorem, an actual executable implementation and a concrete benchmark are separate propositions.
- No verified classical cube-root algorithm or operational break established by this review. Speculation is not a research result.

## Proposed integration queue (not executed)

1. MW-003: produce a theorem crosswalk between the hub's S3 count, the standalone count draft and upstream Semaev formalizations. Record source commit, statement, field characteristic, curve hypotheses, imports, exact axiom closure and novelty scope. Existing count is not a claim of a faster DLP algorithm. Preserve prior Rybakov attribution.
2. MW-004: extend the claim ledger concept to distinguish proof of statement, conditional proof, paper argument, finite experiment, inconclusive and refuted. Every promoted result must have original-statement alignment, independently checked evidence and explicit premises.
3. MW-005: benchmark the review workflow using existing synthetic math targets; compare false acceptance, missed counterexamples, evidence completeness, cost and reviewer agreement. No changes to solver or external-key workflows.
4. Existing AC-001/bochum-btn: review the published theorem scope and update literature cross-references without reopening previously refuted practical-scaling results. Any future mathematical experiments use fixed synthetic controls and pre-registered budgets only.
5. AVO: share claim DAG, immutable evidence and independent-verifier concepts; do not bypass existing MW gates.

## Local handoff

Recover current local and remote state before any sync: the recorded Nov 27 handoff describes divergent histories, so no force push or overwrite. Existing local reference clones should be checked before fetching. New upstreams, if approved for local reference, belong in isolated read-only directories with exact commit, license and dependency manifest recorded; inspect code before running anything. Do not change the hub's Lean toolchain, install dependencies or spend paid API/GPU resources without approval. Use the existing manager and MW acceptance protocol.

Suggested first deliverable: a small theorem-provenance crosswalk and verifier-receipt schema pilot, reviewed under MW-003. No external wallets, real puzzle keys or private-key material; synthetic mathematical controls only.

Limitations: source links checked at documentation/search-result level on 2026-12-06; upstream commit pins, licenses, CI execution, full proofs and local checkout state not independently verified in this session. No repository code pulled or built. No public release or changes to project scope.
