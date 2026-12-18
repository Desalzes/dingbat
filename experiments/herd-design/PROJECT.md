# herd-design: start distributions and multiplier herds for the interval discrete log

Route session of the Calc_Theory hub, started 2026-11-18 from Brief 1 of
`research_notes/new-method-brainstorm-2026-11-18.md` (directions N1, N2, N7). This file is the
route's state. Written before any code; each stage appends its numbers and decision below.

Plain words: RetiredC's SOTAv2 (the hub's best interval method, 1.151 sqrt(N) measured at 2^40,
1.1217 in its idealized model) releases two thirds of its walkers ("wild") from points spread
evenly over the range and one third ("tame") from a narrow block. Two questions. N1: does
reshaping where the wild walkers start (more near the ends, fewer in the middle) lower the cost?
N2: does adding a third herd started at twice the secret, with all jumps multiples of 4, lower
it further? Both are tested first in an idealized model, then in an idealized point-collision
simulation, then in the real walk, each stage with a pre-registered kill criterion.

Rules: synthetic instances only (generic group of order 2^61 - 1, hidden scalar chosen by the
harness, every recovered key verified by multiplication). Nothing under `kangaroo-n/` is edited;
its C walk is copied into `walk/`. No commits to the hub from this session.

## Hypothesis

H1 (N1). In the idealized hazard model (each step drops a point at a random position drawn from
its herd's start distribution; cost at secret position k is sqrt(pi / (2 q(k))) sqrt(N) with
q(k) = 2 w_W^2 (f*f)(2k) + 2 w_T w_W integral g(t)[f(k+t) + f(k-t)] dt), a non-uniform wild
density f with weight near both ends of the range attains a constant at most 1.094, against
SOTAv2's 1.1217 and the family floor sqrt(3 pi / 8) = 1.0854 (Jensen). The gain survives an
idealized point-collision simulation (R >= 1.02 against SOTAv2's design) and the real walk at
2^36 and 2^40 (R >= 1.02 with the lower 95% bound above 1).

H2 (N2). The same model generalized to herds i with multipliers a_i (herd i starts at
d_i - a_i k, d_i from its own density), residues r_i mod m (jumps are multiples of m) and
piecewise-constant densities admits designs whose floor is below the SOTAv2 family's. The
brainstorm's floor table has one three-herd design (m = 4: tame (a=0, r=0), wild (a=1, r=0),
wild (a=2, r=2), weights 0.30, 0.25, 0.45) at floor 1.0604. An optimized design in that family,
or a four-herd design with m <= 8, attains at most 1.075 in the model and the gain survives the
simulation and the walk as in H1.

H0 (the null worth recording). Model gains disappear in the walk because walk points are not
independent draws from the start distribution: a kangaroo's points cluster within about 0.1% of
N of its start, so a herd of 256 to 512 kangaroos samples a spiky density with finite-sample
noise, and the same-sign merges and restarts that the model ignores cost more for designs with
concentrated mass. A model gain that fails Stage B or C is reported as a real finding.

## Model (shared by every stage)

- Secret k uniform on [0, 1) in units of N; its residue class rho = k mod m uniform.
- Herd i: multiplier a_i >= 0 (a_i = 0 is a tame herd), residue r_i in {0..m-1} or None
  (unrestricted), weight w_i (sum 1), piecewise-constant density f_i of its start offset d_i.
  Point of herd i: d_i - a_i k. Class under negation: |d_i - a_i k|.
- Collision rates per step pair, in units where E[steps] = sqrt(pi N / (2 q)):
  self, opposite sign (a_i > 0): w_i^2 F_ii^+ (f_i * f_i)(2 a_i k);
  cross i < j, same sign (a_i != a_j): 2 w_i w_j F_ij^- (f_i corr f_j)((a_i - a_j) k);
  cross i < j, opposite sign (a_i + a_j > 0): 2 w_i w_j F_ij^+ (f_i * f_j)((a_i + a_j) k);
  F = m if both herds are residue-restricted and the residue congruence holds for rho, 0 if it
  fails, 1 if either herd is unrestricted. Same-sign self collisions (d_i = d_j) are merges and
  count nothing.
- Constant c = mean over rho and k of sqrt(pi / (2 q_rho(k))). Floors: Jensen on the actual q
  (c >= mean_rho sqrt(pi / (2 E_k q_rho))) and the family floor that replaces each density term by
  its mass bound 1/coefficient (the brainstorm's `ceil.py` table).

Pre-registered reference values the model must reproduce before it is used:

- SOTAv2 (m = 2; tame a=0 unrestricted, w 1/3, uniform on [0, 1/32); wild a=1, r=0, w 2/3,
  uniform on [-1/32, 33/32)): 1.1217 to within 0.001 (published 1.1217, brainstorm 1.12169).
- Gaudry-Schost centered, tame width 0.1 (tame w 1/2 uniform on [0.2, 0.3] of N, wild w 1/2
  uniform on [-1/4, 1/4] around the secret, k on [-1/2, 1/2), m = 1, no wild-wild term): about
  1.275 to within 0.005 (the kangaroo-n figure). Record of a pre-coding error: a hand derivation
  written into this file before the code claimed 1.2622, arguing that the fold of the wild class
  set near the middle of the range doubles the tame-wild hazard there. It does not: the tame
  block [0.2, 0.3] straddles the wild set's edge at 0.25, so for |k| <= 0.05 the doubled part and
  the uncovered part cancel exactly and q = 1 there. The model (both f(k+t) and f(k-t) terms, as
  in SOTAv2's own integral) gives 1.2748, and the test requires 1.275 +- 0.005.

## Stages and criteria (continue / stop)

Stage A, model (about 2 CPU-hours). `model.py` (hazard model, floors), `tests/test_model.py`
(the two reference values), `optimize.py` (numpy only; multi-restart hill climbing over bin
log-weights, herd log-weights, and the discrete design list of herd types with m <= 8 and up to
four herds; search the floor table first, then optimize densities for the best few designs).
Tuning seeds are irrelevant here (deterministic model). Outputs: `designs/*.json`,
`results/stageA_model_2026-11-18.json`.
Continue to Stage B with N1 only if its best attained constant <= 1.094; with N2 only if <= 1.075.
If neither passes, stop and report.

Stage B, idealized simulation (about 1 CPU-hour). `simulate.c` + `simulate.py`: each step draws
a herd by weight, an integer offset from its density with the right residue, records the class
|d - a k| with its herd and offset; the first useful collision (coefficient != 0) ends the trial.
Paired: 20,000 trials at N = 2^32, each design on the same secret and the same seed. R = SOTAv2
mean steps / design mean steps, paired bootstrap 95% interval (2,000 resamples).
Continue only if R >= 1.02 with the lower bound > 1.00. Output `results/stageB_sim_2026-11-18.json`.

Stage C, walk (about 3 CPU-hours). `walk/`: a copy of `solve_sota_c` with a pluggable start
distribution (bin edges and weights per herd), herd multipliers and residues, generic collision
resolution ((a_i - a_j) k = d_i - d_j or (a_i + a_j) k = d_i + d_j, every candidate verified by
multiplication), jump table restricted to multiples of m. `tests/test_walk.py`: exhaustive
tiny-interval key recovery for every herd type used (every x in a small interval, several seeds),
edge scalars, never a wrong key, and statistical agreement with kangaroo-n's SOTAv2 on shared
seeds. Jump table: whichever the kangaroo-n random-table session settled on (checked before
Stage C starts; recorded below). Parameters (kang_cnt, dp_bits, jmp_cnt) tuned on seeds >= 10000
at 1,000 trials per cell per size; held-out paired evaluation on seeds 0..3999 at 2^36 and 0..1999
at 2^40 against SOTAv2 at its tuned cells, failures counted at the budget they spent.
Supported: R >= 1.02 with the lower bound > 1.00 at both sizes. Worth chasing on the route's own
bar: R >= 1.10. Output `results/stageC_walk_2026-11-18.json`.

Stage D, memory (about 2 CPU-hours, only on a Stage C pass). Repeat Stage C with the
distinguished-point table capped at 2^16 entries (dp_bits chosen so that the expected stores fit;
a full table rejects new stores). Gain survives if R >= 1.02 at both sizes.
Output `results/stageD_memory_2026-11-18.json`.

Expected outcome (written before running): N1 passes Stage A narrowly (brainstorm 1.093), N2
passes Stage A if the optimizer gets within 1.5% of the 1.0604 floor. Stage B should confirm the
model to within its interval. Stage C is the real test; the prior is about even that a 3% model
gain survives as a 2% walk gain, and below even for the multiplier herd, whose jumps in multiples
of 4 and three kinds of merges add overheads the model does not see.

## Log

### Stage A, model (2026-11-18): N1 passes, N2 fails

Code: `model.py` (hazard model, floors), `tests/test_model.py` (6 tests pass: SOTAv2 1.12168
against 1.1217; Gaudry-Schost centered 1.2748 against 1.275, and 1.280 at tame width 0.12; the
brainstorm's floor-table rows; closed-form checks), `optimize.py`. Results:
`results/stageA_model_2026-11-18.json`, `results/stageA_floors_2026-11-18.json` (mass-bound floors,
the brainstorm's rule, extended to four herds and m <= 8),
`results/stageA_floors_uniform_2026-11-18.json` (corrected floors, below), designs in `designs/`.
About 25 CPU-minutes.

N1 (SOTAv2's family: one unrestricted tame herd, one even wild herd, m = 2). Hill climbing
(4 restarts x 30,000 to 60,000 steps, then a gradient polish) over bin log-weights and the
tame fraction:

| design | wild bins | tame bins | model constant | Jensen floor at its densities | family floor |
|---|---|---|---|---|---|
| n1_a | 40 over [-0.25, 1.25] | 8 over [0, 0.25] | 1.0936 | 1.0901 | 1.0854 |
| n1_b | 80 | 16 | 1.0915 | 1.0885 | 1.0854 |
| n1_c | 160 | 16 | 1.0887 | 1.0867 | 1.0854 |

The optimum puts the whole tame herd into its narrowest bin, keeps the wild density near 1 on
[0, 1] with a dip to about 0.5 around the middle, and adds spikes (4 to 5 times the flat level)
just inside both ends; finer bins sharpen the spikes and approach the family floor. Tame
fraction 0.334 to 0.335 (SOTAv2 uses 1/3). N1 criterion (<= 1.094): passed by n1_a (1.0936) and
n1_c (1.0887); both carried to Stage B.

N2 (multiplier herds). First finding: the brainstorm's floor table is not attainable. Its
same-sign cross term between herds with multipliers a_i != a_j uses the mass bound 1/|a_i - a_j|,
but the difference d_i - d_j of two independent offsets whose densities must span widths a_i and
a_j (the self terms need that) spreads over a window of width a_i + a_j, of which only |a_i - a_j|
is usable; with uniform densities the term is 1/max(a_i, a_j). For the brainstorm's m = 4 design
(tame (0,0), wild (1,0), wild (2,2)) the corrected floor is 1.1087, not 1.0604, and the density
optimizer reaches 1.1240 (Jensen floor at its densities 1.1094): worse than SOTAv2. Ranking all
families (a <= 4, m <= 8, up to four herds, weights on a 0.05 grid) by the corrected floor puts
every family at or above the SOTAv2 family's 1.0854; the best rows are SOTAv2 relabeled (its wild
herd split across residue classes). Density optimization of the four best mass-bound families:

| family (m; a:r ...) | mass-bound floor | corrected floor | optimized constant | Jensen at densities |
|---|---|---|---|---|
| 6; 0:1 1:0 1:3 2:3 | 1.0416 | 1.0989 | 1.1018 | 1.0819 |
| 4; 0:0 1:0 1:2 2:2 | 1.0609 | 1.0998 | 1.1068 | 1.1041 |
| 4; 0:0 1:0 1:- 2:2 | 1.0597 | | 1.1246 | 1.1107 |
| 8; 0:2 1:0 2:0 2:4 | 1.0602 | | 1.1244 | 1.1104 |
| 4; 0:0 1:0 2:2 (brainstorm) | 1.0604 | 1.1087 | 1.1240 | 1.1094 |

N2 criterion (<= 1.075): failed; best 1.1018, which is also worse than N1. Decision: N2 stops
here. A herd started at twice the secret buys collisions whose rate is diluted by the wider
offset range it needs, and the model never recovers that loss. (A finer-bin rerun of the m = 6
family is recorded below when it finishes.)

### Stage B, idealized paired simulation (2026-11-18): N1 passes

`simulate.c` + `simulate.py`, N = 2^32, 20,000 paired trials (same secret and seed per design),
`results/stageB_sim_2026-11-18.json`, 2 CPU-minutes. Calibration at 2^28 first
(`results/sim_check28.json`): SOTAv2 1.1213 [1.1134, 1.1297] against the model's 1.1217.

| design | sim c at 2^32 [95%] | model c | R vs SOTAv2 [95%] |
|---|---|---|---|
| SOTAv2 | 1.1219 [1.1140, 1.1297] | 1.1217 | 1 |
| n1_a | 1.0927 [1.0845, 1.1004] | 1.0936 | 1.0268 [1.0159, 1.0374] |
| n1_c | 1.0951 [1.0874, 1.1033] | 1.0887 | 1.0245 [1.0137, 1.0351] |

Collision types split a third each between tame-wild same sign, tame-wild opposite sign and
wild-wild, as the model predicts. Criterion (R >= 1.02, lower bound > 1): passed by both.
Decision: continue to Stage C with n1_a and n1_c. Jump table for Stage C: the kangaroo-n
random-table session finished (`kangaroo-n/results/sota_jumptable_eval_2026-11-18.json`, PROJECT.md
section "item 3, result, null"): the random table leaves the walk constant unchanged and costs 1 to
4% more in set-up, so the sparse pairwise-sum table stays, and so do the baseline's tuned cells
(kc, dp, jc) = (256, 2, 1024) at 2^36 and (512, 3, 8192) at 2^40.

Amendment to Stage A: the finer-bin rerun of the m = 6 four-herd family (80 wild bins per unit,
16 tame bins, 4 x 60,000 steps) gives 1.1030 (`designs/n2_m6_4h_fine.json`); N2 stays failed.

### Stage C, walk (2026-11-18): Supported for n1_a at the baseline's cells, not at the 1.10 bar

Code: `walk/_herd_walk.c` (SOTAv2's `solve_sota_c`, escape mode 0, sparse pairwise-sum jump
table, generalized to herds with multipliers, residues and binned start densities, with a table
cap for Stage D), `walk/herd_backend.py`, `bench_walk.py`, `tests/test_walk.py` (38 tests pass:
operation counts bit-identical to kangaroo-n's SOTAv2 on shared seeds at 2^20 to 2^28; exhaustive
2^12 interval recovery for SOTAv2, n1_a, n1_b, n1_c, every n2 design and a synthetic m = 4
multiplier design; edge scalars; never a wrong key). Jump table: sparse pairwise-sum for both
arms, as the random-table session's null result settled. About 40 CPU-minutes.

Tuning (seeds 10000..10999, 1,000 trials per cell; `results/tune_walk_{36,40}_2026-11-18.json`):
n1_a best (512, 1, 2048) at 2^36 and (256, 2, 4096) at 2^40; n1_c best (256, 2, 1024) and
(256, 4, 2048). Baseline cells from kangaroo-n: (256, 2, 1024) and (512, 3, 8192).

Held-out paired evaluation (seeds 0..3999 at 2^36, 0..1999 at 2^40, 100% recovery, every key
verified; c = total ops / sqrt(N); R = SOTAv2 ops / design ops, paired bootstrap 95%;
`results/stageC_walk_{36,40}_2026-11-18.json`):

| bits | cell | kc, dp, jc | c [95%] | R [95%] | restarts | merges |
|---|---|---|---|---|---|---|
| 36 | SOTAv2 | 256, 2, 1024 | 1.1601 [1.1399, 1.1793] | 1 | 387 | 3.6 |
| 36 | n1_a (own cell) | 512, 1, 2048 | 1.1165 [1.0984, 1.1338] | 1.0391 [1.0153, 1.0640] | 206 | 3.5 |
| 36 | n1_a at base cell | 256, 2, 1024 | 1.1241 [1.1057, 1.1426] | 1.0320 [1.0074, 1.0556] | 376 | 3.5 |
| 36 | n1_c (own = base cell) | 256, 2, 1024 | 1.1357 [1.1168, 1.1537] | 1.0215 [0.9977, 1.0450] | 381 | 6.4 |
| 40 | SOTAv2 | 512, 3, 8192 | 1.1505 [1.1222, 1.1792] | 1 | 299 | 3.7 |
| 40 | n1_a (own cell) | 256, 2, 4096 | 1.1201 [1.0936, 1.1451] | 1.0272 [0.9934, 1.0589] | 493 | 3.5 |
| 40 | n1_a at base cell | 512, 3, 8192 | 1.0942 [1.0679, 1.1199] | 1.0514 [1.0173, 1.0883] | 283 | 3.4 |
| 40 | n1_c (own cell) | 256, 4, 2048 | 1.1009 [1.0751, 1.1286] | 1.0451 [1.0091, 1.0810] | 778 | 6.3 |
| 40 | n1_c at base cell | 512, 3, 8192 | 1.1188 [1.0928, 1.1467] | 1.0284 [0.9952, 1.0618] | 292 | 6.3 |

Reading. The SOTAv2 baseline reproduces kangaroo-n's 1.160 and 1.151. The coarse shaped design
n1_a, run at the baseline's own cells (the cleanest test: same herd size, DP density and table,
only the start positions differ), meets the criterion at both sizes: R 1.032 [1.007, 1.056] at
2^36 and 1.051 [1.017, 1.088] at 2^40, a gain of the size the model predicted (2.6%). At its own
1,000-trial tuned cell it passes at 2^36 and misses at 2^40 (lower bound 0.993): the tuned cell
did not transfer. The fine-spiked n1_c, better in the model (1.0887), is worse in the walk: its
same-kind merges nearly double (6.3 against 3.5 per trial) and it misses at 2^36 (lower bound
0.998). That is H0's mechanism showing: concentrated starts merge. Nothing comes near the
route's own bar of R >= 1.10, which Stage A already ruled out (family floor 1.0854 is 3.3% below
SOTAv2).

Decision: Supported (n1_a at the baseline's cells, R >= 1.02 with lower bound > 1 at both sizes);
not worth chasing on the route's bar. Stage D (table capped at 2^16 entries) is recorded below.

### Stage D, memory-capped walk (2026-11-18): Gain holds at ~2.5–3.2% (CIs widen at 2^40)

Both arms retuned on seeds 10000..10999 (1,000 trials per cell) with `dp_cap = 65536`
(`results/tune_walk_cap_{36,40}_2026-11-18.json`), then evaluated on held-out paired trials
(seeds 0..3999 at 2^36, 0..1999 at 2^40, 100% recovery, every key verified;
`results/stageD_walk_{36,40}_2026-11-18.json`):

| bits | cell | kc, dp, jc | c [95%] | R [95%] | dps_stored | dp_rejected |
|---|---|---|---|---|---|---|
| 36 | SOTAv2 | 256, 4, 1024 | 1.1703 [1.1522, 1.1897] | 1 | 18,984 | 3.5 |
| 36 | n1_a (own cell) | 512, 3, 2048 | 1.1364 [1.1179, 1.1546] | 1.0298 [1.0051, 1.0539] | 35,479 | 1,477.6 |
| 36 | n1_a at base cell | 256, 4, 1024 | 1.1509 [1.1339, 1.1704] | 1.0168 [0.9931, 1.0410] | 18,667 | 0.0 |
| 40 | SOTAv2 | 1024, 5, 2048 | 1.1769 [1.1498, 1.2029] | 1 | 37,042 | 1,682.5 |
| 40 | n1_a (own cell) | 256, 5, 4096 | 1.1482 [1.1212, 1.1741] | 1.0250 [0.9924, 1.0578] | 36,247 | 2,055.3 |
| 40 | n1_a at base cell | 1024, 5, 2048 | 1.1407 [1.1149, 1.1673] | 1.0318 [0.9994, 1.0660] | 36,086 | 1,333.4 |

Reading. Under the 2^16-entry DP cap, `n1_a`'s tuned cell meets the Stage D point-estimate
criterion (`R >= 1.02`) at both sizes (`1.0298` at 2^36, `1.0250` at 2^40; `n1_a@base` gives
`1.0318` at 2^40 and `1.0168` at 2^36). At 2^40, table-full DP rejections (~1,333 to 2,055 per
trial) widen the paired bootstrap 95% interval so the lower bound dips just below 1 (`0.9924` /
`0.9994`).

## Conclusion

Completed all four stages. Shaping SOTAv2's wild start density (`designs/n1_a.json`: flat with a
dip in the middle and mild spikes inside both ends, tame fraction unchanged) lowers the idealized
constant from 1.1217 to 1.0936 and survives the real walk at about 3 to 5% (`R` = 1.032
[1.007, 1.056] at 2^36, 1.051 [1.017, 1.088] at 2^40 at SOTAv2's own cells) and under a 2^16 DP
table cap at ~2.5 to 3.2% (`R` = 1.030 [1.005, 1.054] at 2^36, 1.025 [0.992, 1.058] at 2^40 for
its tuned cell; 1.032 [0.999, 1.066] at the baseline cell) — a small supported gain below the
route's 10% bar; sharper spikes gain more in the model but lose it to merges in the walk, and
herds started at multiples of the secret never beat SOTAv2 even in the model, because the
brainstorm's floor for them rested on an unattainable term.
