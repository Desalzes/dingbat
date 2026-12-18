# Anthropic ETH counting-proof audit — source intake

Date: 2026-12-18  
Tracking: [Calc Theory issue #17]([engine issue 17, private])  
Status: initial source inspection; not a completed proof audit.

## Scope correction

This is deliberately narrower than a proposed generic “counting engine” project. Calc already has:
- the OpenAI Appendix D / Theorem D.1 review and parameter reconstruction in `research_notes/subexponential-ecdl-review-2026-11-18.md`;
- the OpenAI family-378 formalization-scope digest in `research_notes/openai-math-digest-2026-11-18.md`;
- the detailed audit of what prior coverage claims got wrong in `research_notes/ecdlp-counting-engine-coverage-2026-12-17.md`;
- the Dias–Lima constants/crossover audit in `research_notes/dias-lima-constants-audit-2026-12-17.md`;
- the implemented Bochum BTN encoding and toy controls in `bochum-btn/`.

Do not duplicate those results or introduce a parallel route layout. The genuine gap is Calc's own mathematical audit of Anthropic's independent ETH refutation and the exact relation of its network-counting machinery to OpenAI Theorem D.1.

## Immutable Anthropic source pin

Repository: https://github.com/anthropics/formal-math  
Commit: `6bb031d7ecd6f25331359cd20e5d4333f389da9b`  
License stated in `eth/README.md`: Apache-2.0.  
Toolchain stated there: Lean `v4.33.1` and matching Mathlib `v4.33.1`.

Inspected files and blob SHAs:

| Path | Blob SHA |
|---|---|
| `eth/README.md` | `0b3dcf4a858ff802b3275fc5999ffb134c74de60` |
| `eth/proof/README.md` | `6babfbb1bbc4ec7d7465ef3fa50c1eef9f75a95e` |
| `eth/proof/PaperIndex.lean` | `feb17e702ea525781ea3bb4755c3a9d5223e79b5` |
| `eth/proof/maintheorem/CountedRoute/Defs.lean` | `c123575fdecfbdc172e09471d87a8cab22985f39` |
| `eth/proof/rates/ClauseBound/TopN/Defs.lean` | `c5e89d46eb5064c6f52cbe9dcbcc3afaed9ee867` |

## First observations (source statements, not yet independently validated)

1. `eth/README.md` describes the headline theorem as a #3-SAT counting result with a (2^{O(n\log\log n/\sqrt{\log n})}) bound. It says the short Lean statement is not machine-checked for correspondence to the paper; readers are expected to compare it with Appendix E and `PaperIndex.lean`.
2. The README describes the condensed main-body proof as the weaker (2^{o(n)}) decision consequence, but Appendix E and the full formal target also include the quantitative counting MainTheorem. The proof README distinguishes decision-oriented intermediate routes from the separate counting corollary. Do not characterize the entire Lean artifact as only a decision proof.
3. `eth/proof/README.md` distinguishes the paper's #3-SAT counting algorithm from Lean proof paths that use a decision form. It identifies a separate counting corollary and explains that some proof routes do not use the Lean statements of every numbered lemma.
4. The proof README describes `ParityChecksStatement` as defining Step 1 of Appendix D and says its conditional-expectation choice differs from printed Step 2.
5. `CountedRoute/Defs.lean` connects counted operations to the main theorem through a padding model. It explicitly documents substitutions: only the hypothesis on the solver is in counted operations; later arguments use a padding-string model, a computed (e'_\ell\in[e_\ell,2e_\ell]), and (2C_0+1) in place of (C_0).
6. `ClauseBound/TopN/Defs.lean` describes the Lean form of Appendix D(a): a clique solver, level schedule, sparsification, networks of marks, and exhaustive-counting fallback. It is definitions/interface material; do not mistake a declaration of the interface for proof that every paper-to-Lean bridge is aligned.

These observations identify the review targets. They do not establish that the Anthropic theorem is false, that the Lean proof is invalid, or that its alternative Step 2 fails.

## Initial theorem-boundary questions

- Which exact numbered theorem in Anthropic's paper supplies the network-counting bound used by Akshima et al. 2026/3187?
- Is that theorem proved in the Lean repository, or is the Lean development proving a related #3-SAT counting/decision result with a changed network interface?
- What are the exact network objects, graph parameters, tensor domains, arity/degree restrictions, table-query assumptions, and time/space units?
- Does the conditional-expectation parity-check construction prove the same existence property needed by the later recursion, and are all subsequent lemmas parameterized over the choice?
- Which steps are formalized as propositions, which are proved, and which are only paper-level semantic alignment?
- Does Anthropic's theorem imply OpenAI Theorem D.1, merely share a proof technique, or apply to a narrower/wider model? State the relation only after exact statement normalization.

## Required next work

1. Retrieve and hash the complete Anthropic paper source/PDF at the same version as this repository commit; record paper date and any mismatch with the repo snapshot.
2. Read the relevant numbered statements and proofs in full, beginning with the network-counting theorem and Appendix D parity-check construction.
3. Expand `PaperIndex.lean` entries for the relevant Appendix D statements into a table: paper page/number, Lean declaration, exact hypotheses, proof file, dependencies, axioms, and stated differences.
4. Inspect the exact definitions and proofs behind `ParityChecksStatement`, `ChoiceByPotential.lean`, and the later count recursion; determine whether the alternative choice is mathematically adequate.
5. Compare with OpenAI Theorem D.1 as already transcribed in the November 18 Calc review. Do not redo the OpenAI parameter/crossover analysis.
6. Check the downstream use in 2026/3187 against the exact Anthropic theorem, with a premise-by-premise substitution ledger.
7. Only add executable tests where a precise lemma or interface has finite synthetic instances with known answers. Keep all controls local and reproducible.

## Explicit non-goals

- No new generic tensor-contraction implementation.
- No re-audit of the Bochum encoding or its existing toy benchmarks.
- No invented “Dias–Lima matching/root condition”; Dias–Lima is the constants paper already audited.
- No re-derivation of the 39,457-digit conversion or Dias–Lima crossover already covered.
- No real keys, wallets, addresses or transactions.
- No claim of practical ECDLP capability.

## Current disposition

**Source intake only.** Anthropic's formal repository has been pinned and the principal statement-boundary warnings recorded. The paper has not yet been read end-to-end; the relevant proofs have not been independently checked; no Lean build or axiom replay has been run in Calc's environment; no theorem has been promoted.

## Second-pass finding: two distinct Step 2 proof routes

Additional files inspected at the same upstream commit:

| Path | Blob SHA | Role |
|---|---|---|
| `eth/proof/statements/ParityChecksStatement.lean` | `35b403d5112d0c62bce957fa78b7d78532ef651c` | Defines the four-term potential `ChoiceByPotential`; its module comment explicitly says this differs from Appendix D Step 2, which uses Lemma 13. |
| `eth/proof/variables/VariableBound/StepChoice.lean` | `cdb38b76cb1f1bc6951c2a5e294c86f56279862e` | Proves `AppVariables.StepChoice` for the printed Lemma 13 family, including average bounds, potential descent, reached-list bounds and progress/end claims. |
| `eth/proof/rates/ClauseBound/ParityChecks/Count.lean` | `105b9945a9cfc26909fb76d66bd8f83eda68d97d` | Its module comment and theorem `stCountOL` explicitly take `ChoiceByPotential` as a hypothesis for the counting route. |
| `eth/proof/rates/ClauseBound/ParityChecks/Run.lean` | `8f9087f993612417d9e02a0eebc94c2c681fc2ec` | Proves the executable check-selection run (`run_ok`) from `ChoiceByPotential`, including good checks and size/load bounds. |
| `eth/proof/rates/GeneralPieces/ThmRunningTime.lean` | `dbdd4893960e43bd3329f0d9ced3f633c9724e7c` | The theorem A assembly calls `Count.stCountOL` with `stepTwo`, the concrete `ChoiceByPotential` proof. |

This refines the initial warning. The Lean repository does not simply omit the printed Step 2 mathematics: it separately proves the Lemma 13-based `AppVariables.StepChoice` route. But the main #3-SAT counting assembly does **not** use that printed Step 2 route. It uses a different four-term potential and a separately formalized run. This is not automatically a defect: the alternative may be a valid replacement. It is, however, a central proof-alignment question for the independent audit.

### What must now be checked

1. Compare the printed Step 2 algorithm and its Lemma 13 family to the four-term potential route, line by line at the level of required invariants.
2. Verify the alternative route's assumptions (`nb ≥ 2`, potential terms, truncated binomial approximation, oracle interface, and run bounds) are established at every call site.
3. Trace `Count.stCountOL` through `ThmRunningTime.endO2`, the general-pieces assembly, and the final counted theorem; confirm there is no hidden unproved premise or mismatch in network evaluation.
4. Determine whether this is a proof-preserving algorithm substitution, a stronger/different theorem, or a divergence from the paper's stated algorithm. Record the exact proposition and complexity consequences.
5. Keep the printed `StepChoice` proof and the potential-based counting route as distinct branches in the theorem dependency graph.

**No conclusion yet:** the two routes are visibly different, but no mathematical flaw has been identified. The alternative route has dedicated Lean proofs; the remaining question is complete statement alignment and whether the final downstream theorem needs the same exact guarantee as the paper's printed route.


## Full paper reading — 2026-12-18

**Paper read:** Claude (Anthropic), *A (2^{o(n)}) Time Algorithm for 3-SAT*, 49-page October 26, 2026 version, Hexagon `2610.00577v1`, PDF https://hexagonmath.org/pdf/2610.00577. The matching repository PDF at the pinned `formal-math` commit has Git blob SHA `77f4a8f043f65cecf0ee8e4024bf026aff1066e8`. The paper is the Anthropic ETH refutation under review; this is not the separate OpenAI paper.

### Corrected high-level understanding

The paper's Main Theorem is stronger than the ETH headline: one deterministic algorithm counts satisfying assignments of arbitrary (k)-CNF inputs, with an absolute constant independent of (k), in
[
2^{O(\min\{km/\sqrt{\log m},\ k^2 n\log\log n/\sqrt{\log n}\})}.
]
The paper's main body proves a simpler (2^{\delta n}) counting result for each fixed (delta>0); the stronger quantitative result is in Appendices A–D. The authors explicitly say it does not imply P=NP or practical SAT algorithms. For 3-CNF, the stated variable-count bound does not beat exhaustive (2^n) search until (n>10^{108}); for (m=5n), the clause-count bound does not beat brute force until (n>10^{1000}). The paper also says its broad approach is unlikely to help in general below (n>10^7), even in its more favorable instantiations.

**Important correction to the first intake note:** it would be wrong to summarize the Lean artifact as proving only the weaker decision consequence. Appendix E states both `ETHIsFalse` and the full counting `MainTheorem` with the quantitative bound. The repository README separately explains that certain intermediate proof routes recast parts of the argument as decision procedures, while the counting statement is recovered through a distinct counting corollary. The actual proof-route dependency must be read from `PaperIndex.lean` and the assembled theorems, not inferred from the existence of decision-oriented modules.

### Mathematical architecture read

1. **Formula to network (#3-SAT counting):** represent each clause as a vertex with a local Boolean predicate; each shared variable is carried as edge bits and consistency is enforced by equality factors. Redundant pairwise comparisons are removed using a chain, leaving fewer than (3m) edge bits.
2. **Merge/cut recursion:** merging vertices preserves the partition function. A factor (F(z,z')) that factors through (c) bits has a decomposition (sum_{\theta\in\{0,1\}^c}f(z,\theta)f'(z',\theta)); cutting an edge exchanges summation order and enumerates the (c) boundary bits.
3. **Crossing rewrite:** the new step uses a signed eight-square identity on 3-bit blocks. A pair of diagonal equality constraints is rewritten as a sum of row and column terms plus a four-corner parity constraint. For a rectangle, a row choice costs 3 interface bits and a column choice costs 6; the identity guarantees at least half the rectangles take the cheaper orientation in aggregate. This reduces the total edge-bit mass.
4. **Grid and balancing:** arrange (g\times g) nodes; rewrite each 2x2 rectangle; merge rows or columns, choosing the lower total; then group the merged nodes to balance pairwise edge widths. The deterministic algorithm searches groupings, while existence is proved by a probabilistic argument.
5. **Recurrence:** the paper gives a recurrence of the form
[
T_\ell(S)\leq(t+1)^{g^4/4}2^{5S/K_{\ell-1}}\operatorname{poly}(\lambda)T_{\ell-1}(S'),
\quad S'\leq(11/12+2/K_{\ell-1})S,
]
up to level-dependent additive terms and changes in table-value bit length. Since the number of levels is fixed for each target exponent, the exponent can be driven arbitrarily low.
6. **Eight-square identity:** the paper derives the crossing decomposition from a 3-bit sign function σ and the classical Degen–Graves eight-square identity. Appendix F verifies the identity by a finite Boolean computation and connects it to composition of quadratic forms / Hurwitz–Radon structure.
7. **Appendices A–B:** turn the qualitative recursion into quantitative bounds using “pieces” with contraction parameter ρ; the ρ=1/√2 construction uses operators on a polynomial ring indexed by integer partitions and a partition-counting bound.
8. **Appendix C:** count-preserving sparsification ensures the formula decomposition does not double-count satisfying assignments.
9. **Appendix D:** handles variable-count bounds for bounded-occurrence formulas. It defines a truncated inclusion–exclusion quantity (F(\Lambda)) and a nonnegative progress quantity (X(\Lambda)). If (X=0), (F) equals the exact number of satisfying assignments. A 2-adic cutoff lemma truncates the mark sums modulo powers of two. Lemma 13 constructs a family of parity checks with bounded size, bounded clause load and a parity-separation guarantee. The algorithm appends a check minimizing a potential Υ until (X=0), then outputs (F). It translates the sums into networks of marks and invokes the clique/network solver. This yields the λog-log factor in the (n)-bound.
10. **Appendices E–H:** E states the Lean formal claims and lists the formalization boundary; F proves the eight-square identity; G positions the algorithm relative to tensor contraction / branchwidth lower bounds; H explains the search leading to the decomposition.

### Lean alignment: precise issue to resolve

The printed Appendix D Step 2 is the Lemma 13 family-of-checks construction. Anthropic's Lean source has a proof of that route (`AppVariables.StepChoice` in `VariableBound/StepChoice.lean`). But the main counting route assembled in `GeneralPieces/ThmRunningTime.lean` calls `Count.stCountOL` with `stepTwo`, which proves a different `ParityChecks.ChoiceByPotential` theorem: a clause-by-clause four-term potential, using a truncated binomial approximation. `Count.lean` explicitly says this route is used for counting and that Appendix D Step 2 uses Lemma 13 instead. `Run.lean` proves the associated check-selection run and its good-check and load bounds.

This is not automatically a gap. It may be a valid alternative proof of the same necessary existence/counting guarantee. But it means the proof audit must establish:
- the potential route's hypotheses and oracle assumptions are discharged in the exact call sites;
- the four-term potential yields the same needed good-check property and bounds as the printed Lemma 13 construction;
- the count-preserving Step 1 / cutoff machinery is connected to the network-of-marks evaluator without a missing condition;
- the final theorem's statement and machine-cost model match Appendix E and the paper's Theorem 1.

The paper's Appendix E explicitly says the Lean theorem statements are definitions only in the short listing and that no machine can check whether those definitions faithfully express the intended paper statements. It also documents model differences: Lean uses Mathlib's multi-stack Turing-machine steps; the proof routes add a polynomial memory bound in places, replace query-cost steps by padding strings, and make several algorithm-composition/alternation costs explicit. The repository README adds that the theorem statement is a human semantic-alignment responsibility.

### Relation to OpenAI Appendix D: do not conflate

The Anthropic paper does **not** establish OpenAI's Boolean tensor contraction theorem merely because both papers use “tensor network” or count solutions. Anthropic's network recursion is built around a specific dense-clique interface, signed crossing rewrite and word-RAM/table-query model. OpenAI Theorem D.1 is a distinct Boolean tensor-network contraction statement with its own degree cap, coefficient ring/precision and input-description assumptions. The 2026/3187 Bochum paper's use of Anthropic's network-counting machinery must be audited as a separate consumer; the 2026/3020 Zhejiang paper's explicit dependence on OpenAI Appendix D remains a different conditional dependency.

### Revised audit status

- Full paper read at the published 49-page version.
- Main theorem, core recursion, eight-square identity, quantitative pieces construction, count-preserving sparsification, Appendix D parity-check reduction, and Lean appendix inspected.
- Initial Lean boundary note corrected: the formal target includes the quantitative counting Main Theorem; decision-oriented intermediate routes coexist with a separate counting route.
- The alternative four-term-potential route is now the principal proof-alignment target.
- No independent Lean build/replay, proof of semantic equivalence to the paper, or end-to-end mathematical validation has been performed in Calc. The paper's claims remain claims pending this audit.
