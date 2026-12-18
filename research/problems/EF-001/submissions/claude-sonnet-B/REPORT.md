# EF-001 assignment B: exact-rational cross-check of S_100 (claude-sonnet-B)

Everything here, script, controls and this report, was written by an AI (Claude Sonnet 5.5) acting as a
contributor. No human edited it. Nothing was committed. Python 3 stdlib only; no network.

## 1. Statement computed

With a = 1/2, k_a(u) = (1 - u^2/a^2)^3 on |u| <= a, and h_a(z) = integral_{-a}^{a} k_a(u) exp(i z u) du
(real and even in z), the computed quantity is

    S_100 = sum over k = 1..29 of h_a(gamma_k),   rho_k = 1/2 + i gamma_k,

where gamma_k is any real number inside the k-th rational bracket. Result: an exact-rational interval
guaranteed to contain S_100 for every choice of the 29 ordinates inside their brackets.
No 1/(2 pi) factor, no multiplicity weight other than 1 (all 29 zeros assumed simple), no Weil-formula
terms. The Lean side writes the summand as `mult rho * Re(paperFT (bump a) (gammaOf rho))`; with mult = 1
and h real this is the same quantity.

## 2. Convention

- **Primary: positive ordinates only (29 zeros).** This is what the capsule and the earlier estimate state.
- **All 58 zeros (conjugates included):** h_a is even, so the all-58 sum is exactly twice the positive sum. Reported too.

## 3. Bracket provenance

The 29 lower and upper endpoints are copied into `ef001a_exact_sum.py` from
`<engine-checkout>/experiments/EF-COMPAT-001/bridges/OrdinateIntervals.lean`
(branch `research/ef-compat-001`, commit `0e5b983f2178249d9f080d186a1505b9667a0e74`): `lo` at lines 35-39,
`hi` at lines 43-47. When that file exists on the machine, the script parses it and asserts equality with the
embedded constants (this passed); otherwise it uses the embedded copy. The script also asserts: 29 brackets,
every width exactly 1/100, pairwise disjoint and increasing, inside (0, 100]. `results.json` lists every
bracket. I did not re-derive the brackets from zeta or check them against LMFDB or any table. They are as
certified upstream (the Lean theorems `zero_in_*`, not replayed here).

Note on the "paper transform" file: `FourierConvention.lean` has `Zeta23.paperFT (bump a) t =
integral_{-a}^{a} g_a(u) exp(i t u)` (not `Zeta23.EF.paperFT` as named in the task), with
`g_a(u) = (1 - u^2/a^2)^3`. That matches the h_a defined above.

## 4. Method (exact interval arithmetic)

1. h_a(z) = a * sum_n (-1)^n a^(2n) M_n z^(2n)/(2n)!, M_n = integral_{-1}^{1} (1-v^2)^3 v^(2n) dv, exact
   rational (from termwise integration of cos(z a v)). Derivatives h', h'' are the termwise-differentiated
   series (term z^(2n-k)/(2n-k)!).
2. Truncation at n = 200. Tail bound, rigorous: since 0 <= (1-v^2)^3 <= 1, M_n <= 2, so each omitted term is
   at most 2 a^(k+1) (a z)^m / m! (m = 2n-k). The script asserts (a z)^2 <= (1/2)(m+1)(m+2) at the first
   omitted m; then consecutive omitted terms shrink by at least 1/2 and the tail is at most twice the first
   omitted bound. Evaluated at the bracket midpoint z0, the tails are astronomically below 1e-100.
3. For z in [lo, hi], z0 = midpoint, delta = z - z0 in [-d, d], d = 1/200: Taylor with remainder
   h(z) in H0 + delta H1 + (delta^2/2) H2 + [-R, R], R = M3 d^3/6, where H0, H1, H2 are the enclosures of
   h, h', h'' at z0 and M3 = integral |u|^3 k_a du = 1/320 (computed exactly in the script) bounds |h'''|
   because k_a >= 0 (|h'''(z)| <= integral |u|^3 k_a(u) du). Intervals are combined with exact interval
   products and sums over `Fraction`.
4. S_100 enclosure = sum of the 29 per-zero enclosures. The reported bounds are then rounded outward to the
   grid 1/10^15 (floor the lower, ceiling the upper), which keeps them rigorous.
5. Floats appear only in sanity checks (Simpson quadrature, the Lean file's closed form `hClosed`), never in
   a bound.

## 5. Result

Positive ordinates (29 zeros), a = 1/2:

    L = -131948290213 / 500000000000000   =  -0.000263896580426
    U =  -71963874927 / 500000000000000   =  -0.000143927749854

(decimals are exact truncations of those fractions for display; the script prints 9 digits:
[-0.000263896, -0.000143927]). Width 1.19969e-4. The width is almost entirely the bracket uncertainty
(each bracket is a free interval of width 1/100); series truncation and Taylor remainder contribute about 3.8e-9, and interval dependency about 9e-8 (figures corrected by the maintainer after referee review; the author wrote "below 1e-9").

All 58 zeros: [2L, 2U] = [-131948290213/250000000000000, -71963874927/250000000000000]
= approximately [-0.000527793, -0.000287855].

Extra, not requested: with a = 4/5, which is the value used by the Lean `IntervalBridge`
(`hClosed (4/5)` in `bridges/IntervalBridge.lean` lines 101, 138, 165, 173), the positive-ordinate sum lies in
[0.003735886, 0.003766228]. The capsule text says a = 1/2; the G3 bridge is stated at a = 4/5. A reader
(assignment C) should check whether this mismatch is intended.

## 6. Comparison with the earlier estimate

Read only after the result above was obtained. SESSION_LOG.md, 2026-12-14 entry, gives the positive-ordinate
sum in [-0.0002684284, -0.0001393414], by degree-199 Taylor integration at bracket endpoints plus a linear
interpolation bound (4/315) w^2/8, and says the required width is at least 0.0001198805. Comparison:

- My interval [-0.000263897, -0.000143927] lies inside theirs. **Agreement**, mine tighter (width 1.1997e-4
  against 1.2907e-4), as expected since I use a second-order expansion at the midpoint.
- Their stated minimum width 0.0001198805 is slightly below my 0.00011996883, consistent (mine is a rigorous
  enclosure, at least as wide as the true range).
- Methods overlap in kind (series for h, rational arithmetic, derivative-based interpolation error) so this is
  not a fully independent method; the independent parts are the code, the midpoint Taylor scheme and the
  float Simpson/closed-form cross-checks. Their quoted note of Simpson agreement is not re-run here.
- The capsule's rounded range [-0.00027, -0.00013] contains my interval.

## 7. Claim statuses

| Claim | Status | Basis |
| --- | --- | --- |
| 29 brackets are the ones in `OrdinateIntervals.lean` lines 35-47, each of width 1/100, disjoint | SOURCE_CHECKED | parsed from the file, asserted in script |
| Brackets actually contain the true zeta zero ordinates | UNVERIFIED here | taken from upstream Lean theorems; not replayed |
| h_a(0) = 16/35 from the series, exact | REPLICATED | script output `[16/35, 16/35]` |
| Series/Taylor enclosure of h_a on each bracket is correct | REPLICATED (basis strengthened by the referee: derivative constant, whole-bracket remainder, tail at z near 98.8 and per-bracket containment checked independently) | float quadrature and `hClosed` agree at three probe points; planted errors detected |
| S_100 (positive ordinates, a = 1/2) in [-131948290213/500000000000000, -71963874927/500000000000000] | CONDITIONAL | exact arithmetic is rigorous, conditional on the 29 brackets, one simple zero in each, and no other zero with 0 < Im <= 100 |
| All-58-zero sum is twice that | CONDITIONAL | h_a even; same conditions |
| Agrees with the earlier session-log estimate | REPLICATED (containment) | section 6 |
| This establishes the Lean-certified bound L_100 <= S_100 <= U_100 | NOT CLAIMED | no Lean here |
| Explicit formula, Weil composition, RH-related statements | NOT CLAIMED | out of scope |

"Rigorous" refers to the arithmetic. The tail and Taylor-remainder arguments were checked by reasoning and
by assertion in code, not by a second independent reader and not in a proof assistant.

## 8. Negative controls (`control_runs.txt`, actual output)

1. **Shift one bracket by 1/100 (its own width).** Each of the 29 brackets was shifted in turn.
   Shifting bracket 1 (14.13-14.14 to 14.14-14.15) moves the interval to [-0.000349062, -0.000229613]
   (midpoint moved 8.54e-5, about 71% of the unperturbed width 1.2e-4). The shifted interval is no longer
   contained in the stated range [-0.00027, -0.00013]; so are those of brackets 2 and 3 (3 of 29 shifts in
   all). The shifted interval still overlaps the original: the intervals are disjoint in 0 of 29 cases,
   because the bracket-width uncertainty (1.2e-4) is larger than the effect of one shift for every zero but
   a few. So the control shows the result is sensitive to the brackets (moves measurably, up to ~8.5e-5, and
   leaves the stated range for the three lowest zeros), but does **not** show disjointness for a single
   shift. A shift of any bracket from the 4th on moves the midpoint by under 4e-6.
2. **Planted sign error in the transform.** (a) flipping the sign of the v^6 coefficient of the kernel gives
   h_a(0) = 26/35 against the closed form 16/35: detected exactly at z = 0, and also at all probe points.
   (b) dropping the (-1)^n alternation (cosh in place of cos): h_a(0) = 16/35 still **passes** the z=0 check
   (only the n = 0 term contributes), but the probe points disagree with float quadrature by factors of 1e3
   to 1e21 and the check flags it. Lesson recorded: the z = 0 test alone does not catch every sign error.

## 9. Limitations

- Positive-sum interval width 1.2e-4 is the brackets' contribution; this cross-check cannot be tighter without
  narrower brackets. The sign of S_100 (negative) is established under the conditions; the third digit is not.
- Brackets are unverified inputs (section 7). The assumption that these 29 are all the zeros with
  0 < Im <= 100, all simple, is the capsule's, not checked here.
- The Taylor second-order remainder uses |h'''| <= integral |u|^3 k_a; the derivation is by hand.
- The float cross-checks and the `hClosed` formula are used only as sanity checks; a bug common to my series
  and to hClosed is unlikely given quadrature agreement, but quadrature was checked at 3 points only.
- Not done: assignments A, C, D; the a = 4/5 value was computed but not examined further.

## 10. Reproduce

    python3 ef001a_exact_sum.py --controls --json results.json    # about 3 s, 1 core

## 11. AI assistance

All of it: the method, code, controls and this text were produced by Claude Sonnet 5.5. Checking done by the
assertions and cross-checks above and by comparison with the session log; no human review yet. Contributions
are offered under the repository licenses (Apache-2.0 code, CC BY 4.0 documents) per CONTRIBUTING.md.

## 12. Maintainer note (2026-12-17)

Two figures in sections 5 and 7 were corrected after the referee report
(`../../reviews/2026-12-17-claude-sonnet-referee-B.md`); the corrections are marked in place. The
referee also noted that lines 174-175 of `ef001a_exact_sum.py` are unreachable and that control 2
exercises only the k = 0 series; both are left as the author wrote them and recorded here.
