# Referee report: EF-001 assignment B, submission `claude-sonnet-B`

Referee: Claude Sonnet 5.5, independent run, no contact with the author. Date: 2026-12-17.
Submission read: `research/problems/EF-001/submissions/claude-sonnet-B/` (`ef001a_exact_sum.py`,
`results.json`, `control_runs.txt`, then `REPORT.md` last). Only this file was written; scratch code lived
under `[scratch directory]/`. Nothing was committed.

I did not read REPORT.md before forming my own findings. Sections 1 to 5 and the "strongest reason" were
written from the capsule, the script, the output files, the Lean source and my own computations; REPORT.md
was opened afterwards and only section 6 refers to it.

## 1. Statement alignment

What the capsule asks: exact rational enclosure of the finite weighted zero sum `S_100` for
`k_a(u) = (1 - u^2/a^2)^3`, `a = 1/2`, over the 29 brackets, stdlib `fractions` only, compared with the
session-log estimate, with one negative control.

What is computed: `S_100 = sum_{k=1..29} h_a(gamma_k)`, `h_a(z) = integral_{-a}^{a} k_a(u) exp(izu) du`,
`a = 1/2`, gamma_k anywhere in the closed k-th bracket. Positive ordinates only; the all-58 sum is reported
as exactly twice that. No 1/(2 pi) factor, weight 1.

Checks:

- The transform matches the capsule's `h_a`. The code's series is the termwise integral of
  `a * int_{-1}^{1} (1-v^2)^3 cos(zav) dv`. Verified against direct quadrature and the closed form
  `96a((t^3-15t)cos t + (15-6t^2) sin t)/t^7`, `t = az`, at z = 14.13, 50, 98.84 to 60 digits (my run).
- `a = 1/2` is the value in `problem.json` (scope: "compact polynomial test function on |u| <= 1/2") and the
  capsule. The script uses it.
- Convention. The capsule and `problem.json` say "finite weighted zero sum" and never define the weight or the
  window. The only definition in the repository is the Lean one
  (`IntervalBridge.lean` line 138, `mult rho * Re (paperFT (bump (4/5)) (gammaOf rho))`, summed over
  `0 < Im <= 100`), and the session log says "positive ordinates only". The submission matches both: weight
  `mult = 1` (proved in `OrdinateIntervals`), positive window, no 1/(2 pi). The all-58 variant is the Lean
  `interval_bridge_total` quantity (`S_neg + S_pos`). So the computed quantity is the intended one, but the
  capsule text alone does not pin it. This is a capsule defect, not a submission defect.
- The a = 4/5 versus a = 1/2 discrepancy is real and larger than "a note". `IntervalBridge.lean` is stated
  and proved only for `a = 4/5` (header line 15, `hClosed (4/5)` throughout). `STATUS.md` says "Only
  `a = 4/5` has interval data. `a = 1/2` has the proved closed form but no numeric enclosure" and "Not proved
  here: the roadmap's own test function (expected sum in -0.00027 to -0.00013)". So the Lean G3 result does
  not certify the capsule's own statement parameter; the submission's `a = 1/2` enclosure is currently the
  only enclosure for the capsule's function. The submission's extra a = 4/5 value
  [0.003735886, 0.003766228] lies strictly inside the Lean-proved [0.003688227, 0.003814122], which is a
  good consistency check of the code against an independent kernel-checked result.

Verdict: the computed statement matches the intended one; the capsule wording leaves the weight and window
implicit, and the Lean bridge is at a different `a`.

## 2. Mathematical rigor

Each argument checked by hand and by independent computation (mpmath at 60 to 400 digits, scratch only).

1. **Series for h_a.** `h_a(z) = a sum_n (-1)^n a^(2n) M_n z^(2n)/(2n)!`, `M_n = int_{-1}^1 (1-v^2)^3 v^(2n) dv
   = 2 sum_j c_j/(2n+2j+1)`, `c = (1,-3,3,-1)`. Correct. `h_a(0) = 32a/35 = 16/35` for a = 1/2, correct.
   Verdict: sound.
2. **Derivatives.** `h^(k)` termwise with `z^(2n-k)/(2n-k)!`, starting at `n0 = ceil(k/2)`. Correct for
   k = 0, 1, 2 (entire function, termwise differentiation legitimate). Checked against high-precision
   numerical derivatives of the closed form at three z. Verdict: sound.
3. **Tail bound at n = 200, largest ordinate.** Omitted term bound `2 a^(k+1) (az)^m/m!` uses
   `M_n <= 2` (true, indeed `M_n <= 32/35`) and `a * a^(2n) z^m = a^(k+1) (az)^m` with m = 2n-k: correct. Ratio of
   consecutive bound terms is `(az)^2/((m+1)(m+2))`, decreasing in m; the code asserts it is <= 1/2 at the
   first omitted m, so the tail is <= 2 x first omitted bound, which is what the code uses. At the worst
   case z0 = 98.835, w = az = 49.42, first omitted m = 402 - k, ratio about 2442/81406 = 0.03: the assertion
   holds with a large margin. The bound is ~1.7e-193 (k = 0) to 2.8e-192 (k = 2); the actual error of the
   partial sum against the closed form (400 digit mpmath) is ~1e-202, so the bound holds and is not
   vacuous. Terms peak near m ~ 49 at size ~1e21 and cancel to ~1e-6; the code works in exact `Fraction`
   throughout, so there is no rounding cancellation. (My own check at z = 14.135, k = 0..2 returned
   "False" only because my reference closed form at dps 400 has a cancellation floor near 5e-403, far below
   the claimed tail 5e-533 being compared; that is a defect of my reference precision, not of the bound.)
   Verdict: valid, margin enormous.
4. **Derivative constant.** `h'''(z) = int (iu)^3 k_a(u) exp(izu) du`, so `|h'''(z)| <= int |u|^3 k_a(u) du`
   for all real z because `k_a >= 0`. Value: `2 a^4 int_0^1 v^3 (1-v^2)^3 dv = 2 a^4 (1/4 - 1/2 + 3/8 - 1/10)
   = 2 (1/16)(1/40) = 1/320`. Correct. Independent scan of `|h'''|` over z in [0, 110] gives a maximum of
   0.002833, ratio 0.906 to the bound 0.003125: the bound is valid and reasonably tight. Verdict: correct,
   1/320 is the right value for a = 1/2.
5. **Per-bracket enclosure.** Lagrange remainder for the real, C^3 function h_a about the midpoint z0 with
   `delta in [-d, d]`, `d = 1/200`: `h = H0 + delta H1 + delta^2/2 H2 + h'''(xi) delta^3/6`. The code takes
   `H0 + [-d,d]*H1 + [0, d^2/2]*H2 + [-R, R]`, `R = M3 d^3/6`. The remainder is applied over the whole
   bracket (|delta| <= d), not only at endpoints, and delta, delta^2 are treated as independent intervals,
   which is conservative. Verdict: sound. Empirically: against a 401-point scan of the closed form on every
   one of the 29 brackets, the true range lies inside the reported per-zero enclosure for all 29, and the
   true zero ordinates (below) give values inside as well.
6. **Outward rounding and Fraction.** `round_out` floors the lower and ceils the upper endpoint on the
   1/10^15 grid (correct direction); all arithmetic on bounds is `Fraction`; floats occur only in
   `validate_transform`, `float_h_*` sanity code, and decimal display (`dec` is integer arithmetic).
   `Iv.__mul__` takes min/max of the four exact products. Verdict: sound.
7. **Sum.** Sum of 29 independent per-zero enclosures. Valid for every choice of ordinates in the brackets.
   The achievable envelope (sum over independent in-bracket choices) computed from my own scan is
   [-0.00026382518, -0.00014394465], width 0.00011988054, which equals the width the session log says any
   valid enclosure needs (0.0001198805). The submission is [-0.00026389658, -0.00014392775]: contains the
   envelope with slack 7.1e-8 below and 1.7e-8 above. So the result is valid and almost exactly as tight as
   possible for these brackets.

Minor code defects, none affecting a bound: lines 174-175 contain an unreachable stray
`S, per = S_bounds(LO, HI, a)` after `return` inside `validate_transform`; the tail assertion uses a hardcoded
`M_n <= 2` that is meaningless for the planted bad kernel (only used in a control that does not use tails).

## 3. Provenance

- Source: `<engine-checkout>`, branch `research/ef-compat-001`, HEAD
  `0e5b983f2178249d9f080d186a1505b9667a0e74` (equals the commit the script cites), worktree clean.
- `OrdinateIntervals.lean` `def lo` is at lines 34-39 (data on 35-39) and `def hi` at 42-47 (data on 43-47):
  matches the submission's "lines 35-39 / 43-47".
- The script re-parses the file at run time and asserts `grab('lo') == LO and grab('hi') == HI`; my rerun
  printed "brackets match the Lean source file on disk". It also asserts 29 brackets, width exactly 1/100
  each, disjoint, increasing, inside (0, 100].
- Independent sanity (non-rigorous, mpmath `zetazero`, 60 digits): there are exactly 29 zeros with
  0 < gamma <= 100 and each lies strictly inside its bracket. Using the true ordinates the positive sum is
  S_100 = -0.00020436733..., inside the submission's interval. This is a numerical check, not a proof; the
  rigorous statement that the brackets contain zeros remains the upstream Lean theorems (not replayed by the
  author or by me).
- The script falls back silently to embedded constants if the Lean file is missing, so on another machine the
  provenance assertion does not run (it is printed, so not hidden).

Verdict: provenance as stated. Bracket correctness is upstream and unreplayed by the submission; numerically
supported by my independent zero computation.

## 4. Negative controls

Control 1 (shift one bracket by +1/100, all 29 in turn). The capsule asks that the result "moves out of the
stated range". Output: only brackets 1, 2, 3 leave [-0.00027, -0.00013]; 26 of 29 do not; none become
disjoint from the original interval. The author reports this honestly. Assessment:

- It does demonstrate sensitivity to bracket data (largest midpoint shift 8.5e-5, about 71 percent of the
  interval width), and the script is deterministic and reproducible.
- It does not satisfy the capsule's phrasing for a generic bracket; it satisfies it only for the three
  lowest. The cause is structural: the interval width (1.2e-4) is comparable to the stated range (1.4e-4),
  and h_a decays fast with z, so high brackets contribute little. This is a property of the problem, not a
  fault of the code, but the control is weak as evidence of correctness. A stronger control: shift bracket 1
  by several widths, or shift all brackets, or confirm that a deliberately wrong bracket makes a
  `contains-true-zero` check fail (the true zeta ordinates are not used anywhere in the pipeline).
- Neither control tests the bracket-provenance assertion with a perturbed embedded copy (a negative
  control for "the parse would catch a typo").

Control 2 (planted transform errors): flipping the v^6 kernel coefficient is caught at z = 0 and at all
probe points; dropping `(-1)^n` is not caught at z = 0 (author notes this) but is caught at three probe
points by float quadrature (factors 3e3 to 2e21). These checks are real, they can fail, and they fail as
planted. Limits: `validate_transform` exercises only the k = 0 series (h itself) at three z; it does not
exercise the k = 1, 2 derivative series (`n0`, indexing), the Taylor assembly, the `[0, d^2/2]` factor, the
remainder R, or `M3 = 1/320`. A planted wrong M3, dropped H2 term or wrong n0 would not be caught by either
control. My independent scan shows those parts are in fact correct, but the submission's own controls do not
demonstrate it. The probe tolerance is absolute 1e-9, which at z = 98.84 (h about 6e-6) is a loose relative
test (it would miss a 1e-4 relative error), though it is ample for the sign errors planted.

Verdict: control 1 is honest but weak; control 2 is genuine but covers only the base series.

## 5. Rerun result

Command (cwd the submission directory): `nice -n 15 python3 -I ef001a_exact_sum.py --controls --json
[scratch directory]/referee-results.json`. Wall time 2.9 s, one core.

- stdout versus `control_runs.txt`: `diff` empty (identical, byte for byte).
- JSON versus `results.json`: identical (same sha256 `65e633ff43c1560e0f89d27864c23a504971145b8e62af1b62dab4a40a444500`).
- Key values reproduced: positive sum in `[-131948290213/500000000000000, -71963874927/500000000000000]`
  (about [-0.000263897, -0.000143928]); all-58 sum twice that; a = 4/5 extra
  [0.003735886, 0.003766228]; M3 = 1/320; control 1 out-of-range list [1, 2, 3], disjoint list empty;
  control 2 both planted errors caught.
- My own independent numerics (mpmath, scratch only) agree: per-zero enclosures contain the scanned true
  range for all 29 brackets; the true-zero sum -0.000204367 is inside; the achievable envelope width equals
  the session-log's lower bound 0.0001198805.

## 6. Claims in REPORT.md and whether each status is justified

| Claim in REPORT.md | Status given | My verdict |
| --- | --- | --- |
| 29 brackets are those of `OrdinateIntervals.lean` lines 35-47, width 1/100, disjoint | SOURCE_CHECKED | Justified; I checked lines, commit, clean worktree, and the runtime parse |
| Brackets contain the true zero ordinates | UNVERIFIED here | Justified for the author. I find numerical support (29 of 29, mpmath) but that is not a rigorous replay; stays upstream Lean |
| h_a(0) = 16/35 exact from the series | REPLICATED | Justified (trivial, n = 0 term); matches closed form 32a/35 |
| Series/Taylor enclosure of h_a on each bracket is correct | REPLICATED | Claim true (I verified on all 29 brackets) but the stated basis, three float probe points of the k = 0 series plus planted-error detection, does not cover the Taylor assembly, k = 1, 2 series, or M3. The basis is thinner than the claim; fix the wording or add checks |
| S_100 (positive, a = 1/2) in the stated interval | CONDITIONAL on brackets, simplicity, no other zero with 0 < Im <= 100 | Status appropriate. Add the condition that all zeros are on Re s = 1/2 (gamma real) |
| All-58 sum is twice that | CONDITIONAL | Justified (h_a even) |
| Agrees with the earlier session-log estimate | REPLICATED (containment) | Justified; containment verified; the log's widths and 0.0001198805 check out (my envelope computation reproduces it). Wording "REPLICATED" is generous since methods overlap, as the report itself says |
| Does not establish the Lean-certified bound | NOT CLAIMED | Correct |
| Explicit formula / RH statements | NOT CLAIMED | Correct |
| Section 5: "series truncation and Taylor remainder contribute below 1e-9" | prose | Wrong as stated. The Lagrange remainder alone adds 2R = 1.3e-10 per zero, 3.8e-9 over 29 zeros, and the interval treatment (delta and delta^2 independent, dependency overestimation) adds a further ~9e-8 in total (measured slack 7.1e-8 plus 1.7e-8). The conclusion "almost entirely bracket uncertainty" is true (99.93 percent); the 1e-9 figure is not |
| Section 6: the log's minimum width is slightly below the submission's width, consistent | prose | Correct, and in fact the two are within 9e-8 |
| Section 8 description of controls | prose | Accurate and candid, including that control 1 gives disjointness for 0 of 29 |
| Section 7: a = 4/5 mismatch flagged for assignment C | prose | Correct and important (see section 1); recommend the maintainer escalate it |

## 7. Strongest reason the result could be wrong

The arithmetic is, as far as I can test, right. The live risk is that the number does not answer the question
the project cares about:

1. The Lean bridge that "passed G3" is for `a = 4/5`, not the capsule's `a = 1/2`, and nothing kernel-checked
   exists at `a = 1/2`. Anyone reading capsule section 6 ("G2 and G3 passed") could believe `S_100` for the
   frozen statement is certified. It is not; this enclosure, written by one AI run with no second reader, is
   the only one, and its inputs (the brackets) are taken from Lean theorems nobody has independently
   replayed yet (assignment A).
2. The "weighted" in "finite weighted zero sum" is not defined in the capsule. If the formal statement later
   fixes a different weight (a 1/(2 pi) factor, or the full explicit-formula normalisation), this interval
   rescales or changes meaning.
3. The pipeline never uses the true zeta zeros, so a wrong bracket (transcription error upstream) would pass
   every internal check; the checks that the brackets match the Lean file only detect copy errors, not
   wrong brackets. My numerical zero check closes this for now.

## 8. Recommendation

**ACCEPT as CONDITIONAL**, with these named conditions:

1. Classify the enclosure as `CONDITIONAL` (not `REPLICATED`) on: the 29 upstream brackets, one simple zero in
   each on Re s = 1/2, and no other zero with 0 < Im <= 100, until assignment A replays the bracket theorems.
2. Amend the capsule statement to define `S_100` explicitly (positive window, `mult * Re h_a`, no 1/(2 pi))
   and record in capsule section 6 that the Lean IntervalBridge is at `a = 4/5` and that `a = 1/2` has only
   this exact-rational enclosure, with no kernel receipt.
3. Correct REPORT.md in two places: the "below 1e-9" sentence in section 5, and the basis column of the
   "enclosure is correct" row; optionally strengthen control 1 (shift the first bracket by several widths) and
   add a control that plants an error in M3 or the H2 term. Remove the dead lines 174-175 in the script.

Justification: the script is short, stdlib-only, deterministic, and reproduces byte for byte. Every
mathematical step I was asked to attack (series, derivative indexing, tail at n = 200 near z = 100, the
constant 1/320, whole-bracket remainder, outward rounding, exact Fraction use) holds, and my independent
high-precision computation shows the interval contains the true envelope with only about 9e-8 of slack, so the
result is correct and near-optimal for the given brackets, and consistent with both the session-log
estimate and the Lean-proved a = 4/5 range. It cannot be classed REPLICATED because its inputs are unreplayed
upstream theorems and its own controls leave parts of the pipeline untested; it should not be rejected or
returned because the defects are in documentation and control coverage, not in the computed bounds.

I did not read REPORT.md before forming my own findings.
