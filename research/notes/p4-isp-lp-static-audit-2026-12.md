# P4 Static Audit: Invariant Subspaces on Complex $L^p$ (`arXiv:2612.12033v1` / `DaidipyaMathur/ISP-LP`)

- Date: 2026-12-13
- Priority lane: P4 (Invariant subspace theorem reproduction and methodology)
- Audit scope: arXiv metadata fetch + shallow clone + static proof-hygiene and statement-correspondence inspection.
- Verification boundary: **STATIC SOURCE INSPECTION ONLY; NO LOCAL `lake build` OR KERNEL REPLAY EXECUTED YET.** Local isolated build and axiom replay on Lean `v4.34.1` is queued after P0 `EF-COMPAT-001` completes its Lean builds.

## 1. arXiv Metadata Verification (EXECUTED via `export.arxiv.org` and `arxiv.org/abs/2612.12033`)

- Identifier / version: `arXiv:2612.12033v1`
- Title: *Bounded Linear Operators Without Non-Trivial Closed Invariant Subspaces on $L^{p}(\mathbb{N}\times[0,1),\mathbb{C})$ for $1<p<\infty$*
- Authors: Daidipya Mathur, Devansh Gupta
- Submitted / published: `2026-12-07T20:22:41Z`
- Categories: `math.FA` (primary), `cs.LO`
- Comments: `10 pages. Lean 4 formalization available at https://github.com/DaidipyaMathur/ISP-LP`
- Literature claim (abstract summary): constructs, for every $1 < p < \infty$, a bounded linear operator $T$ with $\|T\| \le 1$ on complex $L^p(\mathbb{N}\times[0,1), \mathbb{C})$ whose only closed invariant subspaces are $\{0\}$ and the whole space, generalizing the Anthropic (2026) $\ell^2$ counterexample via $\ell^p$-product blocks, Banach-space duality, $L^p/L^q$ averaging inequalities, dyadic cell bisection, and row-wise Radon-Nikodym duality; author-reported Lean 4 verification using only standard foundational axioms.

## 2. Repository Pin and Inventory (EXECUTED shallow clone in `/tmp/isp-lp-audit/ISP-LP`)

- Repository: `https://github.com/DaidipyaMathur/ISP-LP`
- Pinned HEAD SHA: `8412216e82c9f065ce9e0a5c9c1fd1cf2d9f6d03` (`2026-12-11 00:50:27 +0530`, `Daidipya Mathur`, `Deviations.md added`)
- `lean-toolchain`: `leanprover/lean4:v4.34.1` (note: distinct from Calc Theory hub `v4.36.0`; any future build MUST run in an isolated worktree/directory)
- `lakefile.toml`: package `isp-hilbert-spaces`, `autoImplicit = false`, `defaultTargets = ["Statement", "Challenge", "Solution", "Minimal"]`, requires `mathlib` at `v4.34.1`
- `lake-manifest.json` Mathlib pin: `leanprover-community/mathlib4` rev `d13f23b723b8a846827a245b89c10fc7d3f11612` (`inputRev = "v4.34.1"`)
- License and provenance: **Apache License, Version 2.0**. `NOTICE` records that the repository builds upon work originally developed by Anthropic, PBC (Copyright 2026, Apache-2.0), adding the $L^p$ cell embedding (`Minimal/EmbedLp.lean`), generalization to all $1 < p < \infty$, norm normalization $\|T\| \le 1$, and non-vacuity/axiom audit files.
- Lean source inventory: **18 `.lean` files, 7,282 total Lean lines**:
  - Top-level & audit: `Statement.lean` (65), `Challenge.lean` (43), `Solution.lean` (297), `Audit.lean` (10), `Scripts/PrintAxioms.lean` (10), `Minimal.lean` (7)
  - Core construction: `Minimal/Main.lean` (99), `Minimal/Blocks.lean` (475), `Minimal/Slots.lean` (639), `Minimal/Lemma1.lean` (356), `Minimal/Lemma2Setup.lean` (442), `Minimal/Lemma2Split.lean` (395), `Minimal/Lemma2Reach.lean` (122), `Minimal/Lemma2.lean` (86), `Minimal/Tower.lean` (569), `Minimal/Construction.lean` (284), `Minimal/Limit.lean` (601), `Minimal/EmbedLp.lean` (2,782)

## 3. Static Proof-Hygiene Inspection (STATIC SOURCE INSPECTION, NOT KERNEL-VERIFIED)

Pattern scan across all 18 `.lean` files for `sorry`, `admit`, `axiom `, `native_decide`, `unsafe`, `@[implemented_by`, `CSimp`/`csimp`, `opaque`, `partial def`, `extern`, `macro`, `elab`:

- Proof and statement files (`Statement.lean`, `Solution.lean`, `Minimal.lean`, `Minimal/*.lean`, `Audit.lean`, `Scripts/PrintAxioms.lean`): **0 hits** across all checked patterns.
- `Challenge.lean` (unimported Comparator stub file): 9 hits, all intentional `sorry` stubs (1 docstring mention at line 8; 8 theorem stubs at lines 16, 19, 22, 25, 29, 33, 36, 41 matching the 8 exported `Solution.*` theorems).
- CI / Comparator config (static read only, not run locally): `.github/workflows/ci.yml:16-23` runs `lake build Solution` and `lake env lean Audit.lean` and checks `#print axioms` against `{propext, Classical.choice, Quot.sound}`; `comparator.json` pins the same 8 theorems and 3 axioms.
- Resource note: `Minimal/EmbedLp.lean:1728` sets `maxHeartbeats 800000` on `exists_lp_dual_rep`.

## 4. Statement-vs-Abstract Correspondence (`Statement.lean:18-63`)

| Dimension | arXiv Abstract Claim | Formal Lean Statement | Static Audit Finding |
| --- | --- | --- | --- |
| Ambient space | Complex $L^p(\mathbb{N}\times[0,1), \mathbb{C})$ | `MeasureTheory.Lp ℂ (ENNReal.ofReal p) (Measure.count.prod (volume.restrict (Set.Ico 0 1)))` | Exact match. `DEVIATIONS.md:10-12` notes that $L^p(\mathbb{N}\times[0,1)) \cong L^p([0,1])$ and real-scalar corollaries are paper-only. |
| Exponent $p$ | Every $1 < p < \infty$ | `∀ (p : ℝ) (hp : 1 < p)` (`p : ℝ` implies finite `ENNReal.ofReal p < ⊤`) | Exact match; no hidden restriction on $p$. |
| Scalars | Complex ($\mathbb{C}$) | `ℂ` throughout (`Statement.lean:19, 24, 30, 42, 54`) | Exact match. |
| Norm bound | $\|T\| \le 1$ | Explicit `‖T‖ ≤ 1` in `OnLp`, `OnL2`, `HilbertSpaceForm` | Exact match. |
| Quasinilpotency | In manuscript | `IsQuasinilpotent T` (`‖T^k‖^(1/k) -> 0`), proved via elementary division-with-remainder (`Limit.lean:536-597`) rather than Gelfand's formula (`DEVIATIONS.md:14-18`) | Stronger than abstract; documented proof-method deviation. |
| Non-vacuity and falsifiability | Separable infinite-dim space, nontrivial closed invariant subspaces | `LpSpace_not_finiteDimensional`, `LpSpace_separable`, `L2_not_finiteDimensional`, `id_has_nontrivial_invariant` (`Solution.lean:254-295`) | Strong non-vacuity and negative-control guard; no vacuous-predicate loophole found statically. |
| $p = 2$ recovery | Recovers $\ell^2(\mathbb{N}, \mathbb{C})$ | `Solution.onL2` (`Solution.lean:94-185`) conjugates via `exists_hilbertBasis` + `ι ≃ ℕ` + `reindexLp` | Exact match. |
| Universe level of `ISP` | Separable infinite-dim complex Hilbert space | `ISP` fixes `H : Type` (`Type 0`, `Statement.lean:54`) | Standard harmless choice (every separable Hilbert space is isometrically isomorphic to $\ell^2(\mathbb{N},\mathbb{C}) : \text{Type } 0$). |

## 5. Reusable Mathematical and Formalization Methods for Calc Theory

1. **Decoupled finite-dimensional tower vs. concrete space realization (`Tower` + `IsEmbed`):** Separating the algebraic block-perturbation tower (`Blocks`, `Lemma1`, `Lemma2*`, `Tower`, `Construction`) from concrete Banach-space embeddings (`EmbedLp`) via a 7-field `IsEmbed` interface (`Limit.lean:21-35`).
2. **Multiplier polynomial cancellation (`Lemma1.lean`):** Truncating $(1 - z^2)^{-1/\nu}$ via `PowerSeries.binomialSeries` to control reciprocal roots ($|\lambda_i| \le \tau$) and obtain commuting nilpotents yielding both `Reach` and `Split` ($24 L(t) \tau$).
3. **Primal/dual $L^p/L^q$ averaging inequalities (`Slots.lean`, `Tower.lean`):** Replacing Hilbert orthogonality with $2^{-1/p}$ / $2^{-1/q}$ isometric scalings and pointwise fiber bounds (`Tower.lean:454`).
4. **Row-wise Radon-Nikodym dual representation (`EmbedLp.lean:1729-1755`):** Applying `SignedMeasure.rnDeriv` row-by-row on finite-measure rows $\{r\} \times [0,1)$ to bypass missing global $\sigma$-finite Riesz representation in Mathlib.
5. **Audit-first layout (`Statement.lean` + `Challenge.lean` + `Audit.lean` + `DEVIATIONS.md` + `id_has_nontrivial_invariant`):** Directly mirrors Calc Theory's MW-001/MW-004 and negative-control certificate discipline.

## 6. Next Verification Gate (P4-001B)

Run an isolated local build (`lake exe cache get && lake build Solution && lake env lean Audit.lean`) on Lean `v4.34.1` after P0 `EF-COMPAT-001` finishes its sequential Lean builds, verify exact `#print axioms` output (`{propext, Classical.choice, Quot.sound}` only), and record build time and kernel status before promoting any claim beyond static inspection.

## Addendum 17 Dec 2026: source-checked observations

Scope: read-only observations recorded in `research/notes/intake/external-scan-2-2026-12-17.md` (originally `research_notes/chatgpt-intake/`) (P4 section), drafted by ChatGPT from that note and checked by Claude against the pinned source. Target: `DaidipyaMathur/ISP-LP` at `8412216e82c9f065ce9e0a5c9c1fd1cf2d9f6d03`. No local Lean build, kernel replay or independent proof check is established by these observations.

### C1. Lemma 2 dimension-bound interface

Anchors: `Minimal/Lemma2.lean:42`, `Minimal/Lemma2Reach.lean:22`, `Minimal/Lemma1.lean:298`.
Observation: public `lemma2` concludes `2 <= d`, whereas `qual_reach` requires `hd : 2 * q <= d`. The stronger bound is supplied by `exists_multipliers` and passed on inside the proof (`Lemma2.lean:59` and `:76`).
Status: `SOURCE_CHECKED`.
Does not show: a missing hypothesis in the full proof, an invalid use of `qual_reach`, or a counterexample.
Next gate: trace the stronger bound through the call chain and replay the declarations under the pinned toolchain.

### C4. Three-bound recursive parameter choice

Anchors: `Construction.lean:123-126`, `Tower.lean:131-133`; `Limit.lean` consumes it (about lines 529-532).
Observation: `Level.exists_next` takes the minimum of three bounds, `tau/2`, `(1/2)^(n+3) * mu_min / (24 L)` and `(1/2)^(q^2) / (2q)`; the docstring quoting the paper names two. The third is stored as `tau_quasinilp` in `Tower.lean` and consumed in `Limit.lean`. Manuscript v2 (13 Dec), Section 5, equation (2), defines the recursion as the minimum of three bounds, so v2 and the Lean construction agree; the third bound is also used in Section 7. It states `tau_{n+1} <= 2^{-q_n^2} / (2 q_n)` explicitly.
Status: `SOURCE_CHECKED` for the Lean anchors (re-verified by an independent ChatGPT chat) and for the manuscript v2 statement (Claude read arXiv 2612.12033v2 HTML, Section 5 equation (2)). An earlier draft of this addendum said Section 7; that attribution was wrong.
Does not show: a mathematical inconsistency or a missing bound in v2. Against v2 the "two bounds versus three" observation is moot; it applies only to the earlier text Pajo audited, which Claude could not see.
Next gate: compare manuscript v2 Section 5 equation (2) and Section 7 with the full Lean dependency chain, then the isolated build and axiom audit.

### Anchor correction

Pajo's audit cites `Minimal/Lim1.lean:520`. That file does not exist at the pinned commit; quasinilpotency is proved in `Minimal/Limit.lean` (about lines 517-597). Status: `SOURCE_CHECKED`.

### Challenge file placeholder count

`Challenge.lean:8` is a docstring mention; the real stubs are at lines 16, 19, 22, 25, 29, 33, 36 and 41. Nine lines contain the word, eight are real `sorry` stubs, matching section 3 above. Status: `SOURCE_CHECKED`.

Overall: these observations refine the static audit without changing its verification status. Mathematical correctness remains `UNVERIFIED`; the next gate is the pinned Lean v4.34.1 build, dependency inspection and kernel axiom replay.
