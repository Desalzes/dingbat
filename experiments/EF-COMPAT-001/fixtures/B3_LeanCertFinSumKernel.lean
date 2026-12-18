import LeanCert.Tactic

/-!
EF-COMPAT-001 Fixture B3: LeanCert finite certified sum bounds in strict kernel-only mode.
Exercises `finsum_bound (trust := kernel)` on rational and transcendental 29-term sums.
-/

set_option leancert.trust "kernel"

theorem b3_finsum_inv_sq_29 :
    ∑ k ∈ Finset.Icc (1 : ℕ) 29, (1 : ℝ) / (↑k * ↑k) ≤ 17 / 10 := by
  finsum_bound (trust := kernel)

theorem b3_finsum_inv_sq_29_lower :
    (16 / 10 : ℝ) ≤ ∑ k ∈ Finset.Icc (1 : ℕ) 29, (1 : ℝ) / (↑k * ↑k) := by
  finsum_bound (trust := kernel)

theorem b3_finsum_log_10 :
    ∑ k ∈ Finset.Icc (1 : ℕ) 10, Real.log (↑k : ℝ) ≤ 16 := by
  finsum_bound (trust := kernel)

#assert_trust kernel b3_finsum_inv_sq_29
#assert_trust kernel b3_finsum_inv_sq_29_lower
#assert_trust kernel b3_finsum_log_10

#print axioms b3_finsum_inv_sq_29
#print axioms b3_finsum_inv_sq_29_lower
#print axioms b3_finsum_log_10
