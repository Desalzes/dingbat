module

public import Zeta23.WeilEF.Main
public import Zeta23.Final
public import RHHeight100.Main100
public import HardyFirstZero.FirstZero
public import HardyTenZeros.TenZeros

@[expose] public section

/-!
EF-COMPAT-001 Gate G3, deliverable 1: `OrdinateIntervals` + `ZeroCount` + `Multiplicity` + `Conjugation`.

Everything here is inside the unified Lean v4.35.0-rc2 / Mathlib 065356127b1d environment.
Proves, with no new axioms:

* the 29 certified brackets (`HardyFirstZero.first_zero_on_line`, 9 `HardyTenZeros.zero_in_*`,
  19 `RHHeight100.zero_in_*`) are pairwise disjoint and inside `(0, 100]`;
* a bijection `Fin 29 -> {rho in Zeta23.zetaZeroConfig.carrier | 0 < Im rho <= 100}` whose k-th
  point is a zero on `Re = 1/2` with ordinate in the k-th bracket;
* every bracket contains exactly one point of the carrier, every height-100 zero lies in exactly
  one bracket, is on `Re = 1/2` and is simple (`mult = 1`, analytic order 1);
* the negative-ordinate window `-100 <= Im < 0` is the complex conjugate of the positive one,
  with the same count, simplicity and line.
-/

open Complex

noncomputable section

namespace EFCompat.Bridge

/-- Lower endpoints of the 29 certified brackets, in increasing order. -/
def lo : Fin 29 → ℝ :=
  ![1413 / 100, 2102 / 100, 2501 / 100, 3042 / 100, 3293 / 100, 3758 / 100, 4091 / 100,
    4332 / 100, 4800 / 100, 4977 / 100, 5297 / 100, 5644 / 100, 5934 / 100, 6083 / 100,
    6511 / 100, 67075 / 1000, 6954 / 100, 7206 / 100, 7570 / 100, 7714 / 100, 7933 / 100,
    8291 / 100, 8473 / 100, 8742 / 100, 8880 / 100, 9249 / 100, 9465 / 100, 95865 / 1000,
    9883 / 100]

/-- Upper endpoints of the 29 certified brackets. -/
def hi : Fin 29 → ℝ :=
  ![707 / 50, 2103 / 100, 2502 / 100, 3043 / 100, 3294 / 100, 3759 / 100, 4092 / 100,
    4333 / 100, 4801 / 100, 4978 / 100, 5298 / 100, 5645 / 100, 5935 / 100, 6084 / 100,
    6512 / 100, 67085 / 1000, 6955 / 100, 7207 / 100, 7571 / 100, 7715 / 100, 7934 / 100,
    8292 / 100, 8474 / 100, 8743 / 100, 8881 / 100, 9250 / 100, 9466 / 100, 95875 / 1000,
    9884 / 100]

/-- The k-th open ordinate bracket. -/
def bracket (k : Fin 29) : Set ℝ := Set.Ioo (lo k) (hi k)

/-- Zeros of zeta in the open strip with ordinate in `(0, 100]`, read off `zetaZeroConfig`. -/
def Zpos : Set ℂ := {ρ | ρ ∈ Zeta23.zetaZeroConfig.carrier ∧ 0 < ρ.im ∧ ρ.im ≤ 100}

/-- Zeros of zeta in the open strip with ordinate in `[-100, 0)`. -/
def Zneg : Set ℂ := {ρ | ρ ∈ Zeta23.zetaZeroConfig.carrier ∧ -100 ≤ ρ.im ∧ ρ.im < 0}

/-- The point `1/2 + t i`. -/
def pt (t : ℝ) : ℂ := 1 / 2 + (t : ℂ) * I

/-! ### The brackets as data -/

theorem lo_pos : ∀ k, 0 < lo k := by
  intro k; fin_cases k <;> norm_num [lo]

theorem hi_le : ∀ k, hi k ≤ 100 := by
  intro k; fin_cases k <;> norm_num [hi]

theorem lo_lt_hi : ∀ k, lo k < hi k := by
  intro k; fin_cases k <;> norm_num [lo, hi]

theorem hi_le_lo_succ : ∀ i : Fin 28, hi i.castSucc ≤ lo i.succ := by
  intro i; fin_cases i <;> norm_num [lo, hi]

theorem lo_mono : Monotone lo :=
  Fin.monotone_iff_le_succ.2 fun i =>
    le_trans (lo_lt_hi i.castSucc).le (hi_le_lo_succ i)

/-- The brackets are pairwise disjoint and increasing. -/
theorem hi_le_lo : ∀ j k : Fin 29, j < k → hi j ≤ lo k := by
  intro j k h
  have hj : j ≠ Fin.last 28 := fun e => by
    subst e; exact absurd h (not_lt.mpr (Fin.le_last k))
  obtain ⟨i, rfl⟩ := Fin.exists_castSucc_eq.mpr hj
  exact le_trans (hi_le_lo_succ i) (lo_mono (Fin.castSucc_lt_iff_succ_le.mp h))

theorem bracket_disjoint {j k : Fin 29} (hjk : j ≠ k) : Disjoint (bracket j) (bracket k) := by
  rw [Set.disjoint_left]
  intro t htj htk
  rcases lt_or_gt_of_ne hjk with h | h
  · have := hi_le_lo j k h
    exact absurd (lt_of_lt_of_le htj.2 (le_trans this htk.1.le)) (lt_irrefl _)
  · have := hi_le_lo k j h
    exact absurd (lt_of_lt_of_le htk.2 (le_trans this htj.1.le)) (lt_irrefl _)

theorem bracket_eq_of_mem {j k : Fin 29} {t : ℝ} (hj : t ∈ bracket j) (hk : t ∈ bracket k) :
    j = k := by
  by_contra hne
  exact Set.disjoint_left.mp (bracket_disjoint hne) hj hk

theorem bracket_pos {k : Fin 29} {t : ℝ} (ht : t ∈ bracket k) : 0 < t :=
  lt_trans (lo_pos k) ht.1

theorem bracket_le {k : Fin 29} {t : ℝ} (ht : t ∈ bracket k) : t ≤ 100 :=
  le_trans ht.2.le (hi_le k)

/-- The 29 certified existence statements, indexed by `Fin 29`. -/
theorem bracket_exists : ∀ k : Fin 29, ∃ t ∈ bracket k, riemannZeta (1 / 2 + t * I) = 0 := by
  intro k
  fin_cases k
  · exact HardyFirstZero.first_zero_on_line
  · exact HardyTenZeros.zero_in_2102
  · exact HardyTenZeros.zero_in_2501
  · exact HardyTenZeros.zero_in_3042
  · exact HardyTenZeros.zero_in_3293
  · exact HardyTenZeros.zero_in_3758
  · exact HardyTenZeros.zero_in_4091
  · exact HardyTenZeros.zero_in_4332
  · exact HardyTenZeros.zero_in_4800
  · exact HardyTenZeros.zero_in_4977
  · exact RHHeight100.zero_in_5297
  · exact RHHeight100.zero_in_5644
  · exact RHHeight100.zero_in_5934
  · exact RHHeight100.zero_in_6083
  · exact RHHeight100.zero_in_6511
  · exact RHHeight100.zero_in_67075
  · exact RHHeight100.zero_in_6954
  · exact RHHeight100.zero_in_7206
  · exact RHHeight100.zero_in_7570
  · exact RHHeight100.zero_in_7714
  · exact RHHeight100.zero_in_7933
  · exact RHHeight100.zero_in_8291
  · exact RHHeight100.zero_in_8473
  · exact RHHeight100.zero_in_8742
  · exact RHHeight100.zero_in_8880
  · exact RHHeight100.zero_in_9249
  · exact RHHeight100.zero_in_9465
  · exact RHHeight100.zero_in_95865
  · exact RHHeight100.zero_in_9883

/-! ### Shared definitions: carrier, window, multiplicity -/

theorem mem_carrier_iff (ρ : ℂ) :
    ρ ∈ Zeta23.zetaZeroConfig.carrier ↔ riemannZeta ρ = 0 ∧ 0 < ρ.re ∧ ρ.re < 1 :=
  Iff.rfl

theorem Zpos_eq_window : Zpos = Zeta23.zetaZeroConfig.window 0 100 := rfl

theorem Zpos_ncard : Zpos.ncard = 29 := by
  have h : {ρ : ℂ | riemannZeta ρ = 0 ∧ 0 < ρ.re ∧ ρ.re < 1 ∧ 0 < ρ.im ∧ ρ.im ≤ 100}.ncard = 29 :=
    RHHeight100.zero_count_hundred
  simpa [Zpos, Zeta23.zetaZeroConfig, Zeta23.zetaZeros, Zeta23.IsNontrivialZero,
    and_assoc] using h

theorem Zpos_finite : Zpos.Finite :=
  Set.finite_of_ncard_ne_zero (by rw [Zpos_ncard]; norm_num)

/-- Every height-100 zero is on the critical line and simple (carrier, multiplicity and
analytic-order forms). -/
theorem Zpos_line_simple (ρ : ℂ) (hρ : ρ ∈ Zpos) :
    ρ.re = 1 / 2 ∧ Zeta23.zetaZeroConfig.mult ρ = 1 ∧ analyticOrderAt riemannZeta ρ = 1 := by
  obtain ⟨hmem, hpos, hle⟩ := hρ
  obtain ⟨hz, hre0, hre1⟩ := hmem
  obtain ⟨hre, hord⟩ := RHHeight100.rh_height_hundred ρ hz hre0 hre1 hpos hle
  exact ⟨hre, (RHHeight.toNat_analyticOrderAt_eq_one_iff ρ).mpr hord, hord⟩

/-- Cross-check of the low-height theorem: no zero has ordinate in `(0, 3]`. -/
theorem no_zero_up_to_three (ρ : ℂ) (hρ : ρ ∈ Zeta23.zetaZeroConfig.carrier) (h0 : 0 < ρ.im)
    (h3 : ρ.im ≤ 3) : False :=
  RHHeight.low_height ρ hρ.1 hρ.2.1 hρ.2.2 h0 h3

/-! ### The bijection -/

theorem pt_re (t : ℝ) : (pt t).re = 1 / 2 := by simp [pt]
theorem pt_im (t : ℝ) : (pt t).im = t := by simp [pt]

theorem pt_mem_Zpos {k : Fin 29} {t : ℝ} (ht : t ∈ bracket k)
    (hz : riemannZeta (1 / 2 + t * I) = 0) : pt t ∈ Zpos := by
  refine ⟨⟨hz, ?_, ?_⟩, ?_, ?_⟩
  · rw [pt_re]; norm_num
  · rw [pt_re]; norm_num
  · rw [pt_im]; exact bracket_pos ht
  · rw [pt_im]; exact bracket_le ht

/-- **Ordinate bijection.** There are ordinates `t k` in the k-th bracket such that
`k ↦ 1/2 + t k * i` is a bijection from `Fin 29` onto the height-100 zeros of the carrier. -/
theorem ordinate_bijection :
    ∃ t : Fin 29 → ℝ, (∀ k, t k ∈ bracket k) ∧ (∀ k, riemannZeta (1 / 2 + t k * I) = 0) ∧
      Set.BijOn (fun k => pt (t k)) Set.univ Zpos := by
  choose t ht hz using bracket_exists
  refine ⟨t, ht, hz, ?_, ?_, ?_⟩
  · intro k _
    exact pt_mem_Zpos (ht k) (hz k)
  · intro j _ k _ hjk
    have him : t j = t k := by
      have := congrArg Complex.im hjk
      simpa [pt_im] using this
    exact bracket_eq_of_mem (ht j) (him ▸ ht k)
  · have hinj : Set.InjOn (fun k => pt (t k)) Set.univ := by
      intro j _ k _ hjk
      have him : t j = t k := by
        have := congrArg Complex.im hjk
        simpa [pt_im] using this
      exact bracket_eq_of_mem (ht j) (him ▸ ht k)
    have hsub : (fun k => pt (t k)) '' Set.univ ⊆ Zpos := by
      rintro _ ⟨k, _, rfl⟩
      exact pt_mem_Zpos (ht k) (hz k)
    have hcard : ((fun k => pt (t k)) '' (Set.univ : Set (Fin 29))).ncard = 29 := by
      rw [Set.ncard_image_of_injective _ (Set.injOn_univ.mp hinj), Set.ncard_univ]; simp
    have heq := Set.eq_of_subset_of_ncard_le hsub (by rw [hcard, Zpos_ncard]) Zpos_finite
    intro ρ hρ
    rw [← heq] at hρ
    obtain ⟨k, hk, hkρ⟩ := hρ
    exact ⟨k, hk, hkρ⟩

/-- Each bracket contains the ordinate of exactly one point of the carrier. -/
theorem bracket_unique_zero (k : Fin 29) :
    ∃! ρ : ℂ, ρ ∈ Zeta23.zetaZeroConfig.carrier ∧ ρ.im ∈ bracket k := by
  obtain ⟨t, ht, hz, hbij⟩ := ordinate_bijection
  refine ⟨pt (t k), ⟨(pt_mem_Zpos (ht k) (hz k)).1, ?_⟩, ?_⟩
  · rw [pt_im]; exact ht k
  · rintro ρ ⟨hmem, hρk⟩
    have hρ : ρ ∈ Zpos := ⟨hmem, bracket_pos hρk, bracket_le hρk⟩
    obtain ⟨j, -, rfl⟩ := hbij.surjOn hρ
    have hj : t j ∈ bracket k := by rw [pt_im] at hρk; exact hρk
    have : j = k := bracket_eq_of_mem (ht j) hj
    subst this; rfl

/-- Every height-100 zero lies in exactly one certified bracket. -/
theorem zero_in_unique_bracket (ρ : ℂ) (hρ : ρ ∈ Zpos) : ∃! k : Fin 29, ρ.im ∈ bracket k := by
  obtain ⟨t, ht, hz, hbij⟩ := ordinate_bijection
  obtain ⟨j, -, rfl⟩ := hbij.surjOn hρ
  refine ⟨j, by rw [pt_im]; exact ht j, ?_⟩
  intro k hk
  rw [pt_im] at hk
  exact bracket_eq_of_mem hk (ht j)

/-- The ordinate-count version: exactly 29 zeros, every one simple on the line, in one bracket. -/
theorem zero_count_and_structure :
    Zpos.ncard = 29 ∧
    (∀ ρ ∈ Zpos, ρ.re = 1 / 2 ∧ Zeta23.zetaZeroConfig.mult ρ = 1 ∧
      analyticOrderAt riemannZeta ρ = 1 ∧ ∃! k : Fin 29, ρ.im ∈ bracket k) ∧
    (∀ k : Fin 29, ∃! ρ : ℂ, ρ ∈ Zeta23.zetaZeroConfig.carrier ∧ ρ.im ∈ bracket k) := by
  refine ⟨Zpos_ncard, fun ρ hρ => ?_, bracket_unique_zero⟩
  obtain ⟨h1, h2, h3⟩ := Zpos_line_simple ρ hρ
  exact ⟨h1, h2, h3, zero_in_unique_bracket ρ hρ⟩

/-! ### Conjugation: negative ordinates -/

theorem carrier_conj {ρ : ℂ} (hρ : ρ ∈ Zeta23.zetaZeroConfig.carrier) :
    (starRingEnd ℂ) ρ ∈ Zeta23.zetaZeroConfig.carrier := by
  obtain ⟨hz, h0, h1⟩ := hρ
  have hne : ρ ≠ 1 := fun h => by simp [h] at h1
  refine ⟨?_, ?_, ?_⟩
  · rw [Zeta23.riemannZeta_conj hne, hz, map_zero]
  · simpa using h0
  · simpa using h1

theorem mult_conj {ρ : ℂ} (hρ : ρ ∈ Zeta23.zetaZeroConfig.carrier) :
    Zeta23.zetaZeroConfig.mult ((starRingEnd ℂ) ρ) = Zeta23.zetaZeroConfig.mult ρ := by
  have hne : ρ ≠ 1 := fun h => by have := hρ.2.2; simp [h] at this
  show (analyticOrderAt riemannZeta ((starRingEnd ℂ) ρ)).toNat = (analyticOrderAt riemannZeta ρ).toNat
  rw [Zeta23.analyticOrderAt_zeta_conj hne]

/-- Complex conjugation is a bijection from the positive window to the negative window. -/
theorem conj_bijOn : Set.BijOn (starRingEnd ℂ) Zpos Zneg := by
  refine ⟨?_, ?_, ?_⟩
  · rintro ρ ⟨hρ, h0, h1⟩
    refine ⟨carrier_conj hρ, ?_, ?_⟩ <;> simp <;> linarith
  · exact (Complex.conjCLE.injective).injOn
  · intro ρ ⟨hρ, h0, h1⟩
    refine ⟨(starRingEnd ℂ) ρ, ⟨carrier_conj hρ, ?_, ?_⟩, Complex.conj_conj ρ⟩ <;> simp <;> linarith

theorem Zneg_ncard : Zneg.ncard = 29 := by
  rw [← Zpos_ncard]
  exact (Set.BijOn.ncard_eq conj_bijOn).symm

/-- Negative window: 29 zeros, each on the line and simple, each the conjugate of the zero in
exactly one bracket (that is, `Im rho` lies in exactly one reflected bracket `-bracket k`). -/
theorem Zneg_structure (ρ : ℂ) (hρ : ρ ∈ Zneg) :
    ρ.re = 1 / 2 ∧ Zeta23.zetaZeroConfig.mult ρ = 1 ∧ analyticOrderAt riemannZeta ρ = 1 ∧
      ∃! k : Fin 29, -ρ.im ∈ bracket k := by
  obtain ⟨σ, hσ, rfl⟩ := conj_bijOn.surjOn hρ
  obtain ⟨h1, h2, h3⟩ := Zpos_line_simple σ hσ
  have hσne : σ ≠ 1 := fun h => by have := hσ.1.2.2; simp [h] at this
  refine ⟨by simpa using h1, ?_, ?_, ?_⟩
  · rw [mult_conj hσ.1, h2]
  · rw [Zeta23.analyticOrderAt_zeta_conj hσne, h3]
  · simpa using zero_in_unique_bracket σ hσ

end EFCompat.Bridge

/-! ### Axiom audit -/
#print axioms EFCompat.Bridge.hi_le_lo
#print axioms EFCompat.Bridge.bracket_disjoint
#print axioms EFCompat.Bridge.bracket_exists
#print axioms EFCompat.Bridge.Zpos_ncard
#print axioms EFCompat.Bridge.Zpos_line_simple
#print axioms EFCompat.Bridge.no_zero_up_to_three
#print axioms EFCompat.Bridge.ordinate_bijection
#print axioms EFCompat.Bridge.bracket_unique_zero
#print axioms EFCompat.Bridge.zero_in_unique_bracket
#print axioms EFCompat.Bridge.zero_count_and_structure
#print axioms EFCompat.Bridge.carrier_conj
#print axioms EFCompat.Bridge.mult_conj
#print axioms EFCompat.Bridge.conj_bijOn
#print axioms EFCompat.Bridge.Zneg_ncard
#print axioms EFCompat.Bridge.Zneg_structure
