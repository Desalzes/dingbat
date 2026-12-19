# ISP-001 assignment A: isolated build and axiom audit

Submission for assignment A of [ISP-001](../../CAPSULE.md). Run on 2026-12-19 by an AI session
(Claude Opus 5) on the maintainer's workstation. This is the first time this project has built the
formalization; everything recorded here before today was static inspection.

## What was run

A fresh clone of `DaidipyaMathur/ISP-LP` at the pinned commit
`8412216e82c9f065ce9e0a5c9c1fd1cf2d9f6d03`, in a directory outside this repository and outside any
Lean project of this repository, on the toolchain the pin names (`leanprover/lean4:v4.34.1`,
installed by elan on demand), with Mathlib `d13f23b723b8a846827a245b89c10fc7d3f11612` taken from the
upstream olean cache.

```
lake exe cache get && lake build Solution && lake env lean Audit.lean
```

Each step ran in a systemd cage with `MemoryMax=14G`, `MemorySwapMax=0` and `Nice=15`. The cage never
intervened.

| Step | Exit | Wall | Peak RSS |
| --- | --- | --- | --- |
| toolchain install (`lake --version`) | 0 | 51 s | 0.11 GB |
| `lake exe cache get` (8908 files) | 0 | 161 s | 0.99 GB |
| `lake build Solution` (8938 modules) | 0 | 122 s | 7.13 GB |
| `lake env lean Audit.lean` | 0 | 7 s | 6.67 GB |
| whole run (cgroup peak) | 0 | 5 min 41 s | 9.95 GB |

Versions as recorded by the run: Lean 4.34.1 (commit `5045d0056413266e57c625dcd7c365b10e377c52`),
Lake 5.0.0-src+5045d00, elan 4.3.0. Zero errors in the build; the only warnings are upstream style
and deprecation notices.

## Axiom audit

`Audit.lean` at the pin prints axioms for the eight exported theorems. Verbatim output
([logs/audit.log](logs/audit.log)):

```
'Solution.allLp' depends on axioms: [propext, Classical.choice, Quot.sound]
'Solution.onL2' depends on axioms: [propext, Classical.choice, Quot.sound]
'Solution.not_ISP' depends on axioms: [propext, Classical.choice, Quot.sound]
'Solution.hilbert_space_form' depends on axioms: [propext, Classical.choice, Quot.sound]
'Solution.LpSpace_not_finiteDimensional' depends on axioms: [propext, Classical.choice, Quot.sound]
'Solution.LpSpace_separable' depends on axioms: [propext, Classical.choice, Quot.sound]
'Solution.L2_not_finiteDimensional' depends on axioms: [propext, Classical.choice, Quot.sound]
'Solution.id_has_nontrivial_invariant' depends on axioms: [propext, Classical.choice, Quot.sound]
```

All eight close over exactly the three standard axioms. No `sorryAx`, no `Lean.ofReduceBool`, no
`Lean.trustCompiler`.

## Negative control

The build's exit code alone proves little, because Lean reports `sorry` as a warning and still exits
0. To show the audit is what catches an unproved step, the proof of the private lemma `L2Ω_no_inv`
in `Solution.lean` was replaced by `sorry` in a scratch copy of the pinned tree, as the only change
([control-fault.diff](control-fault.diff)); Mathlib was reused by hard link, so the control cost no
extra download.

`lake build Solution` still exited 0, emitting only
`warning: Solution.lean:28:16: declaration uses `sorry``. The audit caught it
([logs/control_audit.log](logs/control_audit.log)):

| Declaration | Axioms in the control run |
| --- | --- |
| `Solution.onL2` | `[propext, sorryAx, Classical.choice, Quot.sound]` |
| `Solution.not_ISP` | `[propext, sorryAx, Classical.choice, Quot.sound]` |
| `Solution.hilbert_space_form` | `[propext, sorryAx, Classical.choice, Quot.sound]` |
| the other five | unchanged, three standard axioms |

The fault propagated to exactly the three theorems that depend on that lemma and to no others.

## Claim-level status

| Claim | Status | Evidence |
| --- | --- | --- |
| The pinned tree builds on `v4.34.1` with the pinned Mathlib | `REPLICATED` | `logs/build_solution.log`, exit 0, 8938 modules |
| The eight exported theorems depend only on `propext`, `Classical.choice`, `Quot.sound` | `KERNEL_VERIFIED` (this environment) | `logs/audit.log`, receipt `ISP-LP-001-A` |
| The upstream CI claim about `#print axioms`, recorded as `UNVERIFIED` in the static audit | `REPLICATED` | same |
| The audit detects a planted unproved step | `REPLICATED` | `logs/control_audit.log`, `control-fault.diff` |
| The Lean statements match the paper's abstract, without vacuity | `NOT_TESTED` | assignment B; not attempted here |
| The paper's prose proof is correct | `NOT_TESTED` | out of scope per the capsule |
| Novelty against the cited `l^2` construction and Mathlib | `UNASSESSED` | assignment C |

## Limitations

- The receipt attests the named environment only: Lean `v4.34.1`, Mathlib `d13f23b7`, that commit, on
  one x86-64 Linux host. It says nothing about other toolchains.
- This is a same-project replay by an AI session on the maintainer's own machine. Under
  `docs/research-standards.md` that is level 1 to 2 evidence, not an outside review and not a human
  replay. It raises the build-and-axioms question from "author's CI, not run here" to "run here once",
  and nothing further.
- A clean kernel build does not say the formalized statements are the paper's statements. That gap is
  assignment B and is untouched; until it is done, "the eight theorems check" must not be read as "the
  paper's theorem is verified".
- Mathlib came from the upstream olean cache rather than being compiled from source, so the Mathlib
  binaries are trusted as distributed. The eight declarations' own proofs were compiled here.
- Committed logs are sanitised copies: the machine's home directory is written `<home>`.
  `audit.log` and `build_solution.log` contained no machine paths and are byte-identical to the logs
  the run produced, so their hashes match the in-run record in `logs/summary.txt`. `cache_get.log` has
  its carriage-return progress counter stripped. Hashes of the committed copies are in
  [logs.sha256](logs.sha256).
- The build directory and the clone stay outside this repository and outside git, per the capsule's
  acceptance gates. No upstream file was copied into this tree.

## Files

- [`../../receipts/isp-lp-001-a.json`](../../receipts/isp-lp-001-a.json), validates with
  `node tools/research/cert-receipt.mjs`
- `logs/` the run's logs, sanitised, with `logs.sha256`
- `control-fault.diff` the planted fault
