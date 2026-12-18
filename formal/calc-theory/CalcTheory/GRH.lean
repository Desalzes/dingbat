import Mathlib.NumberTheory.LSeries.DirichletContinuation

/-!
# The generalized Riemann hypothesis for Dirichlet L-functions, as a hypothesis

Nothing in this file is proved about the truth of GRH. The statements below are
`def ... : Prop`: they are *propositions*, not axioms. A later theorem that needs GRH takes
`GRHDirichlet` as an explicit hypothesis, so its type shows exactly what it depends on.

The definitions `DirichletLNonvanishingRightOfHalf`, `DirichletLZerosOnLine`,
`PrimitiveDirichletLZerosOnLine` and `RiemannZetaZerosOnLine` are copied verbatim (apart from the
namespace) from `src/Statements.lean` of the community Lean copy of Alpoge's November 2026 proof
(commit 91b27353; the statement-only file `src/Challenge.lean` has identical text). Those are the
statements that proof claims to establish. Whether the proof stands is not decided here.

Plain-language reading. A Dirichlet character `χ` mod `N` is a multiplicative function on the
residues mod `N`; `L(χ, s)` is the Dirichlet series `∑ χ(n) n^(-s)`, continued to all `s`
(Mathlib: `DirichletCharacter.LFunction`). GRH says every zero with real part strictly between
0 and 1 has real part exactly 1/2.
-/

namespace CalcTheory.GRH

/-- Alpoge `Statements.lean`, verbatim: zeros of zeta other than the trivial ones and the pole lie
on the critical line. This is Mathlib's `RiemannHypothesis` unfolded. -/
def RiemannZetaZerosOnLine : Prop :=
  ∀ s : ℂ, riemannZeta s = 0 → (¬∃ n : ℕ, s = -2 * ((n : ℂ) + 1)) → s ≠ 1 → s.re = 1 / 2

/-- Alpoge `Statements.lean`, verbatim: every Dirichlet L-function (every modulus `N`, every
character `χ` mod `N`, primitive or not) is nonzero for `Re s > 1/2`, except the trivial
character at the pole `s = 1`. -/
def DirichletLNonvanishingRightOfHalf : Prop :=
  ∀ (N : ℕ) [NeZero N] (χ : DirichletCharacter ℂ N) (s : ℂ),
    1 / 2 < s.re → (χ ≠ 1 ∨ s ≠ 1) → DirichletCharacter.LFunction χ s ≠ 0

/-- Alpoge `Statements.lean`, verbatim: every zero of every Dirichlet L-function in the open
critical strip has real part `1/2`. -/
def DirichletLZerosOnLine : Prop :=
  ∀ (N : ℕ) [NeZero N] (χ : DirichletCharacter ℂ N) (s : ℂ),
    0 < s.re → s.re < 1 → DirichletCharacter.LFunction χ s = 0 → s.re = 1 / 2

/-- Alpoge `Statements.lean`, verbatim: the same for primitive characters only. -/
def PrimitiveDirichletLZerosOnLine : Prop :=
  ∀ (N : ℕ) [NeZero N] (χ : DirichletCharacter ℂ N), χ.IsPrimitive →
    ∀ s : ℂ, 0 < s.re → s.re < 1 → DirichletCharacter.LFunction χ s = 0 → s.re = 1 / 2

/-- **The hypothesis.** GRH for all Dirichlet L-functions, as two of Alpoge's statements together:
no zeros right of the half line, and all zeros in the open strip on the half line. This is a
proposition to be assumed, never an axiom of this project. -/
def GRHDirichlet : Prop :=
  DirichletLNonvanishingRightOfHalf ∧ DirichletLZerosOnLine

/-- The primitive-character form follows from the all-character form (a special case). -/
theorem GRHDirichlet.primitive (h : GRHDirichlet) : PrimitiveDirichletLZerosOnLine :=
  fun N _ χ _ s h0 h1 hz => h.2 N χ s h0 h1 hz

/-- Alpoge's zeta statement is Mathlib's `RiemannHypothesis` (definitional unfolding). -/
theorem riemannZetaZerosOnLine_iff : RiemannZetaZerosOnLine ↔ RiemannHypothesis := Iff.rfl

end CalcTheory.GRH
