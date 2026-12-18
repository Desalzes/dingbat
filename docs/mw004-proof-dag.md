# MW-004 bounded proof DAG checkpoint | 2026-11-26

> **Historical record from a different initiative.** This note was written for a project then called MTC, in a separate repository. Issue, pull request, claim and branch numbers, and the "frozen private inventory", refer to that repository and its private history. They cannot be resolved from here, and any licence or release statement in the note is a proposal that did not bind, and does not bind, this repository.

Claim: issue #4 comment 7207101007. MW-001A/B/002/003 acceptance gates remain open. This independent finite-domain control is not a general mathematical prover or Lean integration.

## Implementation and semantics

tools/research/proof-dag.mjs: OR goals, AND routes, shared goals, explicit alternatives, exhaustive Boolean leaf and composition checks, exact-context same-formula memoization, deterministic replay from fixed plan and budget, automatic syntactic conjunction decomposition. A failed premise or failed composition invalidates a route, not the parent theorem. A parent with no checked alternative remains UNRESOLVED. Budget exhaustion never certifies a goal. Contradictory assumptions are allowed in classical entailment and vacuity is flagged, including reuse. All results have formal_verified=false. Caller-supplied verdicts are rejected, and the current registry's unreviewed records cannot enter as checked lemmas. This engine has no external proof receipt interface; cache is recomputed within each run.

Limits: 10 Boolean atoms, 128 graph nodes, formula depth 32, 32 initial assumptions, at most 1,000,000 valuation checks. These are narrow controls, not comprehensive runtime/memory limits for adversarial inputs. Conjunction decomposition is the only automatically generated strategy; alternatives are supplied by a planner. Resume means deterministic recomputation, not persistent partial computation. No agent scheduler, arbitrary theorem decomposition, Lean certificate composition, cross-run lemma reuse or formal promotion.

## Verification

25/25 regression fixtures in JS isolate, including vacuity propagation added after review. Independent bitset oracle campaign frozen at b65c67a before execution, using 8 formulas for each of two conjuncts and 8 single-formula contexts (512 total). Exact fetched functions executed in JS isolate: 111 checked, 401 unresolved, zero false acceptances, zero disagreement on whether the conjunction was entailed, 25 reused judgments. The unresolved cases are not theorem refutations; the root is not independently falsified by the solver when all routes fail. This is an exhaustive small control domain only, not held-out model evaluation or statistical evidence about arbitrary mathematics.

Commits: 54a5f23 engine, 3825d9f tests, c934ace and 93c5746 vacuity fix and test, b65c67a oracle, 907371e results. Local Node runner and actual user checkout not inspected this session. Replay: node --test tools/research/proof-dag.test.mjs; node --input-type=module -e "import {campaign} from './tools/research/proof-dag-oracle.mjs'; console.log(campaign())".

## Next

MW-004 remains open: integrate graph progression with the existing capsule and coordination ledger using independently checked immutable Lean receipts, exact target/context alignment, dependency and axiom closure, verified composition proof, and persistent checkpoint replay. Do not trust imported registry status or text equality as proof. AC-001 capsule remains unchanged. If Lean and real review remain blocked, MW-005 independent 24-target preregistration and evaluator design can proceed. No installs, live models, paid calls, CI reruns, visibility changes or mathematical verdict changes.
