import Mathlib.NumberTheory.Chebyshev
import Mathlib.NumberTheory.LegendreSymbol.QuadraticChar.Basic
import Mathlib.Analysis.Complex.ExponentialBounds
import CalcTheory.GRH

/-!
# Least quadratic non-residue: the elementary half of the Ankeny / Bach bound

Goal of the task: from GRH for Dirichlet L-functions, derive that the least quadratic
non-residue mod an odd prime `p` is at most `C (log p)^2`.

What this file proves in Lean (standard axioms only) is the **reduction** of that bound to one
analytic input, `GRHRieszMeanBound`:

  `GRHRieszMeanBound  →  ∃ K, ∀ odd primes p, some quadratic non-residue n ≤ K (log p)^2`.

`GRHRieszMeanBound` is the classical consequence of GRH obtained from the explicit formula
(Davenport, *Multiplicative Number Theory*, ch. 19 and 20, integrated once; Bach 1990):
the smoothed prime sum `∑_{n<x} Λ(n) χ(n) (x - n)` is `O(x^{3/2} log p)` for a nontrivial
character `χ` mod a prime `p`. It is **assumed here, not derived from `GRHDirichlet`**: Mathlib has
no explicit formula and no zero-density or Hadamard-product machinery, so the step
`GRHDirichlet → GRHRieszMeanBound` (`GRHImpliesRieszMeanBound`) is the missing piece and is left
as a stated, unproved proposition.

The smoothing weight `(x - n)` (a Riesz mean of order 1) is what gives `(log p)^2`; the
unsmoothed `∑_{n≤x} Λ(n) χ(n) = O(√x log^2(px))` would only give `(log p)^4`.
-/

open Finset

namespace CalcTheory.GRH

/-- **Assumed analytic input** (consequence of GRH via the explicit formula; not proved here).
For some constant `C`, every nontrivial Dirichlet character `χ` mod a prime `p` and every `x`:
`‖∑_{n<x} Λ(n) (x - n) χ(n)‖ ≤ C · x^{3/2} · log p`, with `x^{3/2} = x · √x`. -/
def GRHRieszMeanBound : Prop :=
  ∃ C : ℝ, ∀ (p : ℕ) [Fact p.Prime] (χ : DirichletCharacter ℂ p), χ ≠ 1 →
    ∀ x : ℕ,
      ‖∑ n ∈ range x,
          ((ArithmeticFunction.vonMangoldt n : ℝ) : ℂ) * ((x : ℂ) - n) * χ (n : ZMod p)‖
        ≤ C * ((x : ℝ) * Real.sqrt x) * Real.log p

/-- **The missing link**, stated but not proved: GRH for Dirichlet L-functions implies the
Riesz-mean bound. Proving it needs the explicit formula for `∑ Λ(n) χ(n) (x - n)` as a sum over
zeros plus the estimate `∑_ρ 1/|ρ|^2 ≪ log p`. -/
def GRHImpliesRieszMeanBound : Prop := GRHDirichlet → GRHRieszMeanBound

/-! ### Elementary part, all proved -/

/-- The `Λ`-weighted sum with weight `m - n`, over `n < m`. -/
noncomputable def lamSum (m : ℕ) : ℝ :=
  ∑ n ∈ range m, ArithmeticFunction.vonMangoldt n * ((m : ℝ) - n)

lemma lamSum_nonneg (m : ℕ) : 0 ≤ lamSum m := by
  unfold lamSum
  refine sum_nonneg fun n hn => mul_nonneg ArithmeticFunction.vonMangoldt_nonneg ?_
  have : n < m := mem_range.mp hn
  have : (n : ℝ) < m := by exact_mod_cast this
  linarith

/-- One step: `lamSum (m+1) = lamSum m + ψ m` (a discrete integral of Chebyshev's `ψ`). -/
lemma lamSum_succ (m : ℕ) : lamSum (m + 1) = lamSum m + Chebyshev.psi m := by
  have hpsi : Chebyshev.psi m = ∑ n ∈ range (m + 1), ArithmeticFunction.vonMangoldt n := by
    have hI : Icc 0 m = range (m + 1) := by
      ext n; simp
    rw [Chebyshev.psi_eq_sum_Icc, Nat.floor_natCast, hI]
  rw [hpsi, sum_range_succ _ m]
  unfold lamSum
  rw [sum_range_succ _ m]
  have h1 : ∀ n ∈ range m,
      ArithmeticFunction.vonMangoldt n * (((m + 1 : ℕ) : ℝ) - n)
        = ArithmeticFunction.vonMangoldt n * ((m : ℝ) - n) + ArithmeticFunction.vonMangoldt n := by
    intro n _
    push_cast
    ring
  rw [sum_congr rfl h1, sum_add_distrib]
  push_cast
  ring

/-- Lower bound for `lamSum`, from Chebyshev's `ψ n ≥ n log 2` for `n ≥ 7` (Mathlib). -/
lemma lamSum_lower {m : ℕ} (hm : 7 ≤ m) :
    Real.log 2 * ((m : ℝ) * (m - 1) / 2 - 21) ≤ lamSum m := by
  induction m, hm using Nat.le_induction with
  | base =>
    have h0 := lamSum_nonneg 7
    norm_num
    linarith
  | succ k hk ih =>
    rw [lamSum_succ]
    have hpsi := Chebyshev.psi_ge_of_seven_le hk
    have hlog : 0 ≤ Real.log 2 := Real.log_nonneg (by norm_num)
    push_cast
    nlinarith

/-- For `m ≥ 14` the lower bound is at least `(log 2 / 8) m^2`. -/
lemma lamSum_ge_sq {m : ℕ} (hm : 14 ≤ m) : Real.log 2 / 8 * (m : ℝ) ^ 2 ≤ lamSum m := by
  have h := lamSum_lower (le_trans (by norm_num) hm)
  have hm' : (14 : ℝ) ≤ m := by exact_mod_cast hm
  have hlog : 0 ≤ Real.log 2 := Real.log_nonneg (by norm_num)
  have : (m : ℝ) ^ 2 / 8 ≤ (m : ℝ) * (m - 1) / 2 - 21 := by nlinarith
  nlinarith

/-- The least positive integer that is a non-square mod `p` exists and is below `p`. -/
lemma exists_nonresidue (p : ℕ) [Fact p.Prime] (hp2 : p ≠ 2) :
    ∃ n : ℕ, 0 < n ∧ n < p ∧ ¬ IsSquare (n : ZMod p) := by
  have hchar : ringChar (ZMod p) ≠ 2 := by
    rw [ZMod.ringChar_zmod_n]; exact hp2
  obtain ⟨a, ha⟩ := FiniteField.exists_nonsquare hchar
  refine ⟨a.val, ?_, ZMod.val_lt a, ?_⟩
  · rcases Nat.eq_zero_or_pos a.val with h | h
    · exfalso; apply ha
      have : a = 0 := (ZMod.val_eq_zero a).mp h
      rw [this]; exact ⟨0, by simp⟩
    · exact h
  · rwa [ZMod.natCast_zmod_val]

/-- **Conditional theorem.** If the Riesz-mean bound holds, then for every odd prime `p` some
quadratic non-residue `n` (with `0 < n`) satisfies `n ≤ K (log p)^2`. Hence the least one does. -/
theorem least_nonresidue_le_of_rieszMeanBound (h : GRHRieszMeanBound) :
    ∃ K : ℝ, ∀ (p : ℕ), p.Prime → p ≠ 2 →
      ∃ n : ℕ, 0 < n ∧ ¬ IsSquare (n : ZMod p) ∧ (n : ℝ) ≤ K * Real.log p ^ 2 := by
  obtain ⟨C, hC⟩ := h
  refine ⟨max 13 ((8 * C / Real.log 2) ^ 2), ?_⟩
  intro p hp hp2
  have : Fact p.Prime := ⟨hp⟩
  classical
  -- the least non-residue `m`
  have hex := exists_nonresidue p hp2
  let Q : ℕ → Prop := fun n => 0 < n ∧ n < p ∧ ¬ IsSquare (n : ZMod p)
  have hQ : ∃ n, Q n := hex
  set m := Nat.find hQ with hm_def
  have hmQ : Q m := Nat.find_spec hQ
  have hmin : ∀ n, n < m → ¬ Q n := fun n hn => Nat.find_min hQ hn
  obtain ⟨hm0, hmp, hmns⟩ := hmQ
  refine ⟨m, hm0, hmns, ?_⟩
  -- all `n` with `0 < n < m` are squares mod `p`
  have hsq : ∀ n, 0 < n → n < m → IsSquare (n : ZMod p) := by
    intro n hn0 hnm
    by_contra hns
    exact hmin n hnm ⟨hn0, lt_trans hnm hmp, hns⟩
  have hp3 : (3 : ℝ) ≤ p := by
    have : 3 ≤ p := by
      have h2 := hp.two_le
      omega
    exact_mod_cast this
  have hlogp : 1 < Real.log p := by
    have h3 : (1 : ℝ) < Real.log 3 := by
      rw [Real.lt_log_iff_exp_lt (by norm_num)]
      exact Real.exp_one_lt_three
    exact lt_of_lt_of_le h3 (Real.log_le_log (by norm_num) hp3)
  have hlog2 : 1 ≤ Real.log p ^ 2 := by nlinarith
  by_cases hsmall : m < 14
  · -- tiny case: `m ≤ 13 ≤ 13 (log p)^2`
    have : (m : ℝ) ≤ 13 := by
      have : m ≤ 13 := by omega
      exact_mod_cast this
    calc (m : ℝ) ≤ 13 * 1 := by linarith
      _ ≤ 13 * Real.log p ^ 2 := by linarith
      _ ≤ max 13 ((8 * C / Real.log 2) ^ 2) * Real.log p ^ 2 :=
          mul_le_mul_of_nonneg_right (le_max_left _ _) (by positivity)
  · push Not at hsmall
    -- the Legendre character as a Dirichlet character mod `p`
    let χ : DirichletCharacter ℂ p := (quadraticChar (ZMod p)).ringHomComp (Int.castRingHom ℂ)
    have hχval : ∀ a : ZMod p, χ a = ((quadraticChar (ZMod p) a : ℤ) : ℂ) := fun a => by
      simp [χ, MulChar.ringHomComp_apply]
    -- `χ n = 1` for `0 < n < m`
    have hχ1 : ∀ n, 0 < n → n < m → χ (n : ZMod p) = 1 := by
      intro n hn0 hnm
      have hne : (n : ZMod p) ≠ 0 := by
        intro h0
        have := (ZMod.natCast_eq_zero_iff n p).mp h0
        have := Nat.le_of_dvd hn0 this
        omega
      rw [hχval, (quadraticChar_one_iff_isSquare hne).mpr (hsq n hn0 hnm)]
      simp
    -- `χ ≠ 1`, since `χ m = -1`
    have hχne : χ ≠ 1 := by
      intro h1
      have hne : (m : ZMod p) ≠ 0 := by
        intro h0
        have := (ZMod.natCast_eq_zero_iff m p).mp h0
        have := Nat.le_of_dvd hm0 this
        omega
      have hm1 : χ (m : ZMod p) = 1 := by
        rw [h1]; exact MulChar.one_apply (isUnit_iff_ne_zero.mpr hne)
      rw [hχval] at hm1
      have hm1' : quadraticChar (ZMod p) (m : ZMod p) = 1 := by exact_mod_cast hm1
      exact hmns ((quadraticChar_one_iff_isSquare hne).mp hm1')
    -- the smoothed sum equals `lamSum m`
    have hsum :
        ∑ n ∈ range m, ((ArithmeticFunction.vonMangoldt n : ℝ) : ℂ) * ((m : ℂ) - n) * χ (n : ZMod p)
          = ((lamSum m : ℝ) : ℂ) := by
      unfold lamSum
      push_cast
      refine sum_congr rfl fun n hn => ?_
      have hnm : n < m := mem_range.mp hn
      rcases Nat.eq_zero_or_pos n with h0 | hpos
      · subst h0; simp [ArithmeticFunction.map_zero]
      · rw [hχ1 n hpos hnm, mul_one]
    have hbound := hC p χ hχne m
    rw [hsum, Complex.norm_real, Real.norm_of_nonneg (lamSum_nonneg m)] at hbound
    have hlow := lamSum_ge_sq hsmall
    have hm14 : (14 : ℝ) ≤ m := by exact_mod_cast hsmall
    have hmpos : (0 : ℝ) < m := by linarith
    have hsqrt : 0 < Real.sqrt m := Real.sqrt_pos.mpr hmpos
    have hlog2pos : 0 < Real.log 2 := Real.log_pos (by norm_num)
    -- (log 2 / 8) m^2 ≤ C m √m log p, so √m ≤ (8 C / log 2) log p
    have hmm : (m : ℝ) * Real.sqrt m * Real.sqrt m = (m : ℝ) * m := by
      rw [mul_assoc, Real.mul_self_sqrt hmpos.le]
    have hkey : Real.sqrt m ≤ (8 * C / Real.log 2) * Real.log p := by
      have h1 : Real.log 2 / 8 * (m : ℝ) ^ 2 ≤ C * ((m : ℝ) * Real.sqrt m) * Real.log p :=
        le_trans hlow hbound
      have h2 : Real.log 2 / 8 * (m * Real.sqrt m) * Real.sqrt m
          ≤ C * Real.log p * (m * Real.sqrt m) := by
        nlinarith [hmm]
      have hpos : 0 < (m : ℝ) * Real.sqrt m := by positivity
      have h3 : Real.log 2 / 8 * Real.sqrt m ≤ C * Real.log p := by
        by_contra hcon
        push Not at hcon
        have := mul_lt_mul_of_pos_right hcon hpos
        nlinarith
      rw [div_mul_eq_mul_div, le_div_iff₀ hlog2pos]
      nlinarith
    have hsq0 : (m : ℝ) = Real.sqrt m ^ 2 := (Real.sq_sqrt hmpos.le).symm
    have hrhs : 0 ≤ (8 * C / Real.log 2) * Real.log p := le_trans hsqrt.le hkey
    calc (m : ℝ) = Real.sqrt m ^ 2 := hsq0
      _ ≤ ((8 * C / Real.log 2) * Real.log p) ^ 2 := pow_le_pow_left₀ hsqrt.le hkey 2
      _ = (8 * C / Real.log 2) ^ 2 * Real.log p ^ 2 := by ring
      _ ≤ max 13 ((8 * C / Real.log 2) ^ 2) * Real.log p ^ 2 :=
          mul_le_mul_of_nonneg_right (le_max_right _ _) (by positivity)

end CalcTheory.GRH

namespace CalcTheory.Statements

/-- Conditional least-non-residue bound (Ankeny / Bach type): if the GRH-derived Riesz-mean bound
`GRHRieszMeanBound` holds, there is a constant `K` such that every odd prime `p` has a quadratic
non-residue `n > 0` with `n ≤ K (log p)^2`. The hypothesis is an explicit antecedent. -/
def least_nonresidue_of_riesz_mean_bound : Prop :=
  CalcTheory.GRH.GRHRieszMeanBound →
    ∃ K : ℝ, ∀ (p : ℕ), p.Prime → p ≠ 2 →
      ∃ n : ℕ, 0 < n ∧ ¬ IsSquare (n : ZMod p) ∧ (n : ℝ) ≤ K * Real.log p ^ 2

end CalcTheory.Statements

namespace CalcTheory.Proofs

theorem least_nonresidue_of_riesz_mean_bound :
    CalcTheory.Statements.least_nonresidue_of_riesz_mean_bound :=
  CalcTheory.GRH.least_nonresidue_le_of_rieszMeanBound

end CalcTheory.Proofs
