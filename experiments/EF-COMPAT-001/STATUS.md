# STATUS - EF-COMPAT-001

Live ledger. Every check lists the command that produced it; raw logs live in `logs/` (git-ignored). Updated: 2026-12-14.

## Gates

| Gate | Meaning | State |
|---|---|---|
| G0 | inputs pinned, originals untouched | **passed 2026-12-13** (`sources.lock.json`, commit `46a2fb3`) |
| G1 | every component reproduces independently | **passed 2026-12-13 (8/8)** (`8efed8f`; management receipts issued on hub `master`) |
| G2 | one common environment, statements preserved | **passed 2026-12-14** (route P1+P3, `v4.35.0-rc2` / Mathlib `065356127b1d`, 316 `.olean` modules; G2.1, G2.2, G2.3 verified) |
| G3 | proved semantic bridges | **bridges 1-3 proved 2026-12-17** (ordinate/zero-count/multiplicity/conjugation, Fourier convention, interval bridge for `a = 4/5`; see Phase 3 ledger). Open inside G3: the roadmap's own test function, a numeric enclosure for `a = 1/2`, and the explicit-formula tail; gate closure is the management session's call |

## Phase 1 ledger (8 / 8 passed)

All builds ran strictly sequentially (CPU-only, single Lean build at a time). All admitted axiom audits returned strictly `[propext, Classical.choice, Quot.sound]` with zero `sorryAx`, zero `Lean.ofReduceBool`, zero `native_decide` auxiliary axioms, and zero custom axioms.

| Check | Description | State | Command | Log |
|---|---|---|---|---|
| A1 | zeta23 minimal import closure rebuilds | **passed** (9015 jobs, exit 0) | `(cd <engine-checkout>/riemann-study/sources/zeta-23-lean/zeta23 && lake exe cache get! && lake build)` | `logs/a1.log`, `logs/phase1.log` |
| A2 | zeta23 headline theorem axiom audit | **passed** (`[propext, Classical.choice, Quot.sound]` only) | `(cd <engine-checkout>/riemann-study/sources/zeta-23-lean/zeta23 && lake env lean .../fixtures/A2_Zeta23AxiomAudit.lean)` | `logs/a2.log` |
| B1 | LeanCert build + rigorous log enclosure, kernel mode | **passed** (`LeanCert` 8620 jobs, exit 0; 3 log theorems kernel-clean + `#assert_trust kernel`) | `bash scripts/phase1-builds.sh b1` + `(cd sources/leancert && lake env lean .../fixtures/B1_LeanCertLogKernel.lean)` | `logs/b1.log` |
| B2 | LeanCert trig enclosure + interval integration, kernel mode | **passed** (7 theorems kernel-clean + `#assert_trust kernel`; see diagnostic notes below) | `(cd sources/leancert && lake env lean .../fixtures/B2_LeanCertTrigIntegralKernel.lean)` | `logs/b2.log` |
| B3 | LeanCert finite certified sum, kernel mode | **passed** (3 theorems including 29-term sum + `Real.log` sum, kernel-clean + `#assert_trust kernel`) | `(cd sources/leancert && lake env lean .../fixtures/B3_LeanCertFinSumKernel.lean)` | `logs/b3.log` |
| C1 | zeta-lab height-100 zero count = 29 rebuilds | **passed** (102 `.olean` modules + `CheckMain100.lean`, exit 0) | `bash scripts/phase1-builds.sh c1` (calls `lake exe cache get!` in `sources/zeta-lab/lean` + `scripts/build-rh100.sh`) | `logs/c1.log`, `logs/phase1.log` |
| C2 | completeness + multiplicity statements verified | **passed** (`RHHeight100.rh_height_hundred`, `zero_count_hundred`, `ncount_three_hundred`, `low_height`; standard axioms only) | `lean -DautoImplicit=false -DrelaxedAutoImplicit=false fixtures/C2_ZetaLabCompletenessAudit.lean` (v4.35.0-rc2) | `logs/c2.log` |
| C3 | certified ordinate brackets exposed | **passed** (all 29 explicit rational `Set.Ioo lo hi` theorems of width `1/100 = 0.01`, standard axioms only) | `lean -DautoImplicit=false -DrelaxedAutoImplicit=false fixtures/C3_ZetaLabBracketsAudit.lean` (v4.35.0-rc2) | `logs/c3.log` |

### Verified declarations and axiom closures

- **A2 (`zeta23`, v4.33.0-rc2, `fixtures/A2_Zeta23AxiomAudit.lean`)**:
  - `Zeta23.WeilEF.EF_lit_zetaZeroConfig : Zeta23.EF.EF_lit Zeta23.zetaZeroConfig`
  - `Zeta23.zetaEF : Zeta23.EF.EF_lit Zeta23.zetaZeroConfig`
  - `Zeta23.paperInputs_zeta : Zeta23.PaperInputs Zeta23.zetaZeroConfig`
  - Axioms for all three: `[propext, Classical.choice, Quot.sound]`.
  - Upstream `<engine-checkout>/riemann-study/sources/zeta-23-lean` was never modified.

- **B1, B2, B3 (`leancert`, v4.36.0, `fixtures/B1..B3_*.lean`)**:
  - Tactic syntax verified directly from `LeanCert/Test/TrustModes.lean`: `set_option leancert.trust "kernel"`, per-invocation `(trust := kernel)` on `leancert`, `interval_decide`, `certify_bound`, `finsum_bound`, and `#assert_trust kernel <thm>`.
  - **B1**: `b1_log2_upper` (`Real.log 2 < 7/10`), `b1_log2_lower` (`69/100 < Real.log 2`), `b1_log2_interval` (`∀ x ∈ Set.Icc 2 3, Real.log x ≤ 11/10`). All `[propext, Classical.choice, Quot.sound]`.
  - **B2**: `b2_cos_point` (`Real.cos 1 < 55/100`), `b2_sin_point` (`84/100 < Real.sin 1`), `b2_cos_interval` (`∀ x ∈ Set.Icc 0 (1/2), 87/100 ≤ Real.cos x`), `b2_poly_kernel_integral` (`(∫ u in 0..1, (1 - u^2)^3) = 16/35`), `b2_transcendental_integral_upper` (`(∫ x in 0..1, Real.exp x) ≤ 2`), `b2_transcendental_integral_lower` (`3/2 ≤ (∫ x in 0..1, Real.exp x)`), `b2_sin_integral_upper` (`(∫ x in 0..1, Real.sin x) ≤ 1`). All `[propext, Classical.choice, Quot.sound]`.
  - **B2 diagnostic notes (preserved in `logs/b2.log`)**:
    1. `leancert` numerical partition search on `∫ x in 0..1, Real.cos x ≤ 9/10` exhausted partitions without closing (coarse `cos` range in `searchPartitionUpperCandidate`), whereas pointwise/interval trig tactics (`interval_decide`, `certify_bound`) produce sharp Taylor-reduced enclosures in kernel mode.
    2. Tight partition integration (`17/10 ≤ ∫ x in 0..1, Real.exp x`, margin ~0.018) hit the default 200,000 `whnf` heartbeats in kernel mode, while margin ~0.22 (`3/2 ≤ ∫ exp`) closed quickly. For EF-001A, evaluating the closed-form analytic Fourier transform `h_a(t)` via integration by parts + trig interval arithmetic + `finsum_bound` avoids numerical quadrature bottlenecks completely.
  - **B3**: `b3_finsum_inv_sq_29` (`∑ k ∈ Icc 1 29, 1/(k*k) ≤ 17/10`), `b3_finsum_inv_sq_29_lower` (`16/10 ≤ ...`), `b3_finsum_log_10` (`∑ k ∈ Icc 1 10, Real.log k ≤ 16`). All `[propext, Classical.choice, Quot.sound]`.

- **C1, C2 (`zeta-lab`, v4.35.0-rc2, `hunts/rh_height_lean/lean/`, `fixtures/C2_ZetaLabCompletenessAudit.lean`)**:
  - `RHHeight100` lives under `sources/zeta-lab/hunts/rh_height_lean/lean/` (not in `sources/zeta-lab/lean/lakefile.toml` default targets). Upstream `build.sh` waits for `MemAvailable >= 30 GiB`, which never clears on a 29 GiB host; `scripts/build-rh100.sh` replays the exact 102-module sequence with a 2 GiB gate without modifying upstream sources, writing `.olean`s to git-ignored `environments/zero-native/rh100-out/`.
  - Verified headline theorems (all `[propext, Classical.choice, Quot.sound]`):
    - `RHHeight100.rh_height_hundred : ∀ ρ : ℂ, riemannZeta ρ = 0 → 0 < ρ.re → ρ.re < 1 → 0 < ρ.im → ρ.im ≤ 100 → ρ.re = 1 / 2 ∧ analyticOrderAt riemannZeta ρ = 1`
    - `RHHeight100.zero_count_hundred : {ρ : ℂ | riemannZeta ρ = 0 ∧ 0 < ρ.re ∧ ρ.re < 1 ∧ 0 < ρ.im ∧ ρ.im ≤ 100}.ncard = 29`
    - `RHHeight100.ncount_three_hundred : Zeta23.Ncount 3 100 = 29`
    - `RHHeight.low_height : ∀ ρ : ℂ, riemannZeta ρ = 0 → 0 < ρ.re → ρ.re < 1 → 0 < ρ.im → ρ.im ≤ 3 → False`
    - `RHHeight.toNat_analyticOrderAt_eq_one_iff : ∀ ρ : ℂ, (analyticOrderAt riemannZeta ρ).toNat = 1 ↔ analyticOrderAt riemannZeta ρ = 1` (already bridges `RHHeight100` simplicity to `Zeta23.zeroMult`).

- **C3 (`zeta-lab` ordinate brackets, `fixtures/C3_ZetaLabBracketsAudit.lean`)**:
  - **YES, `zeta-lab` directly exports all 29 certified ordinate interval brackets as individual kernel-checked theorems.**
  - Note: the aggregated theorem `RHHeight100.twenty_nine_zeros_on_line_below_hundred` erases the explicit endpoints into `∃ ts : Fin 29 → ℝ, StrictMono ts ∧ ∀ k, 0 < ts k ∧ ts k < 100 ∧ riemannZeta (1 / 2 + ts k * I) = 0`, but its 29 constituent theorems ARE publicly exported and directly usable:
    - 1 in `HardyFirstZero`: `first_zero_on_line` on `Ioo (1413/100) (707/50)` = `(14.13, 14.14)`
    - 9 in `HardyTenZeros`: `zero_in_2102`, `2501`, `3042`, `3293`, `3758`, `4091`, `4332`, `4800`, `4977`, each `∃ t ∈ Set.Ioo (a/100) ((a+1)/100), riemannZeta (1/2 + t * I) = 0`
    - 19 in `RHHeight100`: `zero_in_5297`, `5644`, `5934`, `6083`, `6511`, `67075` (`67075/1000 .. 67085/1000`), `6954`, `7206`, `7570`, `7714`, `7933`, `8291`, `8473`, `8742`, `8880`, `9249`, `9465`, `95865` (`95865/1000 .. 95875/1000`), `9883`
  - Every bracket has exact rational width `1/100 = 0.01`, pairwise disjoint and strictly increasing inside `(14.13, 98.84) ⊂ (0, 100)`. Every one of the 29 theorems depends strictly on `[propext, Classical.choice, Quot.sound]`.
  - **Fallback reference (`sources/zeta`, Mercuri)**: `Zeta.Certificates.EulerMaclaurin.Batch0001.batch : BatchSpec 52 1000 1000 149500 1000` seals individual zero intervals inside the private `.olean` via `BatchSpec` (existential `CertifiedZeroIntervals` exposing only count + head/tail endpoints), so `zeta-lab`'s 29 explicit `Set.Ioo` theorems are actually strictly cleaner for EF-001A than Mercuri's top-level `BatchSpec` API. If width `< 0.01` is ever needed for EF-001A's `1e-8` stretch target, tighter boxes can be generated via `zeta-lab`'s `zero_of_tables100` or extracted from Mercuri's per-interval `ZIntervalEM.Certificate`.

## Phase 2 diagnostics (toolchain & Mathlib compatibility)

Exact toolchains and `lake-manifest.json` pins verified directly on disk (2026-12-13):

| Component | Lean toolchain | Mathlib rev | Batteries / Qq / Aesop | Key compatibility notes |
|---|---|---|---|---|
| **A: zeta23** (`11b6c7e`, `zeta23/`) | `v4.33.0-rc2` | `51e6992efd06` | `76e1c118` / `ef42f894` / `7db81900` | Pre-module-system. |
| **C: zeta-lab** (`31fad93`, `lean/`, `lean/bridge/`, `lean/vendor/zeta23/`, `hunts/rh_height_lean/lean/`) | `v4.35.0-rc2` | `065356127b1d` | `ed9b316a` / `786b7acd` / `75d936c7` | **Module-system migrated.** Already vendors `Zeta23` (from upstream `3635e748`) in `lean/vendor/zeta23` and reuses it in `lean/bridge/` (`Zeta23Bridge`) AND `RHHeight100`. |
| **B: leancert** (`fe6aa49`) | `v4.36.0` | `fc4f59e577fe` | `b4b25a38` / `ff055a2f` / `66ff77cf` | **Module-system migrated** (`9a8e329`). Historical commit `d3e7f686` (`2fde8a7`) targets `v4.35.0` and already contains `leancert.trust = "kernel"` and `#assert_trust kernel`. |
| **D: zeta / Mercuri** (`4704234`) | `v4.35.0` | `56a005855ea1` | `66e46918` / `dce0ad79` / `4a174c49` | Module-system migrated; already pulls `leancert @ d3e7f686` via `PrimeNumberTheoremAnd`. |
| **Hub (`Calc_Theory`)** | `v4.36.0` | `fc4f59e577fe` | `b4b25a38` / `ff055a2f` / `66ff77cf` | **Corrected**: hub `lean-toolchain` is `v4.36.0` (matches `leancert @ fe6aa49`), NOT `v4.16.0`. Host `elan` currently has `v4.16.0`, `v4.33.0-rc2`, `v4.35.0-rc2`, `v4.36.0` cached. |

### Route P1-P6 assessment and recommendation for Gate G2

1. **P1 (existing bridge env in `zeta-lab`, `v4.35.0-rc2` / Mathlib `065356127b1d`) ALREADY EXISTS and solves the A+C pair**:
   - `sources/zeta-lab/lean/bridge/` (`Zeta23Bridge`) and `sources/zeta-lab/hunts/rh_height_lean/lean/` (`RHHeight100`) already build on top of `sources/zeta-lab/lean/vendor/zeta23/` at `v4.35.0-rc2` / Mathlib `065356127b1d`.
   - `vendor/zeta23/Zeta23/WeilEF/Main.lean` differs from upstream `11b6c7e` ONLY by the Lean 4.35 module header (`module`, `public import`, `@[expose] public section`), preserving `Zeta23.WeilEF.EF_lit_zetaZeroConfig` and `Zeta23.zetaEF` verbatim.
   - `RHHeight100` ALREADY consumes `Zeta23.Ncount`, `Zeta23.mu`, and `Zeta23.zeroMult` directly, eliminating almost all Phase 3 A-to-C definition-bridge friction.
2. **Recommended Gate G2 execution plan (two-step pairwise check)**:
   - **Step G2.1 (A+C pair on P1, `v4.35.0-rc2`)**: Compile `Zeta23.WeilEF.Main` and `Zeta23.Final` from `sources/zeta-lab/lean/vendor/zeta23` into `environments/unified/` (reusing the 38 `Zeta23` `.olean`s already built in C1) and verify `EF_lit_zetaZeroConfig` + `RHHeight100.rh_height_hundred` + all 29 brackets compile in one file with standard axioms only.
   - **Step G2.2 (adding B = LeanCert, compare P1/P3 vs P4)**:
     - **Route P1+P3 (`v4.35.0-rc2`)**: Test porting the minimal kernel-only `LeanCert` subset (from `d3e7f686`, `v4.35.0`, or `fe6aa49`, `v4.36.0`) onto `v4.35.0-rc2` / Mathlib `065356127b1d`.
     - **Route P4 (`v4.36.0`, Mathlib `fc4f59e577fe`)**: Because `vendor/zeta23` and `RHHeight100` have already completed the Lean 4.35 module-system migration, test forward-porting `vendor/zeta23` (WeilEF closure) + `RHHeight100` one minor version from `v4.35.0-rc2` to `v4.36.0`. This uses `leancert @ fe6aa49` completely unmodified AND aligns with the hub `Calc_Theory` toolchain (`v4.36.0`).
     - Select whichever of P1+P3 vs P4 yields the smaller, cleaner, zero-statement-drift diff.

## Phase 2 ledger (Gate G2 passed 2026-12-14)

All G2 builds and replays ran strictly sequentially (one `lean` process at a time, CPU-only, `nice -n 10`, `-j 2`, `MemAvailable >= 2 GiB` gate). All upstream clones (`sources/leancert`, `sources/zeta-lab`, `sources/zeta`, and hub `riemann-study/sources/zeta-23-lean`) remain 100% unmodified (`git status` clean). Unified artifacts live in git-ignored `environments/unified/out/` (316 `.olean` modules: 102 symlinked read-only from `environments/zero-native/rh100-out/`, 79 newly compiled vendored `Zeta23` modules, 135 newly compiled `LeanCert` kernel-tactic modules). See `environments/unified/BUILD.md`.

| Check | Description | State | Command (single replay or build) | Wall / Peak RSS | Log & sha256 |
|---|---|---|---|---|---|
| G2.1-build | Compile 79 missing vendored `Zeta23` modules (`WeilEF.Main` + `Final`) on `v4.35.0-rc2`, reusing 102 `rh100-out` `.olean`s | **passed** (exit 0; 117/117 `Zeta23` modules ready) | `bash experiments/EF-COMPAT-001/scripts/build-g2-ac.sh` | 8m 17.91s / 3,484,028 kB (3.32 GiB) | `logs/g2_1_build.log` (`471ab7aa0f17177ba07abc19724e35bf5b96ab06e6767f73cbeefe7d34859762`) |
| G2.1 | Joint A+C fixture (`fixtures/G2_1_ACJoint.lean`): WeilEF + Final + `RHHeight100` + 29 brackets + definitional identity proofs | **passed** (exit 0; 43/43 declarations strictly `[propext, Classical.choice, Quot.sound]`) | `bash experiments/EF-COMPAT-001/scripts/replay-unified.sh experiments/EF-COMPAT-001/fixtures/G2_1_ACJoint.lean` | 0m 09.41s / 3,305,160 kB (3.15 GiB) | `logs/g2_1_acjoint.log` (`cc23d6bd3ba88df9c7b2fbc203bee34d0eaf2ad781fc6851d35e6e4114d7ea6f`) |
| G2.2a-unmod | Probe compiling unmodified `LeanCert @ fe6aa49` subset on `v4.35.0-rc2` | **failed as expected at module 15/135** (exit 1; `LeanCert/Core/Taylor.lean:128` `EventuallyEq` `propext`) | `UNMODIFIED=1 bash experiments/EF-COMPAT-001/scripts/build-g2-leancert.sh` | 0m 29.04s / 1,695,868 kB (1.62 GiB) | `logs/g2_2a_leancert_unmodified.log` (`36ec742924492094d9e5c9de42f7316a560ee804b82a4fc9aec64a73f19faa9e`) |
| G2.2a-build | Compile 135-module `LeanCert` kernel-tactic subset (`fe6aa49` + tracked 3-line patch `patches/leancert-fe6aa49-to-v435.patch`) on `v4.35.0-rc2` | **passed** (exit 0; 135/135 modules compiled; 0 statement drift) | `bash experiments/EF-COMPAT-001/scripts/build-g2-leancert.sh` | 4m 41.62s + 0m 20.06s (5m 01.68s patched; 5m 30.72s total incl. first 14) / 2,130,596 kB (2.03 GiB) | `logs/g2_2a_leancert_build.log` (`673796b9690c3ddf814e31c9649778b7739f661f0a1c51726943c3055211fd32`), `logs/g2_2a_leancert_build_part2.log` (`0a2cd4c54413228b73329e81e183a452369b43b0df45305ac97550a666d3c1c7`) |
| G2.2b-probe | Route P4 feasibility probe: compile 5 leaf modules of `vendor/zeta23` + `ZetaLean` against `v4.36.0` / Mathlib `fc4f59e5` | **mixed / hit Mathlib API breakages** (`Defs`, `InstancePriorities`, `ZetaLean.Rigor`, `ZetaLean.IntervalExp` ok; `Zeta23.FromPNTPlus.StrongPNTPrefix` failed with unknown constant + `ring` error) | (probe logged in `logs/g2_2b_p4_probe.log`; temp output `p4-probe/` removed) | 0m 39.01s across 4 active probes / 3,138,736 kB (2.99 GiB) | `logs/g2_2b_p4_probe.log` (`1fbd7cbfdd6c15cf976b5040d1faf757574be9f95ed8dac80d439f51f032a387`) |
| G2.3 | Three-way A+B+C joint smoke (`fixtures/G2_2_ABCJoint.lean`): WeilEF + `RHHeight100` + LeanCert `trust := kernel` (`interval_decide`, `certify_bound`, `leancert`, `finsum_bound`, `#assert_trust kernel`) | **passed** (exit 0; 12/12 theorems `#assert_trust kernel` + `[propext, Classical.choice, Quot.sound]`) | `bash experiments/EF-COMPAT-001/scripts/replay-unified.sh experiments/EF-COMPAT-001/fixtures/G2_2_ABCJoint.lean` | 0m 07.70s / 3,652,456 kB (3.48 GiB) | `logs/g2_3_abcjoint.log` (`773835d3699f1a72aa7e8d79622d7b268445f96d0e87b997dbd7dd52cc0c9154`) |

### Vendored-vs-upstream statement-identity audit (G2.1)

Compared all 117 modules in the `Zeta23.Final` closure (which contains the 57-module `Zeta23.WeilEF.Main` closure) in `sources/zeta-lab/lean/vendor/zeta23/` against read-only upstream `<engine-checkout>/riemann-study/sources/zeta-23-lean/zeta23/` (`11b6c7e`):

- `Zeta23/WeilEF/Main.lean`, `Zeta23/Final.lean`, `Zeta23/ExplicitFormula.lean`, `Zeta23/Statement.lean`, `Zeta23/Statement/SeamClosed.lean`, `Zeta23/Defs.lean`, `Zeta23/Hypotheses.lean`: **identical except for the Lean 4.35 module header** (`module`, `public import`, `@[expose] public section`).
- Across all 57 modules in `Zeta23.WeilEF.Main`: 43 files differ only by the module header. The remaining 14 files contain only:
  - 7 `Zeta23/LinAlg/*.lean` files: 3-line comment wording edit in the file header comment (zero code changes).
  - `Zeta23/FromPNTPlus/EulerMaclaurin.lean`: upstream already carried the module header after the license block (identical).
  - `Zeta23/FromPNTPlus/Tactic/AdditiveCombination.lean`: `public meta section` for Lean 4.35 module syntax.
  - `Zeta23/GammaFacts/StirlingVert.lean`: added `public import Mathlib.Analysis.SpecialFunctions.Complex.LogDeriv`.
  - 4 proof-body Mathlib lemma renames (zero definition/statement changes): `FromPNTPlus/StrongPNTPrefix.lean` (`Finset.prod_le_prod` -> `Finset.prod_le_prod₀`, 2x), `Analytic/RectangleLogDeriv.lean` (`logDeriv_mul` -> `logDeriv_fun_mul`, 2x), `WeilEF/GammaRBracket.lean` (`logDeriv_mul` -> `logDeriv_fun_mul`, 1x), `WeilEF/Landau.lean` (`logDeriv_prod` -> `logDeriv_fun_prod`, `Finset.prod_le_prod` -> `Finset.prod_le_prod₀`, `Finset.prod_le_one` -> `Finset.prod_le_one₀`).
- Across the full 117-module `Zeta23.Final` closure: 102 files differ only by the module header; the only extra non-header diff beyond those 14 is 1 proof-body rename in `RvM/GammaSide.lean` (`logDeriv_mul` -> `logDeriv_fun_mul`). **Statement drift: zero.**

### G2 verified declarations and axiom closures

- **G2.1 (`fixtures/G2_1_ACJoint.lean`, 43 audited declarations, all strictly `[propext, Classical.choice, Quot.sound]`)**:
  - `Zeta23.WeilEF.EF_lit_zetaZeroConfig`, `Zeta23.zetaEF`, `Zeta23.paperInputs_zeta`.
  - `RHHeight100.rh_height_hundred`, `RHHeight100.zero_count_hundred`, `RHHeight100.ncount_three_hundred`, `RHHeight.low_height`, `RHHeight100.twenty_nine_zeros_on_line_below_hundred`.
  - All 29 explicit rational bracket theorems (`HardyFirstZero.first_zero_on_line`, 9 `HardyTenZeros.zero_in_*`, 19 `RHHeight100.zero_in_*`).
  - Shared-definition verification proved inside Lean:
    - `g2_1_carrier_eq : Zeta23.zetaZeroConfig.carrier = {ρ : ℂ | riemannZeta ρ = 0 ∧ 0 < ρ.re ∧ ρ.re < 1}` (proved by `rfl`).
    - `g2_1_mult_eq : Zeta23.zetaZeroConfig.mult = fun ρ => (analyticOrderAt riemannZeta ρ).toNat` (proved by `rfl`).
    - `g2_1_ncount_eq_zeroConfig_N : Zeta23.zetaZeroConfig.N 3 100 = 29` (from `RHHeight100.ncount_three_hundred`).
    - `g2_1_zero_count_via_zeroConfig`, `g2_1_rh100_via_zeroConfig`, `g2_1_first_bracket_in_zeroConfig` (connecting `RHHeight100` and `HardyFirstZero` directly to `Zeta23.zetaZeroConfig`).

- **G2.3 (`fixtures/G2_2_ABCJoint.lean`, 12 audited theorems, all passing `#assert_trust kernel` and strictly `[propext, Classical.choice, Quot.sound]`)**:
  - `g2_2_ef_present` (`Zeta23.EF.EF_lit Zeta23.zetaZeroConfig`), `g2_2_rh100_via_zeroConfig`.
  - `g2_2_first_bracket_bounds`, `g2_2_last_bracket_bounds`, `g2_2_milli_brackets_bounds`: kernel-mode `interval_decide (trust := kernel)` proving nonemptiness, containment in `(0, 100]`, and exact width `1/100` for the extreme brackets `(1413/100, 707/50)` and `(9883/100, 9884/100)` as well as the `/1000`-endpoint brackets `(67075/1000, 67085/1000)` and `(95865/1000, 95875/1000)`.
  - `g2_2_extreme_brackets_in_zeroConfig`: links the extreme certified brackets directly into `Zeta23.zetaZeroConfig.carrier`.
  - `g2_2_first_bracket_cos_upper`, `g2_2_first_bracket_cos_lower`, `g2_2_first_zero_cos_certified`: `certify_bound (trust := kernel)` enclosing `7/10 <= Real.cos (t / 2) <= 72/100` directly on the first certified zero's bracket `(1413/100, 707/50)` and combining with `HardyFirstZero.first_zero_on_line`.
  - `g2_2_poly_kernel_integral` (`(∫ u in (0 : ℝ)..1, (1 - u ^ 2) ^ 3) = 16 / 35` via `leancert (trust := kernel)`), `g2_2_log2_upper` (`Real.log 2 < 7 / 10`), `g2_2_finsum_29_upper` (`∑ k ∈ Icc 1 29, 1 / (k * k) ≤ 17 / 10` via `finsum_bound (trust := kernel)`).

### Route comparison and recommendation (G2.2)

| Criterion | Route P1+P3 (`v4.35.0-rc2` / Mathlib `065356127b1d`) | Route P4 (`v4.36.0` / Mathlib `fc4f59e5`) |
|---|---|---|
| Modules reused from G1 | 102/102 (`RHHeight100` + 38 `Zeta23` modules) | 0 (`RHHeight100` + all 117 `Zeta23` modules must rebuild; 181 modules total) |
| Modules compiled | 79 `Zeta23` + 135 `LeanCert` = 214 modules | 181 (`Zeta23` + `RHHeight100`, incl. 19 heavy `Box*` + `Legs*` modules that took ~50 min in C1) |
| Source files touched | **3 lines in 3 `LeanCert` files** (`patches/leancert-fe6aa49-to-v435.patch`: `Core/Taylor.lean` 1 line `propext`, `Engine/RootFinding/Krawczyk.lean` 1 line `coe_nnnorm`, `Tactic/FinsetIntervalSimproc.lean` 1 import rename `Mathlib.Order.SuccPred.Int` -> `Mathlib.Data.Int.SuccPred`); 0 `Zeta23` / `RHHeight100` files touched | Unbounded until full port; leaf probe immediately hit `StrongPNTPrefix.lean` breakages (`Complex.two_pi_I_inv_smul_circleIntegral_sub_sq_inv_smul_of_differentiable` missing, `ring` failure on line 120) plus static scan found 5 files using `HasDerivAt`/`Continuous`/`Tendsto.comp`, 4 files using `propext`, and 30 files with deprecated `Set.mem_setOf_eq`/`notMem_setOf_iff` |
| Compile outcome | **100% compiled and verified** (316/316 `.olean`s; G2.1 + G2.3 pass exit 0) | Not forward-ported; failed on leaf #5 (`StrongPNTPrefix.lean`) |
| Statement drift | **Zero** (verified by full closure diff + kernel type checks) | Zero expected if ported, but high proof-repair surface |
| Observed wall time | 8m 18s (`Zeta23`) + 5m 31s (`LeanCert` subset) = ~13m 49s build; **7.70s** A+B+C replay | ~55-65 min estimated rebuild + manual proof repairs |
| Observed peak RSS | 3.32 GiB (`Zeta23` build), 2.03 GiB (`LeanCert` build), 3.48 GiB (G2.3 replay) | 2.99 GiB on single leaf `ZetaLean.Rigor` |

**Recommendation for G3**: adopt **Route P1+P3 (`v4.35.0-rc2` / Mathlib `065356127b1d`)** using `environments/unified/out/` and `patches/leancert-fe6aa49-to-v435.patch`. It already compiles all three components (A+B+C) with zero statement drift, only 3 single-line compatibility edits in a tracked patch, zero upstream modifications, and sub-10-second kernel replay. (Because `fe6aa49` compiled with only 3 lines patched, checking out historical `d3e7f686` was unnecessary; `git log d3e7f686..fe6aa49` in read-only `sources/leancert` confirmed `aa3322b` was the `v4.35.0 -> v4.36.0` bump and identified the exact Mathlib API delta.)

## Phase 3 ledger (Gate G3 bridges, 2026-12-17)

All files are in `bridges/`, replayed in the unified `v4.35.0-rc2` / Mathlib `065356127b1d` environment with zero upstream edits. Build command (one `lean` process at a time, `nice -n 10`, `-j 2`, caged with `systemd-run --user --scope -p MemoryMax=5G -p MemorySwapMax=0`, `MemAvailable >= 2 GiB` checked first):
`bash experiments/EF-COMPAT-001/bridges/build-bridges.sh FourierConvention OrdinateIntervals IntervalBridgeLemmas IntervalBridgeData IntervalBridge` (compiled `.olean`s go to the git-ignored `bridges/out/`).
No `sorry`, no `native_decide`, no custom axioms. Every theorem below was audited with `#print axioms` and is exactly `[propext, Classical.choice, Quot.sound]`. The final IntervalBridge theorems also pass `#assert_trust kernel`.

| Id | What is proved | Result | Time / peak RSS | Log (`logs/`, git-ignored) |
|---|---|---|---|---|
| G3.1 | `bridges/OrdinateIntervals.lean`: the 29 brackets are pairwise disjoint, inside `(0, 100]`; `ordinate_bijection` gives `t : Fin 29 -> R` with `t k` in bracket `k` and `Set.BijOn (k |-> 1/2 + t k * i) univ {rho in zetaZeroConfig.carrier \| 0 < Im rho <= 100}` (count 29 from `RHHeight100.zero_count_hundred`); every such zero has `Re = 1/2`, `mult = 1`, `analyticOrderAt riemannZeta = 1`, lies in exactly one bracket, and each bracket holds exactly one carrier point; `RHHeight.low_height` cross-checked; conjugation is a bijection onto the `-100 <= Im < 0` window (count 29, same line and simplicity, conjugate multiplicities equal via `Zeta23.analyticOrderAt_zeta_conj`) | **passed** (15 declarations audited) | 6.29 s / 3,621,700 kB (3.45 GiB) | `g3_build_OrdinateIntervals.log` (`23957f51da0fa5688216c71774d79b97e5ac9a61593e019abebbbfa447ce24f2`) |
| G3.2 | `bridges/FourierConvention.lean`: for every `a > 0` and real `t`, `Zeta23.paperFT (bump a) t` (with `bump a u = (1 - u^2/a^2)^3` on `[-a, a]`, zero outside) equals the cosine integral `integral_{-a}^{a} (1 - u^2/a^2)^3 cos(t u) du` (the sine part vanishes by evenness), and for `t != 0` the closed form `h_a(t) = 96 a ((x^3 - 15 x) cos x + (15 - 6 x^2) sin x) / x^7`, `x = a t`; `h_a(0) = 32 a / 35` (`a = 4/5` gives `128/175`, matching ChatGPT). Instances `a = 1/2` and `a = 4/5` stated. Closed form checked numerically by quadrature at three `t` for both `a` | **passed** (10 declarations audited) | 3.20 s / 3,518,692 kB (3.36 GiB) | `g3_build_FourierConvention.log` (`a81da851cdf8737f8dcb3b9731da9f0e3a07b39515878af2d21de46ff54aee85`) |
| G3.3a | `bridges/IntervalBridgeLemmas.lean`: `trig_pos` / `trig_neg` (reduce `cos x`, `sin x` modulo `2 pi` to a rational anchor with Mathlib `pi_gt_d6` / `pi_lt_d6` and Lipschitz constant 1) and `hClosed_enclose` (monotonicity of the closed form in `cos x`, `sin x` for `x >= 4`) | **passed** | 2.85 s / 3,473,288 kB | `g3_build_IntervalBridgeLemmas.log` (`ddcc1b086cf114ea0ee52975ee7b7b8528dfd455802f6f0b834068a838d38b25`) |
| G3.3b | `bridges/IntervalBridgeData.lean` (generated by `bridges/gen/gen_interval_bridge.py`, which only proposes constants): for each of the 29 brackets `L_k <= hClosed (4/5) t <= U_k` for all `t` in the bracket, from kernel-mode `certify_bound (trust := kernel)` on 4 anchor values of `cos`/`sin` and 2 trig-free rational functions per piece (brackets 0 to 4 split into 8, 4, 2, 2, 2 pieces; 42 pieces in total) | **passed** (2058 lines) | 1m 31.50s / 7,052,656 kB (6.73 GiB) | `g3_build_IntervalBridgeData.log` (`a9720d85fb0c965926b605a33a17bc16bed40f9d3e2be8b5e7fa488d56002948`) |
| G3.3c | `bridges/IntervalBridge.lean` (EF-001A): with `S_pos = sum_{rho in Zpos} mult rho * Re (paperFT (bump (4/5)) (gammaOf rho))` over the actual zeros of `zetaZeroConfig` with `0 < Im <= 100`: `interval_bridge_pos : 36882267537/10^13 <= S_pos <= 19070610437/(5*10^12)` (about `0.003688227` to `0.003814122`); `Sneg_eq_Spos` (negative window, by conjugation and evenness of `h_a`); `interval_bridge_total : 0.007376 <= S_neg + S_pos <= 0.007629` | **passed** (`#assert_trust kernel` on 5 theorems) | 3.24 s / 3,779,792 kB | `g3_build_IntervalBridge.log` (`bb9d021597499d0c0ebe8a8f46821623b3f997d0f2214bf86f509af8b9e425f6`) |

Notes and limits (read these before relying on G3):

- The name in the task text, `Zeta23.EF.paperFT`, does not exist; the definition is `Zeta23.paperFT` (`vendor/zeta23/Zeta23/Defs.lean:48`).
- Why the interval data is built this way: LeanCert's kernel-mode `cos`/`sin` reduce modulo `2 pi` only when the residue lies in `[0, 4]`; otherwise they return `[-1, 1]`. Directly enclosing the closed form on bracket 0 (`x` near 11.3, residue near 5.03) gave range `[-0.0066, 0.0066]` and failed. The anchor and Lipschitz construction avoids this; it is why the enclosure is a little wider than the true value (`2 S_pos` is about `0.00747` to `0.00753` by float sampling; proved `0.007376` to `0.007629`).
- `IntervalBridgeData` peaks at 6.73 GiB RSS (about 3.4 GiB of that is the memory-mapped `.olean` store); the `MemoryMax=5G` cage did not kill it. Splitting the file would lower it if needed.
- Only `a = 4/5` has interval data. `a = 1/2` has the proved closed form but no numeric enclosure.
- Not proved here: the roadmap's own test function (expected sum in `-0.00027` to `-0.00013`), the tail beyond height 100, and any link from `S_pos` to the full explicit-formula identity `Zeta23.EF.EF_lit`. The bridge shows the finite sum over the 29 certified brackets IS the sum over the actual analytic zeros of the shared `zetaZeroConfig`, and that the checker bounds the actual analytic expression `Re paperFT`.
- Another worktree, `<engine-checkout>` (branch `research/ef-g3-ordinate-bridge-2026-12-16`, `12e53e6`), holds a separate G3 candidate by another contributor. It was not read, merged or modified here; the two sets of files are independent and may overlap in content.

## Phase 0 record (2026-12-13)

- Created worktree branch `research/ef-compat-001` off `origin/master` `f0a200b`; hub checkout untouched.
- Cloned `leancert @ fe6aa49`, `zeta-lab @ 31fad93`, `zeta @ 4704234` into git-ignored `sources/`; `zeta23` reuses hub clone @ `11b6c7e` (`anthropics/zeta-23-lean`).
- Licenses confirmed by direct read: `leancert` Apache-2.0, `zeta-lab` MIT, `zeta` Apache-2.0, `zeta23` Apache-2.0.

## Next actions (Gate G3 -> EF-001A)

Update 2026-12-17: items 1 to 3 below are proved for the height-100 window and `a = 4/5` (Phase 3 ledger above). Still open: the roadmap's own test function, a numeric enclosure for `a = 1/2`, and the link to the full explicit formula and tail.

1. **G3 semantic bridges (`bridges/`, inside unified `v4.35.0-rc2` env)**:
   - `OrdinateIntervals` + `ZeroCount` + `Multiplicity` + `Conjugation`: prove the finite-set bijection between the 29 pairwise-disjoint `Set.Ioo` brackets (`HardyFirstZero.first_zero_on_line`, 9 `HardyTenZeros.zero_in_*`, 19 `RHHeight100.zero_in_*`) and `{ρ ∈ Zeta23.zetaZeroConfig.carrier | 0 < ρ.im ∧ ρ.im ≤ 100}`, combining `RHHeight100.zero_count_hundred`, `RHHeight100.rh_height_hundred`, and `RHHeight.low_height` to show every height-100 zero is simple, on `Re ρ = 1/2`, and uniquely enclosed by one of the 29 brackets (plus conjugate symmetry for `-100 ≤ ρ.im < 0`).
   - `FourierConvention`: prove the closed-form analytic Fourier transform `h_a(t) = ∫_{-a}^{a} (1 - u^2/a^2)^3 e^{itu} du` (for `a = 1/2`, even real test function -> cosine integral via integration by parts) matches `Zeta23.EF.paperFT` directly.
   - `IntervalBridge` (EF-001A): enclose `h_a(γ_k)` on each of the 29 certified brackets with `certify_bound (trust := kernel)` and sum with `finsum_bound (trust := kernel)` (or kernel-checked rational arithmetic) to prove `L_100 ≤ S_100 ≤ U_100` in strict `trust := kernel` mode with `#assert_trust kernel` and `[propext, Classical.choice, Quot.sound]` only.
