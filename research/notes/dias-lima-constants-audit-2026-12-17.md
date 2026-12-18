# Audit: Dias and Lima on the constants in OpenAI's ETH refutation, against this hub's 2026-11-18 ECDLP crossover

> **Status: `SOURCE_CHECKED`, not replicated.** Constants come from third-party papers and were read, not re-derived here.

Date: 2026-12-17. Follow-up to `research_notes/ecdlp-counting-engine-coverage-2026-12-17.md`,
which identified this paper as the one real gap the pasted coverage audit surfaced.

Plain summary first. The 18 November review of the Bochum subexponential discrete-log
paper ended with an open item: the speed of the whole method rests on one constant that
OpenAI's manuscript never states, so the point where the method would overtake Pollard
rho could not be bounded. Dias and Lima extract that constant. It is about 16,077.
Substituting it into this hub's own crossover formula moves the most optimistic estimate
from a curve of 2^(2.0 billion) bits out to 2^(5.3 x 10^17) bits, a factor of 260 million
in the exponent. A second finding of theirs is worse for the method: one of the proof's
own parameter inequalities only holds once the network has 2^(2^85) edges, which forces
the curve past 2^(3.9 x 10^25) bits before the proof applies at all. So the open item is
closed, and it closes against the method. Nothing about secp256k1 or P-256 changes; the
18 November verdict was already "no", and it is now "no" with a number attached.

## 1. Source

Fabio Dias and Yvens Lima, "Limits and Constants of OpenAI's Claimed ETH Refutation",
arXiv:2611.00517v1, submitted 2026-10-31T01:12:06Z, primary category cs.CC. Fetched
2026-12-17 via the arXiv API and `arxiv.org/pdf/2611.00517v1`, 645,399 bytes, converted
with `pdftotext -layout` (one font warning, no content loss observed in the sections read).
Sections read in full: 4 ("How large must n be? The constants"), Appendix B.1, Remark B.1,
and the statement lines of Theorems 7.1, 8.1 and 8.3. Sections 3, 5, 6, 9 and 10 were
skimmed by heading only.

This is the second author pairing confirmed: the coverage note recorded "Fabio Dias and
co-author" from a partial API read. Both names are now confirmed.

## 2. What the paper actually establishes about Appendix D

Proposition 4.1 and its proof in Appendix B.1. The recursion of OpenAI's Theorem D.1 is
driven by explicit parameters that the manuscript does state: `s = n + m`,
`lambda = ceil(log2 s)`, `r = 64` groups, `epsilon = 2^-17`, and `u = floor(epsilon * lambda)`
retained valuation levels at the root. Tracing them gives a certified running time of at
least

    2^((K0 * M0 + s) / sqrt(lambda)),    K0 = 2*pi*sqrt(24 * 2^17) / ln 2

where `M0` is the edge count of the network. Reproduced here exactly:

| Quantity | Paper | Recomputed |
|---|---|---|
| `K0` | about 16,077 | 16,077.4 |
| `(2*K0)^2`, the bounded-density threshold on `log2(n+m)` | about 1.034e9 | 1.034e9 |
| 3-CNF coefficient at `alpha = 4.26` | 725,416 | 725,416 |
| `lambda` threshold for that 3-CNF | 5.26e11 | 5.262e11 |
| `C` in the `2^(Cn/sqrt(ln n))` form | about 6.0e5 | 6.039e5 |
| Remark B.1 `theta` factor `(1+pi^2)/(2*pi)` | about 1.7 | 1.730 |

Script: `research_notes/dias_lima_crossover_2026_12_17.py`.

Two qualifications the paper makes about its own extraction, both of which cut against the
method rather than for it. Remark B.1: the argument keeps only the root of the recursion,
the dominant term of `p_t` and the leaf charge, so it understates the certified bound; the
manuscript's own choice of `theta` gives a factor `1 + pi^2` in place of `2*pi`, about 1.73
times larger, and the deeper recursion levels add about 15 percent to the exponent by their
experiment E5. Separately, Section 4 reports that the root count is not mere slack: on small
cases the exact number of enumerated mode tuples is within 10 to 13 percent of the estimate
in the exponent, with the ratio rising toward 1.

## 3. Mapping onto this hub's crossover model, and what that mapping assumes

Section 3 of `research_notes/subexponential-ecdl-review-2026-11-18.md` charges each solver
call as `T(s) = 2^(K * s / sqrt(log2 s))` with `s = c*m*b` edges and `c` about 2,300 edges
per bit per point, measured from this hub's own `bochum-btn` implementation. `K` is the
review's name for "Theorem 2's unstated exponent constant".

Setting `K = K0` is the identification this audit rests on. It is defensible but not free,
and three things have to be said about it:

1. `K0` comes from the recursion parameters `r = 64`, `epsilon = 2^-17` and `u = floor(epsilon*lambda)`,
   which belong to Theorem D.1's recursion and not to the CNF encoding. The CNF-specific part
   of Proposition 4.1 is only the edge count `M0 = 12m - 6n`. So the constant transfers to a
   general network while the edge count is replaced by the ECDLP network's own, which is
   exactly what the review's `c*m*b` supplies. Dias and Lima do not themselves state a
   constant for Theorem D.1 on arbitrary networks, so this step is ours, not theirs.
2. The two cost forms put different quantities under the square root: the review uses
   `sqrt(log2 s)` with `s` the edge count, Dias and Lima use `sqrt(lambda)` with
   `lambda = ceil(log2(n+m))` the instance size, alongside `M0` edges. For the ECDLP network
   these differ by an additive term of about 14 inside the logarithm, which is negligible
   against the magnitudes below but is a genuine mismatch of definitions.
3. `K0` contains `2^17`, so it is not independent of the review's reading 1. The review used
   `epsilon = 2^-17` only as an activation gate, below which the engine does direct summation.
   Dias and Lima show the same parameter also multiplies the cost once the engine is active.
   That is the substance of what is new here: one parameter, two separate penalties, and the
   review had only charged the first.

The review also recorded the scaling rule that the crossover goes like `384*(K*c)^2` in
`log2(b)`. That rule is reproduced below and is what makes the substitution cheap.

## 4. Recomputed crossover

Conditions from review section 3, unchanged: the method beats rho when for some `m >= 2`,
`1/m + K*c*m/sqrt(log2(c*m*b)) < 1/2` and `3/m < 1/2` (Gaussian elimination) or `2/m < 1/2`
(sparse), subject to Lemma 11's range cap `m <= ceil((log2 b)^(1/4))`. Solved by bisection.

| Reading | `K` | Linear algebra | `log2(b)` at crossover | `m` |
|---|---|---|---|---|
| Review reading 2, optimistic | 1 | Gaussian | 2.032e9 | 7 |
| Review reading 2, optimistic | 1 | sparse | 1.469e9 | 5 |
| **With Dias-Lima `K0`** | **16,077** | **Gaussian** | **5.253e17** | **7** |
| **With Dias-Lima `K0`** | **16,077** | **sparse** | **3.798e17** | **5** |
| With `K0` and Remark B.1 corrections | 31,985 | Gaussian | 2.079e18 | 7 |

The first two rows reproduce the review's stated "about 2.0 * 10^9" and "about 1.5 * 10^9"
to three figures, which is an independent check that the review's arithmetic was right.
The scaling rule agrees: `384*(K0*2300)^2 = 5.251e17` against the bisected `5.253e17`.

So the constant alone costs a factor `K0^2 = 2.585e8` in `log2(b)`.

## 5. The binding constraint is not the constant

Remark B.1's last line is the sharper result. The parameter inequality `lambda^(4/5) <= u`
of (D.5), on which the precision estimate (D.11) rests, requires `lambda^(4/5) <= lambda/2^17`
at the root, that is `lambda >= 2^85`, that is `log2 s >= 2^85 = 3.869e25`.

With `s = c*m*b` and `c = 2300`, `m = 7`, this forces

    log2(b) >= 2^85 - log2(2300*7) = 3.8686e25

That is 7.4e7 times further out than the `K0` crossover of section 4, and it is a condition
for the proof to apply at all rather than a cost comparison. It therefore dominates every
reading in the review, including reading 1's `b >= 2^131058`.

Dias and Lima also independently confirm reading 1: their Proposition 4.1 states that the
root call is active only when `lambda >= 2^17`, that is `s >= 2^131072` edges, which is the
threshold the review derived from `epsilon = 2^-17`. Two independent readings of the same
manuscript agree on that gate.

## 6. What this changes in the 2026-11-18 review

Review section 3 closes: "The paper gives no constant for Theorem 2, so the crossover cannot
be bounded above." That sentence can now be retired, with one distinction kept.

What is now bounded is the crossover of the **certified** bound: the point beyond which the
proof as written establishes a speedup. That is `log2(b)` about 5.3e17 from the constant, and
`log2(b)` at least 3.9e25 before (D.5) holds. What remains unbounded is the **true**
crossover of the algorithm, which could be earlier if someone produces a better analysis;
Dias and Lima bound what the existing proof certifies, not what the algorithm does.

Nothing else in the review moves. The verdict stands verbatim, and the three readings in
section 3 are superseded in the direction the review expected rather than contradicted. No
recommendation in section 5 changes: the `bochum-btn` structural measurement is still the
only cheap follow-up, and the review's own advice to wait for the Impagliazzo, Paturi and
Williams group is now partly answered, since Dias and Lima are an outside group reporting on
Appendix D, though not that one and not a referee report.

For the hub's actual routes this is confirmatory and nothing more. At `b = 256` the method
was never in contention and still is not.

## 7. What was not checked

- Sections 3, 5, 6, 9 and 10 of the paper were skimmed by heading only. Theorems 7.1, 7.2,
  8.1 and 8.3 (the lower-bound half of the paper, on the clause-product scheme) were read as
  statements and not audited; they concern the interpolation route, not the tensor
  contraction the ECDLP chain uses.
- The paper's experiments E1 to E5 were not run, and its Appendix C code was not fetched or
  executed. The "about 15 percent" from deeper levels and the "10 to 13 percent" tuple-count
  agreement are the paper's measurements, taken on trust.
- OpenAI's manuscript was not reopened in this session. Every parameter attributed to it
  here (`r = 64`, `epsilon = 2^-17`, `u = floor(epsilon*lambda)`, (D.5), (D.11), (D.13)) is
  as Dias and Lima report it, cross-checked only against the 2026-11-18 review's own reading
  of Theorem D.1, which agrees on `epsilon = 2^-17` and the `2^131072` gate.
- The identification `K = K0` is this session's, with the three caveats in section 3. If the
  general-network constant for Theorem D.1 differs from the CNF-derived one, the section 4
  table scales as the square of the difference.
- No Lean build, no `bochum-btn` execution, and no remeasurement of `c = 2300`; that figure
  is taken from the 2026-11-18 review.
- The Bochum paper itself was not refetched, so its Theorem 2 was not reread to confirm that
  the review's `T(s)` form is the one it uses.
