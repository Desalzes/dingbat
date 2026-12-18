# Digest of the OpenAI math release, for our four routes (2026-11-18)

Source: `openai-math/` (clone of github.com/openai/math, 721 manuscripts in 373 result families).
Folders below are under `openai-math/preprints/`. "Number" is the result number in `openai-math/CONTENTS.md`.
Scan method: I read all 373 result titles, then searched every title, summary, manuscript title and abstract
for the themes in the brief, then read the abstract (and for result 378 the Lean scope note and the relevant
paper pages) of each hit. I did not read any paper in full.

The routes: Lean = `CalcTheory/`; interval DLP = `kangaroo-n/`; algebraic relations = `algebraic-relations/`
(summation polynomials, factor bases, Groebner, sparse linear algebra, isogenies, tensor contraction);
BTN = `bochum-btn/` (Boolean tensor networks).

## Bottom line

- Nothing in the release is about discrete logarithms, index calculus, factor bases, summation polynomials,
  Groebner bases, lattice reduction, generic-group lower bounds, sum-product over finite fields, or point
  counting. The searches for those terms returned no result. The only link to our ECDL work is one
  result, number 378, through the Boolean tensor contraction theorem inside it (the Bochum paper's input).
- Nothing in the release closes any of our routes. No result is a lower bound for any of our problems.
- The most useful finds are: 378 (BTN engine, and a model for stating algorithm costs in Lean), 138 (the first
  worst-case subset-sum algorithm below 2^(n/2), as a cousin of interval DLP) and the Lean files for the
  complexity statements (378, 130, 107).

## How the release describes its own verification

- README: results are "at different stages of verification". Not all have Lean proofs. "Some of the
  unformalized results could have issues." The manuscripts are called "raw research data". Produced by an
  unnamed internal OpenAI model, about three hours of compute per result, about 4,000 problems posed.
- `history.md`: 300 of 719 top-line manuscripts (about 42%) have Lean formalizations. In CONTENTS.md, 245 of
  the 373 families carry a "[Lean]" link to `lean/docs/NNN.md`; I mark those `Lean link` below, the rest `no Lean link`.
- `history.md` records one real failure: on 2026-10-07 three manuscripts (Weil classes on split abelian
  eightfolds, Kuga-Satake correspondences for K3 surfaces, rational Hodge conjecture for K3 products) were
  withdrawn after a sign error. Fourteen more were repaired. So unformalized claims in this release have
  already been wrong at least once.
- `lean/formalization.yaml` says `review: status: unchecked` and `automation: methods: agent`. The Lean was
  written by an agent and no human has reviewed that the Lean statement matches the paper. The release's check
  is the "Comparator" tool (statement in `lean/ComparatorChallenges/`, proof in `lean/OAI/`), which verifies the proof
  against the stated challenge but not that the challenge says what the paper says.
- A "[Lean]" link does not mean the whole headline is proved. Two checked examples:
  - 378: the paper claims time 2^(O(n log log n / sqrt(log n))). The Lean scope note proves the weaker
    2^(O(n (log log n)^2 / sqrt(log n))), for counting k-CNF solutions on a Turing machine.
  - 107: Lean proves omega <= 9/4 over the complex numbers, but over every field only omega < 2.371054886006746.
- Each Lean scope note (`lean/docs/NNN.md`) lists exactly what is formalized. Read it before relying on a Lean link.

## Theme 1: counting satisfying assignments, Boolean tensor contraction (BTN route, algebraic-relations tensor contraction)

**An algorithm that counts the solutions of any k-CNF formula in subexponential time (about 2^(n/sqrt(log n)) up to lower-order factors), which
the release says refutes the Exponential Time Hypothesis (ETH).** Number 378, folder
`The-Exponential-Time-Hypothesis-is-False-October-25-2026`. Status: Lean link (`lean/docs/378.md`), but the
Lean statement is the weaker (log log n)^2 bound on a Turing machine, polynomial space, k-CNF counting only.
The paper's engine is Appendix D, Theorem D.1 (paper pp. 53-54): contract a Boolean tensor network with s
edges and maximum degree about s^0.9 in 2^(O(s / sqrt(log s))) bit operations and polynomial space. That is
the theorem the Bochum subexponential ECDL paper uses as a black box (`subexponential-ecdl/`, its Theorem 2).
The Lean scope note and challenge statement are about SAT counting; I did not find Theorem D.1 stated as a
Lean challenge. Whether the Lean proof covers the general contraction theorem is for the review session to
settle. History says an outside group (Impagliazzo, Paturi, Williams) is examining the proof. Bears on: BTN
route directly (it is the algorithm the route would implement); algebraic-relations tensor contraction (AR-008);
the Bochum ECDL result is conditional on this claim. A separate session is reviewing it in depth; I only point at it.

**Random k-SAT has a finite satisfiability threshold, and the hitting time has variance of order n.**
Number 235, folder `A-Limiting-Satisfiability-Threshold-for-Every-Fixed-Clause-Size-September-25-2026`
(three companion folders). Status: Lean link. Priority for the threshold existence is credited to another
author (ECCC TR26-229). Bears on: BTN route only as background if we ever generate random instances; no
experiment follows.

**Randomized approximate counting of perfect matchings in any graph, and of common bases of two matroids.**
Numbers 113 and 114, folders `A-Fully-Polynomial-Randomized-Approximation-Scheme-for-Perfect-Matchings-in-General-Graphs-September-23-2026`
and `An-FPRAS-for-Common-Integer-Polymatroid-Bases-with-Binary-Capacities-October-5-2026`. Status: both Lean link.
These are approximate counts of structured special cases, not exact counting of general Boolean networks.
Bears on: BTN route only if a network we build happens to be a matching or matroid-intersection instance. Low.

**Weisfeiler-Leman graph refinement needs n^Omega(k) time.** Number 133, folder
`Unconditional-time-lower-bounds-for-Weisfeiler-Leman-equivalence-September-25-2026` (four folders). Status: Lean link.
One of its four papers states its bound "under positive-rate ETH". If 378 holds, that conditional statement
needs re-reading (the unconditional paper in the same family is unaffected). Bears on: none of our routes.

**Area laws and tensor-network approximations for two-dimensional quantum ground states.**
Number 265, folder `Polynomial-PEPS-approximation-of-gapped-square-grid-ground-states-September-24-2026`.
Status: no Lean link. This is about quantum tensor networks (PEPS), not Boolean ones. Bears on: nothing, listed
only because the word "tensor network" matches.

## Theme 2: subset sum and exponential-time algorithms (interval DLP route)

**A randomized algorithm for Subset Sum in time 2^(0.49 n), the first worst-case bound below the classical
2^(n/2) meet-in-the-middle.** Number 138, folders `Subset-Sum-in-Time-2-power-0-49n-October-4-2026` and
`A-Low-Space-Algorithm-for-Worst-Case-Subset-Sum-September-26-2026` (poly(n)*2^(n/2) time with only
O(2^(n/5)) words of space). Status: no Lean link. Bears on: interval DLP. Subset sum is the closest classical
relative of "find a short exponent from a table of points", and the 2^(n/2) barrier is the same barrier as
baby-step giant-step. A generic-group lower bound still forbids any gain for random group elements, so a
gain here would use the arithmetic of integers, as the Bochum paper uses coordinates. The low-space variant is
also a time-space point to compare with kangaroo-n's memory use. Ranked on the shortlist.

## Theme 3: matrix multiplication, fast multiplication, algebraic circuits (sparse linear algebra, Groebner costs)

**The exponent of matrix multiplication over the complex numbers is at most 9/4, and below 2.371054886006746 over
every field.** Number 107, folders `Matrix-Multiplication-Nine-Fourths-October-2-2026`,
`Complex-Matrix-Multiplication-Below-2.258-and-Rectangular-Bounds-September-24-2026`,
`Staggered-extraction-for-exact-matrix-multiplication-over-every-field-September-24-2026`. Status: Lean link;
Lean proves 9/4 over the complex numbers and 2.371054886006746 over every field, in a model counting
additions and multiplications of division-free programs (`lean/docs/107.md`). Bears on: algebraic relations
(dense linear algebra inside Groebner F4/F5 and the cost tables), and only in exponent bookkeeping. It
is an arithmetic-operation exponent, with no practical crossover, and sparse (Wiedemann-type) elimination over
F_p is not changed by it. Ranked on the shortlist as a cost-table check.

**Exact discrete Fourier transforms (and convolutions) with fewer than n log n operations.** Number 130, folders
`An-explicit-power-saving-for-the-exact-discrete-Fourier-transform-September-25-2026`,
`Finite-tensor-savings-and-exact-Fourier-circuits-September-25-2026`. Status: Lean link (circuit version and
uniform program version, saving factor (log n)^(10^-13)). Bears on: polynomial multiplication in
Groebner and resultant steps; no practical effect (the saving is astronomically slow). Low.

**Integer multiplication below n log n bit operations (saving factor (log n)^(2^-182)).** Number 109, folder
`Integer-multiplication-below-n-log-n-September-23-2026`. Status: no Lean link. Same remark as 130; asymptotic only.
Bears on: nothing practical.

**Border determinantal complexity of the permanent is at least cubic; homogeneous depth-five circuits for
iterated matrix products need n^Theta(sqrt n) gates.** Numbers 108 (folder
`A-cubic-lower-bound-for-border-determinantal-complexity-of-the-permanent-September-24-2026`) and 135 (folder
`Homogeneous-depth-five-lower-bounds-for-iterated-matrix-multiplication-September-25-2026`). Status: both Lean link.
Algebraic circuit lower bounds, over the complex numbers or characteristic zero. They do not constrain
algorithms over F_p for our curves. Bears on: none directly; context for why tensor contraction by algebraic circuits is hard.

**Identity testing for noncommutative formulas with an explicit set of test matrices, in every characteristic.**
Number 116, folder `Uniform-Matrix-Hitting-Points-in-Every-Positive-Characteristic-October-4-2026` (three folders).
Status: Lean link. Deterministic polynomial-time construction of test points over F_p. Bears on: algebraic relations
only as a way to test whether two polynomial expressions are equal without randomness; noncommutative formulas
are not what summation polynomials are. Low.

**Boolean circuit lower bound for a polynomial-time language against depth-three circuits; parity not in
constant-depth quantum circuits.** Numbers 112 (`Beyond-the-Square-Root-Exponent-for-Depth-Three-Boolean-Circuits-September-23-2026`)
and 274 (`Product-projection-localization-and-the-QAC0-parity-lower-bound-September-24-2026`). Status: both Lean link.
Circuit-model lower bounds; none concerns discrete logarithms. Bears on: none.

## Theme 4: finite fields, number theory near our objects (algebraic relations, factor bases)

**A deterministic polynomial-time algorithm that factors any polynomial over F_p completely, in time polynomial
in degree and log p, with no randomness, no factoring oracle, no GRH.** Number 142, folder
`Deterministic-Polynomial-Factorization-over-Prime-Fields-October-4-2026`. Status: no Lean link; it depends on
the Hecke zero-free theorem of the companion paper on primitive roots (number 029, below), which also has no Lean
link. Bears on: algebraic relations. Root-finding and factoring in F_p[x] is the step that turns a solved
summation-polynomial or factor-base equation into points. Randomized Cantor-Zassenhaus is already fast, so
this changes reproducibility (a deterministic run), not speed. Ranked on the shortlist, low.

**Artin's primitive root conjecture, infinitude form: for every integer that is not -1 or a square, at least
c x/(log x)^2 primes in (x, 2x) have it as a primitive root.** Number 029, folders
`Primitive-roots-for-every-admissible-integer-base-October-4-2026` and
`Simultaneous-primitive-roots-a-conditional-lower-bound-for-prime-bases-October-4-2026` (the second is conditional on
four stated inputs from the first). Status: no Lean link. Bears on: nothing directly; it is the analytic input
to 142. It is also a statement about the multiplicative group of F_p, where index calculus lives, not about
elliptic-curve groups.

**The prime factors of p-1, for a random prime p, follow the Poisson-Dirichlet law; infinitely many integers
have more than n^(1-eps) totient preimages.** Number 011, folders
`The-Poisson-Dirichlet-Law-for-Prime-Predecessors-September-24-2026`,
`Weighted-Dilation-Graphs-Smooth-Shifted-Primes-and-Totient-Fibers-September-24-2026`,
`Prime-Predecessors-with-an-Even-Number-of-Prime-Factors-September-17-2026`. Status: no Lean link. Bears on: nothing
for elliptic-curve group orders (they are p+1-t, not p-1); it predicts how smooth p-1 is, which matters for
Pohlig-Hellman instances in F_p* only. Cheap check available: compare the measured largest-prime-factor
distribution of p-1 on random 64-bit primes to PD(1).

**Elliptic curves and abelian varieties, but over the rationals or the complex numbers.** Numbers 002 (full BSD
formula from low Selmer corank, `Exact-Birch-Swinnerton-Dyer-Formula-from-Low-Selmer-Corank-October-7-2026`),
004 (Hilbert's tenth problem over Q is undecidable, `Hilberts-tenth-problem-over-the-rational-numbers-October-6-2026`),
030 (modularity of elliptic curves over imaginary quadratic fields, `Modularity-of-elliptic-curves-over-imaginary-quadratic-fields-October-4-2026`):
all no Lean link. Number 032 (rational Hodge conjecture for CM abelian varieties, which via Milne also gives the
Tate conjecture for abelian varieties over finite fields; `The-rational-Hodge-conjecture-for-CM-abelian-varieties-October-6-2026`):
Lean link, and the same family had the October withdrawals of its neighbours. Bears on: none. Point counting
and isogeny computations over F_p are unchanged by any of these.

**Planar distinct distances, unit-distance bound O(n^(4/3-delta)); cubic Gauss sums.** Numbers 167
(`The-weak-pinned-planar-distance-theorem-September-23-2026`) and 023
(`An-unconditional-first-moment-for-cubic-Gauss-sums-September-25-2026`), both Lean link. These are the nearest
things to sum-product and exponential-sum results, but 167 is Euclidean (real plane), not finite fields. Bears on: none.

## Theme 5: factoring (no route; context only)

**A quantum circuit family that factors every integer exactly (probability one) with a fixed finite gate set.**
Number 279, folder `Exact-quantum-factoring-over-a-fixed-finite-gate-set-September-25-2026`. Status: Lean link
(`lean/docs/279.md`). Quantum, so it gives no classical algorithm. Bears on: none of our routes (synthetic classical
instances). There is no classical integer factoring result in the release.

## Theme 6: random walks, mixing, expanders, derandomization (interval DLP and isogeny walks)

**The Thorp shuffle mixes in order log N shuffles for N = 2^d cards.** Number 238, folder
`Optimal-order-mixing-of-the-Thorp-shuffle-September-26-2026` (twelve folders). Status: Lean link. A card-shuffling
random walk, not an additive walk on a group, so it does not give collision constants for Pollard walks.
Bears on: interval DLP only as a mixing-proof technique; none directly.

**The edge-switch chain mixes in polynomial time (O(n^8)) for every degree sequence.** Number 131, folder
`Polynomial-Mixing-of-the-Switch-Chain-for-Every-Graphical-Degree-Sequence-September-25-2026`. Status: Lean link.
Sampling random graphs; not our walks. Bears on: none.

**L = RL = BPL: randomized logarithmic-space computation can be made deterministic.** Number 103, folder
`Exact-Derandomization-of-Logarithmic-Space-L-equals-RL-equals-BPL-September-23-2026`. Status: Lean link.
Pollard-style walks use more than logarithmic space, so it does not apply to our algorithms. Bears on: none.

**Deterministic construction of Ramanujan graphs of every fixed degree on every large even number of vertices.**
Number 178, folder `Deterministic-nonbipartite-Ramanujan-graphs-in-every-fixed-degree-September-23-2026`. Status:
no Lean link. Supersingular isogeny graphs are Ramanujan, but this builds abstract graphs, not isogeny graphs, so
nothing about isogeny walks follows. Number 177 (bounded-degree coboundary expanders in every dimension,
`Bounded-degree-coboundary-expanders-in-every-dimension-September-24-2026`, Lean link) is higher-dimensional and
irrelevant. Bears on: isogenies, as general expander background only.

**Quantum oracle results: unitary synthesis from a Boolean oracle (283) and a quartic gap between randomized and
quantum queries (284).** Folders `Polynomial-Time-Unitary-Synthesis-from-a-Boolean-Oracle-October-5-2026` and
`A-Nearly-Quartic-Separation-Between-Randomized-and-Quantum-Query-Complexity-October-5-2026`. Both no Lean link.
Query-model results for quantum algorithms; not generic-group lower bounds. Bears on: none.

## Theme 7: formal verification of algorithms (Lean route)

**The release's own Lean library as a model for stating algorithm costs.** Results 378, 130 and 107 each have a
Lean statement of a running time or operation count in an explicit machine or circuit model, with a one-page
scope note and a Comparator challenge file:
- 378 states a Turing machine with a tape and a step count (`lean/OAI/Algorithms/SubexponentialSAT/`,
  challenge `lean/ComparatorChallenges/SubexponentialSAT.lean`, theorem `exact_count_and_sat`).
- 130 states circuits with gate counts and uniform programs (`lean/docs/130.md`).
- 107 states division-free arithmetic programs (`lean/docs/107.md`).
Bears on: Lean route. Our `CalcTheory/` statements are structural facts (counts, carving, cardinalities), not
cost claims; if we ever formalize a cost claim these are the existing templates in Lean 4 + Mathlib. The
Comparator workflow (`lean/ComparatorChallenges/README.md`) is an alternative to our `#audit_project` check.
Ranked on the shortlist.

**Weak normalization implies strong normalization for every pure type system.** Number 245, folder
`Weak-and-strong-normalization-in-pure-type-systems-September-25-2026`. Status: Lean link. A result about type
theory, the logic behind proof assistants, not about verifying our code. Bears on: none directly.

## Ranked shortlist (most to least useful)

1. **Result 378, Boolean tensor contraction (Theorem D.1) and its Lean scope.** The whole Bochum ECDL result and
   the BTN route stand on it, and the Lean files cover SAT counting at a weaker bound, so the general contraction
   theorem has less formal backing than the headline suggests. Experiment: in `bochum-btn/`, run exact contraction
   against brute force on the Bochum point-addition networks for toy curves, and fit the real cost against s to see at what
   edge count the claimed 2^(O(s/sqrt(log s))) could beat 2^s. (The proof review itself is the other session's job.)
2. **Result 138, Subset Sum below 2^(n/2).** The first worst-case gain over meet-in-the-middle is the closest
   known relative of the interval-DLP barrier. Experiment: implement the low-space variant and Schroeppel-Shamir in
   Python for n up to about 44, compare time and memory, then cast an interval DLP with a digit decomposition
   as subset sum over a small group as a negative control (generic-group bounds say no gain).
3. **Results 378, 130, 107, the Lean pattern for stating costs.** Experiment: state one cost claim of ours
   (for example the 1.0 to 1.06 sqrt(N) step count of kangaroo-n) in the machine-model style of
   `lean/OAI/Algorithms/SubexponentialSAT/`, and run Comparator on one existing `CalcTheory.Statements` theorem to
   compare it with `scripts/lean-check`.
4. **Result 107, matrix multiplication exponent.** It is Lean-verified, so it can be cited safely.
   Experiment: recompute the algebraic-relations cost tables with omega at 3, 2.81 and 2.371 and see whether any
   recorded verdict changes. Expected: none does, which is worth one line in `HYPOTHESES.md`.
5. **Results 142 with 029 (deterministic factoring over F_p).** Marginal. Experiment: none beyond a note, since
   the bit-complexity constants are impractical; keep as a pointer if reproducible deterministic root-finding is
   ever needed. Neither has a Lean link.

## Count

Scanned: 373 result families (721 manuscripts): every title read, every title, summary, manuscript title and
abstract searched by keyword. Matched: 33 families, of which 23 have a full entry above (378, 235, 113, 114, 133,
265, 138, 107, 130, 109, 108, 135, 116, 142, 029, 011, 279, 238, 131, 103, 178, 032, 245) and 10 are one-line
near misses (112, 274, 167, 023, 002, 004, 030, 177, 283, 284). Of the 33, 21 have a Lean link in CONTENTS.md. No
family matched discrete logarithms, index calculus, factor bases, summation polynomials, Groebner bases, lattice
reduction, generic-group lower bounds, sum-product in finite fields, point counting, or random-walk collision (birthday) bounds.
Search limits: keyword search can miss a result whose abstract uses other words; the title read covers that
for the 373 headline titles, but I did not read all 721 abstracts line by line.
