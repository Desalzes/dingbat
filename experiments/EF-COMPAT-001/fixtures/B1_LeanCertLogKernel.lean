import LeanCert.Tactic

/-!
EF-COMPAT-001 Fixture B1: LeanCert rigorous log enclosure in strict kernel-only mode.
No `native_decide`, no `Lean.ofReduceBool`, no `sorryAx`, no custom axioms.
-/

set_option leancert.trust "kernel"

theorem b1_log2_upper : Real.log 2 < 7 / 10 := by
  leancert (trust := kernel)

theorem b1_log2_lower : (69 / 100 : ℝ) < Real.log 2 := by
  interval_decide (trust := kernel)

theorem b1_log2_interval : ∀ x ∈ Set.Icc (2 : ℝ) 3, Real.log x ≤ 11 / 10 := by
  certify_bound (trust := kernel)

#assert_trust kernel b1_log2_upper
#assert_trust kernel b1_log2_lower
#assert_trust kernel b1_log2_interval

#print axioms b1_log2_upper
#print axioms b1_log2_lower
#print axioms b1_log2_interval
