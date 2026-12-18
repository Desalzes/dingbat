import Mathlib.Algebra.Group.Int.Even
import Mathlib.Algebra.BigOperators.Group.Finset.Basic
import Mathlib.Data.Fintype.Card
import Mathlib.Data.Fintype.Prod
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.LinearCombination

/-!
# Fiber counts for base-field zeros of `S_3`

Exact counting statements from `algebraic-relations/docs/math/rational-triples.md`
behind the `AR-001` / `AR-003` small-curve censuses. Frozen statements live in
`CalcTheory.Statements`, proofs in `CalcTheory.Proofs`.
-/

namespace CalcTheory.Statements

/-- Ordered affine triples summing to zero (`rational-triples.md`, "Counting fibers"):
    in any finite abelian group of order `n`, the pairs `(P, Q)` with `P`, `Q` and `P + Q`
    all nonzero number exactly `(n - 1) * (n - 2)`. The third point `R = -(P + Q)` is
    determined, so this is the count of ordered rational point triples summing to `O`
    with all three points affine. (Applied to the rational 2-torsion subgroup it gives
    the fixed-triple count `h = (t - 1) * (t - 2)`.) -/
def s3_ordered_affine_triple_count : Prop :=
  ∀ (G : Type) [AddCommGroup G] [Fintype G] [DecidableEq G],
    (Finset.univ.filter
        (fun pq : G × G => pq.1 ≠ 0 ∧ pq.2 ≠ 0 ∧ pq.1 + pq.2 ≠ 0)).card =
      (Fintype.card G - 1) * (Fintype.card G - 2)

/-- The rational `x`-triple count `((n - 1)(n - 2) + (t - 1)(t - 2)) / 2` of
    `rational-triples.md` is an exact division: the numerator is even. -/
def s3_rational_xtriple_count_even : Prop :=
  ∀ n t : Int, 2 ∣ (n - 1) * (n - 2) + (t - 1) * (t - 2)

/-- Union-and-overlap count (`rational-triples.md`, "Union and overlap"): if `c` and `ct`
    are the rational `x`-triple counts on the curve (order `n`) and its twist (order `nt`),
    both sharing the `h` all-2-torsion triples, and `n + nt = 2 (p + 1)`, then the number of
    ordered base-field zeros of `S_3` is `c + ct - h = p (p - 1) + (p + 1 - n)^2`. -/
def s3_zero_count_union_overlap : Prop :=
  ∀ p n nt h c ct : Int,
    n + nt = 2 * (p + 1) →
    2 * c = (n - 1) * (n - 2) + h →
    2 * ct = (nt - 1) * (nt - 2) + h →
    c + ct - h = p * (p - 1) + (p + 1 - n) ^ 2

end CalcTheory.Statements

namespace CalcTheory.Proofs

open Finset in
theorem s3_ordered_affine_triple_count :
    CalcTheory.Statements.s3_ordered_affine_triple_count := by
  intro G _ _ _
  set S : Finset (G × G) :=
    univ.filter (fun pq : G × G => pq.1 ≠ 0 ∧ pq.2 ≠ 0 ∧ pq.1 + pq.2 ≠ 0) with hS
  -- Fiber over the first coordinate `P ∈ univ.erase 0`.
  have hmap : ∀ pq ∈ S, pq.1 ∈ univ.erase (0 : G) := by
    intro pq hpq
    simp only [hS, mem_filter, mem_univ, true_and] at hpq
    simpa using hpq.1
  rw [card_eq_sum_card_fiberwise hmap]
  -- Each fiber is `{P} × ((univ.erase 0).erase (-P))`.
  have hfiber : ∀ P ∈ univ.erase (0 : G),
      (S.filter (fun pq => pq.1 = P)).card = Fintype.card G - 2 := by
    intro P hP
    have hP0 : P ≠ 0 := by simpa using hP
    have himg : S.filter (fun pq => pq.1 = P) =
        ((univ.erase (0 : G)).erase (-P)).image (fun Q => (P, Q)) := by
      ext ⟨P', Q⟩
      simp only [hS, mem_filter, mem_univ, true_and, and_true, mem_image, mem_erase, ne_eq]
      constructor
      · rintro ⟨⟨h1, h2, h3⟩, rfl⟩
        refine ⟨Q, ⟨?_, h2⟩, rfl⟩
        intro hQ
        apply h3
        rw [hQ, add_neg_cancel]
      · rintro ⟨Q', ⟨hQ1, hQ2⟩, hEq⟩
        obtain ⟨rfl, rfl⟩ := Prod.mk.inj hEq
        refine ⟨⟨hP0, hQ2, ?_⟩, rfl⟩
        intro hsum
        apply hQ1
        exact (neg_eq_of_add_eq_zero_right hsum).symm
    rw [himg, card_image_of_injective _ (fun Q Q' h => (Prod.mk.inj h).2)]
    have hnegmem : -P ∈ univ.erase (0 : G) := by simpa using hP0
    rw [card_erase_of_mem hnegmem, card_erase_of_mem (mem_univ 0), card_univ]
    omega
  rw [sum_congr rfl hfiber, sum_const, smul_eq_mul, card_erase_of_mem (mem_univ 0), card_univ]

theorem s3_rational_xtriple_count_even :
    CalcTheory.Statements.s3_rational_xtriple_count_even := by
  intro n t
  have h1 : Even ((n - 1) * (n - 2)) := by
    have := Int.even_mul_succ_self (n - 2)
    rwa [show (n - 2) * (n - 2 + 1) = (n - 1) * (n - 2) by ring] at this
  have h2 : Even ((t - 1) * (t - 2)) := by
    have := Int.even_mul_succ_self (t - 2)
    rwa [show (t - 2) * (t - 2 + 1) = (t - 1) * (t - 2) by ring] at this
  exact even_iff_two_dvd.mp (h1.add h2)

theorem s3_zero_count_union_overlap :
    CalcTheory.Statements.s3_zero_count_union_overlap := by
  intro p n nt h c ct hsum hc hct
  have hnt : nt = 2 * (p + 1) - n := by linarith
  subst hnt
  have h2 : 2 * (c + ct - h) = 2 * (p * (p - 1) + (p + 1 - n) ^ 2) := by
    linear_combination hc + hct
  exact mul_left_cancel₀ (by norm_num : (2 : Int) ≠ 0) h2

end CalcTheory.Proofs
