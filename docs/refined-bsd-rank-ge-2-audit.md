# Refined BSD Leading-Coefficient Formula at Rank >= 2: Computational Audit and Research Blueprint

Date: December 2026

## 1. Executive Summary and Epistemic Status

On December 19, 2026, OpenAI released Lean-verified preprints (Family 386) claiming proofs of the weak Birch and Swinnerton-Dyer (BSD) rank conjecture (`ord_{s=1} L(E, s) = rank E(Q)`) and finiteness of the Tate-Shafarevich group `Sha` for abelian varieties over number fields. Independent kernel checks reported 40/40 passes across four Lean kernels, while formal peer review and statement-fidelity audits remain ongoing.

OpenAI's own release notes state explicitly:

> "The rank result over Q leaves the leading coefficient undetermined in general."

Its earlier exact-formula preprints address only Selmer coranks 0 and 1. The exact refined BSD leading-coefficient formula at algebraic rank `r >= 2` therefore remains open over `Q`:

```
L^(r)(E, 1) / r! = (Omega_E * R_E * |Sha(E/Q)| * prod_v c_v) / |E(Q)_tors|^2
```

This note records our independent PARI/GP computational audit across ranks 2, 3, and 4, documents the three structural walls separating weak BSD from the exact leading coefficient, and lays out a three-track research plan.

### Epistemic Boundary

- **Proved (Classical / Peer-Reviewed):** Gross-Zagier and Kolyvagin theorems for `r <= 1`; Cassels-Tate isogeny invariance of the refined BSD quotient across all ranks `r`; Schneider's p-adic BSD formula for the p-part modulo non-degeneracy of the p-adic height pairing and the Iwasawa Main Conjecture.
- **Claimed / Under Verification:** OpenAI Family 386 (December 19, 2026) preprints asserting weak BSD rank equality and finiteness of `Sha(E/Q)` for all `r`.
- **Numerically Verified (This Audit, PARI/GP and Python):**
  - Exact complex and p-adic refined BSD leading coefficients at rank 2 (`389.a1`, Banwait CM family) and rank 3 (`5077.a1` at both anomalous `p = 5` and non-anomalous `p = 7`).
  - Exact rank-2 Cassels 2-isogeny invariance (`12544.g1` vs. `12544.g2`).
  - Independent reproduction of p-adic regulator excess (`v_p(R_p) > r` despite `|Sha|_an = 1`) on `48672.n2` (`p = 5`) and `69696.i2` (`p = 37`), plus two additional hits: congruent number curve `E_34` (`p = 61`, where `Sha[p^infty] = 0` is proved for `p <= 840000`) and rank-4 `234446.a1` (`p = 7`).
  - Independent pure-Python verification of Francesco Naccarato's `FNacc/High-ranks` families (`rank >= 23` over `Q` and `rank >= 24` over `Q(i)`), together with a K3 fibration conductor-growth probe confirming those high-rank conductors blow up too rapidly for direct complex BSD evaluation.

## 2. Computational Audit Results (PARI/GP)

All PARI/GP scripts live in `experiments/bsd-refined-leading/bsd/`. Complex evaluations use 38-digit working precision (`parisizemax` up to 4 GB for modular symbols).

### 2.1 Calibration Control: `389.a1` (Rank 2, `N = 389`)

Minimal-conductor rank-2 curve `[0, 1, 1, -2, 0]`, generators `(0, 0)` and `(1, 0)`, `Delta = 389 > 0` (`c_inf = 2`), `|E(Q)_tors| = 1`, `prod c_v = 1`.

- Complex BSD: `Omega_E+ = 2.490212560855055`, `Omega_E = 4.980425121710110`, `R_E = 0.152460177943144`, `L''(E, 1)/2! = 0.759316500288427`, `|Sha|_an = 1.000000000000`.
- p-adic BSD (`p = 5`, `prec = 6`): `a_5 = -3` (good ordinary, non-anomalous), `v_5(e_5) = 0`, `v_5(R_5) = 2`, `c_0 = O(5^8)`, `c_1 = O(5^6)`, `c_2 = 3 + 4*5 + 3*5^2 + 2*5^3 + 3*5^4 + O(5^5)`.
- Exact GP normalization check: `(c_2 * log_5(6)^2) / (e_5 * R_5 * prod c_v / |tors|^2) = 2 + O(5^5) = c_inf * |Sha|`.

### 2.2 Rank-3 Complex and p-adic BSD: `5077.a1` (Rank 3, `N = 5077`)

Minimal-conductor rank-3 curve `[0, 0, 1, -7, 6]`, generators `(1, 0)`, `(2, 0)`, `(0, 2)`, `Delta = 5077 > 0` (`c_inf = 2`), `|E(Q)_tors| = 1`, `prod c_v = 1`.

- Complex BSD: `Omega_E+ = 2.075843991543467`, `Omega_E = 4.151687983086933`, `R_E = 0.417143558758384`, `L'''(E, 1)/3! = 1.731849900119301`, `|Sha|_an = 1.000000000000`.
- Anomalous prime `p = 5`: `a_5 = -4 == 1 (mod 5)`, giving `v_5(e_5) = 2` and `v_5(R_5) = 1` (`2 + 1 = 3 = r`). Full p-adic modular symbols (`msfromell` + `mspadicinit` + `mspadicseries`) yield `(mu_5, lambda_5) = (0, 3)`, `c_3 = 3 + 4*5 + 4*5^2 + O(5^3)`, and leading-term ratio `2 + O(5^3) = c_inf * |Sha|`.
- Non-anomalous prime `p = 7`: `a_7 = -4`, `v_7(e_7) = 0`, `v_7(R_7) = 3`, `(mu_7, lambda_7) = (0, 3)`, `c_3 = 4 + 7 + 2*7^2 + O(7^3)`, and leading-term ratio `2 + O(7^3) = c_inf * |Sha|`.
- Regulator scan across all good ordinary primes `p <= 97`: zero regulator excess detected (`p = 5` is the only anomalous prime in range).

### 2.3 Rank-2 Cassels 2-Isogeny Invariance (`N = 12544`)

Comparing `12544.g1` (`y^2 = x^3 - 56x`, `Delta > 0`, `c_inf = 2`) against its 2-isogenous curve `12544.g2` (`y^2 = x^3 + 14x`, `Delta < 0`, `c_inf = 1`):

- Ratios `g2 / g1` equal `1.000000000000000` for `L''(E, 1)/2! = 5.688655239421041`, `Omega_E = 1.917013667193227`, `R_E = 2.967456798443184`, `prod c_v = 4`, and `|Sha|_an = 1`.
- Mechanism: the 2-isogeny doubles `Omega_E+` (`0.958506833596613 -> 1.917013667193227`) while flipping `sgn(Delta)` (`c_inf: 2 -> 1`), leaving `Omega_E` unchanged; generator heights scale by `2` and `1/2`, preserving `R_E`.

### 2.4 p-adic Regulator Excess Across Ranks 2 and 4

All curves below verified complex `|Sha|_an = 1.000000000000`:

| Curve | Rank | N | Prime p | a_p | v_p(e_p) | v_p(R_p) | Phenomenon |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `9248.c1` (`y^2 = x^3 - 17x`) | 2 | 9248 | 5 | -4 | 2 | 0 | Anomalous cancellation (`2 + 0 = 2`) |
| `69696.i2` (`y^2 = x^3 + 33x`) | 2 | 69696 | 5 | -4 | 2 | 0 | Anomalous cancellation (`2 + 0 = 2`) |
| `73984.d2` (`y^2 = x^3 + 34x`) | 2 | 73984 | 5 | -2 | 0 | 2 | Generic (`0 + 2 = 2`) |
| `48672.n2` (`y^2 = x^3 + 39x`) | 2 | 48672 | 5 | -2 | 0 | **3** | **Regulator excess (+1 over r), `|Sha| = 1`** |
| `69696.i2` (`y^2 = x^3 + 33x`) | 2 | 69696 | 37 | 2 | 0 | **3** | **Regulator excess (+1 over r), `|Sha| = 1`** |
| `E_34` (`y^2 = x^3 - 1156x`) | 2 | 18496 | 61 | -10 | 0 | **3** | **Regulator excess (+1 over r), `Sha[p^infty] = 0` proved for `p <= 840000`** |
| `234446.a1` (`[1, -1, 0, -79, 289]`) | 4 | 234446 | 5 | -4 | 2 | 2 | Anomalous cancellation (`2 + 2 = 4`) |
| `234446.a1` (`[1, -1, 0, -79, 289]`) | 4 | 234446 | 7 | -5 | 0 | **5** | **Rank-4 regulator excess (+1 over r), `|Sha| = 1`** |

For `234446.a1` (saturated basis `[[6, -5], [4, 3], [5, -2], [8, -15]]`), all other good ordinary primes `11 <= p <= 97` were generic (`v_p(R_p) = 4`). A Mordell rank-2 scan (`y^2 = x^3 + k`, `|k| <= 500`, `N <= 150000`) audited 20 rank-2 curves and found 0 hits with `|Sha|_an >= 4`.

## 3. Three Structural Walls

1. **p-adic vs. Complex Regulator Gap:** Even full p-adic BSD for every prime `p` determines only `v_p(L_p^(r)(E, 1) / (r! * e_p * R_p))`, not the Archimedean quotient `L^(r)(E, 1) / (r! * Omega_E * R_E)`. No general bridge connects `det(<P_i, P_j>_inf)` to `det(<P_i, P_j>_p)` for `r >= 2`.
2. **Non-Degeneracy and Regulator Excess:** Schneider's p-adic leading-coefficient formula requires `det(<P_i, P_j>_p) != 0` (unproved in general for `r >= 2`). Even when non-degenerate, the hits on `48672.n2` (`p = 5`), `69696.i2` (`p = 37`), `E_34` (`p = 61`), and `234446.a1` (`p = 7`) show `v_p(R_p) > r` can occur with trivial `Sha`, so Iwasawa characteristic ideals cannot isolate `|Sha[p^infty]|` without exact control of the p-adic height pairing.
3. **Rank-1 Euler-System Collapse:** Classical Heegner points and Kolyvagin systems map to torsion at `r >= 2` (verified explicitly on `389.a1` in `exp_a_heegner_collapse.gp` and `exp_a2_kolyvagin_ringclass.gp`). Controlling higher-rank Selmer structure requires genuine rank-r Euler systems or derived Nekovar Selmer complexes.

## 4. Next Research Tracks

- **Track A (Non-Trivial `Sha` at Rank >= 2):** Extend the `p`-adic modular symbol and regulator audit to rank-2 curves with genuine `|Sha| >= 4` at primes dividing `|Sha|`.
- **Track B (Regulator Excess Census):** Sweep `delta_p(E) = v_p(R_p) - r` across `r >= 2`, `N < 10000`, `p < 50`, correlating `delta_p(E) > 0` with formal group logarithm degeneracy modulo `p^2`, anomalous reductions, and Tamagawa factors.
- **Track C (Lean 4 Algebraic Capsules):** Formalize Cassels-Tate isogeny invariance of the refined BSD quotient and p-adic valuation bookkeeping (anomalous cancellation and excess bounds) in `formal/calc-theory/`, keeping unconditional Mathlib results strictly separated from any conditional Family 386 assumptions.
