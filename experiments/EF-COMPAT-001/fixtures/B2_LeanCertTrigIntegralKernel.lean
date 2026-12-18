import LeanCert.Tactic

/-!
EF-COMPAT-001 Fixture B2: LeanCert trig enclosures and interval integration in strict kernel-only mode.
Exercises cosine/sine bounds, polynomial integral of the EF-001A kernel shape `(1 - u^2)^3`,
and transcendental partition integration strictly under `trust := kernel`.
-/

open MeasureTheory

set_option leancert.trust "kernel"

theorem b2_cos_point : Real.cos 1 < 55 / 100 := by
  leancert (trust := kernel)

theorem b2_sin_point : (84 / 100 : ℝ) < Real.sin 1 := by
  interval_decide (trust := kernel)

theorem b2_cos_interval : ∀ x ∈ Set.Icc (0 : ℝ) (1 / 2), (87 / 100 : ℝ) ≤ Real.cos x := by
  certify_bound (trust := kernel)

theorem b2_poly_kernel_integral :
    (∫ u in (0 : ℝ)..1, (1 - u ^ 2) ^ 3) = 16 / 35 := by
  leancert (trust := kernel)

theorem b2_transcendental_integral_upper :
    (∫ x in (0 : ℝ)..1, Real.exp x) ≤ 2 := by
  leancert (trust := kernel)

theorem b2_transcendental_integral_lower :
    (3 / 2 : ℝ) ≤ (∫ x in (0 : ℝ)..1, Real.exp x) := by
  leancert (trust := kernel)

theorem b2_sin_integral_upper :
    (∫ x in (0 : ℝ)..1, Real.sin x) ≤ 1 := by
  leancert (trust := kernel)

#assert_trust kernel b2_cos_point
#assert_trust kernel b2_sin_point
#assert_trust kernel b2_cos_interval
#assert_trust kernel b2_poly_kernel_integral
#assert_trust kernel b2_transcendental_integral_upper
#assert_trust kernel b2_transcendental_integral_lower
#assert_trust kernel b2_sin_integral_upper

#print axioms b2_cos_point
#print axioms b2_sin_point
#print axioms b2_cos_interval
#print axioms b2_poly_kernel_integral
#print axioms b2_transcendental_integral_upper
#print axioms b2_transcendental_integral_lower
#print axioms b2_sin_integral_upper
