# ECDLP Theorem 1.1: extracting the hidden L[1/2,c] constant

**Date:** 2026-12-17  
**Status:** research plan and first complexity analysis; no upstream Lean build or independent proof verification yet  
**Route:** P5 ECDLP frontier research  
**Tracking:** [Calc Theory issue #13]([engine issue 13, private])  
**Source intake:** [ecdlp-lhalf-sqrt12-intake-2026-12-15.md](ecdlp-lhalf-sqrt12-intake-2026-12-15.md)

## 1. Exact target and separation of claims

Kaiyi Zhang's *Elliptic Curve Discrete Logarithms in L[1/2] Time*, v1 (16 Dec 2026), states two different results for the same ECDLP input/output specification:

- **Theorem 1.1:** an archived, separate deterministic algorithm with a Lean-proved worst-case single-tape bit-time bound (L_q[1/2,c]) for some absolute (c>0).
- **Theorem 1.2:** a different sphere-isolation algorithm with a mathematically derived explicit constant (sqrt{12}); the complete explicit-bound argument is not end-to-end Lean verified.

Theorem 1.1's Lean declarations are reported as:

- `ECSolve.elliptic_discrete_logarithm : \exists c\in\mathbb R,\ 0<c\land SearchAt(c)`
- `ECSolve.order_and_logarithm : \exists c\in\mathbb R,\ 0<c\land OrderAndSearchAt(c)`

The paper defines (n=3+\lfloor\log_2q\rfloor), (X_n=\sqrt{n\log_2n}), and (L_q[1/2,c]) through the normalized logarithmic time scale. A concrete upper constant means proving
[
\log_2 T(q)\leq (c_{\rm upper}+o(1))X_n
]
uniformly over the stated valid inputs. The order-returning theorem may have a different constant.

**Do not conflate the two algorithms.** The explicit (sqrt{12}) calculation in Sections 1.1 and 3–10 is not a numerical bound for the earlier Lean algorithm. It cannot be copied across as a value of (c).

## 2. What the paper tells us about the hidden constant

Section 2.2 identifies the dependency spine of Theorem 1.1:

1. `Algorithm.lean` proves correctness from an annihilator, primary decomposition, and weighted prefix searches.
2. Simultaneous reconstruction and the numerical solver in `Gauss.lean` discharge the prefix-cost premise in `AlgorithmBits.lean`.
3. The machine compiler accounts for bit operations and single-tape simulation.
4. The archived Lean release is reported to use Lean 4.30.0-rc2, with 508 local modules in its main build and 522 in an optional-parameter build. The declaration audit permits propositional extensionality, classical choice, and quotient soundness; Nanoda and con-leche reportedly accepted exported search and expanded single-tape statements.

These are **author-reported source facts**, not yet independently replayed by Calc. The next step is to obtain the exact release archive and inspect the declarations, not to infer a constant from the theorem's existential surface statement.

## 3. First complexity bookkeeping

Set
[
S(q)=\sqrt{\ln q\,\ln\ln q}.
]
If an algorithm has a fixed finite sequence of stages with
[
T_i(q)=\exp((c_i+o(1))S(q)),
]
then a sequential sum (\sum_iT_i(q)) has leading constant (\max_i c_i), since the largest exponential term dominates. If a stage performs (N(q)=\exp((a+o(1))S(q))) iterations, each costing (\exp((b+o(1))S(q))), the product has leading constant (a+b). More generally, a recurrence must be expanded before assigning constants: nested loops, recursion depth, and repeated subroutines can add constants; fixed polynomial factors in (q) cannot be dismissed as lower-order on this scale.

For every stage, we need the actual bound in the same (S(q)) normalization, including:
- parameter dependence and optimization choices;
- number of invocations and whether invocations are nested;
- field and ring operation bit costs;
- coefficient sizes and precision;
- memory access and tape-head travel;
- compiler/simulation overhead;
- input/output and cleanup costs.

The leading constant for the full algorithm is therefore not automatically the maximum of a guessed list of modules. It is the result of expanding the actual worst-case recurrence and charging the stated single-tape model.

## 4. Main hypotheses

### H1 — The existential witness can be made explicit

The proof may construct a specific real bound through quantitative lemmas, then hide it behind an existential theorem. If so, trace the witness backwards from `Verification.lean` and expose the numerical expression. But a theorem `∃ c, P c` does not by itself imply that the proof term yields a computable or human-readable numeral: classical choice, noncomputable definitions, and asymptotic closure lemmas may obscure the witness. We must distinguish:
- a concrete explicit real expression;
- an explicit but unwieldy expression in named constants;
- a constructive existence proof with an extractable witness;
- a classical existence proof with no useful extraction;
- a proof that only establishes some constant through non-quantified big-O closure.

### H2 — The Gaussian/numerical solver may set the dominant exponent

The paper specifically says the simultaneous reconstruction and numerical solver in `Gauss.lean` discharge the prefix-cost premise of `AlgorithmBits.lean`. This makes that dependency the first place to inspect, not proof that it dominates. Recover the solver's dimension dependence, lattice enumeration count, interval restrictions, precision, and invocation count. Then compose it with the prefix-search schedule.

### H3 — Generic closure lemmas may inflate the constant

A broad theorem for composing subexponential algorithms may introduce loose constants. Replacing it with a route-specific bound could lower the certified upper bound without changing the underlying algorithm. Compare the generic proof path with a direct recurrence, retaining all hypotheses and uniformity requirements.

### H4 — The single-tape simulation may change the leading constant

The theorem is explicitly a single-tape bit-time statement. A RAM or abstract bit-operation bound is not sufficient. Audit head travel, layout, data movement, read/write frequency, input/output conventions, and compiler simulation separately. Do not treat a polynomial simulation overhead as harmless unless it is polynomial in input length (which is lower-order on the (L[1/2]) scale); a subexponential movement cost can affect (c).

### H5 — Better prefix-search geometry may improve the algorithm itself

If the dominant contribution is the number or dimension of weighted prefix queries, investigate alternate branching factors, balanced decompositions, query sharing, and simultaneous reconstruction. Each candidate needs a complete correctness argument and a falsifiable cost prediction.

## 5. Concrete audit sequence

1. Download and checksum `ec-dlog-lean-v1`; preserve it read-only and pin its exact commit, asset IDs, versions, and hashes.
2. Build only in an isolated environment using Lean 4.30.0-rc2. Record exact commands, exit codes, imported roots, axiom closure, and resource use. Do not import it into Calc's Lean 4.36.0 project.
3. Read `Verification.lean`, `Algorithm.lean`, `AlgorithmBits.lean`, `Gauss.lean`, and all transitive cost definitions. Extract a machine-readable dependency table: declaration, statement, hypotheses, cost unit, asymptotic bound, source location, and dependency edges.
4. Locate the exact introduction of (c). Follow every existential witness and every asymptotic conversion. Identify whether the same witness works for both output modes.
5. Reconstruct the end-to-end recurrence and normalize every term to (S(q)). Explicitly prove the rules used to combine terms.
6. Produce a first valid (c_{\rm upper}), even if loose. A valid bound is more valuable than a guessed tight bound.
7. Identify the dominant term and derive at least one tighter alternative. Preserve the old bound as a control.
8. Add synthetic known-answer checks for small finite fields and all boundary cases that the proof's algorithm permits. These checks are consistency evidence, not asymptotic proof.
9. Only after the recurrence is stable, consider a Lean wrapper theorem exporting the explicit bound. Keep the source proof, exported claim, and independent semantic review separate.

## 6. Optimization candidates and proof obligations

| Candidate | Possible gain | Required proof / falsifier |
|---|---|---|
| Replace generic asymptotic composition with direct stage accounting | Reduce slack in (c) | Prove each stage bound and full recurrence; compare derived constants |
| Optimize Gaussian lattice enumeration | Reduce dimension-dependent exponent | Preserve exact reconstruction and interval coverage; compare worst-case node count |
| Share simultaneous reconstruction across prefix queries | Reduce repeated solver cost | Prove shared data are valid for every query and bound storage/tape movement |
| Rebalance prefix dimensions / branching | Reduce number of expensive queries | Prove complete search coverage and optimize the resulting exponent |
| Tighten coefficient precision and arithmetic | Reduce polynomial/subexponential overhead | Prove error margins and exact decision recovery |
| Improve tape layout / access locality | Reduce movement charge | Count head transitions under the actual single-tape model, not RAM operations |

No optimization should be accepted solely because a finite benchmark is faster. The target is a rigorous worst-case bound for the same problem and machine model.

## 7. Guardrails and current status

- P5 work only; do not disrupt P0–P4, G3, Ramanujan, or other worktrees.
- Synthetic known-answer instances only. No real private keys, wallets, addresses, or transactions.
- Keep the upstream archive read-only; preserve attribution and license information.
- No public release or visibility change. Calc Theory remains private.
- Do not claim the unspecified constant is numerically smaller than (sqrt{12}) until both algorithms and models are independently analyzed.
- Do not claim practical cryptographic impact from an asymptotic theorem.

**Completed in this checkpoint:** opened issue #13 and created the isolated research branch. The paper's dependency spine and the first asymptotic bookkeeping rules are recorded here.

**Not yet completed:** source archive retrieval, checksum verification, Lean build, proof-term tracing, explicit constant derivation, independent correctness review, or optimization experiments.


## 8. First upstream artifact inspection (2026-12-17)

The GitHub release page for `ec-dlog-lean-v1` identifies the release target short commit as `da1a0f6` and lists four principal downloads: `ec-dlog-lean.pdf`, `hexagon-source.zip`, `ec-dlog-lean-source.zip`, and `ec-dlog-lean-proof.zip`, plus `SHA256SUMS.txt`. The release says the full source build checked 522 local modules, including 14 refinements; the paper's section 2.2 separately describes 508 modules for the main build and 522 for an optional-parameter build. Preserve this distinction rather than collapsing the counts.

The linked `verification/build-all.txt` artifact is readable on GitHub at the pinned release tag. Its module inventory gives a useful audit map:

- Core composition: `ECSolve.Algorithm`, `ECSolve.AlgorithmBits`, `ECSolve.Integration`, `ECSolve.Verification`.
- Gaussian solver: `ECSolve.GaussSizes`, `GaussPlans`, `GaussTraceCode`, `GaussTiles`, `GaussPeriodProgram`, `GaussLoop`, `GaussSearchProgram`, `GaussProgram`, `GaussRational`, `GaussTape`, `Gauss`, plus `HKZRoutine`, `GaussArithmetic`, `GaussCounts`, `GaussPowers`, `GaussHeights`, `IntegralGaussPack`, and `IntegralPlan`.
- Prefix/degree costs: `ECSolve.DegreePrepareBits`, `DegreeRowBits`, `DegreeValueBits`, `DegreeDriverBits`, `TightDegreeBits`, `TightDegreeValue`, `TightDegreeEngine`, `ColumnsPrefix`, `ProjectMoment`, `ProjectPoly`, and `Project`.
- Annihilator and primary decomposition: `CountAnnihilatorPT`, `PrimaryTime`, `PrimaryMaster`, `PrimaryField`, `PrimaryDense`, `PrimaryVector`, `PrimaryVectorCost`, and `PrimaryVectorProgram`.
- Tape/compiler accounting: `TraceReadCost`, `TraceReadPT`, `TraceCRTQuery`, `TraceCRTCompute`, `TraceCRTStack`, `TraceCRTMultiTape`, `TraceCRTMultiBound`, `TraceCRTProgram`, `TraceCRTTape`, `TraceCRTBit`, `TraceCRTMachine`, `NormalizeMachine`, and `NormalizeDegree`.
- Potential algorithmic shortcuts/refinements: `Shortcut`, `ShortcutProgram`, `ShortcutMachine`, `TunedCore`, `TunedPolicy`, `TunedBudget`, `TunedMachine`, and `TunedResult`.

The build log records the final declarations `ECSolve.elliptic_discrete_logarithm` and `ECSolve.order_and_logarithm` with the permitted axiom list `[propext, Classical.choice, Quot.sound]`. It also records `ECSolve.Gauss.solver`, `ECSolve.Bounds.sized_pool`, `ECSolve.Degree.prefixValue_correct`, and `ECSolve.Count.annihilator_steps` under that same list. This is a published build/audit artifact, not an independent local replay or a semantic proof audit.

### Refined investigation order

The module inventory suggests a better order than reading the 522-module tree linearly:

1. Start at `ECSolve.Verification` and the two existential declarations; extract the actual witness-producing chain.
2. Trace `AlgorithmBits` backward to `DegreePrepareBits`, `DegreeRowBits`, `DegreeDriverBits`, and `TightDegreeBits` to isolate the precise prefix-cost contract.
3. Trace the contract into `GaussSizes` / `GaussPlans` / `GaussProgram` / `GaussTape` / `Gauss`; derive a closed-form bound for the solver as a function of its input dimensions and requested precision.
4. In parallel, bound `CountAnnihilatorPT` and `PrimaryTime` / `PrimaryVectorCost`; these may be lower order, but they must be compared on the same scale.
5. Finally trace the chosen program through `TraceCRT*` and `NormalizeMachine` to the single-tape clock. The existence of separate `MultiTape` and `single_tape` declarations means the RAM/multitape cost must not be mistaken for the final result.
6. Inspect the `Shortcut*` and `Tuned*` modules only after recording the baseline schedule; compare them as candidate optimizations, not as proof that the constant is already tight.

**New status:** source tag and the public verification build log are identified; module-level audit map established. Exact ZIP hashes, archive extraction, source-level constants, and Lean replay remain pending. This advances the source-navigation milestone but does not yet establish any numerical upper bound for (c).
