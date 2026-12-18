# Mathematics audit of the hub and the puzzle route (2026-11-18)

Plain summary first. This is an independent check of the mathematics behind the hub's conclusions: the 30
machine-checked Lean statements and the documents that cite them, the kangaroo constants and their
measurements, the algebraic-relations derivations and verdicts, the collision-rate ("hazard") model in the
method brainstorm, the cost estimates in the Bochum paper review and in bochum-btn, and the puzzle-route
documents. It found no error that overturns a headline conclusion. It found four Lean statements that are
true only because they are about integers, where nothing interesting can happen; several citations that
credit Lean with more than it proves; one wrong mechanism (why the kangaroo jump table cycles so often); one
cost-accounting mismatch that inflates the small-size kangaroo comparisons; in algebraic-relations, one
refutation that rests on trivial zeros, one growth rate contradicted by its own data, and verdicts worded as
asymptotic that only show constant-factor losses at small sizes; several numbers with no source file; and a
few claims stated as optimal or certain that are only heuristic. Nothing was edited except this
note. Owning sessions fix their own files.

How checks were run: `scripts/lean-check --no-fixtures` (build plus strict audit: 30 proved, 0 open, exit
0); a scratch Lean file proving the vacuity results below; numerical re-derivations in Python (scripts in
this session's scratchpad: `hazard.py`, `gsmodel.py`, `cross.py`); reruns of the kangaroo benchmark cells
with their own seeds; hashlib checks of the BIP39 checksum model; and reading every citing document. Three
helper agents did the kangaroo, algebraic-relations and puzzle-document passes; their findings were
spot-checked here and are reported in their own words only where I agree with them.

Terms used once and then plainly: "frozen statement" means a Lean `Prop` in `CalcTheory.Statements` that a
human wrote and the proofs must match exactly; "constant" for interval discrete log means expected group
operations divided by sqrt(N) for an interval of width N; "R" is a ratio of mean costs of two methods with a
paired bootstrap interval; "Refuted" is a hypothesis verdict in `algebraic-relations/HYPOTHESES.md`.

## Findings table (most severe first)

| # | Severity | Area | What is wrong, and what is true | Where |
|---|---|---|---|---|
| 1 | wrong | kangaroo-n | The extra fruitless cycles of SOTAv2's sparse jump table are blamed on 4-cycles. They come from repeated jump distances: the table's effective size 1/sum(p_i^2) predicts the measured cycle rates within 4%, while 4-cycles explain under 3% of the excess. Numerical conclusions of the null results stand. | `kangaroo-n/PROJECT.md` around L305 to 310 and L424 to 435; side notes `kangaroo-n-jumptable-2026-11-18.md`, `kangaroo-n-cycle-escape-2026-11-18.md` |
| 2 | overstated | kangaroo-n | Gaudry-Schost and two-kangaroo runs charge building their jump tables as scalar multiplications (about 0.26 sqrt(N) at 2^24); SOTAv2 charges its table as additions. The 2^24 to 2^28 comparisons therefore favor SOTAv2: R about 1.31 at 2^24 would be about 1.14 on one basis. Under 1% at 2^36 and above. | `_fast_gs.c` L232 and L437 (`solve_gs_c`, `solve_k2_c`); `PROJECT.md` Phase 4 table L197 to 202 |
| 3 | overstated | Lean / algebraic-relations | Four automorphism statements are over the integers, where the hypotheses force the trivial case or cannot be met at all: `j0_aut_eigenvalue_order`, `j1728_aut_curve_preservation` and `j1728_aut_eigenvalue_order` have unsatisfiable hypotheses (no integer solves lam^2+lam+1 = 0 or i^2 = -1), and `j0_aut_curve_preservation` only covers omega = 1. SYNTHESIS cites them as the order-3 and order-4 automorphisms. The intended facts are true over any commutative ring and the proofs would carry over, but the frozen statements do not say so. | `CalcTheory/Basic.lean` L90 to 105; `algebraic-relations/docs/experiments/SYNTHESIS.md` L28 to 29 |
| 3a | wrong | algebraic-relations | The S_4 purity refutation rests only on trivial zeros of the form P + (-P) + Q + (-Q) = O; every nondegenerate zero lifts to the curve, so purity holds and the Refuted verdict is vacuous. | `AR-007.md` L14 to 16; `HYPOTHESES.md` row 12; `SYNTHESIS.md` L9 |
| 3b | wrong | algebraic-relations | AR-004 says the Semaev query cost grows like n^(2/3); its own numbers give n^0.49. The verdict holds on the constant (17.9x rho). | `AR-004.md` L57 |
| 3c | overstated | algebraic-relations | Every Refuted verdict is a constant-factor result at group orders up to 24,979 (Groebner m <= 11, 10 targets per curve); none refutes the asymptotic hypothesis, though SYNTHESIS L3 says "fails ... in asymptotic scaling". The zero-minor verdict does not even follow from its own pre-registered slope rule, which rho itself would fail. | `SYNTHESIS.md` L3; `TASKS.md` row AR-016; `AR-016.md` L49 to 52 |
| 3d | overstated | algebraic-relations | Full F_2 rank and saturated ANF degree are what random data of that shape show, so they say nothing about shortcuts; the one non-generic result (rank 72 of 78 for the Aut6-closed tensor at n = 571) was dismissed without a check. | `AR-008.md` L23; `AR-019.md` L49 |
| 4 | overstated | kangaroo-n | SOTA+ headline constants (about 1.0) count one field inversion per step and do not charge the second point addition. In addition units, the unit used for every other method, SOTA+ is 2.0 to 2.2 sqrt(N), slower than SOTAv2. The bold R column compares inversions against additions. | `src/kangaroo_n/sota.py` around L425 to 430; `PROJECT.md` L190 to 204 |
| 5 | unsupported | kangaroo-n | "Separately" figures 1.160, 1.188, 1.016, 1.009 at 2^36 and 2^40 match no results file; `results/sota_escape_eval_36_40_2026-11-18.json` at the same parameters gives 1.1795, 1.1673, 1.0548, 1.0034. | `PROJECT.md` L204 |
| 6 | overstated | puzzle route | The Weitzman scheduler is called optimal. The ratio rule p/t is optimal only for disjoint single-target search, which the Lean swap identity supports; the code orders overlapping configurations by a greedy that lost to the best order by about 1% in a toy case, and its "original" and "optimized" expected times use two different cost definitions. | `bnw-solve/README.md` L13; `space_carver.py` L274 to 310 |
| 7 | overstated | puzzle route | Lean coverage is described more strongly than the statements: `bnw_single_anchor_release_saving`, `bnw_bip39_checksum_bucket_saving`, `bnw_montgomery_batch_inv_5`, `bnw_blinded_window_folding_4_to_1` and `bnw_clock_midpoint_sum_whole_hour` are one-line ring identities over free integers; they do not count tuples, model the checksum, prove an inverse, prove a folded entry is finite, or give a probability. | `BNW_02BTC_Acceleration_Theory_2026.md` L36, L58, L72, L83, L135; README L15 to 18 |
| 8 | overstated | puzzle route | "Probability 1.0" that the clock pairwise sums are whole hours is a hard-coded constant, conditional on the solver's own midpoint reading; the observed sums are not integers. The unconditional chance 2.16e-4 and the det = 2 argument are right. | report L135; `clock_cone_geometry.py` L95 |
| 9 | wrong | puzzle route | The 11.84 px angular margin is to the EYE-REAL line, not the MOON-TOWER line (172.67 px). The 555.69 px and 46.9x figures are right. | report L140 |
| 10 | unsupported | puzzle route | The DISTINCT count 6,085,629,083,520 for q37 does not reproduce under the stated model (6,130,552,353,120) and is not a multiple of 2048^2; the 0.432 GPU-hour saving inherits this. | report L46 to 47 |
| 11 | overstated | ECDL review | The "absurd floor" crossover of 2^381 bits (Gaussian elimination) uses m = 7, which Lemma 11 of the paper forbids below log2 b of about 1296 (its own item 6 notes the restriction). With the restriction the floor is b > 2^1296 (log base 2) or 2^1870 (natural log). The sparse figure 2^275 survives with log base 2 and becomes 2^369 with natural log. The conclusion only gets stronger. | `research_notes/subexponential-ecdl-review-2026-11-18.md` L86, L43 |
| 12 | fine-but-imprecise | bochum-btn | "20 b^2 bit operations per group operation" is called an upper bound; counted in two-input gates, a schoolbook affine addition (three modular multiplications plus an extended-Euclid inversion) is nearer 80 b^2. The verdict is unaffected: the measured gaps are 1,030x to 13,363x. | `bochum-btn/PROJECT.md` L56 to 57, L120 |
| 13 | fine-but-imprecise | kangaroo-n, brainstorm | 1.1217 has no stated model in PROJECT.md and is called "published" in the brainstorm. It is reproduced exactly (1.121685) by the brainstorm's hazard model with SOTAv2's start design; 1.361, 1.275, 1.280 and sqrt(pi/2) = 1.2533 are all reproduced by the same model counting tame-wild collisions only. They are values of one heuristic model, not bounds or published results. | `PROJECT.md` L135 to 136, L172, L188; brainstorm L132 |
| 14 | fine-but-imprecise | brainstorm | "The whole gap between 1.151 and 1.1217 is accounted for" by restarts, DP tail and set-up: those add 1.7% (to 1.141), the measured gap is 2.6%; the remainder is inside the interval, whose lower end 1.121 also covers 1.1217 itself. | brainstorm L46 to 48 |
| 15 | fine-but-imprecise | Lean | Statements with hypotheses over the integers (`velu_2isog_curve_conservation`, `velu_3isog_curve_conservation`, `gs_collision_recovery`) do not literally imply the finite-field versions the experiments use; hypothesis-free identities do (an integer polynomial identity holds in every commutative ring). The proofs are ideal-membership certificates that would transfer. | `Basic.lean` L71, L106 to 130; SYNTHESIS L30 |
| 16 | fine-but-imprecise | Lean | `s3_closed_root_count_identity` and `s3_zero_count_union_overlap` are arithmetic given their hypotheses; the hard facts (zeros of S_3 are exactly the rational x-triples on curve and twist, overlap h, n + n' = 2(p+1)) are assumptions. SYNTHESIS states the hypotheses correctly; only a reader skipping them would over-read. | `Basic.lean` L65; `Counting.lean` L40 |

Rows 3a to 3d come from section 3, which has further, smaller algebraic-relations findings (lower bounds in AR-009, imprecise wording elsewhere).

## 1. The 30 frozen Lean statements

Build and audit: `scripts/lean-check --no-fixtures` exits 0 with "audit of 'CalcTheory': 30 proved, 0 open,
83 declarations checked". No `sorry`, no `native_decide`, no custom axiom. So every statement below is
proved; the question is only what each one says.

Every statement is over `Int` except the three in `Carving.lean` and `s3_ordered_affine_triple_count`. A
hypothesis-free identity over `Int` is equivalent to the polynomial identity, so it holds in every
commutative ring, including F_p. A statement with hypotheses over `Int` does not transfer that way: it only
speaks about integer solutions of the hypotheses.

| Lean name (file) | What it literally asserts | Status |
|---|---|---|
| `s3_symm_12` (Basic) | S_3(a,b;x1,x2,x3) = S_3(a,b;x2,x1,x3) for all integers | true, polynomial identity |
| `s3_symm_23` (Basic) | same, swapping x2 and x3 | true, polynomial identity |
| `s3_diagonal_neg_psi3` (Basic) | S_3(x,x,x) = -psi_3(x) | true, polynomial identity |
| `s3_quadratic_expansion` (Basic) | S_3(x1,X,x3) = A X^2 + B X + C with the stated A, B, C | true, polynomial identity |
| `s3_discriminant_factorization` (Basic) | B^2 - 4AC = 16 f(x1) f(x3) | true, polynomial identity |
| `s3_degenerate_slice_coeff` (Basic) | B(x1,x1) = -4 f(x1) | true, polynomial identity |
| `s3_closed_root_count_identity` (Basic) | if n + nt = 2(p+1) then (n-1)(n-2) + (nt-1)(nt-2) = 2(p(p-1) + (p+1-n)^2) | true; pure arithmetic, says nothing about S_3 (finding 16) |
| `gs_collision_recovery` (Basic) | if sw^2 = 1 and st*et = sw*(n1+ew) then n1 = st*sw*et - ew | true; the signed-collision algebra |
| `gs_centered_collision_recovery` (Basic) | same with the centre `mid` subtracted and added back | true |
| `s3_twist_scaling_invariance` (Basic) | S_3(d^2 a, d^3 b; d x) = d^4 S_3(a, b; x) | true; covers isomorphism (d a square) and quadratic twist (d a non-square) |
| `j0_aut_curve_preservation` (Basic) | if omega^3 = 1 (integer) and y^2 = x^3 + b then y^2 = (omega x)^3 + b | true but trivial: the only integer omega is 1 (finding 3) |
| `j0_aut_eigenvalue_order` (Basic) | if lam^2 + lam + 1 = 0 (integer) then lam^3 = 1 | vacuous: no integer satisfies the hypothesis |
| `j1728_aut_curve_preservation` (Basic) | if i^2 = -1 (integer) and y^2 = x^3 + a x then (i y)^2 = (-x)^3 + a(-x) | vacuous: no integer i |
| `j1728_aut_eigenvalue_order` (Basic) | if lam^2 = -1 (integer) then lam^4 = 1 | vacuous |
| `velu_2isog_curve_conservation` (Basic) | for an integer root x0 of f, the cleared-denominator Velu x-map sends the curve equation to the codomain equation with a2 = a - 5v, b2 = b - 7w | true; satisfiable hypotheses (for example a = -1, b = 0, x0 = 0); I rederived the map: X = x + v/(x - x0), Y = y (1 - v/(x - x0)^2) |
| `velu_3isog_curve_conservation` (Basic) | for an integer root x0 of psi_3, same with v = 2(3x0^2 + a), u = 4 f(x0), w = u + x0 v | true; satisfiable (a = 0, x0 = 0); matches Velu's formulas for a 3-torsion kernel. Only the x-map and the curve equation, not that the map is a group homomorphism |
| `bnw_montgomery_batch_inv_5` (Basic) | with the stated 12 products and a free `invAll`, z_i u_i = prod5 * invAll for each i (as a sum of squares equal to 0) | true; polynomial identity. The let-chain does contain exactly 4 + 8 = 12 products, but Lean does not count them, and `invAll` is not required to be an inverse |
| `bnw_single_anchor_release_saving` (Basic) | (Mf + k M Mf) - (Mf + k (M-1) Mf) = k Mf | true; trivial ring identity on free integers |
| `bnw_two_anchor_shell_decomposition` (Basic) | M^2 Mf = (M-1)^2 Mf + 2(M-1) Mf + Mf | true; binomial identity |
| `bnw_weitzman_two_stage_swap` (Basic) | (p2 t2 + p1 (t2 + t1)) - (p1 t1 + p2 (t1 + t2)) = p1 t2 - p2 t1 | true; the adjacent-exchange step for disjoint targets |
| `bnw_bip39_checksum_bucket_saving` (Basic) | Q C - Q = (C - 1) Q | true; trivial |
| `bnw_pairwise_sum_reconstruction` (Basic) | from the three pairwise sums, s12 + s13 - s23 = 2 t1 and cyclically | true. Its docstring says it proves det = 2; it does not (that is `bnw_pairwise_sum_det_two`) |
| `bnw_clock_midpoint_sum_whole_hour` (Basic) | (2k1 + 1 + d1) + (2k2 + 1 + d2) = 2(k1 + k2 + 1) + (d1 + d2) | true; trivial, no probability |
| `bnw_blinded_window_folding_4_to_1` (Basic) | distributivity of the four blinded rows into one 8-bit index | true; trivial; no range constraint on b_i, no group, no finiteness |
| `s3_ordered_affine_triple_count` (Counting) | in any finite abelian group of order n, #{(P,Q): P, Q, P+Q all nonzero} = (n-1)(n-2) (natural-number subtraction, correct also for n = 1) | true; a genuine theorem |
| `s3_rational_xtriple_count_even` (Counting) | (n-1)(n-2) + (t-1)(t-2) is even for all integers | true; consecutive-integer products |
| `s3_zero_count_union_overlap` (Counting) | given n + nt = 2(p+1), 2c = (n-1)(n-2) + h, 2ct = (nt-1)(nt-2) + h, then c + ct - h = p(p-1) + (p+1-n)^2 | true for every h; the geometric facts are hypotheses (finding 16) |
| `bnw_single_anchor_carve_disjoint_union` (Carving) | under three hypotheses (base fixes every anchor; release j fixes every other anchor; a release tuple showing its anchor is in the base), carved releases are pairwise disjoint, disjoint from the base, and the union is unchanged | true; a genuine set-level theorem; the hypotheses are satisfiable and the third is necessary (the puzzle agent found a counterexample without it) |
| `bnw_pairwise_sum_matrix_mulVec` (Carving) | the matrix [[1,1,0],[0,1,1],[1,0,1]] maps (t1,t2,t3) to the pairwise sums | true |
| `bnw_pairwise_sum_det_two` (Carving) | that matrix has determinant 2 | true |

### Finding 3 in detail: four automorphism statements say nothing

What the document says: SYNTHESIS L28 to 29: "omega^3 = 1 preserves y^2 = x^3 + b under x -> omega x, and
lambda^2 + lambda + 1 = 0 gives lambda^3 = 1 (AR-006)"; "i^2 = -1 preserves y^2 = x^3 + ax under (x, y) ->
(-x, iy), and lambda^2 = -1 gives lambda^4 = 1 (AR-010)".

What is true: the quantifiers are over `Int`. I proved in Lean (scratch file, `lake env lean`, exit 0):
`¬ ∃ lam : Int, lam^2 + lam + 1 = 0`, `¬ ∃ i : Int, i^2 = -1`, and `w^3 = 1 → w = 1` for integer w. So
`j0_aut_eigenvalue_order`, `j1728_aut_curve_preservation` and `j1728_aut_eigenvalue_order` are vacuously
true and `j0_aut_curve_preservation` is the identity map. The facts AR-006 and AR-010 use live in F_p with
p = 1 mod 3 or p = 1 mod 4, where these roots exist. The same proofs (`linear_combination (lam - 1) * h`
and so on) go through verbatim over `ZMod p` or any `CommRing`; I checked the eigenvalue one over `ZMod 7`.
The mathematics is right; the frozen statements are not about it.

Lean names: `CalcTheory.Statements.j0_aut_curve_preservation`, `j0_aut_eigenvalue_order`,
`j1728_aut_curve_preservation`, `j1728_aut_eigenvalue_order` (`CalcTheory/Basic.lean` L90 to 105).

### Citation check, document by document

- `algebraic-relations/docs/experiments/SYNTHESIS.md` L18 to 39. The lean-route session's earlier
  corrections are in place (it no longer claims AR-002, AR-005, AR-007, AR-008 coverage, and it now names
  the Counting lemmas). Remaining issues: L28 to 29 (finding 3), L30 (Velu over integers, finding 15).
  L27 and L37 state the hypotheses of the two counting identities correctly. L3 lists "machine-checked Lean 4
  algebra" among the evidence for "every tested nongeneric prime-field method fails to beat O(sqrt n) in
  asymptotic scaling"; the Lean files prove identities used by solvers and say nothing about scaling. Read
  together with L18, which is accurate, this is a framing issue rather than a false claim.
- `bochum-btn/PROJECT.md`: cites no Lean statement.
- `kangaroo-n/PROJECT.md`: cites no Lean statement by name. `gs_collision_recovery` and
  `gs_centered_collision_recovery` match the recovery formulas in `gaudry_schost.py` L211 to 213
  (n1 = s s2 e - e2), which is what SYNTHESIS L31 says.
- `bnw-solve/README.md` and the acceleration report: finding 7. One correct correction from the lean-route
  session is now visible: the README cites `bnw_pairwise_sum_det_two` for det = 2 and
  `bnw_single_anchor_carve_disjoint_union` for disjointness. Still overstated: report L36 says
  `bnw_single_anchor_release_saving` "counts them"; report L72 cites `bnw_montgomery_batch_inv_5` for
  "1 inversion + 3(P-1) multiplications" (the count is true and the helper checks inverses numerically over
  the secp256k1 prime, but Lean states neither); README L15 says `bnw_bip39_checksum_bucket_saving` "proves
  the bucket identity" (it proves Q C - Q = (C-1) Q only); report L83 cites the folding identity for
  finiteness and a 4x saving (4x holds only for the 8-bit table; the 4-bit table halves additions); report
  L135 and README L18 attach "probability 1.0" to the midpoint identity. README L5 and report L5 place all
  identities in `Basic.lean`; six are in `Carving.lean` and `Counting.lean` (24 + 3 + 3 = 30).

No statement has hypotheses that are inconsistent except the three vacuous ones above. No other statement is
false or misnamed.

## 2. kangaroo-n constants, formulas and results

### Literature constants

| Constant | Claimed source | Check |
|---|---|---|
| 2 | van Oorschot-Wiener 1999, two kangaroos | correct, (2 + o(1)) sqrt(N) average case |
| 1.818, 1.714 | Galbraith-Pollard-Ruprai 2013, three and four kangaroos | the eprint 2010/617 abstract gives about 1.715 for four kangaroos (1.714 is the same figure rounded differently); 1.818 for three kangaroos is not in that abstract and was not checked against the full text |
| 1.737 / 1.7195 | Fowler thesis arXiv 1501.07019, five / seven kangaroos | 1.737 for five kangaroos is supported by a search snippet; 1.7195 for seven was not found. Note five kangaroos (1.737) being worse than four (1.714) is plausible (the thesis studies when more kangaroos help) but deserves a sentence |
| 1.66 to 2.08 | "Galbraith slides, Ascona" | 2.08 is the original Gaudry-Schost analysis; 1.661 is Galbraith-Pollard-Ruprai's improved Gaudry-Schost (eprint 2010/617 abstract). These are two different algorithms, not a range of one; cite the paper rather than slides. The hub's own plain Gaudry-Schost measures 2.16 to 2.43, matching the 2.08 design |
| 1.36 | Galbraith-Ruprai PKC 2010 (eprint 2010/615), Gaudry-Schost with negation | correct as an attribution; it assumes inversion is cheap relative to a group operation (true for elliptic curves) and is reproduced below by the hazard model |

### The centered tame set, 1.361 toward 1.28, and 1.1217 (finding 13)

PROJECT.md L135 to 136 says centering the tame set moves the constant "from 1.361 toward sqrt(pi/2) ~ 1.253
(specifically ~1.280 at tame_width = 0.12)", and L172 calls 1.275 the asymptote at tame_width 0.1. No model
is written down. I reconstructed one: collisions arrive as a Poisson process whose rate after T steps is
q T^2 / (2N) for a secret at position n, so the expected cost is sqrt(pi N / (2 q(n))), averaged over n.
For Gaudry-Schost with negation as coded in `gaudry_schost.py` (secret uniform on [-N1, N1], wild offsets
uniform on [-N1/2, N1/2], tame fraction 0.5, only tame-wild collisions are looked up, L207 to 213):

| Design | Model constant |
|---|---|
| tame uniform on [-N1, N1] (uncentered) | 1.3607 (Galbraith-Ruprai's 1.361) |
| tame centered at N1/2, half-width 0.10 N1 | 1.2747 (doc: about 1.275) |
| tame centered at N1/2, half-width 0.12 N1 | 1.2791 (doc: about 1.280) |
| full tame coverage of one mirror image | sqrt(pi/2) = 1.2533 (doc: the "two-set bound") |

So the doc's four numbers are mutually consistent values of one model, and the measured 1.309 [1.269,
1.354] at 2^40 is consistent with 1.275. Two corrections: sqrt(pi/2) is the floor of this model for designs
that use tame-wild collisions only, not a theorem, so "SOTAv2 breaks below the 1.2533 bound" (L188) means
"SOTAv2 also uses wild-wild collisions"; and the same model says that if `gs_equiv_centered` also looked up
wild-wild mirror collisions (n1 + u1 = -(n1 + u2)), its constant would drop to about 1.21 at tame fraction
0.45 to 0.5. That is an untested, cheap improvement, not a defect.

The SOTAv2 value 1.1217 is reproduced exactly by the same model with SOTAv2's design (section 4). It is the
hub's own idealized number; I found no external publication of it (finding 13).

### Cost accounting and R values

- Recomputed from the code with the same seeds (the JSON stores means and intervals, not per-trial arrays,
  so the helper agent reran the deterministic C cells): 2^40 SOTAv2 base, 2000 trials: c = 1.1505 [1.121,
  1.1795], matching PROJECT.md; 2^32 base 1.1543 [1.1356, 1.1744] and 2^36 base 1.1601 [1.1409, 1.1794],
  identical; paired R for deterministic escape vs base at 2^40: 1.0045 [0.9714, 1.0394]; non-backtracking vs
  base at 2^36: 0.9928 [0.9731, 1.0126]; all identical to the JSON. Method: R is the ratio of summed ops
  over paired trial indices; the interval is a paired percentile bootstrap over trial indices, 2000
  resamples; failures stay in at the budget. This is sound.
- Consistent across files: negation is free everywhere; each walk start costs 2 in both Python and C;
  distinguished-point storage, lookups and cycle checks are uncharged everywhere (the doc says so).
- Inconsistent (finding 2): jump-table construction is charged as scalar multiplications in Gaudry-Schost
  and two-kangaroo runs and as additions in SOTA. Removing the set-up term, two kangaroos come out at 2.09,
  2.09, 1.97, 1.99 at 2^24 to 2^36, which matches the theoretical 2.0, so the term is real and is part of
  what PROJECT.md calls "o(1) terms at small N".
- Inconsistent (finding 4): SOTA+ resets the operation counter after the second point; `raw_adds` keeps it.
  The 7/16, 5/16, 3/16, 1/16 quarter probabilities and the 1.3125 rate gain are correct
  (4 x 84/256 = 1.3125, 1/sqrt(1.3125) = 0.873), so "about 0.87 x SOTAv2 in inversions" is right and
  "about 1.0 sqrt(N)" needs the unit beside it.
- Finding 5: the "Separately" figures at L204.
- Minor: L92 "thesis bound 1.47 sqrt(N)" is the ratio 2/1.36 = 1.47, not a cost constant; the relation
  fraction is "1 to 3%" at L305 and "0.5 to 2.2%" at L435 (the stats file says 0.54 to 2.24%).

### Cycle rate of the sparse jump table (finding 1)

What the document says: "1 to 3% of random index triples (a, b, c) satisfy d_a - d_b + d_c in the table, so
4-cycles are abundant and the herd cycles about once per kangaroo per trial instead of the textbook
1/(2 jmp_cnt) per step"; and the cycles that the non-backtracking escape leaves "are 4-cycles from these
relations".

What is true: a step returns to the previous class when the canonical sign flips (probability 1/2) and the
next jump has the same distance as the last (probability sum p_i^2 = 1/r_eff over distinct distances). The
rate is therefore 1/(2 r_eff) per step; for a random table r_eff = jmp_cnt and this is the textbook rate.
Predicted vs measured cycles per kangaroo (steps = ops / kang_cnt, r_eff from
`results/jumptable_stats_2026-11-18.json`): 2^32 0.670 vs 0.675; 2^36 1.456 vs 1.499; 2^40 0.571 vs 0.579;
random table at 2^40 0.145 vs 0.151. 4-cycles close with probability about (relation fraction)/jmp_cnt per
step, giving 0.004 to 0.011 per kangaroo against excesses of about 0.43 to 0.5. The non-backtracking mode
removes only same-index returns, a share r_eff/jmp_cnt of the total: predicted 43%, 40%, 25% vs measured
40%, 37%, 25%. The remaining cycles after non-backtracking are distinct indices with equal distance, not
4-cycles. The null results (escapes and the random table do not move the constant) are unaffected.

## 3. algebraic-relations: derivations and verdicts

Files are in `<engine-checkout>/algebraic-relations/` (working tree of branch
`research/positive-controls`, read only). The helper agent brute-forced the counting claims on every
nonsingular curve over p = 5, 7, 11, 13 and recomputed the tables; I spot-checked A1 and A2 against the
documents.

### A1. wrong: the four-point purity "counterexample" is only trivial cancellations

What the documents say: AR-007.md L16, HYPOTHESES.md row 12 and SYNTHESIS.md L9: a zero of the four-point
summation polynomial S_4 with a rational target (y_T nonzero) can have "non-rational mixed lifts", 90 of
786 on the order-13 curve over F_11, so purity fails for S_4.

What is true: AR-007.md L16 itself attributes the 90 to "permutations of T + (-T) + P_tw + (-P_tw) = O".
Every one of them has two pairs of equal x-coordinates, so it is the relation P + (-P) + Q + (-Q) = O,
which holds for any points and carries no discrete-log information. Every zero without such a pairing lifts
to E(F_p). So S_4 purity holds for every nondegenerate zero, and the Refuted verdict rests only on
degenerate ones. Separately, the 1,261 total in AR-007.md L14 is the formal Sylvester-resultant count with
no handling of degree drops; the exact common-root count is 1,151, while AR-008.md L9 says its resultant
does handle degree drops, so AR-007 and AR-008 do not describe the same zero set. How checked (helper
agent): polynomial gcd over F_11 and brute force over F_121 for all 16 sign patterns, then classifying each
zero by Frobenius and equal-x pairs.

### A2. wrong: AR-004's query cost does not grow like n^(2/3)

AR-004.md L57 says the query search cost of the quadratic Semaev solver grows like n^(2/3), faster than
rho. Its own numbers (386.6 at n = 103 to 3,230.8 at n = 7,901) give a log-log slope of 0.489, about
n^(1/2) (I recomputed: ln(3230.8/386.6) / ln(7901/103) = 0.489; AR-009 L19 reports 0.4934). The Refuted
verdict for this row still holds on the constant: 17.9x rho's total cost at n = 7,901 with precomputation.

### A3. overstated: the zero-minor verdict does not follow from its own pre-registered rule

TASKS.md row AR-016 (committed before the results, by commit time) says Refuted needs every search slope at
least 0.45 and total cost not below rho. The ratio search (`zm_ratio`) has search slopes 0.365 to 0.393
(AR-016.md L52), so the first clause fails and the rule does not produce "Refuted" for it. The threshold is
also badly calibrated: Pollard rho's own search slope in the same fit is 0.397 (L49), so a square-root
method fails the rule's own test. What the data show: `zm_ratio`'s search exponent is no worse than rho's,
and its total cost is a constant 1.2x to 2.0x above rho at n >= 7,901. That refutes "beats rho at these
sizes", not the exponent clause. "Las Vegas" (`zero_minor.py` L1) is right in that every returned log is
verified by scalar multiplication, but the searches stop at a trial cap and can fail (0 to 3 of 10), with
no failure bound stated; no Schwartz-Zippel argument appears anywhere, so none is misstated. The attribution
to "Mahalanobis and Abdullah" has no source in `docs/literature/`.

### A4. overstated: full F_2 rank and saturated ANF degree are what random data look like

AR-008.md L23 says modular reduction "prevents any low-rank Boolean decomposition or low-degree ANF
shortcut"; AR-019.md L49 and HYPOTHESES row 16 reuse this. A uniform random 55 x 8017 binary matrix has full
row rank with probability essentially 1, and random 13-bit Boolean functions have ANF degree 12 or 13; the
indicator [z < p] alone already has degree 13. With no null model the tests have no power to show structure
or its absence. Conversely AR-019's 72/78 rank deficiency at n = 571 for the Aut6-closed tensor is dismissed
as "column packing", but corank 6 in a random 78 x 87 matrix has probability around 2^-90: it is real
structure that was not investigated.

### A5. overstated: asymptotic "Refuted" verdicts from small sizes

SYNTHESIS.md L3 says "every tested nongeneric prime-field method fails to beat O(sqrt n) single-target
Pollard rho in asymptotic scaling." The data go to n <= 24,979 (group order, about 15 bits), Groebner
systems to m <= 11, and 10 targets per curve with min-max ranges but no intervals outside AR-016. Verdict by
verdict:

| HYPOTHESES row | Verdict correct for the implementation tested? | Refutes the asymptotic claim? |
|---|---|---|
| 5: zero (1,2,4) lifts on E | yes; it is a twist zero (all three right-hand sides are nonsquares mod 17) | not a scaling claim |
| 7: relations give a scaling advantage (AR-004) | yes, as a constant at n <= 7,901 | no; and its stated exponent is wrong (A2) |
| 8, 9, 10: rank and coverage (AR-002, AR-005, AR-005b) | yes; existence counterexamples (10 is near-definitional) | not scaling claims |
| 11: Aut6 beyond a constant (AR-006) | constant factor yes | no; exponents 0.56 vs 0.45 from 10 targets cannot be separated, the verdict rests on theory |
| 12: S_4 purity (AR-007) | no (A1) | n/a |
| 13: Groebner beats MITM (AR-007, AR-012) | yes at m <= 11, and the timings compare a full variety against one lookup | no; "solving degree 12, 15, 18" mixes timeout lower bounds |
| 14: SGE plus Wiedemann (AR-014) | yes, 4.6x at one size | not scaling |
| 15: zero-minor beats rho (AR-016) | constant factor only; rule mismatch (A3) | no |
| 16: tensor coordinates or Aut6 reduce rank or ANF (AR-019) | tests generic (A4) | no |

So each verdict is correct for the code at the sizes run, and none refutes an asymptotic hypothesis. The
asymptotic conclusion still rests where it always did: on theory (Semaev-style index calculus over prime
fields has no known subexponential analysis) rather than on these measurements.

### A6. overstated: AR-009's lower bounds

Shoup's generic-group bound is quoted correctly, but sqrt(pi n / (2|Aut|)) (AR-009.md L7) is the expected
cost of an automorphism-quotient rho walk, not a lower bound. Generic-group bounds do not bind the
summation-polynomial, tensor or Groebner solvers, which use the curve equation, so SYNTHESIS L14 ("confirms
consistency with Shoup GGM") is vacuous for them. The precomputation bounds M T^2 = Omega(n) and
S + K T = Omega(min(n, sqrt(K n))) (AR-009.md L8) are given no theorem statement or source, and L10's
Omega(n^(1 - (k-1) alpha)) is a counting heuristic. The k = 2 combinatorial bound at L32 is correct.

### A7. fine-but-imprecise

- AR-011.md L57 "exact O(sqrt(K n)) scaling verified": shown at one n only.
- AR-006.md L10 base-size formula ceil((n/9)^(1/3)) gives 7 and 15; the configs use 6 and 14.
- AR-017 treewidths are min-fill upper bounds; "bounded treewidth fails" should say the heuristic width grows.
- AR-014.md L33 "crosses below dense_rref at m = 640" is a 4% margin at one point, and `sge_dense` is
  cheaper than `sge_wiedemann` throughout.
- AR-013.md L44 "confirming h([2^k]P) = 4^k h(P)" uses naive heights (ratios 3.5 to 4.3): consistent, not
  a confirmation.
- Headers: AR-017.md says AR-007, AR-010b.md says AR-010. SYNTHESIS L1 and L3 cover AR-001 to AR-009 while
  the repo has AR-010 to AR-019.

### Verified correct in algebraic-relations

- `docs/math/rational-triples.md`: the fiber formula ((n-1)(n-2) + h)/2, the union and overlap (the overlap
  is exactly the all-2-torsion triples), the closed count p(p-1) + (p+1-n)^2, and the set equality "zeros of
  S_3 = rational x-triples on E union those on its twist", on all 328 nonsingular curves over p = 5, 7, 11,
  13; AR-003's category table reproduces exactly.
- The Frobenius purity proof for S_3: if Frob(P_i) = eps_i P_i and the lift sums to O, each sign class sums
  to a 2-torsion point; with three points a singleton class holding a non-2-torsion point S gives 2S = O, a
  contradiction. The hypotheses (a sum-O lift exists, by Semaev 2004) match the use, and the argument is not
  vacuous for three points.
- AR-001 and AR-002 tables, the 4m > n coverage threshold, AR-005's use of rank over F_n, the AR-016
  Riemann-Roch equivalence (3d affine points sum to O iff the evaluation matrix is singular; brute force
  reproduces 105 and 4,556 singular subsets), the recovered-log formula, AR-010's Velu checks, AR-012's
  degree bound, and the arithmetic in AR-013, AR-017 and AR-009's M T^2 / n invariant.
- Not checked: AR-005's census, AR-008 and AR-019 numbers beyond the generic tests, wall-clock timings, raw
  `results/*.jsonl`.

## 4. The brainstorm's hazard model

### Derivation

Put the secret at position k (fraction of N). Each step drops a point at a random position drawn from its
herd's start density: wild herd fraction w_W with offset density f, tame fraction w_T with density g. With
the negation map a wild point at d1 - k and another at d2 - k are the same class when d1 + d2 = 2k; a tame
point t and a wild point meet when d = k + t or d = k - t. After T steps there are (w_W T)^2 / 2 wild-wild
pairs, each colliding with probability (f*f)(2k)/N, doubled by the parity trick (all wild offsets and jumps
even, so d1 + d2 lives on the even integers), and w_T w_W T^2 tame-wild pairs, each colliding with
probability integral g(t)[f(k+t) + f(k-t)] dt / N (no parity gain: tame starts have both parities, wild
points occupy one coset at twice the density, and these cancel). The expected number of useful collisions is
q(k) T^2 / (2N) with

    q(k) = 2 w_W^2 (f*f)(2k) + 2 w_T w_W integral g(t) [f(k+t) + f(k-t)] dt,

exactly the brainstorm's formula (L128 to 131). If collisions form a Poisson process, P(none by T) =
exp(-q T^2 / (2N)) and E[T] = sqrt(pi N / (2 q(k))). Correct.

### SOTAv2's design: 1.12169 confirmed

SOTAv2 (`sota.py` L270 to 307): shifted secret k in [1/32, 33/32], wild offsets uniform even on [0, 34/32),
tame uniform on [0, 1/32), w_T = 1/3. Every tame offset keeps both k + t and k - t inside the wild support,
so the tame-wild integral is 2 x 32/34; (f*f)(2k) = (2/L^2) min(k, L - k) with L = 34/32. Then
c = integral over k of sqrt(pi / (2 q(k))) has a closed form (q is linear in min(k, L-k)):
c = 1.1216846 (numerical and closed form agree to 1e-13). The brainstorm's 1.12169 and PROJECT.md's 1.1217
are right for this model. In the same model the tame fraction that minimizes c is about 0.35 (1.12123), not
exactly 1/3; the difference is 0.04%.

### Jensen floor: 1.0854 confirmed, with its scope

x -> x^(-1/2) is convex, so E_k[q^(-1/2)] >= (E_k q)^(-1/2). Over k uniform on a unit range,
integral (f*f)(2k) dk <= 1/2 and integral f(k +- t) dk <= 1, so E q <= w_W^2 + 4 w_T w_W = 4w - 3w^2 with
w = w_W, maximized at w = 2/3 with value 4/3. The floor is sqrt(pi / (2 x 4/3)) = sqrt(3 pi / 8) =
1.0854019. SOTAv2 at 1.12168 is 3.3% above it. Correct. Scope: it is a floor for one tame herd plus one
wild herd with the parity trick, inside the model; it is not attainable (equality needs q constant in k and
both coverage integrals saturated, which conflict); and other families can go lower (the brainstorm's own
m = 4 multiplier-herd design has a model floor of 1.0604). The brainstorm says both of these things.

For SOTAv2's specific design, E q = 1.2795, so its own Jensen bound is 1.1080; the 1.2% between 1.1080 and
1.1217 is the cost of q varying with k. Worst case over k is 1.332 (secret at the low end), best 0.969
(middle): the constant is an average over secrets, not a guarantee for one secret.

### Assumptions a real walk violates

1. Points are not independent draws from the start density. A kangaroo's points are consecutive positions of
   one walk, strongly correlated, and the walk drifts forward by the mean jump, so the occupied density is the
   start density smeared by the drift, which changes over a persistent herd's life.
2. A collision is noticed only at the next distinguished point: a tail of about kang_cnt x 2^dp_bits steps
   (0.4% at 2^40) that the model does not charge.
3. After a collision the two walks merge; same-kind merges waste the rest of a walk and force a restart.
4. Fruitless cycles under the negation map, and the restarts they cause (0.4% at 2^40), each costing a start.
5. Set-up: the jump table and each walk start cost group operations (0.9% at 2^40).
6. The jump function must behave like a random function; the sparse pairwise-sum table does not (effective
   size about 25 to 50% of jmp_cnt), which raises the cycle rate (finding 1).
7. The Poisson approximation needs many pairs with small, independent collision probabilities; finite-N
   corrections are of order 1/sqrt(N).
8. The secret is assumed uniform on the interval; per-secret cost ranges from 0.97 to 1.33.

## 5. The ECDL review's crossover and the bochum-btn cost model

### Crossover (finding 11)

The review's condition (L74 to 76): the algorithm beats rho when 1/m + K c m / sqrt(log2(c m b)) < 1/2 and
3/m < 1/2 (2/m < 1/2 for sparse linear algebra). Rechecked: m >= 7 (Gaussian) or m >= 5 (sparse) is right.
Minimizing log2 b over m:

| Reading | Review | Recomputed, ignoring Lemma 11 | With Lemma 11 (m <= ceil((log b)^(1/4))), log2 / natural log |
|---|---|---|---|
| K c = 1, Gaussian | log2 b about 381 | 381.35 (m = 7) | 1296 / 1870 |
| K c = 1, sparse | 275 | 275.46 (m = 5) | 275.46 / 369.3 |
| K = 1, c = 2300, Gaussian | 2.0e9 | 2.03e9 | unchanged |
| K = 1, c = 2300, sparse | 1.5e9 | 1.47e9 | unchanged |
| Activation threshold s >= 2^131072, c = 2300 | b >= 2^131058 (m = 7), 2^131060 (m = 2) | log2 b >= 131058.03, 131059.8 | unchanged |

The review's arithmetic is right as computed. It does not apply its own item 6 (L43: Lemma 11 needs
m <= ceil((log b)^(1/4))): at log2 b = 381, ceil(381^(1/4)) = 5 < 7, so the Gaussian "absurd floor" is
really at least 2^1296 bits. The paper's log base is not stated in the review; with natural log the sparse
floor also rises, to 2^369. The direction makes the conclusion stronger. Other checks: 2^(2^17) = 2^131072;
"the headline exponent dips under b/2 only when (log2 b)^(1/4) > 2, b > 65,536" is correct; "crossover
scales like 384 (K c)^2 in log2 b" is (7 / (1/2 - 1/7))^2 = 384.16, correct for m = 7. The review writes
"beats rho only past 2^275 bits" nowhere as an unconditional claim; L86 labels it the K c = 1 reading.

### bochum-btn (finding 12)

PROJECT.md L56 to 57: "A group operation at b bits costs at most about 20 b^2 bit operations with schoolbook
arithmetic; this is used as an upper bound for rho." Counted in two-input gates: a b x b schoolbook product is
b^2 AND gates plus about b^2 full adders (about 5 gates each), about 6 b^2; reduction mod p about as much
again; an affine addition needs three modular multiplications plus an inversion, and binary extended Euclid
is about 2b iterations of a few b-bit additions, roughly 40 b^2. Total near 80 b^2. So 20 b^2 is not an
upper bound in gates; it is a reasonable order-of-magnitude figure. The conclusion survives with a factor of
4 to spare many times over: the derived ratios are 1,030x, 3,172x and at least 13,363x at b = 3, 4, 5.

The rest of the cost model is sound: predicate evaluations are a lower bound on bit operations for the
network side; rho is charged set-up plus query, and set-up dominates at these sizes (about 131 of 147 group
operations per target at b = 3), which favors the network, so the comparison is conservative.

Slope rule and the Refuted verdict: the rule (slope of log2 predicate evaluations against b below 0.5) was
pre-registered; the fit uses three points, b = 3, 4, 5, with the 5-bit point capped (a lower bound), so 2.15
is itself a lower bound; between the two uncapped points the slope is log2 5.6 = 2.5. PROJECT.md L48 to 50
says explicitly that the experiment cannot test the paper's asymptotic 2^(O(b / (log b)^(1/4))) claim and the
verdict is labelled "refuted at this implementation level". That is the correct scope: the verdict refutes
exact depth-first contraction of this network, not the paper's asymptotic theorem.

## 6. The puzzle-route documents

All in `<sibling-checkout>/puzzles/btc-02-picture/`; README = `harness/bnw-solve/README.md`, report =
`reports/bnw-acceleration-theory-2026-11-18/BNW_02BTC_Acceleration_Theory_2026.md`.

- BIP39 checksum buckets (README L15, report L58 to 68). The factors 16, 32, 256 are 2^c with c = n/3
  checksum bits (12, 15, 24 words). The call reduction is exact, not an average: for every (n-1)-word
  prefix, each entropy bucket q of the last word holds exactly one checksum-valid word (checked with hashlib
  over 40 random prefixes per length for n = 12 to 24: 128, 64, 32, 16, 8 valid words, one per bucket). So
  README's caveat "the factors assume uniform prefixes" is attached to the wrong claim; uniformity matters
  only for how many survivors a restricted pool leaves (a 2037-word pool gave 127, not 128). The table
  ratios 2037/128 = 15.91, 2034/64 = 31.78, 2025/8 = 253.1 are right. Severity: fine-but-imprecise.
- Montgomery batch inversion (report L72). 1 inversion plus 3(P - 1) multiplications is the standard count
  and the Lean let-chain has exactly 12 products for P = 5. Savings 1,068 (P = 5) and 1,869 (P = 8) follow
  from 270 multiplications per inversion: 5 x 270 - (270 + 12) = 1,068 and 8 x 270 - (270 + 21) = 1,869,
  both correct. The 270 is libsecp256k1's addition chain; naive square-and-multiply on p - 2 is about 503,
  so the savings depend on that constant. The K3 table totals (-2,597, -1,774, -3,398) reproduce from the
  helpers, but about 60% of each comes from an unstated mixed-addition cost model (12 vs 11 field operations
  per addition), not from inversions.
- Determinant 2 (report L134). det [[1,1,0],[0,1,1],[1,0,1]] = 2 (differences give 0). On the circle group
  (R/12Z)^3 the map is a surjective homomorphism with kernel {0, (6,6,6)}, so it is 2-to-1 and pushes the
  uniform measure to the uniform measure; the three sums of independent uniform angles are therefore
  independent and uniform, and P(all three within 0.03 of a whole hour) = 0.06^3 = 2.16e-4 (Monte Carlo
  2.21e-4). Correct. The reconstruction recovers 2 t_i, which on a 12-hour dial fixes each hand only up to
  a half-turn (6 hours) applied to all three at once; the report's "2-to-1" already says this. The
  conditional "probability 1.0" is finding 8.
- Weitzman identity (README L13). The swap identity is right, and with disjoint targets and known costs it
  gives the rule "search in decreasing p/t", which the puzzle agent confirmed against brute force on 300
  random 5-config instances. It does not make the overlapping-coverage greedy optimal (finding 6).
- Set algebra (report L30 to 40). Carving disjointness and union preservation are proved in Lean under
  three hypotheses; the report states the first two and not the third (a release tuple showing its anchor
  must lie in the base). The saving 6 x 28^6 = 2,891,341,824 and 86,446,602,816 - 2,891,341,824 =
  83,555,260,992 are exact. The q37 unique and raw counts and the 7,549,747,200 duplicates are exact; the
  DISTINCT count is finding 10. The "5 fixed anchors" in report L42 to 44 do not fit the listed free slots
  (four anchor slots remain, giving 4,100 FIX tokens, not 4,101); this needs the config file to settle.
- Blinded folding (report L83 to 85). The sum of all blinding offsets being the identity does not make each
  folded entry finite; that needs every partial offset sum to be non-identity, which holds for generic
  offsets but is not guaranteed. "4x fewer additions" holds for the 8-bit table only.

## What I verified as correct

- All 30 frozen statements are proved with standard axioms only; 26 say what their names say (findings 3,
  15 and 16 qualify the rest).
- Semaev S_3 identities (symmetry, diagonal = -psi_3, quadratic slice, discriminant 16 f(x1) f(x3),
  degenerate slice, twist scaling) and the Velu 2- and 3-isogeny x-maps.
- The affine triple count (n-1)(n-2) in any finite abelian group, and the union count
  p(p-1) + (p+1-n)^2 given its hypotheses.
- Signed and centered Gaudry-Schost collision recovery, as used in `gaudry_schost.py`.
- Hazard model q(k), the SOTAv2 constant 1.12168, the Jensen floor sqrt(3 pi / 8) = 1.08540, and the
  Gaudry-Schost model values 1.3607, 1.2747, 1.2791 and sqrt(pi/2).
- Kangaroo headline measurement 1.1505 [1.121, 1.1795] at 2^40 and four other cells, two paired R values,
  the bootstrap method, the textbook cycle rate 1/(2 jmp_cnt), the SOTA+ quarter probabilities and 1.3125,
  2/1.714 = 1.167, the 1.7% overhead budget at 2^40.
- ECDL crossover arithmetic (381, 275, 2.0e9, 1.5e9, 2^131058) as computed, and the m >= 7 / m >= 5
  conditions.
- bochum-btn: the comparison direction (network lower bound vs rho upper bound) and the scope of its
  Refuted verdict.
- algebraic-relations: fiber, union and overlap counts and the S_3 zero-set equality on all 328 curves over
  p = 5 to 13; the three-point Frobenius purity proof; the Riemann-Roch zero-minor equivalence; AR-001, AR-002
  and AR-003 tables.
- Puzzle route: BIP39 bucket factors (exact), Montgomery count and savings, det = 2 and the 2.16e-4 chance,
  the swap identity, carving and its counts, the K3 operation table.

## Not covered

Primary PDFs of Galbraith-Pollard-Ruprai and Fowler were not opened (1.714 and 1.661 are checked against
the eprint 2010/617 abstract only; 1.818, 1.737 and 1.7195 are not checked against primary text). Benchmark timings and GPU-hour totals in the puzzle report were not
checked. The Bochum paper itself was not re-read; section 5 checks the review's arithmetic, not its reading of
the paper.

## Do the hub's conclusions still stand?

Yes. The kangaroo work's central result, that SOTAv2 runs at about 1.15 sqrt(N) at 2^40 and that neither
cycle escapes nor a random jump table change that, reproduces exactly from the code; what needs correcting is
the explanation of why the jump table cycles (repeated distances, not 4-cycles), the units of the SOTA+
headline, and the small-size comparisons where Gaudry-Schost is charged more for its table. The idealized
1.1217 and the 1.0854 floor are right inside a model the brainstorm states clearly and PROJECT.md does not.
The Lean layer is sound but four automorphism statements are about integers and therefore say nothing, and
several puzzle-route citations treat one-line arithmetic identities as if they proved counts, optimality or
probabilities. The Bochum review's conclusion (no practical crossover) holds with an even larger margin than
it states, and the bochum-btn verdict is correctly limited to the implementation it tested. In
algebraic-relations the counting derivations and the three-point purity proof are right and check out on
every small curve, but the Refuted verdicts are measurements of specific code at small sizes: they show
those implementations lose to rho by constant factors, not that the ideas cannot scale. One verdict (four-point
purity) rests on trivial zeros, one stated growth rate (AR-004) is contradicted by its own data, and one
(zero-minor) does not follow from its own rule. The overall picture, that nothing tested here beats Pollard
rho, stands; the stronger wording, that these methods fail asymptotically, is supported by theory and not by
these experiments.
