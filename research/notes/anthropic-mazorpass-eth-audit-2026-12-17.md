# Audit: the Anthropic and Mazor-Pass ETH refutations, and what they do not give the ECDLP chain

Date: 2026-12-17. Third and last item from
`research_notes/ecdlp-counting-engine-coverage-2026-12-17.md`, which recorded the
Anthropic refutation as a genuine gap and ECCC 2026/347 as unreachable. The operator
supplied the ECCC report directly, so both are now covered.

Plain summary first. There are three separate claimed proofs that the Exponential Time
Hypothesis is false: OpenAI's, Anthropic's, and one by Mazor and Pass. Anthropic's is the
strongest in verification terms, because it carries a Lean 4 proof that a machine checks
down to three standard axioms, re-checked by a second independent kernel. That sounds like
it should settle the question the 18 November review left open, which was whether the
counting engine behind the Bochum elliptic-curve result is real. It does not. Anthropic's
formal statement is about counting the satisfying assignments of Boolean formulas, and the
Bochum reduction explicitly cannot use that form; it needs a general statement about
contracting tensor networks, which Anthropic never formalized. Mazor and Pass do not use
tensor networks at all. So after three refutations, one of them machine-checked, the exact
statement the elliptic-curve result consumes is still certified by nobody.

## 1. Sources, pinned

- **Anthropic.** Claude (Anthropic), "A 2^o(n) Time Algorithm for 3-SAT". Paper
  `Hexagon:2610.00577v1`, dated 2026-10-26, posted 2026-10-27 (identifier and dates as
  cited by Mazor and Pass; hexagonmath.org returns HTTP 200 for it). Lean formalization in
  `github.com/anthropics/formal-math`, directory `eth/`, added at commit
  `16a5ce41304fcdaea4e0be7c132e1c361dc26da5`, 2026-10-27T03:07:21Z. Apache-2.0, copyright
  2026 Anthropic PBC. Toolchain `leanprover/lean4:v4.33.1` with matching Mathlib.
  Files read in full: `README.md`, `NOTICE`, `MainResults.lean`, `comparator.json`,
  `lean-toolchain`. Not fetched: `paper.pdf`, `proof/`, `scripts/`, `Challenge.lean`,
  `Solution.lean`.
- **Mazor and Pass.** Noam Mazor (New York University) and Rafael Pass (Cornell Tech,
  Technion, Tel Aviv University), "Counting from Geographic Information Retrieval: An
  Elementary Refutation of ETH", ECCC Report No. 347 (2026), dated 2026-11-25, 18 pages.
  Supplied by the operator as a local PDF after eccc.weizmann.ac.il was unreachable from
  here on 2026-12-17. Converted with `pdftotext`; note that `pdftotext -layout` silently
  truncates this file after page 2, and the plain mode was used instead.
- **OpenAI**, for comparison: manuscript 378 of the `openai-math` clone, as read in
  `research_notes/subexponential-ecdl-review-2026-11-18.md`. Not reopened this session.

The local `openai-math` clone contains no mention of Anthropic, so the two releases do not
cite each other there. Mazor and Pass cite both, as `[Ope26, Cla26]`, and present their work
as an alternative proof of the same theorem rather than a correction of either.

## 2. What Anthropic actually formalized, and why it does not reach the ECDLP chain

This is the decisive finding of the audit.

`eth/MainResults.lean` is a statements-only file: it imports Mathlib, contains no proofs, and
is deliberately kept short so a human can check that it says what the paper says. The repo is
explicit that no machine checks that correspondence. Two definitions are the claims:

- `ETHIsFalse`, that `¬ (0 < s 3)`, where `s k` is the infimum of δ ≥ 0 such that some
  deterministic machine decides k-SAT in time O(2^(δn)), on Mathlib's `Turing.FinTM2`.
- `MainTheorem`, which asserts one machine `M` with finite stack alphabets and one constant
  `C`, both fixed before `k` and the formula, such that for every `k >= 1`, `n >= 4`, and
  every k-CNF `φ` on `x_0 … x_{n-1}` with `m >= 2` clauses, no clause repeated and every
  variable occurring, `M` outputs the number of satisfying assignments within

      2^(C * min{ k*m/sqrt(log m),  k^2*n*log(log n)/sqrt(log n) })   steps, log = log2.

`PrintAxioms` reports both depending only on `propext`, `Classical.choice` and `Quot.sound`,
and `comparator.json` enables the `nanoda` second kernel over those two theorem names. On the
repo's own account this is a genuine kernel-level verification, and that is more than OpenAI's
release offers.

**But `MainTheorem` quantifies over k-CNF formulas and nothing else.** It is a #k-SAT
counting bound. It states no theorem about contracting a general Boolean tensor network.

Section 2 of the 18 November review established why that is fatal for the ECDLP chain: the
Bochum reduction "needs this general form, not the k-SAT corollary", because encoding the
discrete logarithm as SAT gives `n = O(b^2 log b)` variables and a bound of
`2^(O(b^2 ...))`, which is not subexponential in `b`. A counting bound for k-CNFs, however
well verified, cannot be substituted into that reduction. So Anthropic's Lean proof leaves the
review's gap exactly where it was: the review recorded that OpenAI's Theorem D.1 "has no Lean
statement (the Lean work covers only the weaker k-SAT counting bound)", and Anthropic's Lean
work covers only a k-SAT counting bound too, by a different route and with a better
verification story.

One qualification in Anthropic's favour, which does not change the conclusion. The README's
"condensed form" of the key idea is a general tensor-network statement: writing
`2^(e(K)*K^2*λ)*poly(λ)` for the time to contract networks on `K_K` with λ bits per edge and
arbitrary node tensors, it asserts `e(9K^16) <= 0.9*e(K) + O(1/K)`, proved by putting nodes on
a grid and using `SWAP = I − 2*singlet` per bit. So the underlying method is about general
tensor contraction, and its recursion (a 0.9 contraction factor with blow-up `9K^16`) is
structurally unlike OpenAI's Appendix D recursion (64 groups, `epsilon = 2^-17`). The machinery
may well generalize. What is formalized does not, and the README itself says the condensed
description rederives only `O(2^(δn))` for 3-SAT, not even the sharper bounds of the paper.

## 3. What Mazor and Pass prove

Theorem 1: for every constant `ε > 0`, #3SAT with 3-bounded occurrences can be computed in
time `2^(εN) poly(N)`. Corollary 11 extends this to counting by clauses, Lemma 10 being the
standard reduction to bounded occurrences with `N <= 3m`; Corollary 12 then gets ETH is false
via the Impagliazzo-Paturi-Zane sparsification lemma. They attribute Theorem 1 itself to
`[Ope26, Cla26]` and present an alternative proof of it.

Their engine is a new primitive they call geographic information retrieval: given a request
pattern fixed in advance, assign addresses to readers and database entries so entries are well
spread along each axis, then preprocess the database into a short public hint that lets a reader
recover a distant entry by reading only entries near its own address. Theorem 6 gives a 2-local
`(δ, g, u)`-GIR for any degree-3 bipartite graph, with `u` depending on `δ` and `g`. The
references are to index coding with side information and to minrank and the Lovasz theta
function, not to tensor contraction.

Two consequences for this hub. First, **a search of the extracted text finds no occurrence of
"tensor" anywhere in the 18 pages.** Their proof is tensor-free, so it supplies no substitute
for Theorem D.1 either; the ECDLP reduction cannot consume it at all. Second, their bound is of
the form "for every constant `ε > 0`, time `2^(εN)`", with `u` in Theorem 6 obtained from `δ`
and `g` without an explicit bound. That form carries no rate function, so unlike OpenAI's
`2^(O(n log log n / sqrt(log n)))` there is no exponent to compare against Pollard rho and no
crossover can be computed from it even in principle.

Their AI statement records that OpenAI ChatGPT (Astra) was used extensively to study the two
prior manuscripts and explore constructions, with the main ideas attributed to the authors.

## 4. The constant in Anthropic's formalized bound

> **Superseded in part, 2026-12-17.** The constant was extracted later the same day; see
> `research_notes/anthropic-constant-extraction-2026-12-17.md`. The paper's own analysis puts
> the crossover at `log2 m >= 8046` for `k = 3`, `r = 1`, implying an effective constant of
> about 25 to 30. The `C = 1` rows below are arithmetically correct as sensitivity analysis but
> unattainable for this paper, and the remark that the bound "would bite above about 512
> clauses" is withdrawn. The structural conclusion of this note is unaffected.

`MainTheorem`'s `C` is existentially quantified and never given, which is the same weakness
Dias and Lima documented for OpenAI (see `research_notes/dias-lima-constants-audit-2026-12-17.md`).
This session did not extract it; `paper.pdf` and `proof/` were not read. What follows is
sensitivity analysis only, in their style, against brute force `2^n` at `k = 3`.
Script: `research_notes/anthropic_eth_constant_2026_12_17.py`.

Variable branch, `C*k^2*n*log(log n)/sqrt(log n) < n`:

| `C` | `log2 n` needed | `n` has about |
|---|---|---|
| 1 | 1.58e4 | 4,740 digits |
| 2 | 8.73e4 | 2.63e4 digits |
| 3 | 2.32e5 | 6.97e4 digits |
| 10 | 3.88e6 | 1.17e6 digits |

Clause branch, `C*k*m/sqrt(log m) < n` with `m = alpha*n`, which needs `log2 m > (C*k*alpha)^2`:

| `C` | `alpha` | `log2 m` needed | `m` has about |
|---|---|---|---|
| 1 | 1 | 9 | 2.7 digits |
| 2 | 1 | 36 | 10.8 digits |
| 3 | 1 | 81 | 24.4 digits |
| 10 | 1 | 900 | 271 digits |
| 1 | 4.26 | 163 | 49.2 digits |
| 10 | 4.26 | 1.63e4 | 4,917 digits |

The asymmetry is the point. Anthropic's bound takes the minimum of two branches, and the
clause branch is far less sensitive to `C` than the variable branch. For a 3-CNF with
3-bounded occurrences, three literals per clause gives `alpha = m/n <= 1`, so the clause
branch is the operative one. (The `C = 1` reading of that row is withdrawn: see the note at
the head of this section. The paper's own figure is `log2 m >= 8046`, still far below OpenAI's
certified requirement of `log2(n+m) > 1.03e9`.)

Three cautions on that comparison, all of which cut the same way. It is a sensitivity
analysis of an unextracted constant, not an extraction, so it says what `C` would cost and
not what `C` is. The comparison is against `2^n` brute force, not against the best known
#3-SAT algorithms, which are much faster and, as Dias and Lima note, would push every entry
further out. And it says nothing about the ECDLP chain, which cannot use this statement
whatever its constant turns out to be.

## 5. What this changes in the 2026-11-18 review

Nothing in the verdict, and one thing in its reasoning.

The review's closing advice was to wait for "the Impagliazzo, Paturi and Williams group
[to report] on Appendix D or a Lean statement of Theorem D.1 [to appear] in the openai/math
clone". The second condition can now be sharpened: a Lean statement of a #k-SAT counting
bound exists, kernel-verified with a second kernel, and it is not Theorem D.1 and does not
substitute for it. The condition should be restated as a Lean statement, from anyone, of a
general Boolean tensor network contraction. No such statement exists in any of the three
releases.

The stronger reading, worth recording because it is counterintuitive: the credibility of
"ETH is false" and the credibility of the Bochum ECDLP speedup are close to independent. ETH
could be false, with a machine-checked proof, and the elliptic-curve result still rest on an
uncertified theorem, because the three refutations prove the ETH-relevant statement by three
different routes and only one of them even passes through the general contraction the ECDLP
reduction needs. Counting more refutations does not strengthen the ECDLP chain.

The 2026-11-18 verdict stands, now for a third reason alongside the missing Lean statement
and Dias-Lima's constants. All route priorities unchanged. At `b = 256` nothing moves.

## 6. What was not checked

- Anthropic's `paper.pdf`, `proof/`, `scripts/`, `Challenge.lean` and `Solution.lean` were not
  fetched. No `lake build` was run, no axiom print reproduced, and Comparator and `nanoda`
  were not executed. The kernel-verification claims in section 2 are the repository's own,
  read from its README, not reproduced here; the repo states the build takes about 8 minutes
  on 24 virtual CPUs and peaks near 7 GB, which this machine's current memory state does not
  comfortably allow.
- The correspondence between `MainResults.lean` and Anthropic's paper was not checked, which
  is exactly the check the repository says no machine performs. My reading that `MainTheorem`
  is k-CNF-only rests on the Lean statement itself, which is unambiguous on that point, and
  not on the paper.
- `Hexagon:2610.00577v1` resolves (HTTP 200) but the paper behind it was not read. Its date
  and identifier are as Mazor and Pass cite them.
- Mazor and Pass: read Theorem 1, Theorem 6, Definitions 5 and 7, Theorem 8, Lemma 10,
  Corollaries 11 and 12, Lemma 13, the abstract, the introduction and the references. The
  proofs in Sections 3 to 5, which are the substance of the GIR construction, were not
  audited. The "no tensor" finding is from a text search of the extracted PDF, so it would
  miss the concept under another name.
- The constant `C` was not extracted from either Anthropic or Mazor and Pass. For Mazor and
  Pass there is no rate to extract.
- OpenAI's manuscript was not reopened; claims about it here come from the 2026-11-18 review.
- No Lean build, no `bochum-btn` execution, no change to any experiment registry entry.
