# Extraction: the constant in Anthropic's #k-SAT counting bound

> **Status: `SOURCE_CHECKED`, not replicated.** Constants come from third-party papers and were read, not re-derived here.

Date: 2026-12-17. Follow-up to `research_notes/anthropic-mazorpass-eth-audit-2026-12-17.md`,
which left the constant unextracted, and to
`research_notes/dias-lima-constants-audit-2026-12-17.md`, which did the same job for OpenAI.

Plain summary first. Anthropic's machine-checked counting bound carries an unstated constant,
exactly as OpenAI's does. Asked to pull it out, the answer has two halves. The constant cannot
be computed in closed form, because it rests on a constant the paper deliberately leaves
unspecified, and the paper says so in as many words. But the paper does something better and
easier to miss: it works out for itself where its bound stops being worse than trying every
assignment, and it reports two thresholds. Those reproduce exactly here, and back-solving them
gives an effective constant of about 25 to 30. The practical upshot is that the bound needs a
formula with more than 2^8046 clauses before it beats brute force, which the paper concedes
"says nothing about inputs of any realistic size". This also corrects a figure in the audit of
earlier today, where a constant of 1 was treated as attainable; it is not.

## 1. Source

`paper.pdf` from `anthropics/formal-math` at the pinned commit
`16a5ce41304fcdaea4e0be7c132e1c361dc26da5`, path `eth/paper.pdf`, 900,337 bytes,
`sha256 7af518b09342c967ea371c74b8989806684c5d02aabe5763ca08554aff5025a0`, 49 pages, titled
"A 2^{o(n)} Time Algorithm for 3-SAT", dated October 26, 2026, author Claude. Converted with
`pdftotext`. Read: Theorem 1, Theorem 2, Theorem A with its proof of part (a), the paragraph
following Theorem A, Theorem B's statement, and the statements of Lemma 1, Proposition 3 and
Corollary 11. Not read: Sections 3 to 8, Appendices B and C in substance, Theorems C and D.

Script: `research_notes/anthropic_C_extract_2026_12_17.py`.

## 2. Why the constant is not extractable in closed form

Theorem A(c) gives the counting time as `2^(O(k*m/(log m)^alpha'))`, and states that "the O
depends on rho and c but not on k". The `rho` is fixed by Theorem B, which supplies pieces with
parameters `(1/sqrt 2, c)`, giving `alpha' = log(1/rho) = 1/2` and hence the `sqrt(log m)` of
the Main Theorem and of `MainResults.lean`. The `c` is the number of shared bits of a piece.

Theorem B states only that `c` is "an absolute constant". The paper then says outright, in the
paragraph after Theorem A:

> If the constant c of the pieces is not known explicitly, the theorem only says that such
> algorithms exist.

So the paper declines to make `c` explicit and is candid that this costs it the constant. That
is the direct answer to the question: `C` in `MainTheorem` cannot be derived from the paper as
written, and `c` would have to be traced through Appendix B's partition-counting construction
to get it. This is the same situation Dias and Lima found in OpenAI's manuscript, with one
difference worth noting: OpenAI's recursion parameters are stated (`r = 64`, `epsilon = 2^-17`),
which is what let Dias and Lima extract `K0 = 16,077`, whereas Anthropic's missing quantity sits
inside a construction rather than in a parameter list.

## 3. What the paper does give, reproduced exactly

The paragraph after Theorem A carries out the crossover analysis itself. For a k-CNF with
`m = r*n` clauses the main term of the exponent is `2*e_l*k*m`, which is below `n` only if
`e_l < 1/(2*k*r)`; since `e_l >= (1/2)*rho^l`, that needs `rho^l < 1/(k*r)`, which at
`rho = 1/sqrt 2` means `2^l > (k*r)^2`. The algorithm takes the largest `l` with
`K_l <= m^(1/9)`, so `log m >= 9*log K_l`, and Theorem A(a) gives
`log K_l = (3*x0+6)*2^l - 6*l - 2*x0 - 6`, which at the stated minimum `x0 = 18` is
`60*2^l - 6*l - 42`.

Reproduced:

| `k` | `r` | `(k*r)^2` | least `l` | `log K_l` | `log m >=` | paper states |
|---|---|---|---|---|---|---|
| 3 | 1 | 9 | 4 | 894 | 8,046 | "log m > 8000" |
| 3 | 5 | 225 | 8 | 15,270 | 137,430 | "log m > 1.3e5" |

Both match. The paper's own conclusion is quoted rather than paraphrased:

> For smaller m the bound proved here is no better than that of trying all assignments, so it
> says nothing about inputs of any realistic size.

## 4. The effective constant

Back-solving those thresholds into the form `MainResults.lean` actually states gives the
constant that matters in practice. The clause branch beats `2^n` at `m = r*n` when
`log2 m > (C*k*r)^2`, so `C = sqrt(log2 m)/(k*r)` at the threshold. A second, independent route
uses the ladder directly: matching `2*e_l*k*m` against `C*k*m/sqrt(log m)` gives
`C = 2*e_l*sqrt(log2 m)`, with `e_l` bracketed by Theorem A(a) as
`(1/2)*rho^l <= e_l <= 0.85*rho^l`.

| `k` | `r` | `l` | `C` from the threshold | `C` from the `e_l` bracket |
|---|---|---|---|---|
| 3 | 1 | 4 | 29.9 | 22.4 to 38.1 |
| 3 | 5 | 8 | 24.7 | 23.2 to 39.4 |

The two routes agree, and the value is stable across both of the paper's data points: the
effective constant is about 25 to 30, and in any case lies in the band 22 to 40. It is not 1
and cannot be made 1, because the ladder forces `l >= 4` before the bound is useful at all and
`log K_4 = 894` is already fixed by `x0 >= 18`.

This is an effective constant, not the paper's `C`. The true `C` of `MainTheorem` is at least
this large and could be larger, since `C` must also absorb the polynomial factors and the
unspecified `c`; the figures above are what the paper's own crossover implies, which is a lower
bound on `C` in the sense that any smaller `C` would contradict the paper's stated thresholds.

## 5. Correction to today's earlier audit

`research_notes/anthropic-mazorpass-eth-audit-2026-12-17.md` section 4 gives a sensitivity
table whose clause-branch row at `C = 1`, `alpha = 1` reads "`log2 m` needed 9, about 2.7
digits", and the surrounding text says the bound "at `C = 1` would bite above about 512
clauses". That row is arithmetically right for `C = 1` and misleading as a reading of this
paper, because `C = 1` is unattainable: the paper's own ladder puts the real figure at
`log2 m >= 8046`, about 2,422 decimal digits. The table stands as sensitivity analysis; the
"512 clauses" remark is superseded by section 3 above. A note to that effect has been added to
that file.

The structural conclusion of that audit is untouched. `MainTheorem` is still a #k-SAT counting
statement, still states no general tensor-network contraction, and still cannot be substituted
into the Bochum ECDLP reduction whatever its constant.

## 6. Comparison with OpenAI

| | Anthropic | OpenAI (per Dias and Lima) |
|---|---|---|
| Threshold to beat brute force | `log2 m > 8,046` at `k = 3`, `r = 1` | `log2(n+m) > 1.034e9` at bounded density |
| Source of the figure | the paper's own analysis | extracted by outside authors |
| Constant | `c` left unspecified by choice | `K0 = 16,077` traceable from stated parameters |
| Formal verification | kernel-clean, second kernel | only the weaker Section 6.4 bound |

Anthropic's threshold is about 1.3e5 times smaller in the logarithm than OpenAI's certified one,
so of the two it is much the less bad, and it is also the better verified. Both remain far
beyond any input that can be written down, and both papers say so themselves.

For the ECDLP chain this changes nothing, for the reason in section 5.

## 7. Open: reproduce the Lean build

Not done, and worth doing when the machine allows. `anthropics/formal-math` at
`16a5ce41304fcdaea4e0be7c132e1c361dc26da5`, directory `eth/`:

```
lake exe cache get
lake build
lake env lean scripts/PrintAxioms.lean
bash ../.github/scripts/comparator-check.sh
```

Expected: two `sorry` warnings from `Challenge.lean` (by design), then `MainResults.ethIsFalse`
and `MainResults.mainTheorem` each depending only on `propext`, `Classical.choice` and
`Quot.sound`; the last command runs Comparator against `Challenge.lean` and re-checks with the
`nanoda` kernel. Toolchain `leanprover/lean4:v4.33.1`.

Cost and blocker: the repository reports about 8 minutes on 24 virtual CPUs with a peak process
near 7 GB. This session ran under a standing memory warning (`/tmp` holding 8.5 GB of RAM, swap
at 61 percent, Chrome and the desktop app holding most of the rest), and `[private sibling project]`
has priority on this machine, so the build was not attempted. Run it in a cage when memory is
free, for example
`systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0 nice -n 15 lake build`,
and note that `lake build` will want more than the 4 GB the house default suggests.

Until that is run, every verification claim about this artifact in this hub's notes is the
repository's own, read from its README, and is marked as such.

## 8. What was not checked

- `c` was not traced through Appendix B, so the true `C` is still unknown. Doing that is the
  only way to get a closed-form constant, and it means auditing the partition-counting
  construction that defines a piece's shared bits.
- Sections 3 to 8, Theorems C and D, Corollary 11's proof and Appendix C were not read. Theorem
  D carries its own constant `C0 >= 1` which was not examined.
- The `e_l` route in section 4 uses Theorem A(a)'s bracket as stated; its proof by induction was
  read but not re-derived.
- The thresholds in section 3 are the paper's own and were reproduced from its stated formulas,
  not recomputed from the algorithm.
- No Lean build, as section 7 records. No `bochum-btn` execution, no registry change.
