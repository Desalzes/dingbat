module

public import Zeta23.WeilEF.Main
public import Zeta23.Final
public import RHHeight100.Main100
public import HardyFirstZero.FirstZero
public import HardyTenZeros.TenZeros

@[expose] public section

/-!
EF-COMPAT-001 Gate G2.1: Joint A+C compatibility fixture on Lean v4.35.0-rc2 / Mathlib 065356127b1d.
Imports vendored Zeta23 (Weil explicit formula + Final) alongside zeta-lab RHHeight100,
HardyFirstZero, and HardyTenZeros in ONE Lean environment with zero statement drift.
-/

open Complex

-- 1. Statement-preservation type checks (unfolded signatures)
example : Zeta23.EF.EF_lit Zeta23.zetaZeroConfig := Zeta23.WeilEF.EF_lit_zetaZeroConfig
example : Zeta23.EF.EF_lit Zeta23.zetaZeroConfig := Zeta23.zetaEF
example : Zeta23.PaperInputs Zeta23.zetaZeroConfig := Zeta23.paperInputs_zeta

example : ∀ ρ : ℂ, riemannZeta ρ = 0 → 0 < ρ.re → ρ.re < 1 → 0 < ρ.im → ρ.im ≤ 100 →
    ρ.re = 1 / 2 ∧ analyticOrderAt riemannZeta ρ = 1 :=
  RHHeight100.rh_height_hundred

example :
    {ρ : ℂ | riemannZeta ρ = 0 ∧ 0 < ρ.re ∧ ρ.re < 1 ∧ 0 < ρ.im ∧ ρ.im ≤ 100}.ncard = 29 :=
  RHHeight100.zero_count_hundred

example : Zeta23.Ncount 3 100 = 29 :=
  RHHeight100.ncount_three_hundred

example : ∀ ρ : ℂ, riemannZeta ρ = 0 → 0 < ρ.re → ρ.re < 1 → 0 < ρ.im → ρ.im ≤ 3 → False :=
  RHHeight.low_height

-- 2. Kernel-checked proof that both sides share the exact same Mathlib `riemannZeta`
--    and the exact same `Zeta23.zetaZeroConfig`.
theorem g2_1_carrier_eq :
    Zeta23.zetaZeroConfig.carrier = {ρ : ℂ | riemannZeta ρ = 0 ∧ 0 < ρ.re ∧ ρ.re < 1} :=
  rfl

theorem g2_1_mult_eq :
    Zeta23.zetaZeroConfig.mult = fun ρ => (analyticOrderAt riemannZeta ρ).toNat :=
  rfl

theorem g2_1_ncount_eq_zeroConfig_N :
    Zeta23.zetaZeroConfig.N 3 100 = 29 := by
  simpa [Zeta23.zetaZeroConfig] using RHHeight100.ncount_three_hundred

theorem g2_1_zero_count_via_zeroConfig :
    {ρ : ℂ | ρ ∈ Zeta23.zetaZeroConfig.carrier ∧ 0 < ρ.im ∧ ρ.im ≤ 100}.ncard = 29 := by
  have h : {ρ : ℂ | riemannZeta ρ = 0 ∧ 0 < ρ.re ∧ ρ.re < 1 ∧ 0 < ρ.im ∧ ρ.im ≤ 100}.ncard = 29 :=
    RHHeight100.zero_count_hundred
  simpa [Zeta23.zetaZeroConfig, Zeta23.zetaZeros, Zeta23.IsNontrivialZero, and_assoc] using h

theorem g2_1_rh100_via_zeroConfig :
    ∀ ρ ∈ Zeta23.zetaZeroConfig.carrier, 0 < ρ.im → ρ.im ≤ 100 →
      ρ.re = 1 / 2 ∧ Zeta23.zetaZeroConfig.mult ρ = 1 := by
  intro ρ hρ hpos hle
  obtain ⟨hz, hre0, hre1⟩ := hρ
  obtain ⟨hre, hord⟩ := RHHeight100.rh_height_hundred ρ hz hre0 hre1 hpos hle
  exact ⟨hre, (RHHeight.toNat_analyticOrderAt_eq_one_iff ρ).mpr hord⟩

theorem g2_1_first_bracket_in_zeroConfig :
    ∃ t ∈ Set.Ioo (1413 / 100 : ℝ) (707 / 50),
      (1 / 2 + t * I) ∈ Zeta23.zetaZeroConfig.carrier := by
  obtain ⟨t, ht, hz⟩ := HardyFirstZero.first_zero_on_line
  refine ⟨t, ht, hz, ?_, ?_⟩
  · simp
  · simp; norm_num

-- 3. Explicit #check of headline declarations (including unfolded types) and all 29 brackets
#check (Zeta23.WeilEF.EF_lit_zetaZeroConfig : Zeta23.EF.EF_lit Zeta23.zetaZeroConfig)
#check (Zeta23.zetaEF : Zeta23.EF.EF_lit Zeta23.zetaZeroConfig)
#check (Zeta23.paperInputs_zeta : Zeta23.PaperInputs Zeta23.zetaZeroConfig)
#check @Zeta23.EF.EF_lit
#check @Zeta23.zetaZeroConfig
#check (RHHeight100.rh_height_hundred :
  ∀ ρ : ℂ, riemannZeta ρ = 0 → 0 < ρ.re → ρ.re < 1 → 0 < ρ.im → ρ.im ≤ 100 →
    ρ.re = 1 / 2 ∧ analyticOrderAt riemannZeta ρ = 1)
#check (RHHeight100.zero_count_hundred :
  {ρ : ℂ | riemannZeta ρ = 0 ∧ 0 < ρ.re ∧ ρ.re < 1 ∧ 0 < ρ.im ∧ ρ.im ≤ 100}.ncard = 29)
#check (RHHeight100.ncount_three_hundred : Zeta23.Ncount 3 100 = 29)
#check (RHHeight.low_height :
  ∀ ρ : ℂ, riemannZeta ρ = 0 → 0 < ρ.re → ρ.re < 1 → 0 < ρ.im → ρ.im ≤ 3 → False)
#check @RHHeight100.twenty_nine_zeros_on_line_below_hundred
#check @HardyFirstZero.first_zero_on_line
#check @HardyTenZeros.zero_in_2102
#check @HardyTenZeros.zero_in_2501
#check @HardyTenZeros.zero_in_3042
#check @HardyTenZeros.zero_in_3293
#check @HardyTenZeros.zero_in_3758
#check @HardyTenZeros.zero_in_4091
#check @HardyTenZeros.zero_in_4332
#check @HardyTenZeros.zero_in_4800
#check @HardyTenZeros.zero_in_4977
#check @RHHeight100.zero_in_5297
#check @RHHeight100.zero_in_5644
#check @RHHeight100.zero_in_5934
#check @RHHeight100.zero_in_6083
#check @RHHeight100.zero_in_6511
#check @RHHeight100.zero_in_67075
#check @RHHeight100.zero_in_6954
#check @RHHeight100.zero_in_7206
#check @RHHeight100.zero_in_7570
#check @RHHeight100.zero_in_7714
#check @RHHeight100.zero_in_7933
#check @RHHeight100.zero_in_8291
#check @RHHeight100.zero_in_8473
#check @RHHeight100.zero_in_8742
#check @RHHeight100.zero_in_8880
#check @RHHeight100.zero_in_9249
#check @RHHeight100.zero_in_9465
#check @RHHeight100.zero_in_95865
#check @RHHeight100.zero_in_9883

-- 4. Full axiom audit
#print axioms Zeta23.WeilEF.EF_lit_zetaZeroConfig
#print axioms Zeta23.zetaEF
#print axioms Zeta23.paperInputs_zeta
#print axioms RHHeight100.rh_height_hundred
#print axioms RHHeight100.zero_count_hundred
#print axioms RHHeight100.ncount_three_hundred
#print axioms RHHeight.low_height
#print axioms RHHeight100.twenty_nine_zeros_on_line_below_hundred
#print axioms HardyFirstZero.first_zero_on_line
#print axioms HardyTenZeros.zero_in_2102
#print axioms HardyTenZeros.zero_in_2501
#print axioms HardyTenZeros.zero_in_3042
#print axioms HardyTenZeros.zero_in_3293
#print axioms HardyTenZeros.zero_in_3758
#print axioms HardyTenZeros.zero_in_4091
#print axioms HardyTenZeros.zero_in_4332
#print axioms HardyTenZeros.zero_in_4800
#print axioms HardyTenZeros.zero_in_4977
#print axioms RHHeight100.zero_in_5297
#print axioms RHHeight100.zero_in_5644
#print axioms RHHeight100.zero_in_5934
#print axioms RHHeight100.zero_in_6083
#print axioms RHHeight100.zero_in_6511
#print axioms RHHeight100.zero_in_67075
#print axioms RHHeight100.zero_in_6954
#print axioms RHHeight100.zero_in_7206
#print axioms RHHeight100.zero_in_7570
#print axioms RHHeight100.zero_in_7714
#print axioms RHHeight100.zero_in_7933
#print axioms RHHeight100.zero_in_8291
#print axioms RHHeight100.zero_in_8473
#print axioms RHHeight100.zero_in_8742
#print axioms RHHeight100.zero_in_8880
#print axioms RHHeight100.zero_in_9249
#print axioms RHHeight100.zero_in_9465
#print axioms RHHeight100.zero_in_95865
#print axioms RHHeight100.zero_in_9883
#print axioms g2_1_carrier_eq
#print axioms g2_1_mult_eq
#print axioms g2_1_ncount_eq_zeroConfig_N
#print axioms g2_1_zero_count_via_zeroConfig
#print axioms g2_1_rh100_via_zeroConfig
#print axioms g2_1_first_bracket_in_zeroConfig

end
