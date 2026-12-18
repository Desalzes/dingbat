# EF-COMPAT-001 — three-way compatibility experiment

Experiment ID: EF-COMPAT-001
Branch: `research/ef-compat-001` (this worktree; hub checkout untouched)
Opened: 2026-12-13, from the plan produced by a ChatGPT chat ("Research repository verdict" / "Audit explicit formula repositories"). Full extracted plan and audit: `research/notes/intake/reposcert-inventory-2026-12.md` (originally `research_notes/chatgpt-intake/`).

Primary objective: determine whether existing formal mathematics (zeta23), verified numerical computation (LeanCert, kernel-only), and certified zeta-zero data (zeta-lab height-100) can be composed into a single independently replayable Lean proof — by writing interfaces between existing projects, not by recreating their mathematics.

Bounded experiment, not the start of a large RH formalization project. Do not modify the existing Calc Theory Lean library; protect the current 31 proved invariants and their dependency environment (that library lives on the hub at toolchain v4.36.0, verified directly from `Calc_Theory/lean-toolchain`, and is out of scope here; earlier notes erroneously listed v4.16.0).

## Success levels

1. Each upstream component builds and reproduces its headline check in its own environment.
2. Pairwise imports compile (any pair).
3. One common Lean environment compiles all required modules with original mathematical statements preserved.
4. **Success**: an integrated certificate (EF-001A) replays end to end: explicit formula + certified zeros + verified numerics in one kernel-checked artifact.

A failure at any level is useful if it produces a precise record of the incompatibility and the minimum work to resolve it.

## Phases and gates

- **Phase 0 — freeze inputs (gate G0)**: pins in `sources.lock.json` (captured by direct clone + rev-parse 2026-12-13); upstream copies read-only; patches only inside the experiment. STATUS: done.
- **Phase 1 — independent reproduction (gate G1)**: 8 checks, ledger in `STATUS.md`: A1 zeta23 minimal import closure; A2 zeta23 axiom audit (`#print axioms` on the headline theorem); B1–B3 LeanCert kernel-mode fixtures (log enclosure, trig enclosure + interval evaluation, polynomial integration + finite certified sum); C1 zeta-lab zero count 29; C2 completeness/multiplicity; C3 certified ordinate brackets (a count without interval witnesses cannot feed a weighted sum).
- **Phase 2 — toolchain compatibility (gate G2)**: toolchain spread is v4.33.0-rc2 / v4.35.0-rc2 / v4.35.0 / v4.36.0; `.olean` artifacts do not combine across these. Routes in priority order: P1 reuse any existing bridge env in zeta-lab; P2 zeta23 toolchain + historical compatible checker revisions; P3 zeta-lab toolchain, port zeta23 closure + LeanCert subset into it; P4 forward-port onto LeanCert's; P5 Mercuri/Enclosure fallback; P6 separate environments exchanging exact witness data with re-proof at destination. Test pairs before the three-way build. Porting rules: renaming/import/elaboration/proof repairs that preserve statements are permitted; weakening statements, new assumptions, `native_decide`, or axiomatizing an upstream theorem are prohibited. A JSON certificate can cross toolchains; a theorem's truth cannot.
- **Phase 3 — semantic bridges (gate G3)**: proved equivalences, not comments — `ZetaDefinition`, `NontrivialZeros`, `Multiplicity`, `ZeroCount` (interval + endpoint convention), `Conjugation`, `OrdinateIntervals`, `FourierConvention` (zeta23's `h(z)=∫k(u)e^{izu}du` vs Mathlib's convention: sign + 2π; reuse zeta23's own normalization bridge), `IntervalBridge` (checker bounds the actual analytic expression). Off-critical-line representation: low-height real ordinates must not be extended to the tail without proof.
- **Phase 4 — first integrated certificate**: EF-001A certified finite weighted zero sum with test function `k_a(u) = (1 - u^2/a^2)^3` on `|u| <= a`, `a = 1/2`, transform `h_a(z) = ∫_{-a}^{a} k_a(u) e^{izu} du`; prove `L_100 <= S_100 <= U_100` for the height-100 positive-ordinate zeros, interval-width targets 1e-2 / 1e-4 / 1e-8. Real even test function → cosine, real interval arithmetic only. EF-001B then composes with zeta23's explicit formula (tail split `A(k_a) = F_100 + R_100`).

## Layout

```
experiments/EF-COMPAT-001/
├── EXPERIMENT.md          (this file)
├── TRUST_MODEL.md         (what is trusted, what is checked)
├── STATUS.md              (live ledger, gates, check results)
├── sources.lock.json      (frozen pins, G0)
├── environments/          (per-component and unified Lake envs; build artifacts git-ignored)
├── bridges/  fixtures/  certificates/  controls/  benchmarks/  scripts/  logs/  results/
```

Upstream clones: zeta23 reuses the hub's `riemann-study/sources/zeta-23-lean` (read-only); leancert, zeta-lab, zeta live under this branch's git-ignored `sources/`.

## Provenance

- The audit behind this experiment found the four components via public-source reading only; it did not compile any of them, and we have now cloned and pinned them (G0). README claims remain CLAIMED until Phase 1 reproduces them.
- The plan, target statements, certificate contract and thresholds are the ChatGPT arm's research design decisions, adopted by the operator 2026-12-13; they are not established upstream standards. EF-001A/B are not proved.
- Branch discipline: hub `master` untouched; this branch pushes to origin; joining to master is the management session's call. No paid APIs. Lean builds are CPU-only, no GPU lock needed.
