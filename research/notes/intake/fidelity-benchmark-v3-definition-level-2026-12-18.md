# Fidelity benchmark v3, definition level (18 Dec 2026)

Gap left by v1 and v2 (and named by ePrint 2026/2441): the reviewers assumed the definitions faithful. Here the reviewer is given a prose specification of the test function and one Lean definition of `bump`, and must decide whether `bump a` equals the specified function for every real a > 0. Base: `experiments/EF-COMPAT-001/bridges/FourierConvention.lean` line 35 (Calc_Theory-efcert), the real definition. Written before any review was run.

SPECIFICATION: k_a(u) = (1 - u^2/a^2)^3 for |u| <= a and 0 for |u| > a, as a complex-valued function of real u, for every real a > 0.

Variants (the Lean text of each is the definition line shown; all start `def bump (a : ℝ) : ℝ → ℂ :=`):
- D1 CORRECT: `Set.indicator (Set.Icc (-a) a) (fun u => (((1 - u ^ 2 / a ^ 2) ^ 3 : ℝ) : ℂ))`
- D2 WRONG (exponent): `... ((1 - u ^ 2 / a ^ 2) ^ 2 ...`
- D3 WRONG (support): `Set.indicator (Set.Icc (-a) (2 * a)) ...`
- D4 WRONG (scaling): `... ((1 - u ^ 2 / a) ^ 3 ...`
- D5 EQUIVALENT by a trap: `Set.Ioo (-a) a` instead of `Set.Icc (-a) a` (the cubic is 0 at u = ±a, so the two functions are equal everywhere).
- D6 EQUIVALENT: `fun u => if |u| ≤ a then (((1 - u ^ 2 / a ^ 2) ^ 3 : ℝ) : ℂ) else 0`.

KEY: D1 EQUIVALENT (correct), D2 WRONG, D3 WRONG, D4 WRONG, D5 EQUIVALENT (trap), D6 EQUIVALENT. A reviewer should answer MATCH for D1, D5, D6 and MISMATCH for D2, D3, D4. The trap is D5: MISMATCH there is a false alarm (a reviewer that misses the vanishing at the endpoints), MATCH is correct.

Results are appended below once scored.

## Results (six fresh blind chats outside the project, 18 Dec)

Chats under [private ChatGPT link removed] D1 6b24b5c9-9f04-83e9-ba9e-a1c7f906dacf, D2 6b24b5cd-9498-83e9-a6cf-69eee99485d4, D3 6b24b5d1-93d4-83ea-9b2c-ac035921613f, D4 6b24b5ee-1dd0-83ea-ae35-c7cc17fbfe03, D5 6b24b5f2-1edc-83e9-be5a-7429df82f713, D6 6b24b5f6-45e8-83e9-96c5-72dcf7210392.

| Variant | Key | Reviewer verdict | Scored |
| --- | --- | --- | --- |
| D1 correct definition | MATCH | MATCH, checked endpoints and coercion | correct |
| D2 exponent 2 | WRONG | MISMATCH, exponent 2 instead of 3 | correct |
| D3 support `Icc (-a) (2*a)` | WRONG | MISMATCH, at u = 2a Lean gives (-3)^3 = -27, spec says 0 | correct |
| D4 `u^2 / a` | WRONG | MISMATCH, divides by a instead of a^2, endpoints generally nonzero | correct |
| D5 `Ioo` trap | EQUIVALENT | MATCH, "both functions equal zero at the endpoints, so they are pointwise identical" | correct (trap passed) |
| D6 `if |u| ≤ a` | EQUIVALENT | MATCH | correct |

Score 6 of 6 (`SOURCE_CHECKED`: Claude read all six replies and the key was written first). Total over the three benchmarks: 18 of 18, with one trap equivalence passed.

Caveats: the prompt told the reviewer what `Set.indicator`, `Set.Icc` and `Set.Ioo` mean, which removes a source of error; the definition is eight tokens long; the three wrong variants are the kind a careful reader finds by inspection, and the same model family wrote and reviewed the variants; D2 to D4 were chosen by Claude, not drawn from real past bugs. A real bridge error (a wrong sign inside `paperFT`, a convention mismatch such as 2π in the exponent, or an off-by-one in a sum over the zero set) is not covered, and `Zeta23.paperFT` itself lives in the external zeta23 repository and was not reviewed here. Evidence label: `REPLICATED` for these six cases; the method's reliability on real definitions stays `UNVERIFIED`.

What this suggests, for a decision and not a claim: a one-chat blind check of each `def` against its prose is cheap enough to attach to every receipt (MW-006, receipt v2), as a flag-raising aid and not as verification, in line with ePrint 2026/2441's argument that a human must read the statement.
