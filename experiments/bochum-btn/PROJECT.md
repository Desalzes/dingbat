# bochum-btn: Boolean tensor networks for elliptic-curve discrete logs

State file for the Boolean tensor network route of the Calc_Theory hub. Read it first, update it last.

## What the code does (as of 2026-11-18)

`btn.py` defines a Boolean Tensor Network (BTN): a hypergraph whose edges carry bits and whose vertices
carry Boolean predicates on their incident edges. `contract` counts satisfying assignments exactly and
`find_witness` returns one, both by depth-first branching on edge bits with constraint propagation
(functional propagators for gadgets that compute outputs from inputs, exhaustive local narrowing for
vertices with at most six unassigned edges). Both accept `stats` (DFS nodes, vertex visits, predicate
evaluations) and `max_nodes` (raises `NodeLimitExceeded`).

`gadgets.py` builds parsimonious gadgets following the Bochum paper (Akshima et al., "A Subexponential
Time Algorithm for Elliptic Curve Discrete Logarithm", Oct 2026): constants, equality, gated equality,
integer addition, less-than-constant (Lemma 2), two-stage FFT integer multiplication (Theorem 3, edge
bound 1100(d+1), degree bound 136(d+1)^(3/4)), and modular addition and multiplication (Lemma 8).

`ec_btn.py` builds the paper's Section 3 network: point validity on a short Weierstrass curve over F_p,
the five-case point addition P1 + P2 = P3 (Corollary 2), the hashed factor-base test
H_i(enc(A)) = (alpha_i * (2x + (y mod 2)) + beta_i) mod s' < tau (Section 3.2), and the Lemma 11
decomposition network A_1 + ... + A_m = R with A_i in factor base F_i.

Tests (`python3 -m pytest bochum-btn -q`, 9 tests, about 20 s) check parsimony and soundness of every
gadget by exhaustive contraction on 2 to 4 bit words, the five point-addition cases on the order-13 curve
over F_7, and an end-to-end discrete log on that curve: collect N+1 decompositions with `find_witness`,
solve the linear dependency mod 13, recover the scalar. `bench_btn.py` prints structural sizes only
(edges, vertices, max degree, edges/(m*b)) for b = 4..256; nothing before this file measured the cost of
contraction against any baseline.

## The question

AR-007 and AR-008 in `algebraic-relations` already settled the group-level version of this route: the
factored 3-point summation-polynomial tensor contraction costs about twice Pollard rho for a single target
at n = 7,901, the prime-field linking tensor has full F2 rank and saturated ANF degree (no low-rank
shortcut), and the bit-circuit treewidth of the S3 zero slice grows linearly with bit width (29 at p = 107).
Those results do not touch what this directory implements: the Bochum paper's own bit-level decomposition
network with hashed factor bases, whose claimed cost rests on a subexponential contraction algorithm
(OpenAI Appendix D.4) that nobody has run at a practical size (isogeny-labs/crypto PR 2878 found its
admission threshold is 0 on every 64-bit representable graph, so it falls back to exact summation).

The narrower question that is still open and testable here:

> Does exact contraction (witness search) of the Bochum decomposition network cost less per decomposition
> attempt than the trivial oracle that enumerates the factor base, at any bit width we can reach, and does
> its cost per attempt grow with the bit width b more slowly than 2^(b/2)?

Both conditions are necessary for the route to beat Pollard rho. The paper's asymptotic claim
2^(O(b / (log b)^(1/4))) cannot be distinguished from 2^(cb) at b <= 7 and is not what this experiment
tests; what it tests is whether the exact contraction that exists has any advantage at all.

## Cost model

- Curve-side algorithms (Pollard rho, enumeration oracle) are charged in group operations: one affine point
  addition or doubling, including its field inversion. Setup (random-walk table) and query (walk steps)
  are reported separately. Counted in two-input gates, a schoolbook affine point addition at b bits costs
  about 80 b^2: three modular multiplications at about 12 b^2 each (b^2 AND gates plus about b^2 full
  adders for the product, as much again for the reduction) and a binary extended-Euclid inversion of about
  2b iterations of a few b-bit additions, near 40 b^2. The curve side is charged 80 b^2 bit operations per
  group operation as its upper bound. (The first write-up and the `comparison` block of the results JSON
  used 20 b^2, which is an order-of-magnitude figure, not an upper bound; the ratios below are recomputed
  at 80 b^2 from the same counts, a factor of 4 smaller.)
- The tensor network side is charged in predicate evaluations inside `find_witness` (plus DFS nodes and
  vertex visits for scaling). One predicate evaluation reads at least one bit, so predicate evaluations are a
  lower bound on bit operations. If the BTN lower bound exceeds the rho upper bound, the comparison does
  not depend on either implementation.
- Wall-clock seconds in the same CPython interpreter on the same machine are reported as a secondary
  measure for both sides.
- Index calculus per target: with N = sum |F_i| and empirical decomposition probability P_succ, the derived
  cost is (N + 1) / P_succ attempts times the mean attempt cost, plus linear algebra mod r (negligible
  here). Rho per target is setup plus mean query cost.
- All means come with 95% bootstrap intervals (10,000 resamples). Capped attempts count as the cap, so
  capped rows are lower bounds.

## Acceptance test (pre-registered before the run)

Ladder of prime-order, non-anomalous curves over the largest b-bit prime at b = 3, 4, 5 bits (BTN side)
and b = 3..7 (rho side), m = 2 hashed factor bases with tau chosen so |F_1| |F_2| is about r, 100 random
decomposition attempts R = uP + vQ per curve at 3 and 4 bits, 100 rho targets per curve. Every
decomposition is checked by point addition and hash membership, every recovered scalar by multiplication,
and every `find_witness` verdict (found / none) is checked against the enumeration oracle.

Deviation from the plan as first written: the 5-bit row was trimmed from 50 attempts capped at 12,000 DFS
nodes to 40 attempts capped at 10,000 nodes to limit CPU time. The cap makes that row a lower bound.

- Supports the route: fitted slope of log2(mean predicate evaluations per attempt) against b is below 0.5,
  and the derived index-calculus cost per target is below rho's per-target cost in bit operations
  (BTN lower bound below rho upper bound) at the largest b measured.
- Refutes the route at this implementation level: slope at or above 0.5, or the BTN per-attempt cost
  exceeds the enumeration oracle at every b with the ratio growing in b.

## Scope rule

Synthetic instances only: curves found by brute-force point counting over small primes, random scalars
with known answers. No real puzzle keys, addresses, or transactions; those belong to [private sibling project] and [private sibling project].
Work stays inside `bochum-btn/`; `algebraic-relations/` is read-only from here.

## Result (2026-11-18): refuted at this implementation level

Run: `python3 experiment_contraction_vs_rho.py` with seed 20261118, 10 worker processes, 901 s wall,
about 8,240 CPU-seconds (2.3 CPU-hours) on the tensor-network side, which overran the one-CPU-hour budget
even after trimming the 5-bit row. Raw data: `results/contraction_vs_rho_2026-11-18.json` (every attempt
with its target point, verdict, decoded points, counters, seconds, u and v; every rho trial with its
scalar and op counts). Intervals are 95% bootstrap intervals from 10,000 resamples.

Exact contraction of the Bochum decomposition network, per decomposition attempt (m = 2):

| b (p, r) | attempts found / none / capped | P_succ | predicate evaluations | DFS nodes | seconds (10 in parallel) | oracle group ops |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 3 (7, 11) | 100 / 0 / 0 | 1.00 [1.00, 1.00] | 2,479,482 [2,197,365, 2,771,708] | 844 [742, 948] | 8.0 [7.0, 9.0] | 5 |
| 4 (13, 11) | 64 / 36 / 0 | 0.64 [0.55, 0.73] | 13,798,439 [12,428,100, 15,158,434] | 3,137 [2,839, 3,428] | 33.7 [30.2, 37.1] | 2 |
| 5 (31, 29) | 15 / 0 / 25 (cap 10,000 nodes) | at least 0.375 [0.225, 0.525] | at least 48,994,303 [42,307,689, 55,008,368] | at least 7,957 [6,865, 8,947] | at least 101.9 [87.6, 115.1] | 5 |

Pollard rho on the same curves, 100 targets each, all 500 scalars verified by multiplication, 0 failures
(29 table restarts in total, charged to setup):

| b (p, r) | query group ops / sqrt(r) | total group ops per target (setup + query) | seconds per target |
| ---: | ---: | ---: | ---: |
| 3 (7, 11) | 4.842 [4.363, 5.343] | 147.0 | 0.07 ms |
| 4 (13, 11) | 4.945 [4.490, 5.412] | 148.7 | 0.07 ms |
| 5 (31, 29) | 4.991 [4.659, 5.331] | 215.1 | 0.10 ms |
| 6 (61, 59) | 4.855 [4.434, 5.314] | 279.8 | 0.14 ms |
| 7 (127, 131) | 4.508 [4.172, 4.850] | 347.5 | 0.18 ms |

Derived comparison, charging rho and the oracle 80 b^2 bit operations per group operation (upper bound,
see the cost model) and the tensor network one bit operation per predicate evaluation (lower bound):

| b | BTN / oracle, per attempt | index calculus via BTN / rho, per target | index calculus via BTN / rho, seconds |
| ---: | ---: | ---: | ---: |
| 3 | 689x | 258x | 1.2 million x |
| 4 | 5,390x | 793x | 5.1 million x |
| 5 | at least 4,899x | at least 3,341x | at least 29.6 million x |

Scaling: the fitted slope of log2(predicate evaluations per attempt) against b is 2.15 bits per bit
(nodes 1.62, seconds 1.84), against the 0.5 the acceptance test required; the 5-bit cap makes these lower
bounds. Between 3 and 4 bits, where nothing was capped, nodes grew 3.7x and predicate evaluations 5.6x.
The 15 uncapped 5-bit attempts averaged 4,550 nodes and 28.6 million predicate evaluations.

Checks: every uncapped verdict agreed with the enumeration oracle (100/100, 100/100, 15/15); every
decomposition found passed point addition and hash membership (100, 64, 15); the end-to-end index-calculus
pipeline recovered the target scalar and verified it by multiplication on all three curves (11 relations
used at 3 and 5 bits, 7 at 4 bits). The solver that ran inside the 4-bit run tried only the first nullspace
vector, whose target coefficient happened to be zero, and reported no recovery; the fixed solver tries
every basis vector and its result is stored beside the original under `index_calculus_pipeline_recomputed`.

Timing caveat: seconds per attempt were measured with 10 processes sharing 12 cores; single-process
calibration gave 1 to 2 s at 3 bits and 13 to 16 s at 4 bits, so the wall-clock ratios are inflated by
roughly 2 to 4x. The operation counts are not affected.

Both refutation conditions hold: the cost per attempt grows far faster than 2^(b/2), and exact contraction
loses to the trivial enumeration oracle by three to four orders of magnitude with the gap widening in b. This is
the bit-level counterpart of AR-007 (bit-circuit treewidth about 3b for modular multiplication and 4b for
the S3 slice, 29 at p = 107) and AR-008 (group-level 3-point contraction at about twice rho): exact
contraction of these networks is exponential in the bit width because every modular multiplication mixes
all bit positions.

## Next

1. Nothing further on exact contraction of this network unless someone proposes a contraction order or
   algorithm whose cost is not exponential in treewidth; AR-007's measured treewidths already rule that
   out for generic exact contraction.
2. The one untested piece of the Bochum claim is the subexponential contraction procedure itself (OpenAI
   Appendix D.4), which isogeny-labs found degenerates to exact summation at every 64-bit-representable
   size. Worth revisiting only if a working implementation of that procedure appears; this directory then
   supplies parsimony-tested gadgets, an oracle check and a paired rho baseline to plug it into.
3. Optional and cheap: a single-process rerun at 3 and 4 bits if clean wall-clock ratios are wanted
   (counts are already clean). A rerun of the script reproduces the JSON except for timings.
4. Hub roadmap: mark the Boolean tensor network route closed; keep the code as a tested reference
   implementation of the Bochum gadgets (Lemma 2, Theorem 3, Lemma 8, Corollary 2, Lemma 11).
