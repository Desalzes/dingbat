# Alpöge / Claude mathematics claims: ABC-focused intake

Date: 2026-12-15  
Status: source review and handoff note; not a new proof or an independent replay by Calc_Theory.

## Why this note exists

This records the prior ChatGPT discussion about the December 2026 claims associated with Levent Alpöge and AI-assisted Lean proofs, with the ABC conjecture as the immediate research target. It preserves the earlier questions and proposed audit tasks while correcting the distinction between the original statement archive and the later proof projects.

## Source chronology and what is actually established

1. **7 December 2026: statement archive.** The Waterloo exposition describes a 41-file Lean archive. Each file states a theorem and ends with a `sorry` placeholder; the archive itself contains no proofs. The exposition explicitly says it does not establish that the statements are true and does not certify that its translations or definitions match intended standard notions. See [Waterloo exposition](https://www.math.uwaterloo.ca/~mrubinst/alpoge_41_statements/) and [PDF](https://www.math.uwaterloo.ca/~mrubinst/alpoge_41_statements/alpoge-statements.pdf).

2. **12-14 December 2026: separate proof projects and independent checking.** Andrew Sutherland's MIT page reports receipt of 15 Lean projects on 12 December and describes sandboxed builds, statement comparisons, and multiple proof checkers. Its summary says all 41 published statements pass every check completed, no target fails, each proof uses only Lean's three standard axioms, and Lean's kernel accepts it. The same page explicitly cautions that whether the statements say what was intended is a separate question. This is an external audit report, not a replay performed by Calc_Theory. See [MIT verification overview](https://math.mit.edu/~drew/alpoge-anon-claude/index.html).

3. **ABC-specific checks.**
   - [MIT project-11](https://math.mit.edu/~drew/alpoge-anon-claude/project-11/index.html) reports `AbcInequalityRationals.Statement` passing statement comparison, Lean default and paranoid kernels, nanoda, con-leche, con-ron, and the combined comparator. It records Lean v4.34.1, Mathlib pin `d13f23b7`, 3,434 modules / 482,641 lines in the project, and a 2,511-module closure for the rational ABC solution. Some unrelated checker limits occur for another theorem in the same project.
   - [MIT project-13](https://math.mit.edu/~drew/alpoge-anon-claude/project-13/index.html) reports `AbcInequalityFields.Statement` and `AbcInequalityRelative.RelativeForm` passing all listed checks. It records Lean v4.34.1, the same Mathlib pin, 3,175 modules / 499,037 lines in the project, and whole-closure fresh replays with Lean's kernel and lean4lean. The page states the number-field statement as a conjunction of three components: `AbcStatement.SharpInequalityAllDegrees`, `Arithmetic.FixedDegree.SharpInequalityFixedDegree`, and `Arithmetic.AllDegreesForm.BoundedDegree.InequalityFixedDegree`. The relative target is `RelativeForm`; the page's target definition also displays `RelativeForm ∧ AllDegrees`.
   - The MIT overview maps `AbcInequalityRelative.AllDegrees` to project-02 as well as `RelativeForm` to project-13. See the [overview's target table](https://math.mit.edu/~drew/alpoge-anon-claude/index.html).

## What this does and does not mean

- The MIT report is evidence that the received Lean projects were built and that the named theorems passed the described statement-comparison and kernel/checker pipeline.
- A kernel-accepted proof establishes the exact proposition represented by the Lean definitions. It does not, by itself, establish that a hand-written definition is the intended standard mathematical notion, that hypotheses are the desired ones, or that a translation captures the informal conjecture without unintended strengthening/weakening.
- The Waterloo exposition independently flags this definition-alignment issue for the 41-file statement archive. The MIT page likewise says intended meaning is a separate question.
- Therefore, do not describe this as an unqualified resolution of the classical abc conjecture until Calc_Theory has audited the exact Lean definitions, quantifiers, constants, field conventions, and correspondence with accepted formulations. Do not conflate the statement-only archive with the later proof-bearing projects.
- The earlier chat's rough height/radical/discriminant summary is a lead for inspection, not a verified transcription. Re-derive it from the actual source files before relying on it.

## Earlier ChatGPT discussion preserved as leads

The previous conversation proposed focusing on the ABC files and auditing:
- `AbcInequalityRationals.lean`
- `AbcInequalityFields.lean`
- `AbcInequalityRelative.lean`

The earlier summary described the number-field statements in terms of height, radical, and discriminant contributions. That summary was not a line-by-line source audit. Treat the following as explicit open questions, not findings:

1. Do the height and radical definitions match the standard absolute logarithmic Weil height and the intended normalized logarithmic radical?
2. Are local contributions at ramified and bad primes handled correctly?
3. Is the discriminant term normalized consistently (absolute discriminant versus root discriminant, degree factors, and base-field dependence)?
4. Does the relative statement quantify uniformly over precisely the intended extensions and fixed relative degrees?
5. Are all auxiliary hypotheses, exceptional cases, and constants stated as intended?
6. Can each formal statement be mapped to a published classical formulation without silently changing the theorem?

## Recommended Calc_Theory work plan

1. Obtain the exact source files from the MIT project exports / linked archive and pin their hashes and revisions. Do not substitute the statement-only tarball for the proof projects.
2. Read all three ABC statement files verbatim and record every definition and theorem binder in a source crosswalk.
3. Compare the Lean definitions against standard references for abc over Q, number fields, and relative extensions. Separate mathematical equivalence from proof checking.
4. Inspect the proof project dependency closure and audit axioms, `sorry`, custom axioms, unsafe declarations, native evaluation, and trust boundary using the MIT logs and source.
5. Add small synthetic sanity checks for the definitions (not as proof of abc), and use strict Lean checks only after the source and dependency pins are fixed.
6. Produce a verdict per statement: statement alignment, proof-kernel status, dependency/trust status, and remaining interpretation questions. Keep these verdicts separate.

## Source links for review

- [Scientific American article that prompted the discussion](https://www.scientificamerican.com/article/anthropic-employee-claims-to-have-toppled-several-of-maths-most-famous-problems/)
- [MIT independent verification overview](https://math.mit.edu/~drew/alpoge-anon-claude/index.html)
- [MIT project-11: rational ABC](https://math.mit.edu/~drew/alpoge-anon-claude/project-11/index.html)
- [MIT project-13: number-field and relative ABC](https://math.mit.edu/~drew/alpoge-anon-claude/project-13/index.html)
- [MIT bridges to Formal Conjectures](https://math.mit.edu/~drew/alpoge-anon-claude/bridges/) (linked from the MIT overview; direct page retrieval was unavailable during this intake)
- [Waterloo: all 41 statements described](https://www.math.uwaterloo.ca/~mrubinst/alpoge_41_statements/)
- [Waterloo PDF](https://www.math.uwaterloo.ca/~mrubinst/alpoge_41_statements/alpoge-statements.pdf)
- [Waterloo detective note: “Forty-one statements and a missing definition”](https://www.math.uwaterloo.ca/~mrubinst/alpoge_41_statements/forty-one-statements-detective.pdf)
- [De-obfuscated community repository](https://github.com/MichaelDevine/Alpoge-Anonymous-Claude) (secondary source; inspect against primary source exports)

## Current Calc_Theory status

No Lean source from the ABC projects has yet been added to or built in Calc_Theory as part of this intake. No theorem has been independently replayed by this repository. This note is a sourced research handoff only. The repository remains private; no visibility change is proposed.
