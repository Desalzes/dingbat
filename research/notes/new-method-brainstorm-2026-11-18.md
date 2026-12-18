# New-method brainstorm for the two discrete-log problems (2026-11-18)

Plain summary first. This note looks for methods that are new, rather than replays of the literature, for
two problems: finding a secret number known to lie in a short range (the interval discrete log) and finding
an arbitrary secret on an elliptic curve (the full-group discrete log). It lists what the hub has measured,
proposes fourteen directions, argues against each one, and ranks the survivors. The honest headline: nothing
here is likely to beat the measured constants by the 10% the interval route set as its bar. One direction
already shows a small, real gain on paper. RetiredC's SOTAv2 algorithm (the hub's best interval method) starts
its walkers uniformly across the range. A short calculation in this session shows that this uniform start
leaves about 3% on the table in SOTAv2's own design family. (An earlier claim of about 5% for walkers also
started at twice the secret was wrong; see the correction under N2.) Those numbers come from an idealized collision model, which reproduces SOTAv2's idealized
constant of 1.1217 exactly (that constant is itself the value of this model with SOTAv2's design, not a
published bound); they have not yet been checked on a real walk. On the full-group side, every method the
algebraic-relations route tested lost to Pollard rho on prime-order curves. Nothing proposed here changes
that, and the useful work left there is a calibration check, not a new method.

Sources read: `docs/roadmap.md`, `kangaroo-n/PROJECT.md`, `algebraic-relations/{HYPOTHESES,TASKS,DECISIONS}.md`,
`algebraic-relations/docs/experiments/SYNTHESIS.md` and the AR-0xx docs it cites, `bochum-btn/PROJECT.md`,
`research_notes/subexponential-ecdl-review-2026-11-18.md`, `research_notes/openai-math-digest-2026-11-18.md`,
`reports/Math_Skill_ECDLP_Avenues_2026.md`, the abstract and overview of openai/math result 138
(`openai-math/preprints/Subset-Sum-in-Time-2-power-0-49n-October-4-2026/`), and the sibling hand-over notes.
Calculations done for this note (about 20 CPU-minutes) are reproducible from the scripts in the shared notes
folder, `<home-config>/Claude/side-session-notes/local_744398c9-3086-4507-bacf-d22ae3726286/new-method-brainstorm-scripts/`
(`cal.py`, `opt2.py`, `mc.py`, `ceil.py`, `best_A0.25.npy`).

Notation used throughout: N is the interval length and n the group order; "c" is mean group operations divided
by sqrt(N) (interval) and "R" is a paired ratio baseline ops / variant ops, as in `kangaroo-n`.

---

## 1. What we know

### 1.1 Measured constants

Interval discrete log (`kangaroo-n`, generic group of order 2^61 - 1 unless noted, every key verified):

| Method | c (mean ops / sqrt(N)) | Size, trials | Reference value |
|---|---|---|---|
| Two kangaroos, distinguished points | 2.08 | 2^40, 1000 | 2 (van Oorschot-Wiener) |
| Four kangaroos | 1.91 | 2^32, 120 | 1.714 (Galbraith-Pollard-Ruprai) |
| Gaudry-Schost with negation, half wild set | 1.51 | 2^32, 120 | 1.36 (Galbraith-Ruprai) |
| Gaudry-Schost with negation, centered tame set | 1.309 [1.269, 1.354] | 2^40, 1000 | about 1.275 for tame width 0.1 |
| Same, on real secp256k1 | 1.663 [1.564, 1.762] | 2^24, 200 | small-N overheads dominate |
| SOTAv2 (RetiredC Kang-1) | 1.151 [1.121, 1.180] | 2^40, 2000 | 1.1217 (idealized) |
| SOTA+ (RetiredC Kang-1) | 0.984 to 1.039 inversion steps, about 2.0 raw additions | 2^32 to 2^40 | about 1.0 |

- Deterministic and non-backtracking cycle escapes in SOTAv2: R 0.98 to 1.01, every interval covering 1. At
  2^40 restarts (0.4%), the distinguished-point tail (0.4%) and set-up (0.9%) add 1.7%, taking 1.1217 to
  about 1.141; the measured gap to 1.151 is 2.6%, and the remaining 0.9% lies inside the confidence interval
  [1.121, 1.180], whose lower end also covers 1.1217 itself.
- Most fruitless cycles come from the sparse pairwise-sum jump table (45 to 50% distinct jump distances, 1 to 3%
  of index triples close a 4-cycle). A random-table rerun is in progress in another session.
- The tuned SOTAv2 cells use 1 to 3 distinguished-point bits, which the cost model treats as free memory; the
  constant at a realistic memory budget has not been measured.

Full-group elliptic-curve discrete log (`algebraic-relations`, prime-order curves, n = 103 to 99,707):

- Pollard rho baseline: about 8,265 field operations at n = 7,901 (AR-008).
- Order-6 automorphisms on j = 0 curves: walk steps fall by 1.81x to 2.42x for n >= 1,951 (theory sqrt(6) = 2.45);
  order-4 on j = 1728: 1.88x to 2.47x (theory 2). Constant factors only (AR-006, AR-010b).
- Multi-target: Kuhn-Struik shared distinguished points reach about 737 field ops per target at K = 32,
  n = 7,901 (AR-011).

### 1.2 Refuted hypotheses, one line each

| Claim | Task | Why it failed |
|---|---|---|
| Two-point summation-polynomial index calculus beats rho on one target | AR-004 | O(n^(2/3)) query work; 17.9x rho at n = 7,901; the table variant needs O(n^(2/3)) precomputation and 307 KB. |
| Row count or target coverage predicts modular rank | AR-002, AR-005, AR-005b | Equal row counts gave rank 0 to 2; full coverage leaves a rank gap of 1. |
| j = 0 automorphism classes change the scaling | AR-006 | Constant sqrt(6) only; the automorphism pair table still needs O(n^(2/3)) memory. |
| Rational target forces rational lifts of S_4 zeros | AR-007 | 90 of 786 zeros are twist-mixed lifts. |
| Buchberger Groebner bases beat direct relation search | AR-007, AR-012 | Solving degree grows with factor-base size; 14,957x slower than meet-in-the-middle at m = 10. |
| Boolean tensor contraction of S_3 helps | AR-008, AR-017 | Full F_2 rank, saturated algebraic degree, bit-level treewidth linear in bit width; 2.03x rho. |
| Lower-bound models are violated anywhere | AR-009 | Apparent small-n wins are fixed set-up cost; walk-unit slopes converge to 0.50. |
| Isogeny transfer helps | AR-010 | Transfers preserve everything; only a sqrt(6) constant when the target curve is j = 0. |
| Index calculus amortizes over many targets | AR-011 | Multi-target generic solvers (tuned baby-step giant-step, shared-DP rho) beat it at every (n, K). |
| Xedni-style LLL lifts produce dependences | AR-013 | 0 dependent lifts in 600 unplanted probes for n >= 103; heights blow up with log p. |
| Sparse linear algebra rescues index calculus | AR-014 | Linear algebra drops 22.8x, but the pair table keeps the method 4.60x rho. |
| Sidon factor bases improve rank per cost | AR-015 | Selection costs 4x to 7.7x a full rho solve. |
| Riemann-Roch zero-minor searches beat rho | AR-016 | Equivalence exact (0 of 207,929 mismatches); best search is baby-step giant-step plus overhead, 1.18x to 2.02x rho. |
| Coordinate changes or automorphism-closed bases lower F_2 rank or degree | AR-019 | Rank stays full, degree b - 1 or b; 2.07x steeper slope than the automorphism rho. |
| The Bochum Boolean tensor network contracts below rho | bochum-btn | Cost slope 2.15 bits per bit against a 0.5 threshold; 1,030x to 13,363x rho. |
| The Bochum subexponential claim matters at real sizes | review note | Rests on an unverified theorem; beats rho only past 2^275-bit curves under the most generous reading. |

AR-020 (Macaulay and F4-style linear algebra on the symmetrized system) is in progress.

### 1.3 Hard limits

- Generic-group lower bound (Shoup 1997): any algorithm that only uses group operations needs on the order of
  sqrt(n) operations for the full group and sqrt(N) for an interval. Only the constant is open for generic methods.
- Multi-instance: K targets need on the order of sqrt(K n) operations in total (Yun, Eurocrypt 2015); with a
  precomputed table of S points the per-instance time T satisfies S T^2 >= about n (Corrigan-Gibbs and Kogan,
  Eurocrypt 2018; Bernstein and Lange, Indocrypt 2012 give the matching algorithm).
- Galbraith-Ruprai open question: beat 1.36 sqrt(N) for the interval with negation, or find a simpler algorithm.
  SOTAv2 at 1.12 already beats that number, so the bar now is SOTAv2 itself.
- The 1.2533 sqrt(N) bound quoted in the avenues report holds only for two-set tame/wild walks on negation
  classes. SOTAv2 escapes it by letting one wild herd collide with its own mirror image. Every "lower bound"
  below 1.2533 is a bound on a family of designs, not on all algorithms; this note derives two such family
  bounds (Section 2, N1 and N2).
- Nongeneric full-group attacks are known only for special curves: anomalous curves (Smart, linear time),
  small embedding degree (transfer to a finite field: Menezes-Okamoto-Vanstone, Frey-Rueck), and curves over
  extension fields F_(q^k) (summation polynomials and Weil descent: Gaudry 2009, Diem 2011). The hub has run none
  of them; every AR fixture is a prime-order curve over a prime field.

---

## 2. Candidate directions

Fourteen directions: eight for the interval problem (N1 to N8), two borrowed across routes (N9 from the
subset-sum result, N10 interval walks inside index calculus), four for the full group (N11 to N14). Each gives the idea in plain words, the quantity it would change, why existing results
do not already rule it out, and the smallest falsifying experiment with a numeric criterion and a CPU-hour
estimate.

### N1. Shape the wild starting points instead of spreading them evenly

Idea. SOTAv2 releases two thirds of its walkers ("wild", started at the secret minus a random offset) with
offsets spread evenly across the range, and one third ("tame", known positions) in a small block. A wild walker
meeting the mirror image of another wild walker reveals the secret. How often that happens, for a given secret,
depends on how much the offset spread overlaps its own reflection about the secret. For secrets near the ends
of the range that overlap is thin, so those secrets cost more. Placing more wild starts near the ends and fewer
in the middle evens this out.

Quantity. The idealized constant (1.1217 for SOTAv2) and the walk-level c (1.151 at 2^40).

Why not already ruled out. The hub reproduced SOTAv2 with its own start distribution and never varied
the distribution's shape. The escape experiment changed cycle handling only.

What this session already found. In an idealized model where each step drops a point at a random position from
its herd's distribution, the expected cost for secret position k (as a fraction of N) is
sqrt(pi / (2 q(k))), with
q(k) = 2 w_W^2 (f*f)(2k) + 2 w_T w_W integral over t of g(t) [f(k+t) + f(k-t)] dt,
where f is the wild offset density, g the tame density, w_W and w_T the herd fractions, and f*f the
self-convolution (the factor 2 in the first term is the parity trick). With SOTAv2's choices this model
gives 1.12169, matching the 1.1217 quoted in `kangaroo-n/PROJECT.md`. That figure has no stated model there;
it is the value of this same hazard model with SOTAv2's design, not a published result or a bound. Two results follow:

- Floor of the family. By Jensen's inequality the constant is at least sqrt(pi / (2 E q)), and E q is at most
  w_W^2 + 4 w_T w_W, maximized at w_W = 2/3 (SOTAv2's own choice). So no start distribution in this family can
  go below sqrt(3 pi / 8) = 1.0854. SOTAv2 sits 3.3% above that floor.
- A crude optimizer (40-bin wild density on [-0.25, 1.25], 8-bin tame density, hill climbing, 4 restarts)
  reached 1.093 in the model. The best wild density is roughly flat with spikes at both ends of the range and a
  shallow dip in the middle; best tame fraction 0.33. A direct point-collision simulation at N = 2^26 (2,400
  trials per arm, separate seeds, not paired) gave 1.093 +- 0.012 for this design against 1.126 +- 0.012 for
  SOTAv2's: a difference of about two standard errors, consistent with the model.

Falsifier. Confirm the 1.093 design with paired idealized simulation (20,000 trials at N = 2^32), then carry it
into the SOTAv2 C walk at 2^36 and 2^40 (4,000 and 2,000 paired trials). Pass: walk-level R >= 1.02 with the
lower 95% bound above 1.00 at both sizes. Fail: R interval covers 1 at either size. Cost: about 3 CPU-hours.

### N2. Add walkers started at twice (or three times) the secret

Idea. The secret point h = kG gives 2h = 2kG for one doubling. A herd started at 2k minus offsets collides
with the k-herd in two new ways (positions d1 - k = d2 - 2k gives k = d2 - d1; d1 - k = -(d2 - 2k) gives
3k = d1 + d2), and with itself (4k = d1 + d2). If all jumps are multiples of m and each herd's offsets sit
on a chosen residue mod m, some of these collisions are forced onto a single residue class, which multiplies
their rate by m. SOTAv2's parity trick is the case m = 2 with one wild herd.

Quantity. The idealized constant floor and the walk constant.

Why not already ruled out. The published kangaroo variants use herds at k, -k and tame positions only (three
and four kangaroos, Gaudry-Schost, SOTAv2). No hub result touches multiplier herds. The generic lower bound
fixes only the order sqrt(N).

What this session already found. Counting collision rates per residue class of k mod m and applying Jensen
inside each class gives a floor for each design (`ceil.py`; herds with multipliers 0 to 4, m in {1, 2, 3, 4, 6},
up to three herds, weights on a 0.05 grid):

| m | best design (multiplier, residue mod m), weights | floor |
|---|---|---|
| 1 | (0), (1), (2) at 0.40, 0.55, 0.05 | 1.171 |
| 2 | tame (0, spread), wild (1, 0) at 0.35, 0.65 (SOTAv2's family) | 1.0857 |
| 3 | (0,1), (1,0), (2,0) | 1.117 |
| 4 | tame (0,0), wild (1,0), wild (2,2) at 0.30, 0.25, 0.45 | **1.0604** |
| 6 | (0,0), (0,3), (3,0) | 1.087 |

So one three-herd design (jumps multiples of 4; herds at k and at 2k) has a floor 2.3% below SOTAv2's family
floor and 5.5% below SOTAv2's idealized 1.1217. Floors are not attainable values; how much of the gap a real
design closes is the open question. Four-herd designs were not searched.

Correction (added after the herd-design route ran, `herd-design/PROJECT.md`): this floor table is wrong. Its
same-sign cross term between herds with different multipliers uses the bound 1/|a_i - a_j|, but the offset
densities must span widths a_i and a_j for the self terms, so the difference of two offsets spreads over
width a_i + a_j and the usable term is about 1/max(a_i, a_j). With that correction the m = 4 design's floor
is 1.1087, not 1.0604; every multiplier family sits at or above the SOTAv2 family's 1.0854, and the best
optimized design reached 1.1018, worse than N1. The 5.5% ceiling claimed for N2 does not hold; N2 is failed.

Falsifier. Optimize the herd densities of the m = 4 design in the idealized model. Pass to walk stage if the
attained idealized constant is <= 1.075 (4% below SOTAv2). Kill if it is above 1.093 (no better than N1).
Then the same walk test as N1. Cost: 2 CPU-hours for the model and simulation, 3 for the walk.

### N3. A precomputed table shared by many intervals on one curve

Idea. When many secrets lie in intervals of the same length on the same curve, a one-off table of
distinguished points from walks over a centered range can be reused. Every new secret is then found by a short
walk that hits the table. The new part is building that table with the hub's negation, parity and
mirror-collision tricks.

Quantity. Per-instance constant kappa in ops = kappa sqrt(N / T) for a table of T points, at fixed
precomputation.

Why not already ruled out. AR-011 measured shared tables only for the full group with K <= 32 and without
negation. `kangaroo-n` has no precomputation mode. The space-time bound S T^2 >= N fixes the exponent, not
kappa.

Falsifier. N = 2^32 and 2^36, tables T in {2^8, 2^10, 2^12}, 1,000 instances each, precomputation reported
separately. Compare a plain Bernstein-Lange table against a centered negation-class table with parity. Pass:
kappa ratio <= 0.80 (ideal 0.71) with the upper 95% bound below 0.90. Fail: ratio >= 0.90. Cost: about 4
CPU-hours.

### N4. Many secrets at once, using sums as well as differences

Idea. With K secrets in the same interval, a collision between walkers of two different secrets gives either
k_i - k_j or k_i + k_j. Keep every such relation in a graph and solve whole connected components at once, as
soon as a component contains a known tame point or an odd cycle of sum relations.

Quantity. Total ops / sqrt(K N) at K in {4, 16, 64}.

Why not already ruled out. AR-011 used difference relations only, and in the full group. Interval
multi-target with negation is not in the hub.

Falsifier. N = 2^32, 200 batches per K. Baseline: Kuhn-Struik style (a solved secret becomes tame), negation
classes, difference relations only. Pass: variant <= 0.85x baseline total ops at K = 16 with the interval
excluding 0.95. Fail: >= 0.95. Cost: about 2 CPU-hours.

### N5. Choosing among several candidate steps, counted in field multiplications

Idea. SOTA+ computes both P + J and P - J for one inversion and keeps the one with the smaller hash bin, which
concentrates the walk on part of the state space and raises the collision rate by 84/64. Taking the minimum
hash over c candidates raises it by c^2 / (2c - 1) (4/3 for c = 2, 16/7 for c = 4). The question is whether
any c wins once every field multiplication is counted.

Quantity. Field multiplications per solved instance (and later GPU wall-clock).

Why not already ruled out. The hub counts SOTA+ in inversion steps (1.0) and raw additions (2.0), never in
field multiplications. A rough count in this session (batched inversion about 3M, square about 0.8M) puts
SOTAv2 at about 5.8M per step and SOTA+ at about 7.6M per inversion step, so SOTA+ would be about 14% more
expensive than SOTAv2 per solved instance (1.0 x 7.6 against 1.15 x 5.8). That count is unverified and assumes
compute-bound arithmetic.

Falsifier. Count multiplications in the C engine for c = 1 (SOTAv2), 2 (SOTA+) and 4, at 2^36 with 2,000
trials. Pass: some c >= 2 uses >= 5% fewer multiplications than SOTAv2. Fail otherwise. Cost: 1 CPU-hour. A
GPU throughput test would follow only on a pass, through `[private GPU scheduler]`.

### N6. Design the jump table from the measured cycle structure

Idea. Build a cheap jump table with no short additive relations (no d_a - d_b + d_c in the table), so 4-cycles
vanish without paying for a random table.

Quantity. Restarts per trial, and c.

Why not already ruled out. The random-table run now in progress tests the other side of the same question.

Falsifier. At 2^40, 2,000 paired trials. Pass: c falls by >= 1% with the interval excluding 0. Fail
otherwise. Cost: 1 CPU-hour.

### N7. The constant at a fixed memory budget

Idea. Fix the distinguished-point table size (2^10, 2^14, 2^18 entries) and retune SOTAv2 and the N1 or N2
designs under that budget, giving a memory-time frontier rather than one free-memory constant.

Quantity. c as a function of memory.

Why not already ruled out. It is open item 4 in `kangaroo-n/PROJECT.md`.

Falsifier. Not a method test; it decides whether the N1/N2 gains survive realistic memory. Pass (gain
survives): R >= 1.02 at 2^16-entry memory. Cost: 2 CPU-hours.

### N8. Automorphism classes for the interval problem, and for two-dimensional secrets

Idea. On j = 0 curves the map psi multiplies points by lambda, which gave the full-group route a sqrt(6)
saving. For an interval, lambda k mod n leaves the range. If the secret is two-dimensional, k = k1 + lambda k2
with both parts small (as in GLV-style key generation), psi maps the region to a rotated copy, and classes of
size 6 are meaningful.

Quantity. c for one-dimensional intervals; area-normalized constant for two-dimensional secrets.

Why not already ruled out. AR-006 and AR-010 tested the full group only.

Falsifier. One-dimensional: count, over 10^6 random collisions on a j = 0 curve with N = 2^20, the fraction of
psi-class collisions that are useful; kill if it is <= 2 N / n (pure chance). Two-dimensional: Gaudry-Schost 2D
with negation against the same with order-6 classes, area 2^32, 500 trials; pass if R >= 1.5 (ideal sqrt(3)).
Cost: 1 CPU-hour for both.

### N9. Borrow the subset-sum algorithm of openai/math result 138

Idea. Write the secret's bits as a subset sum and apply the new O(2^(0.49 n)) worst-case algorithm.

Quantity. Exponent of the interval search.

Why not already ruled out. Result 138 is new (October 2026), so no paper has tried it on this problem.

Falsifier. Cast an interval of 2^24 as subset sum over 24 points, implement the 138 pipeline in generic-group
form, count operations. Kill if ops >= 2 sqrt(N). Cost: 2 CPU-hours.

### N10. Interval-style walks inside the index-calculus relation search

Idea. Replace the table lookup of AR-004's relation collection with a kangaroo-style walk that collides
T + aG with sums of two factor-base points.

Quantity. Field ops per relation and per solved target.

Why not already ruled out. AR-004 and AR-016 used tables and baby-step giant-step, not walks.

Falsifier. n = 2,083 to 24,979, 10 targets per curve. Kill if total ops exceed rho at n >= 7,901. Cost: 2
CPU-hours.

### N11. Positive controls: curves where nongeneric methods are known to win

Idea. Run Smart's attack on anomalous curves (#E = p), and pairing transfer on an embedding-degree-2
subgroup, through the same paired harness, accounting and verdict rules that refuted AR-004 to AR-019.

Quantity. Whether the harness flags a known win: search-op slope and total ops against rho.

Why not already ruled out. The fixtures deliberately exclude both families (sibling hand-over note), so the
harness has never been shown able to report a win. Every "Refuted" verdict rests on a method that has never
said "Supported".

Falsifier (of the harness, not the attack). Anomalous j = 0 curves from primes with 4p = 1 + 3v^2 at n from
about 10^3 to 2^40, 10 targets each. Pass: Smart's attack shows search-op slope < 0.1 and fewer total ops than
rho for n >= 7,901 under the AR accounting. Fail (harness defect): anything else. Cost: about 1 CPU-hour.

### N12. Curves over extension fields, where summation polynomials do work

Idea. Run the route's symmetrized summation-polynomial machinery (AR-012) and its F4-style solver (AR-020) on
prime-order curves over F_(p^3), where decomposition attacks are known to beat rho asymptotically
(Gaudry: about q^(4/3) against q^(3/2) for k = 3).

Quantity. Crossover size against rho on the same curves.

Why not already ruled out. Every AR fixture is over a prime field.

Falsifier. p from 11 to about 2^8, curves over F_(p^3) of prime order, 10 targets. Pass: decomposition total
ops fall below rho at some feasible size, or the fitted slope is below rho's by >= 0.05. Fail: slope at or
above rho's through the largest feasible size. Cost: 10 to 40 CPU-hours (Groebner in pure Python).

### N13. A bit-level tensor network for the interval secret

Idea. Make the secret's bits the free variables of a Boolean network and contract it.

Quantity. Contraction cost slope in bits per bit.

Why not already ruled out. bochum-btn tested full-range secrets, not short intervals.

Falsifier. Reuse `bochum-btn` with the top bits fixed to zero, b = 3 to 6. Kill if slope >= 0.5 bits per bit.
Cost: 1 CPU-hour.

### N14. Full-group rho on j = 0 curves with SOTA-style engineering

Idea. Bring the persistent herd, batched inversion and candidate selection of SOTA+ to automorphism-class rho
and measure in field multiplications.

Quantity. Field ops per solve against the AR-006 automorphism rho.

Why not already ruled out. AR-006 used a plain 16-branch walk.

Falsifier. n = 8,191 to 24,979 plus a 2^40 generic simulation, 200 trials. Pass: >= 10% fewer field ops than
`dp_aut6`. Cost: 2 CPU-hours.

---

## 3. Referee objections

Each objection names the result or theorem that threatens the idea; the verdict says whether it stays.

- **N1 (shaped wild starts).** Objection: the gain is at most 3.3% by this note's own Jensen bound, below the
  route's 10% bar, and the idealized model ignores walk mechanics. Persistent walkers drift, so a start
  distribution is only the initial position distribution, and the model may not survive the walk (SOTAv2
  itself loses 2.6% between 1.1217 and 1.151). A 2.5% effect also needs about 4,000 paired trials per size to
  resolve. Verdict: **keep**, as the cheap first half of a combined brief. It is the only item with a measured
  non-null signal, but the ceiling is small and known in advance.
- **N2 (multiplier herds).** (Superseded: the herd-design route found the 1.060 floor rested on an
  unattainable cross term; corrected floors are all at or above 1.0854, so N2 failed. The original
  objection follows.) Objection: herds at 2k spread their positions over twice the range, and Jensen
  floors are optimistic. The 1.060 floor assumes perfect overlap. Walks with jumps restricted to multiples of 4
  may also mix worse and cycle more, and the measured cycle overhead already costs about 1.7%.
  Galbraith-Pollard-Ruprai and Fowler explored multi-herd kangaroo layouts (without negation classes), which
  suggests the easy gains are gone. Verdict: **keep**, merged with N1. It is the only direction whose ceiling
  (about 5% under SOTAv2) is not already small enough to dismiss, and the first stage costs two CPU-hours.
- **N3 (precomputed table).** Objection: Bernstein and Lange (2012) already treat interval precomputation and
  may already use negation. If so, this is a replication, and the regime (many secrets of the same length on
  one curve) is narrow. Verdict: **keep, after a literature check**. If the 2012 paper already reports a
  negation constant, demote to replication.
- **N4 (sum relations).** Objection: Yun's sqrt(K n) bound fixes the scaling. A careful Kuhn-Struik
  implementation on negation classes already records opposite-sign collisions, which are the sum relations.
  The graph adds bookkeeping, not collisions. Verdict: **demote**. Expected gain is a few percent from solving
  components early.
- **N5 (candidate selection).** Objection: the c^2 / (2c - 1) boost grows like c/2 while cost grows like c,
  so for c >= 3 the extra candidates cost more than they save. My count says SOTA+ already loses in
  multiplications. GPU kernels are often memory-bound, where multiplication counts mislead, so the decisive test
  needs the GPU queue. Verdict: **demote** as a method. The one-hour multiplication count is still worth
  running before anyone carries SOTA+ rather than SOTAv2 to the GPU.
- **N6 (relation-free table).** Objection: the escape experiment's gap accounting caps all cycle effects at
  about 0.4% in this cost model, and the random-table session is answering the same question. Verdict:
  **drop for now**. Revisit only for GPU, where a restart costs a scalar multiplication.
- **N7 (memory frontier).** Objection: this is accounting, not a method, and it belongs to the `kangaroo-n`
  route. Verdict: **demote**, but run it as the last stage of the top brief if N1/N2 pass. A gain that exists
  only with free memory is not a gain.
- **N8 (automorphisms).** Objection, one-dimensional case: lambda k mod n is spread over the whole group, so a
  psi-class collision with the interval happens with probability about N/n. Galbraith and Ruprai say only
  negation helps intervals. Embedding the interval in two dimensions to make the classes meaningful costs area
  N^2, so the walk costs about N/sqrt(6), far worse than sqrt(N). Two-dimensional case: a niche problem, and
  Galbraith-Ruprai's multidimensional Gaudry-Schost work may already include it. Verdict: **drop**
  (one-dimensional), **demote** (two-dimensional).
- **N9 (result 138).** Objection: the algorithm needs integer arithmetic. It assigns each subset a phase
  e_P(phi . I) mod a prime P and uses an isolation lemma. In a prime-order group, evaluating such a phase on a
  point is the discrete log itself. Shoup's generic bound forbids any gain for an algorithm that only adds
  points. The only linear filters a curve group has are subgroup characters, which exist only for composite
  order, and that case is plain Pohlig-Hellman combined with the interval. Verdict: **drop**. Keep it as a
  one-paragraph negative control at most, as the openai-math digest already proposed.
- **N10 (walks in relation search).** Objection: AR-004's counting (n / m^2 tries per relation, m relations,
  m^2 precomputation, optimum m = n^(1/3), total n^(2/3)) does not depend on how the collisions are found.
  The isogeny-labs hashed-base runs cited in SYNTHESIS.md show yield conservation. AR-016's best search
  (zm_ratio) was already a collision search and cost 1.18x to 2.02x rho. Verdict: **drop**, refuted in
  principle by AR-004, AR-011 and AR-016.
- **N11 (positive controls).** Objection: it is not a new method, and the outcome is known (Smart's attack is
  linear time). Verdict: **keep** as calibration. A harness that cannot say "Supported" on a known win makes
  every "Refuted" verdict weaker than they look, and this is the cheapest way to close that gap.
- **N12 (extension fields).** Objection: the asymptotic win needs Groebner computations whose hidden constants
  are large. AR-007 and AR-012 show pure-Python Groebner timing out at factor-base size 7 to 11, so the
  crossover is likely beyond what the hub can reach. The result is known in the literature (Gaudry, Diem,
  Joux-Vitse). Verdict: **demote**. Worth doing only if AR-020's F4 solver reaches m >= 13 comfortably.
- **N13 (bit-level network for intervals).** Objection: bochum-btn measured 2.15 bits per bit. Fixing the top
  bits shrinks the network but not the per-bit slope, which is set by the point-addition gadgets. Verdict:
  **drop**, refuted by the bochum-btn result.
- **N14 (SOTA engineering on automorphism rho).** Objection: AR-006 already reaches 1.81x to 2.42x of the
  sqrt(6) = 2.45 ideal, so the room is under 10% at large n. The same multiplication-count doubt as N5
  applies. Verdict: **demote**.

---

## 4. Ranking and top three

Score = probability of a non-null result times value of that result. Value scale: 5 = a new interval constant
at least 5% below SOTAv2 (a real answer to the Galbraith-Ruprai question); 2 = a constant gain in a known regime
or a practical cost-model correction; 1 = calibration that changes how much existing verdicts can be trusted;
0 = dropped.

| Rank | Direction | P(non-null) | Value | Score | Verdict |
|---|---|---|---|---|---|
| 1 | N1 + N2 herd design (shaped starts, multiplier herds) | 0.6 (2 to 3% gain survives the walk); 0.15 (>= 4%) | 1.5 / 5 | 0.9 + 0.75 = 1.65 | keep |
| 2 | N3 precomputed negation table | 0.5 (and maybe already published) | 2 | 1.0 | keep after literature check |
| 3 | N11 positive controls | 0.95 | 1 | 0.95 | keep (calibration) |
| 4 | N5 candidate selection, multiplication count | 0.25 | 2 | 0.5 | demote |
| 5 | N4 sum relations, many secrets | 0.3 | 1.5 | 0.45 | demote |
| 6 | N12 extension-field summation polynomials | 0.15 | 2.5 | 0.38 | demote |
| 7 | N7 memory frontier | 0.9 | 0.3 | 0.27 | demote (fold into brief 1) |
| 8 | N8 two-dimensional automorphism classes | 0.4 | 0.5 | 0.2 | demote |
| 9 | N14 SOTA engineering on automorphism rho | 0.3 | 0.5 | 0.15 | demote |
| 10 | N6 relation-free jump table | 0.1 | 1 | 0.1 | drop for now |
| - | N9, N10, N13 | 0 | 0 | 0 | dropped (generic bound; AR-004/011/016; bochum-btn) |

### Brief 1: herd design (N1 then N2)

- Directory: `<engine-checkout>/herd-design/` (new; do not edit `kangaroo-n/`, which another session is
  using; reading and copying its C walk is fine). Add a `PROJECT.md` with the hypothesis and criteria below,
  written before any code.
- Files: `model.py` (the hazard model q(k) of N1 generalized to herds with multipliers a_i, residues r_i mod m
  and piecewise-constant densities; Jensen floors), `optimize.py` (numpy only, since scipy is not installed:
  multi-restart hill climbing or CMA-style search over densities, weights and the discrete design list from
  `ceil.py`, now including four-herd designs), `simulate.c` (idealized point-collision simulation with paired
  seeds: same secret and same random stream per design), `walk/` (a copy of `solve_sota_c` from
  `kangaroo-n/src/kangaroo_n/_fast_gs.c` with a pluggable start distribution and multiplier herds),
  `tests/` (model reproduces 1.1217 for SOTAv2's design; tiny-interval exhaustive key recovery for every new
  herd type; every recovered key verified by multiplication), `results/`.
- Baselines: SOTAv2's design in the same model (1.12169, must reproduce to +-0.001) and the Gaudry-Schost
  centered design (about 1.275 for tame width 0.1, +-0.005). In the walk: SOTAv2 at its tuned held-out cells,
  1.151 [1.121, 1.180] at 2^40, with whatever jump table the random-table session settles on.
- Stage A (model, 2 CPU-hours): optimize N1 (one wild herd) and N2 (up to four herds, m up to 8).
  Continue if the best attained idealized constant is <= 1.094 (N1) or <= 1.075 (N2).
- Stage B (idealized simulation, 1 CPU-hour): 20,000 paired trials at N = 2^32 per design. Continue if R
  against SOTAv2's design is >= 1.02 with the lower bound above 1.
- Stage C (walk, 3 CPU-hours): held-out paired evaluation at 2^36 (4,000 trials) and 2^40 (2,000), parameters
  tuned on seeds >= 10000. Supported: R >= 1.02 with lower bound > 1 at both sizes. Worth chasing on the
  route's own bar: R >= 1.10, which needs an N2 design near its floor.
- Stage D (memory, 2 CPU-hours, only on a Stage C pass): repeat Stage C with the distinguished-point table capped
  at 2^16 entries (N7).
- Total: about 8 CPU-hours, CPU only, no GPU.

### Brief 2: precomputed negation table for many intervals (N3)

- Step 0 (one hour, no compute): read Bernstein and Lange, "Computing small discrete logarithms faster"
  (Indocrypt 2012), for whether and how they use negation in the interval case. If they report a negation
  constant, the brief becomes a replication and drops below N5.
- Directory: `<engine-checkout>/interval-precomp/`. Files: `PROJECT.md`, `precomp.c` (table builder: T
  distinguished points from tame walks over a centered range, class representatives under negation, parity
  restricted), `solve.c` (per-instance wild walks until a table hit), `bench.py` (paired instances, bootstrap
  intervals), `tests/`, `results/`.
- Baseline: the same builder and solver without negation (plain Bernstein-Lange), and SOTAv2 with no table.
- Trials: N = 2^32 and 2^36, T in {2^8, 2^10, 2^12}, 1,000 instances per cell, precomputation ops reported
  separately, S T^2 / N reported for every cell.
- Criterion: Supported if the per-instance constant ratio (negation table over plain table) is <= 0.80 with the
  upper bound below 0.90. Refuted if the ratio is >= 0.90.
- Cost: about 4 CPU-hours.

### Brief 3: positive controls for the algebraic-relations harness (N11)

- Directory: `algebraic-relations/` (its own git repo, under its `AGENTS.md`): register the task as AR-021 in
  `TASKS.md` with hypothesis and criteria before any code, on a research branch.
- Files: `src/curves/cm_anomalous.py` (primes with 4p = 1 + 3v^2, choose the twist of y^2 = x^3 + b with
  #E = p, verify the order), `src/solvers/smart_anomalous.py` (p-adic lift to Z/p^2, formal-group logarithm, with
  mod-p^2 operations charged as field ops at a stated weight), `benchmarks/positive_control.py`,
  `configs/positive-control.json`, `results/positive-control-*.jsonl`, `tests/test_smart_anomalous.py`,
  `docs/experiments/AR-021.md`, plus a `HYPOTHESES.md` row.
- Baseline: the route's `pollard_rho` on the same anomalous curves (they have prime order, so rho runs
  unchanged), under `InstrumentedCurve` accounting.
- Trials: n from about 10^3 to 2^40 (rho only up to about 2^30), 10 targets per curve, seed 20261117, every log
  verified by `scalar_mul`.
- Criterion: the harness passes if, under the same slope rule used for AR-016 and AR-019, Smart's attack
  shows search-op slope < 0.1 and total ops below rho for n >= 7,901. If the harness cannot show this, re-audit
  the accounting behind the AR "Refuted" verdicts before trusting them. Optional second control: pairing
  transfer on a supersingular embedding-degree-2 subgroup, only if index calculus in F_(p^2) is already
  available.
- Cost: about 1 CPU-hour plus one session of implementation.

---

## 5. Verdict for the operator

Nothing here is likely to beat the measured constants by a margin that matters for real use. The best
candidate, reshaping where SOTAv2 starts its walkers and adding walkers at twice the secret, has a proven
ceiling. Shaping alone can gain at most about 3%. This note first claimed up to 5.5% for the doubled-secret designs;
the herd-design route later showed that floor rested on an unattainable term, and those designs do no better
than shaping alone. A real walk will keep less than 3%. The full-group route has no new method in it: every idea either falls to a result
the hub already has (AR-004, AR-011, AR-016, the bochum-btn slope) or to the generic lower bound. Still, the
first candidate is worth this week's compute. It is CPU only, about 8 CPU-hours in all, and its first two
stages (3 CPU-hours) settle whether anything survives. A model-level gain over SOTAv2 already shows up, about
2.5% in a model that reproduces SOTAv2's idealized constant of 1.1217 exactly, so the experiment starts from a real
signal. Start it first, after the random-table session in `kangaroo-n` finishes so the walk stage uses the
settled jump table. Run the anomalous-curve control in algebraic-relations alongside it when that route next
has a session: it is cheap, and it is the only way to show that the route's "Refuted" verdicts come from
a harness that could have said "Supported". Do the precomputed-table idea only if the 2012 Bernstein-Lange paper
turns out not to cover negation already. Do not spend the GPU on any of this yet.
