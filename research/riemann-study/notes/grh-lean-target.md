# grh-lean-target: GRH as a Lean hypothesis, and how far the least non-residue bound gets

Progress: DONE as a partial result. The hypothesis is stated, and the bound is reduced in Lean to one named analytic input that is not derived from GRH. Written 2026-11-28 on branch `claude/grh-lean-target-f74d26`. Not pushed, not merged.

## Summary for the operator

The generalized Riemann hypothesis (GRH) says that a family of functions, the Dirichlet L-functions (each one encodes how primes fall into residue classes mod some number N), have all their interesting zeros on one vertical line, real part 1/2. The target was to state GRH in Lean as a hypothesis and use it to prove that the smallest number that is not a square mod an odd prime p (a quadratic non-residue) is at most C times (log p) squared. I got half of this. In Lean I stated GRH as a hypothesis using the exact text of Alpoge's statements, and proved that the bound on the least non-residue follows from one explicit prime-sum estimate (the "Riesz-mean bound" below). I did not prove that GRH implies that estimate: that needs an analytic tool (the explicit formula, which turns a prime sum into a sum over zeros) that Mathlib does not have. So the end-to-end claim "GRH implies the bound" is not proved here; the two halves are.

## Where things are

- `CalcTheory/GRH.lean`: the hypothesis (about 60 lines). Imported by the root.
- `CalcTheory/LeastNonResidue.lean`: the reduction (about 250 lines). Imported by the root.
- `scripts/lean-check` passes: 32 statements proved, 0 open (was 31 before this branch). The two main theorems use only `propext`, `Classical.choice`, `Quot.sound` (`#print axioms`). No `sorry`, no `axiom`.

## What is what (labels: PROVED-LEAN, PROVED-FROM, QUOTED, ASSUMED)

1. **GRH as a hypothesis (QUOTED text, defined in Lean).** `CalcTheory.GRH.GRHDirichlet := DirichletLNonvanishingRightOfHalf ∧ DirichletLZerosOnLine`. The four underlying definitions (`RiemannZetaZerosOnLine`, `DirichletLNonvanishingRightOfHalf`, `DirichletLZerosOnLine`, `PrimitiveDirichletLZerosOnLine`) are copied verbatim from `src/Statements.lean` of the community Lean copy (commit 91b27353), read by text search only. They are `def ... : Prop`, never axioms. Whether Alpoge's proof of them is correct is not decided here; the project treats them as assumed.
2. **Two small facts about the hypothesis (PROVED-LEAN).** `GRHDirichlet.primitive`: the all-character statement gives the primitive-character statement. `riemannZetaZerosOnLine_iff`: Alpoge's zeta statement is Mathlib's `RiemannHypothesis`, by unfolding (`Iff.rfl`).
3. **The assumed analytic input (ASSUMED, stated as a Prop).** `GRHRieszMeanBound`: there is a constant C such that for every prime p, every nontrivial Dirichlet character χ mod p and every natural x, the smoothed prime sum `|Σ_{n<x} Λ(n)(x-n)χ(n)|` is at most `C x^(3/2) log p` (Λ is the von Mangoldt function, which is log q on prime powers q^k and 0 elsewhere). This is the textbook consequence of GRH obtained from the explicit formula (Davenport, Multiplicative Number Theory, ch. 19-20, integrated once; Bach 1990). I wrote the shape from memory of that method, not from a re-read of the source, so the exact form (powers of x, the log p factor, all x ≥ 1) is my reconstruction. Numerical sanity check only (not evidence of truth for all p): for primes 3 ≤ p < 1500 and x ≤ 6000 the ratio `|S|/(x^(3/2) log p)` never exceeded 0.42 (script in the session scratchpad, not committed).
4. **The missing link (stated, not proved).** `GRHImpliesRieszMeanBound := GRHDirichlet → GRHRieszMeanBound`. Nothing proves or assumes it; it is a proposition only.
5. **The reduction (PROVED-LEAN).** `least_nonresidue_le_of_rieszMeanBound`: from `GRHRieszMeanBound`, there is K such that every odd prime p has a positive integer n, non-square mod p, with `n ≤ K (log p)^2`. So the least non-residue is bounded by that. The audited pair is `CalcTheory.Statements.least_nonresidue_of_riesz_mean_bound` and `CalcTheory.Proofs.least_nonresidue_of_riesz_mean_bound`. Combined with item 4 it would give the target; item 4 is what is missing.

How the reduction goes: take the least non-residue m. Every n with 0 < n < m is a square mod p, so the Legendre character is 1 on all of them and the smoothed sum equals the plain sum `Σ_{n<m} Λ(n)(m-n)`, which does not depend on p. Mathlib's Chebyshev bound `ψ(n) ≥ n log 2` for n ≥ 7 (`Chebyshev.psi_ge_of_seven_le`) gives that sum at least `(log 2 / 8) m^2` for m ≥ 14. Against the assumed upper bound `C m^(3/2) log p` this forces `√m ≤ (8C / log 2) log p`, so `m ≤ (8C/log 2)^2 (log p)^2`. For m < 14 the bound holds trivially since `log p > 1`. The constant is `K = max 13 ((8C/log 2)^2)`, not optimised.

## What is missing (exactly)

Item 4. Proving `GRHDirichlet → GRHRieszMeanBound` needs, in order: (a) the explicit formula expressing `Σ Λ(n)χ(n)(x-n)` as `-Σ_ρ x^(ρ+1)/(ρ(ρ+1))` plus terms from the trivial zeros and from `L'/L(0, χ)`; (b) the Hadamard product (or an equivalent partial-fraction expansion of `L'/L`) for `L(s, χ)`, which needs that it is an entire function of order 1 with bounds; (c) the estimate `Σ_ρ 1/|ρ|^2 ≪ log p` over the zeros, from the functional equation and Stirling-type bounds on Gamma; (d) the bound on `L'/L(0, χ)`; (e) a contour-integral (Perron-type) inversion to pass from the Dirichlet series to the prime sum, with the error terms tracked.

What Mathlib has toward that (checked by file listing and `grep` in the local copy at `.lake/packages/mathlib`, this toolchain, Lean v4.36.0): the L-function `DirichletCharacter.LFunction` with analytic continuation; the functional equation for primitive characters (`IsPrimitive.completedLFunction_one_sub`); the Chebyshev function and the prime number theorem in `Chebyshev.lean` and `WeakPNT.lean`; Jensen's formula (`Analysis/Complex/JensenFormula.lean`), the usual first step toward zero counting. What I found no trace of: Hadamard factorization, any explicit formula, Perron's formula, zero-counting functions for L-functions. These are "not found by grep", so treat as strong evidence, not as a guarantee.

Realistic size of item 4: this is the main content of a graduate course in analytic number theory, and a research-level Lean project of its own (weeks to months, not hours). I did not attempt it.

## Other limits to keep in mind

- This is conditional on two things the repo does not prove: Alpoge's proof (for `GRHDirichlet`) and the explicit-formula step (for the Riesz-mean bound). The Lean theorem is unconditional only in the sense that it takes `GRHRieszMeanBound` as a hypothesis.
- The existence of a non-residue below p and the identification of the Legendre symbol with a Dirichlet character mod p are proved in Lean, with Mathlib's `quadraticChar`.
- The constant K is existential and not explicit. Bach's explicit bound (`2 (log p)^2`) is not reproduced.
- Not done: any of the other consequences in `grh-consequences.md` (Miller's test, least prime in a progression, class groups). The same missing link blocks all of them.
- Not touched: `riemann-study/` apart from this note; `SESSION_LOG.md`, `DECISIONS.md` and the roadmap (hub bookkeeping is the management session's job under the repo rules).

## Reproduce

```bash
scripts/lean-check
```

Expected last lines: `audit of 'CalcTheory': 32 proved, 0 open`, `9 passed, 0 failed`, `lean-check: OK`. In a fresh worktree first run `mkdir .lake && ln -s <main checkout>/.lake/packages .lake/packages` so Mathlib is not rebuilt.
