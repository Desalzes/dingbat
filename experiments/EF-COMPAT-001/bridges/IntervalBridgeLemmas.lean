module

public import FourierConvention
public import Mathlib.Analysis.Real.Pi.Bounds
public import Mathlib.Analysis.SpecialFunctions.Trigonometric.Bounds

@[expose] public section

/-!
EF-COMPAT-001 Gate G3, deliverable 3 (support): generic lemmas used by the per-bracket data in
`IntervalBridgeData.lean`.

* `trig_pos` / `trig_neg`: reduction of `cos x`, `sin x` modulo `2 pi` to an anchor point `y`
  (Lipschitz constant 1), so that LeanCert's kernel-mode trig evaluation only ever sees arguments in
  `[0, pi]` (its built-in reduction gives `[-1, 1]` when the residue mod `2 pi` is in `(4, 2 pi)`).
* `hClosed_enclose`: for `x = (4/5) t >= 4`, the closed form `hClosed (4/5) t` is monotone in the
  values `cos x`, `sin x` (coefficient `x^3 - 15 x > 0`, coefficient `15 - 6 x^2 < 0`).
-/

open Real

noncomputable section

namespace EFCompat.Bridge

theorem trig_pos (x : ℝ) (m : ℕ) (y r : ℝ) (h : |x - m * (2 * π) - y| ≤ r) :
    |Real.cos x - Real.cos y| ≤ r ∧ |Real.sin x - Real.sin y| ≤ r := by
  have hc : Real.cos x = Real.cos (x - m * (2 * π)) := (Real.cos_sub_nat_mul_two_pi x m).symm
  have hs : Real.sin x = Real.sin (x - m * (2 * π)) := (Real.sin_sub_nat_mul_two_pi x m).symm
  constructor
  · rw [hc]
    exact le_trans (by simpa using Real.abs_cos_sub_cos_le (x - m * (2 * π)) y) h
  · rw [hs]
    exact le_trans (by simpa using Real.abs_sin_sub_sin_le (x - m * (2 * π)) y) h

theorem trig_neg (x : ℝ) (m : ℕ) (y r : ℝ) (h : |m * (2 * π) - x - y| ≤ r) :
    |Real.cos x - Real.cos y| ≤ r ∧ |Real.sin x + Real.sin y| ≤ r := by
  have e0 : (m : ℝ) * (2 * π) - x = -(x - m * (2 * π)) := by ring
  have hc : Real.cos x = Real.cos (m * (2 * π) - x) := by
    rw [e0, Real.cos_neg, Real.cos_sub_nat_mul_two_pi]
  have hs : Real.sin x = - Real.sin (m * (2 * π) - x) := by
    rw [e0, Real.sin_neg, Real.sin_sub_nat_mul_two_pi, neg_neg]
  constructor
  · rw [hc]
    exact le_trans (by simpa using Real.abs_cos_sub_cos_le (m * (2 * π) - x) y) h
  · rw [hs]
    have := Real.abs_sin_sub_sin_le (m * (2 * π) - x) y
    have e : -Real.sin (m * (2 * π) - x) + Real.sin y = -(Real.sin (m * (2 * π) - x) - Real.sin y) := by
      ring
    rw [e, abs_neg]
    exact le_trans (by simpa using this) h

theorem hClosed_enclose {t c1 c2 s1 s2 : ℝ} (hx : 4 ≤ 4 / 5 * t)
    (hc1 : c1 ≤ Real.cos (4 / 5 * t)) (hc2 : Real.cos (4 / 5 * t) ≤ c2)
    (hs1 : s1 ≤ Real.sin (4 / 5 * t)) (hs2 : Real.sin (4 / 5 * t) ≤ s2) :
    96 * (4 / 5) * ((((4 / 5) * t) ^ 3 - 15 * ((4 / 5) * t)) * c1 +
        (15 - 6 * ((4 / 5) * t) ^ 2) * s2) / ((4 / 5) * t) ^ 7 ≤ hClosed (4 / 5) t ∧
    hClosed (4 / 5) t ≤ 96 * (4 / 5) * ((((4 / 5) * t) ^ 3 - 15 * ((4 / 5) * t)) * c2 +
        (15 - 6 * ((4 / 5) * t) ^ 2) * s1) / ((4 / 5) * t) ^ 7 := by
  set x : ℝ := 4 / 5 * t with hxdef
  have hx0 : 0 < x := by linarith
  have hP : 0 ≤ x ^ 3 - 15 * x := by nlinarith [sq_nonneg x]
  have hQ : 15 - 6 * x ^ 2 ≤ 0 := by nlinarith
  have hden : 0 < x ^ 7 := pow_pos hx0 7
  unfold hClosed
  have e : 4 / 5 * t = x := hxdef.symm
  simp only [e] at *
  have hnum_lo : (x ^ 3 - 15 * x) * c1 + (15 - 6 * x ^ 2) * s2 ≤
      (x ^ 3 - 15 * x) * Real.cos x + (15 - 6 * x ^ 2) * Real.sin x := by
    nlinarith [mul_le_mul_of_nonneg_left hc1 hP, mul_le_mul_of_nonpos_left hs2 hQ]
  have hnum_hi : (x ^ 3 - 15 * x) * Real.cos x + (15 - 6 * x ^ 2) * Real.sin x ≤
      (x ^ 3 - 15 * x) * c2 + (15 - 6 * x ^ 2) * s1 := by
    nlinarith [mul_le_mul_of_nonneg_left hc2 hP, mul_le_mul_of_nonpos_left hs1 hQ]
  constructor
  · apply div_le_div_of_nonneg_right _ hden.le
    exact mul_le_mul_of_nonneg_left hnum_lo (by norm_num)
  · apply div_le_div_of_nonneg_right _ hden.le
    exact mul_le_mul_of_nonneg_left hnum_hi (by norm_num)

end EFCompat.Bridge
