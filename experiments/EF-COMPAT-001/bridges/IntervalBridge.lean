module

public import OrdinateIntervals
public import FourierConvention
public import IntervalBridgeData
public import LeanCert.Tactic.IntervalAuto
public import LeanCert.Tactic.FinSumBound
public import LeanCert.Tactic.LeanCert

@[expose] public section

/-!
EF-COMPAT-001 Gate G3, deliverable 3: `IntervalBridge` (EF-001A).

Statement proved here, with `a = 4/5` and `h_a = Zeta23.paperFT (bump a)`:

  S_pos = sum over the zeros rho of `Zeta23.zetaZeroConfig` with `0 < Im rho <= 100` of
          `mult rho * Re (paperFT (bump (4/5)) (gammaOf rho))`,
  S_neg = the same sum over `-100 <= Im rho < 0`.

* `S_pos` is enclosed: `0.003688227 <= S_pos <= 0.003814122` (exact rational constants below).
* `S_neg = S_pos`, so the full symmetric sum `2 S_pos` lies in `[0.007376, 0.007629]`.

The enclosure of `h_a` on the 29 certified brackets is the kernel-mode `certify_bound` data of
`IntervalBridgeData.lean`; the identification of the sum over the actual analytic zeros with the
finite sum over brackets is `OrdinateIntervals.ordinate_bijection` plus
`FourierConvention.paperFT_bump_closed`.
-/

open Complex

noncomputable section

namespace EFCompat.Bridge

/-- Lower enclosure constants `L_k` (generated). -/
def Ls : Fin 29 → ℝ :=
  ![(35526546527 / 10000000000000 : ℝ),
    (-51773543 / 500000000000 : ℝ),
    (492951207 / 10000000000000 : ℝ),
    (1852326677 / 10000000000000 : ℝ),
    (97224613 / 5000000000000 : ℝ),
    (75566771 / 2000000000000 : ℝ),
    (8822301 / 2000000000000 : ℝ),
    (-260800341 / 5000000000000 : ℝ),
    (353659 / 15625000000 : ℝ),
    (-200932129 / 10000000000000 : ℝ),
    (12424901 / 5000000000000 : ℝ),
    (46944797 / 10000000000000 : ℝ),
    (-136515863 / 10000000000000 : ℝ),
    (1559257 / 1250000000000 : ℝ),
    (-38723739 / 10000000000000 : ℝ),
    (-4390771 / 500000000000 : ℝ),
    (3417273 / 625000000000 : ℝ),
    (6040413 / 2500000000000 : ℝ),
    (-8189939 / 2500000000000 : ℝ),
    (5453057 / 2000000000000 : ℝ),
    (542081 / 156250000000 : ℝ),
    (-18158647 / 5000000000000 : ℝ),
    (11589737 / 10000000000000 : ℝ),
    (2418163 / 1250000000000 : ℝ),
    (-6594523 / 5000000000000 : ℝ),
    (6156739 / 10000000000000 : ℝ),
    (5288209 / 2500000000000 : ℝ),
    (2078869 / 5000000000000 : ℝ),
    (-16435929 / 10000000000000 : ℝ)]

/-- Upper enclosure constants `U_k` (generated). -/
def Us : Fin 29 → ℝ :=
  ![(7293161551 / 2000000000000 : ℝ),
    (-464755603 / 5000000000000 : ℝ),
    (549335957 / 10000000000000 : ℝ),
    (1906954071 / 10000000000000 : ℝ),
    (213254727 / 10000000000000 : ℝ),
    (39545993 / 1000000000000 : ℝ),
    (25802083 / 5000000000000 : ℝ),
    (-252592271 / 5000000000000 : ℝ),
    (117360471 / 5000000000000 : ℝ),
    (-193795963 / 10000000000000 : ℝ),
    (27590043 / 10000000000000 : ℝ),
    (49684839 / 10000000000000 : ℝ),
    (-132239179 / 10000000000000 : ℝ),
    (279733 / 200000000000 : ℝ),
    (-18490203 / 5000000000000 : ℝ),
    (-10641537 / 1250000000000 : ℝ),
    (11315537 / 2000000000000 : ℝ),
    (6327197 / 2500000000000 : ℝ),
    (-7892459 / 2500000000000 : ℝ),
    (3540089 / 1250000000000 : ℝ),
    (2241247 / 625000000000 : ℝ),
    (-35211737 / 10000000000000 : ℝ),
    (2431571 / 2000000000000 : ℝ),
    (20041973 / 10000000000000 : ℝ),
    (-12654477 / 10000000000000 : ℝ),
    (6511679 / 10000000000000 : ℝ),
    (21807727 / 10000000000000 : ℝ),
    (4441119 / 10000000000000 : ℝ),
    (-7963027 / 5000000000000 : ℝ)]

theorem hbracket_all : ∀ (k : Fin 29), ∀ t ∈ bracket k,
    Ls k ≤ hClosed (4/5) t ∧ hClosed (4/5) t ≤ Us k := by
  intro k t ht
  have htc : t ∈ Set.Icc (lo k) (hi k) := ⟨ht.1.le, ht.2.le⟩
  fin_cases k
  · exact hb_00 t htc
  · exact hb_01 t htc
  · exact hb_02 t htc
  · exact hb_03 t htc
  · exact hb_04 t htc
  · exact hb_05 t htc
  · exact hb_06 t htc
  · exact hb_07 t htc
  · exact hb_08 t htc
  · exact hb_09 t htc
  · exact hb_10 t htc
  · exact hb_11 t htc
  · exact hb_12 t htc
  · exact hb_13 t htc
  · exact hb_14 t htc
  · exact hb_15 t htc
  · exact hb_16 t htc
  · exact hb_17 t htc
  · exact hb_18 t htc
  · exact hb_19 t htc
  · exact hb_20 t htc
  · exact hb_21 t htc
  · exact hb_22 t htc
  · exact hb_23 t htc
  · exact hb_24 t htc
  · exact hb_25 t htc
  · exact hb_26 t htc
  · exact hb_27 t htc
  · exact hb_28 t htc


/-- Weil-side summand `m_rho * Re h_a(gamma_rho)` for `a = 4/5`. -/
def hval (ρ : ℂ) : ℝ :=
  (Zeta23.zetaZeroConfig.mult ρ : ℝ) * (Zeta23.paperFT (bump (4 / 5)) (Zeta23.gammaOf ρ)).re

theorem Zneg_finite : Zneg.Finite := by
  rw [← conj_bijOn.image_eq]
  exact Zpos_finite.image _

/-- Positive-ordinate sum over the zeros of `zetaZeroConfig` with `0 < Im <= 100`. -/
def Spos : ℝ := ∑ ρ ∈ Zpos_finite.toFinset, hval ρ

/-- Negative-ordinate sum over the zeros with `-100 <= Im < 0`. -/
def Sneg : ℝ := ∑ ρ ∈ Zneg_finite.toFinset, hval ρ

theorem gammaOf_of_re {ρ : ℂ} (hre : ρ.re = 1 / 2) : Zeta23.gammaOf ρ = (ρ.im : ℂ) := by
  have h : ρ = 1 / 2 + (ρ.im : ℂ) * I := by
    apply Complex.ext <;> simp [hre]
  unfold Zeta23.gammaOf
  rw [h]
  simp

theorem paperFT_bump_even {a : ℝ} (ha : 0 < a) (t : ℝ) :
    Zeta23.paperFT (bump a) ((-t : ℝ) : ℂ) = Zeta23.paperFT (bump a) (t : ℂ) := by
  rw [paperFT_bump_cos ha, paperFT_bump_cos ha]
  congr 2
  funext u
  rw [neg_mul, Real.cos_neg]

theorem hval_of_mem {ρ : ℂ} (hρ : ρ ∈ Zpos) :
    hval ρ = hClosed (4 / 5) ρ.im := by
  obtain ⟨hre, hmult, -⟩ := Zpos_line_simple ρ hρ
  have him : ρ.im ≠ 0 := (ne_of_gt hρ.2.1)
  unfold hval
  rw [hmult, gammaOf_of_re hre, paperFT_bump_closed (by norm_num) him]
  simp

theorem Spos_eq_sum :
    ∃ t : Fin 29 → ℝ, (∀ k, t k ∈ bracket k) ∧ Spos = ∑ k : Fin 29, hClosed (4 / 5) (t k) := by
  obtain ⟨t, ht, hz, hbij⟩ := ordinate_bijection
  refine ⟨t, ht, ?_⟩
  unfold Spos
  symm
  refine Finset.sum_bij (fun k _ => pt (t k)) ?_ ?_ ?_ ?_
  · intro k _
    rw [Set.Finite.mem_toFinset]
    exact hbij.mapsTo (Set.mem_univ k)
  · intro j _ k _ hjk
    exact hbij.injOn (Set.mem_univ j) (Set.mem_univ k) hjk
  · intro ρ hρ
    rw [Set.Finite.mem_toFinset] at hρ
    obtain ⟨k, hk, hkρ⟩ := hbij.surjOn hρ
    exact ⟨k, Finset.mem_univ k, hkρ⟩
  · intro k _
    have hmem : pt (t k) ∈ Zpos := hbij.mapsTo (Set.mem_univ k)
    rw [hval_of_mem hmem, pt_im]

/-- **EF-001A enclosure.** `L_100 <= S_pos <= U_100` with the exact rational sums of the generated
constants. -/
theorem interval_bridge_pos :
    (36882267537 / 10000000000000 : ℝ) ≤ Spos ∧ Spos ≤ 19070610437 / 5000000000000 := by
  obtain ⟨t, ht, hS⟩ := Spos_eq_sum
  rw [hS]
  have hb := fun k => hbracket_all k (t k) (ht k)
  constructor
  · calc (36882267537 / 10000000000000 : ℝ) = ∑ k : Fin 29, Ls k := by
          simp only [Fin.sum_univ_succ, Ls]; norm_num
      _ ≤ _ := Finset.sum_le_sum fun k _ => (hb k).1
  · calc _ ≤ ∑ k : Fin 29, Us k := Finset.sum_le_sum fun k _ => (hb k).2
      _ = (19070610437 / 5000000000000 : ℝ) := by
          simp only [Fin.sum_univ_succ, Us]; norm_num

theorem Sneg_eq_Spos : Sneg = Spos := by
  unfold Sneg Spos
  symm
  refine Finset.sum_bij (fun ρ _ => (starRingEnd ℂ) ρ) ?_ ?_ ?_ ?_
  · intro ρ hρ
    rw [Set.Finite.mem_toFinset] at hρ ⊢
    exact conj_bijOn.mapsTo hρ
  · intro ρ hρ σ hσ h
    rw [Set.Finite.mem_toFinset] at hρ hσ
    exact conj_bijOn.injOn hρ hσ h
  · intro σ hσ
    rw [Set.Finite.mem_toFinset] at hσ
    obtain ⟨ρ, hρ, hρσ⟩ := conj_bijOn.surjOn hσ
    exact ⟨ρ, by rwa [Set.Finite.mem_toFinset], hρσ⟩
  · intro ρ hρ
    rw [Set.Finite.mem_toFinset] at hρ
    obtain ⟨hre, hmult, -⟩ := Zpos_line_simple ρ hρ
    have hre' : ((starRingEnd ℂ) ρ).re = 1 / 2 := by simpa using hre
    have hm : Zeta23.zetaZeroConfig.mult ((starRingEnd ℂ) ρ) = Zeta23.zetaZeroConfig.mult ρ :=
      mult_conj hρ.1
    unfold hval
    rw [hm, gammaOf_of_re hre', gammaOf_of_re hre]
    have : (((starRingEnd ℂ) ρ).im : ℂ) = ((-ρ.im : ℝ) : ℂ) := by simp
    rw [this, paperFT_bump_even (by norm_num)]

/-- Full symmetric sum over `0 < |Im rho| <= 100`. -/
theorem interval_bridge_total :
    (7376 / 1000000 : ℝ) ≤ Sneg + Spos ∧ Sneg + Spos ≤ 7629 / 1000000 := by
  obtain ⟨h1, h2⟩ := interval_bridge_pos
  rw [Sneg_eq_Spos]
  constructor <;> linarith

end EFCompat.Bridge

#assert_trust kernel EFCompat.Bridge.hbracket_all
#assert_trust kernel EFCompat.Bridge.Spos_eq_sum
#assert_trust kernel EFCompat.Bridge.interval_bridge_pos
#assert_trust kernel EFCompat.Bridge.Sneg_eq_Spos
#assert_trust kernel EFCompat.Bridge.interval_bridge_total

#print axioms EFCompat.Bridge.hbracket_all
#print axioms EFCompat.Bridge.Spos_eq_sum
#print axioms EFCompat.Bridge.interval_bridge_pos
#print axioms EFCompat.Bridge.Sneg_eq_Spos
#print axioms EFCompat.Bridge.interval_bridge_total
