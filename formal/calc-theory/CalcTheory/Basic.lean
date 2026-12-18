import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.LinearCombination

/-!
# Algebraic & Interval-Walk Invariants for ECDLP Research

Human-frozen target statements live in `CalcTheory.Statements` and are
machine-checked against `CalcTheory.Proofs` by `#audit_project CalcTheory strict`.
-/

/-- Short Weierstrass cubic right-hand side `x^3 + a*x + b`, over any commutative ring. -/
def weierstrassRhs {R : Type} [CommRing R] (a b x : R) : R := x ^ 3 + a * x + b

/-- Third Semaev summation polynomial `S_3(x_1, x_2, x_3)` in symmetric form. -/
def semaevS3 (a b x1 x2 x3 : Int) : Int :=
  let s1 := x1 + x2 + x3
  let s2 := x1 * x2 + (x1 + x2) * x3
  let s3 := x1 * x2 * x3
  (s2 - a) ^ 2 - 4 * s1 * (s3 + b)

/-- Third division polynomial `psi_3(x)` for `y^2 = x^3 + a*x + b`, over any commutative ring. -/
def psi3 {R : Type} [CommRing R] (a b x : R) : R :=
  3 * x ^ 4 + 6 * a * x ^ 2 + 12 * b * x - a ^ 2

/-- Leading coefficient `A` of `S_3(x_1, X, x_3)` viewed as a quadratic in `X`. -/
def s3QuadA (x1 x3 : Int) : Int := (x1 - x3) ^ 2

/-- Linear coefficient `B` of `S_3(x_1, X, x_3)` viewed as a quadratic in `X`. -/
def s3QuadB (a b x1 x3 : Int) : Int := -2 * (x1 + x3) * (x1 * x3 + a) - 4 * b

/-- Constant coefficient `C` of `S_3(x_1, X, x_3)` viewed as a quadratic in `X`. -/
def s3QuadC (a b x1 x3 : Int) : Int := (x1 * x3 - a) ^ 2 - 4 * b * (x1 + x3)

namespace CalcTheory.Statements

/-- `S_3` is symmetric in its first two coordinates. -/
def s3_symm_12 : Prop :=
  ∀ a b x1 x2 x3 : Int, semaevS3 a b x1 x2 x3 = semaevS3 a b x2 x1 x3

/-- `S_3` is symmetric in its last two coordinates. -/
def s3_symm_23 : Prop :=
  ∀ a b x1 x2 x3 : Int, semaevS3 a b x1 x2 x3 = semaevS3 a b x1 x3 x2

/-- Diagonal identity (`AR-003`): `S_3(x, x, x) = -psi_3(x)`. -/
def s3_diagonal_neg_psi3 : Prop :=
  ∀ a b x : Int, semaevS3 a b x x x = -psi3 a b x

/-- Quadratic slice expansion (`AR-004`): `S_3(x_1, X, x_3) = A*X^2 + B*X + C`. -/
def s3_quadratic_expansion : Prop :=
  ∀ a b x1 X x3 : Int,
    semaevS3 a b x1 X x3 = s3QuadA x1 x3 * X ^ 2 + s3QuadB a b x1 x3 * X + s3QuadC a b x1 x3

/-- Quadratic discriminant identity (`AR-004`): `B^2 - 4AC = 16 * f(x_1) * f(x_3)`. -/
def s3_discriminant_factorization : Prop :=
  ∀ a b x1 x3 : Int,
    (s3QuadB a b x1 x3) ^ 2 - 4 * s3QuadA x1 x3 * s3QuadC a b x1 x3 =
      16 * weierstrassRhs a b x1 * weierstrassRhs a b x3

/-- Degenerate quadratic slice linear coefficient when `x_1 = x_3`: `B = -4 * f(x_1)`. -/
def s3_degenerate_slice_coeff : Prop :=
  ∀ a b x1 : Int, s3QuadB a b x1 x1 = -4 * weierstrassRhs a b x1

/-- Curve + twist closed `S_3` zero-count identity (`AR-001`, `AR-003`). -/
def s3_closed_root_count_identity : Prop :=
  ∀ p n nt : Int,
    n + nt = 2 * (p + 1) →
    (n - 1) * (n - 2) + (nt - 1) * (nt - 2) = 2 * (p * (p - 1) + (p + 1 - n) ^ 2)

/-- Signed canonical Gaudry-Schost collision recovery (`kangaroo-n`), over any commutative ring
    (so over `Int` and over `ZMod n`, where the walk's exponents live). -/
def gs_collision_recovery : Prop :=
  ∀ {R : Type} [CommRing R] (n1 et ew st sw : R),
    sw ^ 2 = 1 →
    st * et = sw * (n1 + ew) →
    n1 = st * sw * et - ew

/-- Centered Gaudry-Schost collision recovery (`kangaroo-n`), over any commutative ring. -/
def gs_centered_collision_recovery : Prop :=
  ∀ {R : Type} [CommRing R] (n1 mid et ew st sw : R),
    sw ^ 2 = 1 →
    st * et = sw * ((n1 - mid) + ew) →
    n1 = st * sw * et - ew + mid

/-- Negation-folded precomputed-table collision recovery (`interval-precomp`, `_precomp.c`
    `solve_target`). The wild point is `sign * p_center + d * G` with `p_center = (k - mid) * G`,
    so its exponent is `sign * (k - mid) + d`; the table stores a tame point `t * G`. A hit means
    the two agree up to the tame sign `st`: `st * t = sign * (k - mid) + d`, and the recovered key
    is `k = sign * (st * t - d) + mid` (the code's two candidates `sign * (± t - d)` plus the
    recentring shift). Unlike `gs_centered_collision_recovery`, the accumulated distance `d` is
    added *after* the walk sign, because canonicalising a point to its negation class flips both
    `sign` and `d` together. Over any commutative ring, so it holds over `Int` and over `ZMod Q`,
    where the exponents live. -/
def precomp_neg_collision_recovery : Prop :=
  ∀ {R : Type} [CommRing R] (k mid t d sign st : R),
    sign ^ 2 = 1 →
    st * t = sign * (k - mid) + d →
    k = sign * (st * t - d) + mid

/-- Quadratic twist scaling invariance of `S_3` (`AR-001`, `AR-003`). -/
def s3_twist_scaling_invariance : Prop :=
  ∀ d a b x1 x2 x3 : Int,
    semaevS3 (d ^ 2 * a) (d ^ 3 * b) (d * x1) (d * x2) (d * x3) = d ^ 4 * semaevS3 a b x1 x2 x3

/-- `j = 0` order-3 curve automorphism preserves `y^2 = x^3 + b` (`AR-006`), over any commutative
    ring `R`: in particular over `F_p` with `p ≡ 1 (mod 3)`, where a primitive cube root `ω ≠ 1`
    exists. (Over `Int` the only cube root of `1` is `1`, so the integer statement said nothing.) -/
def j0_aut_curve_preservation : Prop :=
  ∀ {R : Type} [CommRing R] (ω x b y : R),
    ω ^ 3 = 1 → y ^ 2 = x ^ 3 + b → y ^ 2 = (ω * x) ^ 3 + b

/-- `j = 0` eigenvalue `lam^2 + lam + 1 = 0` satisfies `lam^3 = 1` (`AR-006`), over any
    commutative ring (the hypothesis has no integer solution; it has two in `F_p`, `p ≡ 1 (mod 3)`). -/
def j0_aut_eigenvalue_order : Prop :=
  ∀ {R : Type} [CommRing R] (lam : R), lam ^ 2 + lam + 1 = 0 → lam ^ 3 = 1

/-- `j = 1728` order-4 curve automorphism preserves `y^2 = x^3 + a*x` (`AR-010`), over any
    commutative ring: in particular over `F_p` with `p ≡ 1 (mod 4)`, where `i^2 = -1` has a root
    (it has none in `Int`). -/
def j1728_aut_curve_preservation : Prop :=
  ∀ {R : Type} [CommRing R] (i x a y : R),
    i ^ 2 = -1 → y ^ 2 = x ^ 3 + a * x → (i * y) ^ 2 = (-x) ^ 3 + a * (-x)

/-- `j = 1728` eigenvalue `lam^2 = -1` satisfies `lam^4 = 1` (`AR-010`), over any commutative
    ring. -/
def j1728_aut_eigenvalue_order : Prop :=
  ∀ {R : Type} [CommRing R] (lam : R), lam ^ 2 = -1 → lam ^ 4 = 1

/-- Cleared-denominator Velu 2-isogeny curve conservation (`AR-010`), over any commutative ring
    `R` with `x0` a root of `f` in `R` (the experiments take `R = F_p`). -/
def velu_2isog_curve_conservation : Prop :=
  ∀ {R : Type} [CommRing R] (a b x0 x : R),
    weierstrassRhs a b x0 = 0 →
    let v := 3 * x0 ^ 2 + a
    let w := x0 * v
    let a2 := a - 5 * v
    let b2 := b - 7 * w
    let dx := x - x0
    let xNum := x * dx ^ 2 + v * dx
    weierstrassRhs a b x * (dx ^ 2 - v) ^ 2 * dx ^ 2 =
      xNum ^ 3 + a2 * xNum * dx ^ 4 + b2 * dx ^ 6

/-- Cleared-denominator Velu 3-isogeny curve conservation (`AR-010`), over any commutative ring
    `R` with `x0` a root of `psi_3` in `R`. -/
def velu_3isog_curve_conservation : Prop :=
  ∀ {R : Type} [CommRing R] (a b x0 x : R),
    psi3 a b x0 = 0 →
    let v := 2 * (3 * x0 ^ 2 + a)
    let u := 4 * weierstrassRhs a b x0
    let w := u + x0 * v
    let a2 := a - 5 * v
    let b2 := b - 7 * w
    let dx := x - x0
    let xNum := x * dx ^ 2 + v * dx + u
    weierstrassRhs a b x * (dx ^ 3 - v * dx - 2 * u) ^ 2 =
      xNum ^ 3 + a2 * xNum * dx ^ 4 + b2 * dx ^ 6

end CalcTheory.Statements

namespace CalcTheory.Proofs

theorem s3_symm_12 : CalcTheory.Statements.s3_symm_12 := by
  intro a b x1 x2 x3
  simp only [semaevS3]
  ring

theorem s3_symm_23 : CalcTheory.Statements.s3_symm_23 := by
  intro a b x1 x2 x3
  simp only [semaevS3]
  ring

theorem s3_diagonal_neg_psi3 : CalcTheory.Statements.s3_diagonal_neg_psi3 := by
  intro a b x
  simp only [semaevS3, psi3]
  ring

theorem s3_quadratic_expansion : CalcTheory.Statements.s3_quadratic_expansion := by
  intro a b x1 X x3
  simp only [semaevS3, s3QuadA, s3QuadB, s3QuadC]
  ring

theorem s3_discriminant_factorization : CalcTheory.Statements.s3_discriminant_factorization := by
  intro a b x1 x3
  simp only [s3QuadA, s3QuadB, s3QuadC, weierstrassRhs]
  ring

theorem s3_degenerate_slice_coeff : CalcTheory.Statements.s3_degenerate_slice_coeff := by
  intro a b x1
  simp only [s3QuadB, weierstrassRhs]
  ring

theorem s3_closed_root_count_identity : CalcTheory.Statements.s3_closed_root_count_identity := by
  intro p n nt h
  have hnt : nt = 2 * (p + 1) - n := by linarith
  rw [hnt]
  ring

theorem gs_collision_recovery : CalcTheory.Statements.gs_collision_recovery := by
  intro R _ n1 et ew st sw hsw hcol
  calc
    n1 = sw ^ 2 * (n1 + ew) - ew := by
      rw [hsw]
      ring
    _ = sw * (sw * (n1 + ew)) - ew := by ring
    _ = sw * (st * et) - ew := by rw [← hcol]
    _ = st * sw * et - ew := by ring

theorem gs_centered_collision_recovery : CalcTheory.Statements.gs_centered_collision_recovery := by
  intro R _ n1 mid et ew st sw hsw hcol
  calc
    n1 = sw ^ 2 * ((n1 - mid) + ew) - ew + mid := by
      rw [hsw]
      ring
    _ = sw * (sw * ((n1 - mid) + ew)) - ew + mid := by ring
    _ = sw * (st * et) - ew + mid := by rw [← hcol]
    _ = st * sw * et - ew + mid := by ring

theorem precomp_neg_collision_recovery :
    CalcTheory.Statements.precomp_neg_collision_recovery := by
  intro R _ k mid t d sign st hsign hcol
  have hkey : sign * (k - mid) = st * t - d := by
    calc
      sign * (k - mid) = (sign * (k - mid) + d) - d := by ring
      _ = st * t - d := by rw [hcol]
  calc
    k = k - mid + mid := by ring
    _ = sign ^ 2 * (k - mid) + mid := by rw [hsign]; ring
    _ = sign * (sign * (k - mid)) + mid := by ring
    _ = sign * (st * t - d) + mid := by rw [hkey]

theorem s3_twist_scaling_invariance : CalcTheory.Statements.s3_twist_scaling_invariance := by
  intro d a b x1 x2 x3
  simp only [semaevS3]
  ring

theorem j0_aut_curve_preservation : CalcTheory.Statements.j0_aut_curve_preservation := by
  intro R _ ω x b y hω hy
  calc
    y ^ 2 = x ^ 3 + b := hy
    _ = ω ^ 3 * x ^ 3 + b := by rw [hω]; ring
    _ = (ω * x) ^ 3 + b := by ring

theorem j0_aut_eigenvalue_order : CalcTheory.Statements.j0_aut_eigenvalue_order := by
  intro R _ lam hlam
  linear_combination (lam - 1) * hlam

theorem j1728_aut_curve_preservation : CalcTheory.Statements.j1728_aut_curve_preservation := by
  intro R _ i x a y hi hy
  calc
    (i * y) ^ 2 = i ^ 2 * y ^ 2 := by ring
    _ = (-1) * (x ^ 3 + a * x) := by rw [hi, hy]
    _ = (-x) ^ 3 + a * (-x) := by ring

theorem j1728_aut_eigenvalue_order : CalcTheory.Statements.j1728_aut_eigenvalue_order := by
  intro R _ lam hlam
  linear_combination (lam ^ 2 - 1) * hlam

theorem velu_2isog_curve_conservation : CalcTheory.Statements.velu_2isog_curve_conservation := by
  intro R _ a b x0 x hroot
  simp only [weierstrassRhs] at hroot ⊢
  have hb : b = -(x0 ^ 3 + a * x0) := by linear_combination hroot
  rw [hb]
  ring

theorem velu_3isog_curve_conservation : CalcTheory.Statements.velu_3isog_curve_conservation := by
  intro R _ a b x0 x hpsi
  simp only [psi3, weierstrassRhs] at hpsi ⊢
  linear_combination
    (-(6 * x ^ 5 - 30 * x0 * x ^ 4 + 48 * x0 ^ 2 * x ^ 3 - 36 * x0 ^ 3 * x ^ 2 +
      18 * x0 ^ 4 * x - 6 * x0 ^ 5 - 12 * b * x ^ 2 + 24 * b * x0 * x - 12 * b * x0 ^ 2 -
      4 * a * x ^ 3 + 12 * a * x0 ^ 2 * x - 8 * a * x0 ^ 3)) * hpsi

end CalcTheory.Proofs
