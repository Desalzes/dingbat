module

public import RHHeight100.Main100

@[expose] public section

open Complex

-- Verify exact unfolded types for completeness, simplicity, and zero count = 29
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

#check @RHHeight100.rh_height_hundred
#check @RHHeight100.zero_count_hundred
#check @RHHeight100.ncount_three_hundred
#check @RHHeight.low_height
#check @RHHeight.toNat_analyticOrderAt_eq_one_iff
#check @RHHeight100.twenty_nine_zeros_on_line_below_hundred

#print axioms RHHeight100.rh_height_hundred
#print axioms RHHeight100.zero_count_hundred
#print axioms RHHeight100.ncount_three_hundred
#print axioms RHHeight.low_height
#print axioms RHHeight100.twenty_nine_zeros_on_line_below_hundred

end
