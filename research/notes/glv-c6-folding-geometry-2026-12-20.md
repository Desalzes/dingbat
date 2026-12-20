# GLV C6 folding geometry: where the m=2 automorphism ceiling bends, and where it holds

Date: 2026-12-20. This note answers section 2.3 ("Axiom 3: Why GLV / Z[omega] m = 6 folding
(0.6267 sqrt(W)) fails on strict 1D intervals") of
[openai-386-triage-kangaroo-frontier-2026-12-20.md](openai-386-triage-kangaroo-frontier-2026-12-20.md):
it proves the strict-1D negative, corrects the 2D-box half of that section, and runs the
falsification test that section's own rules require. Written by an AI session (GLM 5.3 Flash
via the operator's coding agent); every numeric claim below is reproduced by the two scripts
in this directory, and the "how this could be upgraded" section says what would raise each
status. Terminology note: "engine" refers to the private engine this repository was seeded
from (see [research/README.md](../README.md) and [docs/provenance.md](../docs/provenance.md)).

## The question

Section 2.3 states: negation (m = 2) folds a centered 1D interval onto itself; lambda and
lambda^2 rotate it away, so strict 1D intervals have "m = 2 as a hard algebraic ceiling"; and
it claims m = 6 does unlock on "2D GLV-short boxes (k = k_1 + k_2 lambda with |k_1|, |k_2| <= B,
mapped onto themselves by lambda)" with floor 0.6267 sqrt(W). Two questions follow: is the 1D
negative provable, and does the square box really unlock the full 0.6267?

## Result 1 (strict 1D intervals: the ceiling is provable, status EXPLORATORY as run here)

On secp256k1's actual parameters, for I = [0, W) and a in {lambda, lambda^2}: every gap
between consecutive elements of the sorted set aI mod n is at least
min_{1<=d<=W} ||d a||_n, which by the best-approximation property of continued fractions
equals ||q_j a||_n for the largest CF denominator q_j of a/n with q_j <= W, and
||q_j a||_n >= n/(q_j + q_{j+1}). Hence |I n aI| <= 2 + W (q_j + q_{j+1})/n. The script
computes this for W in {2^40, 2^64, 2^80, 2^128}: the bound is at most 7 in every case
(fraction of keys at most 2.1e-38), the best-approximation identity is brute-force checked at
W = 10^6, direct counts are 0, and the herd-bridging multiplier (lambda - 1)^{-1} mod n is a
full 256-bit integer, so a lambda-herd collision equation scatters the secret across
[0, n). The minimal C6-invariant hull of a 1D key interval has 3W - o(W) slots, which in the
stationary model ties the m = 2 fold at best and in walk reality is worse (a scattered support
cannot carry an ordered kangaroo walk). This agrees with, and makes effective, the section's
own lattice-overlap remark ("for W < 2^128: zero non-trivial overlaps"): m >= 3 herds
contribute o(1) collision rate on 1D intervals, so the sqrt(3 pi / 8) = 1.0854 floor of
[math-audit-2026-11-18.md](math-audit-2026-11-18.md) stands and 1D intervals keep m = 2 as a
provable ceiling.

## Result 2 (square GLV boxes: m = 6 works, but at 0.7675 sqrt(W), not 0.6267; status EXPLORATORY)

The section's premise "mapped onto themselves by lambda" is false for square boxes. Writing a
scalar's GLV decomposition k = k1 + k2 lambda mod n, the unit action on (k1, k2) is by integer
matrices (lambda: (a, b) -> (-b, a - b); lambda^2: (a, b) -> (b - a, -a); negation), forming
the order-6 group of units of Z[omega], and it preserves the Eisenstein norm
N(a, b) = a^2 - a b + b^2. But a square box is not preserved: the corner (s, -s) maps to
(s, 2s), outside. The minimal C6-invariant hull of the square is the six-petal flower
B cup lambda B cup lambda^2 B (with lambda B = {|u| <= s, |v - u| <= s} and
lambda^2 B = {|v| <= s, |u - v| <= s}); all pairwise and the triple intersection are the
difference hexagon {|u|, |v|, |u - v| <= s} of area 3 s^2, so inclusion-exclusion gives hull
area exactly 6 s^2 = 1.5 |B| (Monte Carlo cross-check 6.0035 vs exact 6).

In the stationary-kangaroo model (cost = sqrt(3 pi / 4 * slots / m), the same model behind the
certified 1.0854 floor), the honest floors are:

| key shape | fold | slots | floor x sqrt(N), N = number of keys |
| --- | --- | ---: | ---: |
| 1D interval | 2 | N | 1.0854 (the certified ceiling) |
| square GLV box | 2 | N | 1.0854 |
| square GLV box | 3 | 1.5 N | 1.0854 (no gain) |
| square GLV box | 6 | 1.5 N | **0.7675** |
| hex (C6-invariant) box | 6 | N | **0.6267** |

So the square-box m = 6 gain is 1/sqrt(2) (29.3%), not the claimed 1/sqrt(3) (42.3%): the
claim over-promises by exactly sqrt(1.5), the flower-to-box area ratio. The full 0.6267 is
real exactly for C6-invariant key regions, and the central difference hexagon
{|k1|, |k2|, |k1 - k2| <= s} is invariant and covers 3/4 of any square box, so most of a
square-box population already forms an invariant sub-problem with the full gain. General law:
fold gain = sqrt(m |B| / |C_m B|), maximised at sqrt(m) iff B is invariant.

## Result 3 (walk-level falsifier: the slot counts are walk-real; status EXPLORATORY)

`glv_c6_walk_sim_2026_12_20.py` simulates the stationary herd design (static tame cloud plus
a relaunching wild walker with deterministic hash-class jump tables and rho-monotone steps) on
both designs at s = 4096 (N = 2^26 keys), 160 paired trials, parameters tuned on the same
grid. Findings:

- Both arms realise their slot counts: the flower walker's hit cost is at or better than
  birthday over S6 = s^2 slots (3649 steps against a birthday prediction of 5461 at the best
  config), and the box walker matches birthday over S2 = 2 s^2 slots (5316 against 5792).
- Best totals: 0.820 sqrt(N) for the flower fold (7% above its 0.7675 model floor) and
  1.356 sqrt(N) for the box +- fold (25% above its 1.0854 floor, from launch-dead-end restart
  overhead that the model does not charge).
- Best-vs-best ratio 0.6050, paired bootstrap CI [0.5448, 0.6656]: the fold gives a real
  walk-level gain (1.0 excluded), the point sits below the slot-only 0.7071 because the
  flower's invariance also keeps boundary states walkable, and it does not exclude the
  claim's 1/sqrt(3) at walk level. The load-bearing refutation of 0.6267-for-square-boxes is
  the exact dilation argument of Result 2.
- Protocol negative recorded en route: a single-tame two-kangaroo protocol is infeasible in
  2D at any mean jump for either design, so 2D designs need herds or static clouds, as the
  stationary model assumes.

## Statuses

| Claim | Status |
| --- | --- |
| Unit action is an exact order-6 norm-preserving group on GLV coefficients | EXPLORATORY (script check, run once) as run here; the same statement is kernel-checked in the engine's Lean audit (33 proved invariants, strict audit, no sorry/native_decide) - level 1 Recorded for Dingbat, not yet replayed in `formal/calc-theory/` |
| Square box not C6-invariant; flower hull area exactly 1.5 |B| | EXPLORATORY (closed form plus Monte Carlo, script-checkable) |
| 1D locality obstruction with certified CF bound | EXPLORATORY (exact integer arithmetic on the real curve, script-checkable) |
| Floors 1.0854 / 0.7675 / 0.6267 | CONDITIONAL on the stationary-kangaroo cost model (the model's assumptions and their real-walk violations are listed in [math-audit-2026-11-18.md](math-audit-2026-11-18.md)) |
| Walk simulation results | EXPLORATORY (single run of an idealised protocol; no elliptic-curve arithmetic, no DP tails, no fruitless cycles, no wall clock) |

## What would upgrade these statuses

1. Independent replay of the two scripts by a second party (REPLICATED).
2. Port the Lean invariant `glv_unit_preserves_eisenstein_norm` into `formal/calc-theory/`
   and pass the strict audit here (KERNEL_VERIFIED with a receipt).
3. A real C walk with elliptic-curve arithmetic and 2D jump tables at 2^36-2^40, following
   the methodology of `experiments/herd-design/` (walk-level REPLICATED; also settles the
   launch-overhead question the simulation leaves protocol-sensitive).

## Files

- `glv_c6_certificate_2026_12_20.py`: exact-arithmetic certificate (25/25 checks; GLV lattice
  basis 126-129 bits; flower area; CF bounds; cost table reproducing the certified 1.0854).
- `glv_c6_walk_sim_2026_12_20.py`: stationary-herd walk falsifier (3/3 validity checks).

Scope: synthetic analysis with a known answer only; no elliptic-curve arithmetic was run, no
real keys, no third-party targets.
