module

public import Zeta23.WeilEF.Main
public import Zeta23.Final

@[expose] public section

/-!
EF-COMPAT-001 Gate G3, deliverable 2: `FourierConvention`.

For `a > 0` let `g_a(u) = (1 - u^2/a^2)^3` on `[-a, a]` (zero outside). Proves, inside the unified
Lean v4.35.0-rc2 / Mathlib 065356127b1d environment, for all real `t`:

* `Zeta23.paperFT (bump a) t = ∫ u in [-a,a], g_a(u) * exp(i t u)` (the zeta23 convention,
  `f^(tau) = ∫ f(u) e^{i tau u} du`, is exactly the integral that the plan calls `h_a(t)`);
* it is real and equals the cosine integral `∫ u in -a..a, g_a(u) cos(t u)` (the sine part vanishes
  because `g_a` is even);
* closed form for `t ≠ 0`, with `x = a t`:
      h_a(t) = 96 a ((x^3 - 15 x) cos x + (15 - 6 x^2) sin x) / x^7,
  and for `t = 0`: `h_a(0) = 32 a / 35`;
* the instances `a = 1/2` and `a = 4/5`.

The name in the task text, `Zeta23.EF.paperFT`, does not exist: the definition is `Zeta23.paperFT`
(`vendor/zeta23/Zeta23/Defs.lean:48`).
-/

open Complex MeasureTheory

noncomputable section

namespace EFCompat.Bridge

/-- The even bump `u ↦ (1 - u^2/a^2)^3` on `[-a, a]`, zero outside, complex-valued as required by
`Zeta23.paperFT`. -/
def bump (a : ℝ) : ℝ → ℂ :=
  Set.indicator (Set.Icc (-a) a) (fun u => (((1 - u ^ 2 / a ^ 2) ^ 3 : ℝ) : ℂ))

/-- The real polynomial `(1 - u^2/a^2)^3`. -/
def gpoly (a u : ℝ) : ℝ := (1 - u ^ 2 / a ^ 2) ^ 3

/-- Closed form of `h_a(t)` for `t ≠ 0`. -/
def hClosed (a t : ℝ) : ℝ :=
  96 * a * (((a * t) ^ 3 - 15 * (a * t)) * Real.cos (a * t) +
    (15 - 6 * (a * t) ^ 2) * Real.sin (a * t)) / (a * t) ^ 7

/-! ### Real primitive of `g(u) cos(t u)` -/

/-- Even part of the primitive: the coefficient polynomial multiplying `sin (t u)`. -/
def Pp (c t u : ℝ) : ℝ :=
  (1 / t + 6 * c / t ^ 3 + 72 * c ^ 2 / t ^ 5 + 720 * c ^ 3 / t ^ 7)
    + (-3 * c / t - 36 * c ^ 2 / t ^ 3 - 360 * c ^ 3 / t ^ 5) * u ^ 2
    + (3 * c ^ 2 / t + 30 * c ^ 3 / t ^ 3) * u ^ 4
    + (-c ^ 3 / t) * u ^ 6

/-- Odd part of the primitive: the coefficient polynomial multiplying `cos (t u)`. -/
def Qp (c t u : ℝ) : ℝ :=
  (-6 * c / t ^ 2 - 72 * c ^ 2 / t ^ 4 - 720 * c ^ 3 / t ^ 6) * u
    + (12 * c ^ 2 / t ^ 2 + 120 * c ^ 3 / t ^ 4) * u ^ 3
    + (-6 * c ^ 3 / t ^ 2) * u ^ 5

theorem hasDerivAt_Pp (c t u : ℝ) :
    HasDerivAt (Pp c t)
      (2 * (-3 * c / t - 36 * c ^ 2 / t ^ 3 - 360 * c ^ 3 / t ^ 5) * u
        + 4 * (3 * c ^ 2 / t + 30 * c ^ 3 / t ^ 3) * u ^ 3
        + 6 * (-c ^ 3 / t) * u ^ 5) u := by
  have h := ((((hasDerivAt_const u (1 / t + 6 * c / t ^ 3 + 72 * c ^ 2 / t ^ 5 + 720 * c ^ 3 / t ^ 7)).add
      ((hasDerivAt_pow 2 u).const_mul (-3 * c / t - 36 * c ^ 2 / t ^ 3 - 360 * c ^ 3 / t ^ 5))).add
      ((hasDerivAt_pow 4 u).const_mul (3 * c ^ 2 / t + 30 * c ^ 3 / t ^ 3))).add
      ((hasDerivAt_pow 6 u).const_mul (-c ^ 3 / t)))
  exact h.congr_deriv (by norm_num; ring)

theorem hasDerivAt_Qp (c t u : ℝ) :
    HasDerivAt (Qp c t)
      ((-6 * c / t ^ 2 - 72 * c ^ 2 / t ^ 4 - 720 * c ^ 3 / t ^ 6)
        + 3 * (12 * c ^ 2 / t ^ 2 + 120 * c ^ 3 / t ^ 4) * u ^ 2
        + 5 * (-6 * c ^ 3 / t ^ 2) * u ^ 4) u := by
  have h := (((hasDerivAt_id u).const_mul (-6 * c / t ^ 2 - 72 * c ^ 2 / t ^ 4 - 720 * c ^ 3 / t ^ 6)).add
      ((hasDerivAt_pow 3 u).const_mul (12 * c ^ 2 / t ^ 2 + 120 * c ^ 3 / t ^ 4))).add
      ((hasDerivAt_pow 5 u).const_mul (-6 * c ^ 3 / t ^ 2))
  exact h.congr_deriv (by norm_num; ring)

/-- The primitive: `F(u) = P(u) sin(t u) + Q(u) cos(t u)` has derivative `g(u) cos(t u)`. -/
theorem hasDerivAt_prim {a t : ℝ} (ha : a ≠ 0) (ht : t ≠ 0) (u : ℝ) :
    HasDerivAt (fun u => Pp (a ^ 2)⁻¹ t u * Real.sin (t * u) + Qp (a ^ 2)⁻¹ t u * Real.cos (t * u))
      (gpoly a u * Real.cos (t * u)) u := by
  have hP := hasDerivAt_Pp (a ^ 2)⁻¹ t u
  have hQ := hasDerivAt_Qp (a ^ 2)⁻¹ t u
  have hs : HasDerivAt (fun u => Real.sin (t * u)) (Real.cos (t * u) * t) u := by
    simpa using ((hasDerivAt_id u).const_mul t).sin
  have hc : HasDerivAt (fun u => Real.cos (t * u)) (-Real.sin (t * u) * t) u := by
    simpa using ((hasDerivAt_id u).const_mul t).cos
  have h := (hP.mul hs).add (hQ.mul hc)
  refine h.congr_deriv ?_
  unfold gpoly Pp Qp
  field_simp
  ring

theorem integral_cos_bump {a t : ℝ} (ha : 0 < a) (ht : t ≠ 0) :
    (∫ u in (-a)..a, gpoly a u * Real.cos (t * u)) = hClosed a t := by
  have hderiv : ∀ u ∈ Set.uIcc (-a) a,
      HasDerivAt (fun u => Pp (a ^ 2)⁻¹ t u * Real.sin (t * u) + Qp (a ^ 2)⁻¹ t u * Real.cos (t * u))
        (gpoly a u * Real.cos (t * u)) u := fun u _ => hasDerivAt_prim ha.ne' ht u
  have hint : IntervalIntegrable (fun u => gpoly a u * Real.cos (t * u)) MeasureTheory.volume (-a) a := by
    apply Continuous.intervalIntegrable
    unfold gpoly
    fun_prop
  rw [intervalIntegral.integral_eq_sub_of_hasDerivAt hderiv hint]
  simp only [Pp, Qp, hClosed, mul_neg, Real.sin_neg, Real.cos_neg]
  have ha' : a ≠ 0 := ha.ne'
  field_simp
  ring

theorem integral_cos_bump_zero {a : ℝ} (ha : 0 < a) :
    (∫ u in (-a)..a, gpoly a u * Real.cos (0 * u)) = 32 * a / 35 := by
  have hderiv : ∀ u ∈ Set.uIcc (-a) a,
      HasDerivAt (fun u : ℝ => u - u ^ 3 / a ^ 2 + 3 * u ^ 5 / (5 * a ^ 4) - u ^ 7 / (7 * a ^ 6))
        (gpoly a u * Real.cos (0 * u)) u := by
    intro u _
    have h := ((((hasDerivAt_id u).sub ((hasDerivAt_pow 3 u).div_const (a ^ 2))).add
      ((hasDerivAt_pow 5 u).const_mul 3 |>.div_const (5 * a ^ 4))).sub
      ((hasDerivAt_pow 7 u).div_const (7 * a ^ 6)))
    refine h.congr_deriv ?_
    have ha' : a ≠ 0 := ha.ne'
    simp only [gpoly, zero_mul, Real.cos_zero, mul_one]
    norm_num
    field_simp
    ring
  have hint : IntervalIntegrable (fun u => gpoly a u * Real.cos (0 * u)) MeasureTheory.volume (-a) a := by
    apply Continuous.intervalIntegrable
    unfold gpoly
    fun_prop
  rw [intervalIntegral.integral_eq_sub_of_hasDerivAt hderiv hint]
  have ha' : a ≠ 0 := ha.ne'
  field_simp
  ring

/-! ### The sine part vanishes -/

theorem integral_sin_bump {a : ℝ} (t : ℝ) :
    (∫ u in (-a)..a, gpoly a u * Real.sin (t * u)) = 0 := by
  have h := intervalIntegral.integral_comp_neg (a := -a) (b := a)
    (fun u : ℝ => gpoly a u * Real.sin (t * u))
  have hneg : (∫ u in (-a)..a, gpoly a (-u) * Real.sin (t * -u))
      = -∫ u in (-a)..a, gpoly a u * Real.sin (t * u) := by
    rw [← intervalIntegral.integral_neg]
    congr 1
    ext u
    simp [gpoly, mul_neg, Real.sin_neg]
  rw [hneg, neg_neg] at h
  linarith

/-! ### Link to `Zeta23.paperFT` -/

theorem paperFT_bump_eq_interval {a : ℝ} (ha : 0 < a) (t : ℝ) :
    Zeta23.paperFT (bump a) (t : ℂ) =
      ∫ u in (-a)..a, ((gpoly a u : ℝ) : ℂ) * Complex.exp (Complex.I * t * u) := by
  unfold Zeta23.paperFT
  have hpt : ∀ u : ℝ, bump a u * Complex.exp (Complex.I * t * u) =
      Set.indicator (Set.Icc (-a) a)
        (fun u : ℝ => ((gpoly a u : ℝ) : ℂ) * Complex.exp (Complex.I * t * u)) u := by
    intro u
    by_cases hu : u ∈ Set.Icc (-a) a
    · simp [bump, gpoly, Set.indicator_of_mem hu]
    · simp [bump, Set.indicator_of_notMem hu]
  simp_rw [hpt]
  rw [integral_indicator measurableSet_Icc, intervalIntegral.integral_of_le (by linarith),
    ← integral_Icc_eq_integral_Ioc]

/-- **Fourier convention bridge.** `Zeta23.paperFT` of the bump at a real argument is the real
number `∫_{-a}^{a} g_a(u) cos(t u) du`. -/
theorem paperFT_bump_cos {a : ℝ} (ha : 0 < a) (t : ℝ) :
    Zeta23.paperFT (bump a) (t : ℂ) =
      ((∫ u in (-a)..a, gpoly a u * Real.cos (t * u) : ℝ) : ℂ) := by
  rw [paperFT_bump_eq_interval ha t]
  have hcont : ∀ f : ℝ → ℂ, Continuous f → IntervalIntegrable f MeasureTheory.volume (-a) a :=
    fun f hf => hf.intervalIntegrable _ _
  have hexp : ∀ u : ℝ, ((gpoly a u : ℝ) : ℂ) * Complex.exp (Complex.I * t * u) =
      ((gpoly a u * Real.cos (t * u) : ℝ) : ℂ) + Complex.I * ((gpoly a u * Real.sin (t * u) : ℝ) : ℂ) := by
    intro u
    have : Complex.I * (t : ℂ) * (u : ℂ) = ((t * u : ℝ) : ℂ) * Complex.I := by push_cast; ring
    rw [this, Complex.exp_mul_I]
    push_cast
    ring
  simp_rw [hexp]
  have h1 : IntervalIntegrable (fun u : ℝ => ((gpoly a u * Real.cos (t * u) : ℝ) : ℂ))
      MeasureTheory.volume (-a) a := by
    apply hcont; unfold gpoly; fun_prop
  have h2 : IntervalIntegrable (fun u : ℝ => Complex.I * ((gpoly a u * Real.sin (t * u) : ℝ) : ℂ))
      MeasureTheory.volume (-a) a := by
    apply hcont; unfold gpoly; fun_prop
  rw [intervalIntegral.integral_add h1 h2, intervalIntegral.integral_const_mul,
    intervalIntegral.integral_ofReal, intervalIntegral.integral_ofReal, integral_sin_bump t]
  simp

/-- **Closed form**, `t ≠ 0`. -/
theorem paperFT_bump_closed {a : ℝ} (ha : 0 < a) {t : ℝ} (ht : t ≠ 0) :
    Zeta23.paperFT (bump a) (t : ℂ) = ((hClosed a t : ℝ) : ℂ) := by
  rw [paperFT_bump_cos ha t, integral_cos_bump ha ht]

/-- Value at the origin. -/
theorem paperFT_bump_zero {a : ℝ} (ha : 0 < a) :
    Zeta23.paperFT (bump a) ((0 : ℝ) : ℂ) = ((32 * a / 35 : ℝ) : ℂ) := by
  rw [paperFT_bump_cos ha 0, integral_cos_bump_zero ha]

/-- The instances used downstream. -/
theorem paperFT_bump_half {t : ℝ} (ht : t ≠ 0) :
    Zeta23.paperFT (bump (1 / 2)) (t : ℂ) = ((hClosed (1 / 2) t : ℝ) : ℂ) :=
  paperFT_bump_closed (by norm_num) ht

theorem paperFT_bump_four_fifths {t : ℝ} (ht : t ≠ 0) :
    Zeta23.paperFT (bump (4 / 5)) (t : ℂ) = ((hClosed (4 / 5) t : ℝ) : ℂ) :=
  paperFT_bump_closed (by norm_num) ht

end EFCompat.Bridge

#print axioms EFCompat.Bridge.hasDerivAt_prim
#print axioms EFCompat.Bridge.integral_cos_bump
#print axioms EFCompat.Bridge.integral_cos_bump_zero
#print axioms EFCompat.Bridge.integral_sin_bump
#print axioms EFCompat.Bridge.paperFT_bump_eq_interval
#print axioms EFCompat.Bridge.paperFT_bump_cos
#print axioms EFCompat.Bridge.paperFT_bump_closed
#print axioms EFCompat.Bridge.paperFT_bump_zero
#print axioms EFCompat.Bridge.paperFT_bump_half
#print axioms EFCompat.Bridge.paperFT_bump_four_fifths
