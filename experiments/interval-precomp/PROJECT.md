# interval-precomp: Precomputed Negation Tables for Many Intervals (N3)

Route session of the `Calc_Theory` hub, started 2026-11-18 from Brief 2 of
`research_notes/new-method-brainstorm-2026-11-18.md` (direction N3).

## Background (Step 0)
Bernstein and Lange ("Computing small discrete logarithms faster", INDOCRYPT 2012)
demonstrated precomputed distinguished-point tables of size $T = N^{1/3}$ achieving
$\sim 1.93 N^{1/3}$ ops per interval query (and $1.77 l^{1/3}$ for full groups of order $l$).
Here we directly test whether adding negation equivalence classes ($\tilde{X} = \min(X, Q - X)$)
to a centered DP table improves the per-instance constant $\kappa$ in
$\text{ops} = \kappa \sqrt{N / T}$ on synthetic generic-group intervals ($Q = 2^{61} - 1$).

## Hypothesis & Criteria
- **Baseline:** Plain DP table of $T$ entries built from tame walks over $[-N/2, N/2)$ without negation,
  and per-instance wild walks until a table hit.
- **Treatment:** Negation-class DP table of $T$ entries built from tame walks over $[0, N/2)$
  under canonicalized $\tilde{X} = \min(X, Q - X)$, and per-instance wild walks in negation classes.
- **Grid:** $N \in \{2^{32}, 2^{36}\}$, $T \in \{2^8, 2^{10}, 2^{12}\}$, 1,000 paired instances per cell.
  Precomputation ops reported separately from per-instance query ops.
- **Supported:** Per-instance constant ratio ($\kappa_{\text{neg}} / \kappa_{\text{plain}}$)
  $\le 0.80$ (ideal $1/\sqrt{2} \approx 0.71$) with upper 95% bootstrap bound $< 0.90$.
- **Refuted:** Ratio $\ge 0.90$.

## Log (2026-11-18): Supported

Code: `_precomp.c`, `precomp.py`, `tests/test_precomp.py` (2 tests pass: exhaustive edge-scalar
recovery at $N = 1024$ and 50 random instances at $N = 2^{20}$), `bench.py`.

Held-out paired evaluation (`results/precomp_eval_2026-11-18.json`, 1,000 instances per cell,
100% recovery, every key verified by multiplication; both arms tuned on separate seeds):

| $N$ | $T$ | Plain $\kappa$ [95% CI] | Neg $\kappa$ [95% CI] | Ratio $\kappa_{\text{neg}} / \kappa_{\text{plain}}$ [95% CI] | Plain $S T^2/N$ | Neg $S T^2/N$ | Plain precomp ops | Neg precomp ops |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| $2^{32}$ | 256 | 2.1005 [2.0035, 2.1990] | 1.6598 [1.5827, 1.7410] | **0.7902** [0.7470, 0.8348] | 4.412 | 2.755 | 1,374,032 | 2,094,857 |
| $2^{32}$ | 1024 | 2.1075 [2.0115, 2.2102] | 1.4670 [1.4038, 1.5301] | **0.6961** [0.6604, 0.7311] | 4.441 | 2.152 | 3,369,040 | 4,064,975 |
| $2^{32}$ | 4096 | 2.2758 [2.1768, 2.3796] | 1.7118 [1.6365, 1.7863] | **0.7522** [0.7173, 0.7871] | 5.179 | 2.930 | 6,792,937 | 8,756,954 |
| $2^{36}$ | 256 | 1.9950 [1.9100, 2.0891] | 1.5120 [1.4441, 1.5798] | **0.7579** [0.7135, 0.8049] | 3.980 | 2.286 | 4,798,074 | 7,408,193 |
| $2^{36}$ | 1024 | 2.0698 [1.9774, 2.1628] | 1.6574 [1.5763, 1.7423] | **0.8008** [0.7582, 0.8448] | 4.284 | 2.747 | 13,121,647 | 16,774,378 |
| $2^{36}$ | 4096 | 2.1500 [2.0482, 2.2521] | 1.6543 [1.5826, 1.7265] | **0.7694** [0.7213, 0.8199] | 4.623 | 2.737 | 26,764,879 | 31,560,458 |

## Conclusion
**Supported.** Folding the centered precomputed DP table under negation ($\tilde{X} = \min(X, Q - X)$)
reduces per-instance query cost by **~20–30%** across all six $(N, T)$ cells (ratios `0.6961–0.8008`,
with every 95% CI upper bound $\le 0.8448 < 0.90$), reducing $\kappa$ from `1.995–2.276` to
`1.467–1.712` and $S T^2 / N$ from `3.98–5.18` to `2.15–2.93`. Precomputation cost is ~1.2–1.5x
higher for the negation table (due to cycle-escape checks and duplicate-DP filtering during build),
which amortizes over multiple targets.

## Pre-registration (2026-11-24): equal precomputation

Written before any tuning or held-out run of this study. Only a diagnostic on tuning-range
table seeds (880000..880004, never used for evaluation) ran first; it found that no build walk
is ever abandoned in a fruitless cycle, and that the negation table's extra precomputation is
duplicate walks (1.8 to 2.0 walks per stored DP against 1.46 to 1.49 for plain), because the
query-tuned negation table uses the plain walk length on half as many classes.

**Question.** The 2026-11-18 result compares tables of equal size $T$ (equal memory). The negation
table also used 1.2 to 1.5 times the precomputation. Does its per-query gain survive when the
plain arm gets the same precomputation?

**Arms** (all on $(\mathbb{Z}/Q, +)$, $Q = 2^{61}-1$, generator 7, 64 jumps, interval $[0, N)$):
- `P0` plain table, stop at $T$ distinct DPs (2026-11-18 build).
- `N0` negation table, stop at $T$ distinct DPs (2026-11-18 build). The treatment under test.
- `B` (primary) plain table with **equal precomputation, more entries**: built until it has spent
  exactly the precomputation ops of its paired `N0` table (same table index), keeping every DP.
  Its walk parameters come from the plain arm's own query-tuned curve: plain is tuned at sizes
  $T' \in T \times \{1, \sqrt2, 2, 2\sqrt2, 4\}$ (grid extended upward if needed), the mean tuned
  precomputation $P(T')$ is interpolated (log-log) to the `N0` tuning budget, and `B` uses the tuned
  configuration of the bracketing $T'$ whose $\log P$ is nearer. This is the operator's question:
  spend the negation table's extra precomputation on a bigger plain table built the usual way.
- `C` (secondary) plain table with **equal memory and equal precomputation**, spending the extra
  budget the Bernstein-Lange way: build until the paired `N0` budget is spent, then keep the $T$ DPs
  with the largest weight (total length of walks reaching the DP plus $4W$ per walk, BL 2012 Sec. 3).
- `D` (secondary) negation table with **equal memory and equal precomputation at the plain level**:
  built until it has spent the precomputation ops of its paired `P0` table, at most $T$ entries,
  walk parameters tuned under that budget. Tests whether the negation gain needs the extra budget.

**Tuning** (tuning seeds only; held-out seeds never touched): every arm is tuned by the same rule,
minimum mean query ops over 5 tuning tables (seeds 5000000..5000004) x 200 tuning secrets, configs
with any failed query excluded. Grid: dp bits $\in$ round$(\tfrac12\log_2(N/T_{\text{arm}})) + \{-2..2\}$,
mean jump $\in \tfrac{N}{8 \cdot 2^{dp}} \times \{\tfrac1{16}, \tfrac18, \tfrac14, \tfrac12, 1, 2\}$; if the winner
sits on a grid edge the grid is extended by one step on that side, repeatedly. The 2026-11-18 grid
was $\{\tfrac14, 1, 2\}$ and plain chose $\tfrac14$, its edge, in all six cells, so both `P0` and `N0` are
re-tuned on the wider grid (their configurations may differ from 2026-11-18). Tuning budgets for
`B`, `C`, `D` are the mean precomputation of the tuned `N0` (for `B`, `C`) or `P0` (for `D`) over the
5 tuning tables; in held-out runs each budget is the paired table's actual precomputation.

**Held-out evaluation.** Grid $N \in \{2^{32}, 2^{36}\}$, $T \in \{256, 1024, 4096\}$ (anchors). Per cell:
10 held-out tables per arm (seeds 7000000..7000009, same index across arms) x 100 held-out secrets
per table = 1,000 paired instances (secrets and query-walk seeds identical across arms; secret seed
2026112499, not used before). Query cap $100\sqrt{N/T} + 10^4$ ops; failed queries count their ops
and are reported. Every recovered scalar is checked by multiplication ($k \cdot 7 \bmod Q$ equals the
target) and against the known secret; the subgroup order is checked ($Q$ prime by deterministic
Miller-Rabin, generator nonzero, so its order is $Q > N$). Precomputation ops are reported per arm.

**Statistics.** Ratio of mean query ops (numerator arm over denominator arm). 95% intervals by a
two-stage bootstrap, 4,000 resamples: resample the 10 table indices, then the 100 instances within
each, with the same draws for both arms (pairing kept; table-to-table variance included, which the
single-table 2026-11-18 run left out). Break-even queries at equal memory:
$k^* = (\bar P_{N0} - \bar P_{P0}) / (\bar C_{P0} - \bar C_{N0})$, same bootstrap; above $k^*$ queries the
negation table has the lower total cost. For `B`, `C`, `D` the precomputation is equal by
construction, so the arm with the lower query cost wins at every $k$.

**Bars** (unchanged from 2026-11-18, applied per cell to each ratio):
- Supported: ratio $\le 0.80$ with upper 95% bound $< 0.90$.
- Refuted: ratio $\ge 0.90$ (point estimate).
- Otherwise inconclusive.

Primary ratio $R_B = \bar C_{N0} / \bar C_B$. The 20 to 30 percent claim **survives at equal precomputation**
if all six cells are Supported, is **refuted at equal precomputation** if the geometric mean of the six
$R_B$ is $\ge 0.90$, and is **partly supported** otherwise. Secondary ratios $R_C = \bar C_{N0} / \bar C_C$,
$R_D = \bar C_D / \bar C_{P0}$ and the equal-memory replication $R_A = \bar C_{N0} / \bar C_{P0}$ get the same
per-cell bars and are reported, but do not decide the primary verdict.

**Predictions** (from the 2026-11-18 numbers, written before running). Query cost scales like
$\sqrt{N/T}$ and, on a query-tuned curve, precomputation like $\sqrt{NT}$, so matching a 1.2 to 1.5x budget
gives `B` about 1.4 to 2.3 times as many entries and $R_B \approx$ ratio x budget ratio $\approx 0.84$ to $1.21$:
expect Refuted or inconclusive in most cells. `C`: BL 2012 Table 4.2 needs about 2.5x
precomputation for a 20 percent query gain from selection, so with 1.2 to 1.5x expect $R_C$ about
0.80 to 0.90. `D`: a negation table walking $\sqrt2$ shorter has the plain arm's coverage at about
0.71x its precomputation, so expect $R_D \approx 0.70$ to $0.80$ (Supported).

## Prior art (2026-11-24)

Read in full: Bernstein and Lange, "Computing small discrete logarithms faster", INDOCRYPT 2012,
version dated 2012-09-19 (`https://cr.yp.to/dlog/cuberoot-20120919.pdf`; the ePrint 2012/458 PDF
returned 403). Findings, by section:
- **No negation anywhere.** The text never mentions the negation map, automorphisms or equivalence
  classes (full-text search for negat, automorph, equivalence, class, inver finds only unrelated
  words). Tables come from base-g r-adding walks (Sec. 3, "The basic algorithm"); the interval
  version spreads tame walks over the interval and stops each at its first DP (Sec. 3, "Adapting
  the method to a small interval"), which is the design of this route's plain arm.
- **Their lever for extra precomputation is selection, not symmetry.** Generate 2T to 1000T DPs and
  keep the T with most ancestors, estimated by total walk length plus 4W per walk (Sec. 3,
  "Choosing the most useful distinguished points"). For intervals of length 2^48 with W = 2^19
  (Sec. 4, Table 4.2) the query costs about 2.10 to 2.32 sqrt(l/T) with no selection, 1.63 to 1.67
  from a 2T pool and 1.44 to 1.53 from an 8T pool, at precomputation of about 0.86 to 1.41, 2.0 to
  3.6 and 15.5 to 36.7 sqrt(lT). Headline (abstract, Sec. 4): 1.93 l^(1/3) per interval query with
  T = l^(1/3), after 1.21 l^(2/3) precomputation.
- **They frame the same trade-off this study tests.** Setup grows like sqrt(lT) and each query
  shrinks like sqrt(l/T); the setup cost "becomes negligible as the number of targets handled
  grows past T" (Sec. 3). Sec. 4 (Figure 4.3) adds that tuning the walk length for the cheapest
  query at fixed pool size is not the best precomputation-versus-query trade-off.

Later work checked (full text where reachable):
- Negation map in rho, no tables: Wiener-Zuccherato (SAC 1998), Gallant-Lambert-Vanstone (Math.
  Comp. 2000), Bos-Kleinjung-Lenstra (ANTS 2010, best speedup 1.29 in their setting),
  Bernstein-Lange-Schwabe (PKC 2011, fruitless-cycle handling, close to sqrt 2).
- Negation for intervals, no tables: Galbraith-Ruprai (PKC 2010) shift the interval to
  [-N/2, N/2] and run Gaudry-Schost on classes {u, u^-1}; the hub's `kangaroo-n` route reproduced it.
- Bernstein-Lange, "Non-uniform cracks in the concrete" (ASIACRYPT 2013, cr.yp.to version
  2013-09-14): precomputation as advice; no negation or equivalence classes in the text.
- Hong-Lee, "Analysis of possible pre-computation aided DLP solving algorithms" (J. Korean Math.
  Soc. 52, 2015): surveys DP tables (Lee-Cheon-Hong 2011, BL 2012) and adds Hellman-matrix
  variants; no negation. Galbraith's CRYPTREC review of EdDSA (2020, Sec. 4.5) on
  precomputation and multiple instances: no equivalence classes. Chatzigiannis-Chalkias-Nikolaenko
  (ESORICS DPM/CBT 2021): baby-step giant-step lookup tables for decryption, cites BL 2012, no
  negation.
- Software: RCKangaroo by RetiredCoder (GPLv3, `github.com/RetiredC/RCKangaroo`, "-tames" since
  v3.0) runs a symmetric kangaroo (negation classes, the SOTA method this hub reproduced in
  `kangaroo-n`) and can save its tame DPs to a file and reload them to solve later keys in the
  same range. DPs are keyed by x-coordinate, which negation does not change, and the collision
  check tries both signs (`RCKangaroo.cpp`, `Collision_SOTA`). The README says reloaded tames
  lower K but gives no measured gain and no precomputation accounting.

**Verdict: partly known.** Negation classes and precomputed DP tables are each standard, and
public puzzle-solving software already combines them (RCKangaroo tames, a full kangaroo DP store
rather than a BL-style table). No paper found measures negation inside a BL-style table, the
size of the gain, or its precomputation cost; the expected factor (a negation table is a BL table
on N/2 classes, so sqrt 2) is an easy consequence of the two known ingredients.
