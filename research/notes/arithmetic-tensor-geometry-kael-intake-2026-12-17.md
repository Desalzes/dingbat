# Arithmetic Tensor Geometry and KAEL comparison — research intake

Date: 2026-12-17  
Tracking issue: [#19]([engine issue 19, private])  
Discussion: https://www.reddit.com/r/RSAI/comments/1ymxjqw/openais_arithmetic_tensor_geometry_compare_it/  
Primary manuscript pointer: https://github.com/openai/math/tree/main/preprints/Arithmetic-tensor-geometry-December-11-2026

## Question

The Reddit discussion compares OpenAI's December 2026 *Arithmetic Tensor Geometry* manuscript with a framework called KAEL. The research question is whether the relationship is (a) shared use of standard mathematical ingredients, (b) a genuine structural reconstruction of the same mathematical object, or (c) theorem-level overlap. Mathematical equivalence and historical provenance are separate questions and must be assessed independently.

## Existing Calc work to reuse

Do not rebuild the older Boolean tensor / ETH counting analysis:

- `research_notes/openai-math-digest-2026-11-18.md`: survey of the OpenAI mathematics release, including the scope of result 378 and Appendix D.
- `research_notes/subexponential-ecdl-review-2026-11-18.md`: detailed review of OpenAI Appendix D and the Boolean tensor contraction result.
- `research_notes/ecdlp-counting-engine-coverage-2026-12-17.md`: audited correction of an external coverage proposal.
- Issue #17: Calc-side audit of Anthropic's ETH counting proof and its relationship to OpenAI Appendix D.
- `bochum-btn/`: existing Boolean tensor-network reference implementation and synthetic tests.

Arithmetic Tensor Geometry is a distinct manuscript. This track must not duplicate or silently reopen the Appendix D / ETH-counting-engine work.

## Initial comparison hypotheses (not findings)

The prior discussion listed prime valuations, Smith invariants, cyclic/Fourier spectral methods, kernel/image cardinalities, exterior powers, tensor contractions, and an integrated geometric cost as possible points of contact.

These are only candidate comparison categories. Several are standard mathematical tools; their appearance in both frameworks would not establish a distinctive correspondence. The alleged shared-index cost and the proposed relational-rank reconstruction must be extracted from primary sources and independently derived before any equivalence claim is made.

The Reddit post and its comments do not, by themselves, establish KAEL's actual definitions, theorems, dates, or authorship. No claim of copying, priority, or independent discovery is warranted at intake.

## Work plan

1. Pin the exact OpenAI manuscript revision, source commit, file hashes, publication/version metadata, and companion Lean statements if any. Extract definitions and theorem statements with precise source locations.
2. Identify the KAEL primary source: repository or publication, author/maintainer, immutable commit(s), dated notes, and license. If it cannot be identified, record a blocker; do not infer its contents from Reddit summaries.
3. Build a claim-by-claim crosswalk. Distinguish standard ingredients from shared definitions, constructions, inequalities, proof architecture, and theorem statements.
4. Independently derive the manuscript's shared-index information cost and geometric functional. Check normalization, hypotheses, degeneracies, and each inequality.
5. Freeze the proposed integrated relational-rank statement before testing it. Use exact small synthetic examples and negative controls to determine whether it is equivalent, weaker, stronger, or unrelated.
6. Audit provenance separately using immutable commits, archived versions, contemporaneous notes, and verifiable timestamps. Similar equations and terminology are not provenance evidence.
7. Only after statement alignment, formalize a small exact core in Lean in an isolated location; do not mix it into the existing ECDLP/BTN formalization.
8. Report verified correspondences, non-correspondences, unresolved claims, and evidence limitations. Preserve all existing negative results.

## Acceptance gates

- Exact primary-source pins and a reproducible definition/theorem crosswalk.
- KAEL source identified and pinned, or an explicit source-identification blocker.
- At least one central identity independently derived with assumptions and negative controls checked.
- Equivalence supported by proof, not terminology or numerical resemblance.
- Mathematical findings and provenance findings reported separately.
- Existing Appendix D / Bochum work and all prior verdicts unchanged.

## Initial status

**Intake + public source discovery.** A public KAEL v0 inventory dated 2026-12-04 has been located, but its named component sources and any versioned repository remain unlocated. No independent theorem reproduction, Lean proof, provenance audit, or priority claim has been completed.