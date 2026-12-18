module

public import Zeta23.WeilEF.Main
public import Zeta23.Final
public import RHHeight100.Main100
public import HardyFirstZero.FirstZero
public import HardyTenZeros.TenZeros
public import LeanCert.Tactic.IntervalAuto
public import LeanCert.Tactic.FinSumBound
public import LeanCert.Tactic.LeanCert

@[expose] public section

/-!
EF-COMPAT-001 Gate G2.3: Three-way A + B + C joint compatibility smoke fixture
in ONE Lean environment (v4.35.0-rc2 / Mathlib 065356127b1d, route P1+P3).

Imports:
- A: vendored Zeta23 explicit formula (`Zeta23.WeilEF.Main`, `Zeta23.Final`)
- B: LeanCert minimal kernel-only tactic subset (`IntervalAuto`, `FinSumBound`, `LeanCert`)
- C: zeta-lab height-100 zero verification (`RHHeight100.Main100`, `HardyFirstZero`, `HardyTenZeros`)

Every theorem runs strictly in `trust := kernel` mode and is audited with both
`#assert_trust kernel` and `#print axioms`.
-/

open Complex MeasureTheory

set_option leancert.trust "kernel"

-- 1. Joint A+C declarations visible alongside B in the same file
theorem g2_2_ef_present : Zeta23.EF.EF_lit Zeta23.zetaZeroConfig :=
  Zeta23.WeilEF.EF_lit_zetaZeroConfig

theorem g2_2_rh100_via_zeroConfig :
    ∀ ρ ∈ Zeta23.zetaZeroConfig.carrier, 0 < ρ.im → ρ.im ≤ 100 →
      ρ.re = 1 / 2 ∧ Zeta23.zetaZeroConfig.mult ρ = 1 := by
  intro ρ hρ hpos hle
  obtain ⟨hz, hre0, hre1⟩ := hρ
  obtain ⟨hre, hord⟩ := RHHeight100.rh_height_hundred ρ hz hre0 hre1 hpos hle
  exact ⟨hre, (RHHeight.toNat_analyticOrderAt_eq_one_iff ρ).mpr hord⟩

-- 2. Kernel-checked bracket geometry and (0, 100] containment via LeanCert (trust := kernel)
theorem g2_2_first_bracket_bounds :
    (0 : ℝ) < 1413 / 100 ∧ (1413 / 100 : ℝ) < 707 / 50 ∧ (707 / 50 : ℝ) ≤ 100 ∧
      (707 / 50 : ℝ) - 1413 / 100 = 1 / 100 := by
  refine ⟨?_, ?_, ?_, ?_⟩
  · interval_decide (trust := kernel)
  · interval_decide (trust := kernel)
  · interval_decide (trust := kernel)
  · norm_num

theorem g2_2_last_bracket_bounds :
    (0 : ℝ) < 9883 / 100 ∧ (9883 / 100 : ℝ) < 9884 / 100 ∧ (9884 / 100 : ℝ) ≤ 100 ∧
      (9884 / 100 : ℝ) - 9883 / 100 = 1 / 100 := by
  refine ⟨?_, ?_, ?_, ?_⟩
  · interval_decide (trust := kernel)
  · interval_decide (trust := kernel)
  · interval_decide (trust := kernel)
  · norm_num

theorem g2_2_milli_brackets_bounds :
    (0 : ℝ) < 67075 / 1000 ∧ (67075 / 1000 : ℝ) < 67085 / 1000 ∧ (67085 / 1000 : ℝ) ≤ 100 ∧
      (67085 / 1000 : ℝ) - 67075 / 1000 = 1 / 100 ∧
    (0 : ℝ) < 95865 / 1000 ∧ (95865 / 1000 : ℝ) < 95875 / 1000 ∧ (95875 / 1000 : ℝ) ≤ 100 ∧
      (95875 / 1000 : ℝ) - 95865 / 1000 = 1 / 100 := by
  refine ⟨?_, ?_, ?_, ?_, ?_, ?_, ?_, ?_⟩
  · interval_decide (trust := kernel)
  · interval_decide (trust := kernel)
  · interval_decide (trust := kernel)
  · norm_num
  · interval_decide (trust := kernel)
  · interval_decide (trust := kernel)
  · interval_decide (trust := kernel)
  · norm_num

theorem g2_2_extreme_brackets_in_zeroConfig :
    (∃ t ∈ Set.Ioo (1413 / 100 : ℝ) (707 / 50),
      0 < t ∧ t ≤ 100 ∧ (1 / 2 + t * I) ∈ Zeta23.zetaZeroConfig.carrier) ∧
    (∃ t ∈ Set.Ioo (9883 / 100 : ℝ) (9884 / 100),
      0 < t ∧ t ≤ 100 ∧ (1 / 2 + t * I) ∈ Zeta23.zetaZeroConfig.carrier) := by
  constructor
  · obtain ⟨t, ht, hz⟩ := HardyFirstZero.first_zero_on_line
    have hb := g2_2_first_bracket_bounds
    refine ⟨t, ht, lt_trans hb.1 ht.1, le_trans ht.2.le hb.2.2.1, hz, ?_, ?_⟩
    · simp
    · simp; norm_num
  · obtain ⟨t, ht, hz⟩ := RHHeight100.zero_in_9883
    have hb := g2_2_last_bracket_bounds
    refine ⟨t, ht, lt_trans hb.1 ht.1, le_trans ht.2.le hb.2.2.1, hz, ?_, ?_⟩
    · simp
    · simp; norm_num

-- 3. Kernel-only trig interval enclosure evaluated directly on the first zero's bracket
theorem g2_2_first_bracket_cos_upper :
    ∀ t ∈ Set.Icc (1413 / 100 : ℝ) (707 / 50), Real.cos (t / 2) ≤ 72 / 100 := by
  certify_bound (trust := kernel)

theorem g2_2_first_bracket_cos_lower :
    ∀ t ∈ Set.Icc (1413 / 100 : ℝ) (707 / 50), (7 / 10 : ℝ) ≤ Real.cos (t / 2) := by
  certify_bound (trust := kernel)

-- Combine the C zero existence with the B kernel-checked trig enclosure
theorem g2_2_first_zero_cos_certified :
    ∃ t : ℝ, (1 / 2 + t * I) ∈ Zeta23.zetaZeroConfig.carrier ∧
      (7 / 10 : ℝ) ≤ Real.cos (t / 2) ∧ Real.cos (t / 2) ≤ 72 / 100 := by
  obtain ⟨t, ht, _, _, hmem⟩ := g2_2_extreme_brackets_in_zeroConfig.1
  have hcc : t ∈ Set.Icc (1413 / 100 : ℝ) (707 / 50) := ⟨ht.1.le, ht.2.le⟩
  exact ⟨t, hmem, g2_2_first_bracket_cos_lower t hcc, g2_2_first_bracket_cos_upper t hcc⟩

-- 4. EF-001A polynomial kernel integral, log bound, and 29-term finite sum in kernel mode
theorem g2_2_poly_kernel_integral :
    (∫ u in (0 : ℝ)..1, (1 - u ^ 2) ^ 3) = 16 / 35 := by
  leancert (trust := kernel)

theorem g2_2_log2_upper : Real.log 2 < 7 / 10 := by
  leancert (trust := kernel)

theorem g2_2_finsum_29_upper :
    ∑ k ∈ Finset.Icc (1 : ℕ) 29, (1 : ℝ) / (↑k * ↑k) ≤ 17 / 10 := by
  finsum_bound (trust := kernel)

-- 5. Strict kernel-only trust assertions on EVERY theorem
#assert_trust kernel g2_2_ef_present
#assert_trust kernel g2_2_rh100_via_zeroConfig
#assert_trust kernel g2_2_first_bracket_bounds
#assert_trust kernel g2_2_last_bracket_bounds
#assert_trust kernel g2_2_milli_brackets_bounds
#assert_trust kernel g2_2_extreme_brackets_in_zeroConfig
#assert_trust kernel g2_2_first_bracket_cos_upper
#assert_trust kernel g2_2_first_bracket_cos_lower
#assert_trust kernel g2_2_first_zero_cos_certified
#assert_trust kernel g2_2_poly_kernel_integral
#assert_trust kernel g2_2_log2_upper
#assert_trust kernel g2_2_finsum_29_upper

-- 6. Explicit #print axioms on EVERY theorem
#print axioms g2_2_ef_present
#print axioms g2_2_rh100_via_zeroConfig
#print axioms g2_2_first_bracket_bounds
#print axioms g2_2_last_bracket_bounds
#print axioms g2_2_milli_brackets_bounds
#print axioms g2_2_extreme_brackets_in_zeroConfig
#print axioms g2_2_first_bracket_cos_upper
#print axioms g2_2_first_bracket_cos_lower
#print axioms g2_2_first_zero_cos_certified
#print axioms g2_2_poly_kernel_integral
#print axioms g2_2_log2_upper
#print axioms g2_2_finsum_29_upper

end
