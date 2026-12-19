# EF-001 assignment A: independent replay of G2 and G3 from a clean checkout

Submission for assignment A of [EF-001](../../CAPSULE.md). Run on 2026-12-19 by an AI session
(Claude Opus 5) on the maintainer's workstation.

Assignment A asks for a rebuild of `OrdinateIntervals`, `FourierConvention` and `IntervalBridge` on a
clean checkout of the pinned environment. That is what this is: the whole unified environment was
rebuilt from source on this host, not reused from an existing build.

## What "clean checkout" meant here

The pinned branch was cloned fresh and checked out at `0e5b983f2178249d9f080d186a1505b9667a0e74`
("EF-COMPAT-001 G3: interval bridge for h_{4/5} over the 29 certified brackets"), into a directory
outside this repository. The three upstream projects were then cloned at the commits in
`experiments/EF-COMPAT-001/sources.lock.json`:

| Component | Pin | Checked out |
| --- | --- | --- |
| zeta23 (`anthropics/zeta-23-lean`) | `11b6c7e3c927df2658f513b6b68ea7f8929c62c5` | yes |
| leancert (`alerad/leancert`) | `fe6aa4903b16e9b27209deac8a64302abd62e030` | yes |
| zeta-lab (`teal-sea/zeta-lab`) | `31fad9371565f5e0a8117d620355da64e7b653c4` | yes |

The checkout had no `bridges/out/` and no `environments/*/out` directories, so nothing was inherited
from an earlier build. Mathlib `065356127b1dc0016f66b7283ce0ce2c4055aa55` matched what was already in
this host's lake cache, so `lake exe cache get` decompressed 8723 files and downloaded none.

## Stages, in order

Each stage ran in a systemd cage with `MemoryMax=9G`, `MemorySwapMax=0`, `Nice=15`. No cage
intervened and nothing was killed.

| Stage | What | Exit | Wall | Peak RSS |
| --- | --- | --- | --- | --- |
| 1 | zero data, `build-rh100.sh`, 102 modules | 0 | 34 min 17 s | 4.43 GB |
| 2 | Zeta23 `WeilEF.Main` + `Final` closure, `build-g2-ac.sh`, 79 modules | 0 | 4 min 55 s | 3.66 GB |
| 3 | LeanCert kernel-only subset, `build-g2-leancert.sh`, 135 modules | 0 | 3 min 33 s | 2.33 GB |
| 4 | the five bridge modules, `bridges/build-bridges.sh` | 0 | 1 min 47 s | 7.04 GB |

Zero errors in every stage. After stage 3 the unified store held **exactly 316 `.olean` modules**, the
count the environment's `BUILD.md` records. The LeanCert compatibility patch
(`patches/leancert-fe6aa49-to-v435.patch`) applied cleanly to its three files, with upstream untouched.

Stage 4 ran the checkout's own `build-bridges.sh` unmodified, in dependency order.

| Module | Exit | Wall | Peak RSS | Declarations audited |
| --- | --- | --- | --- | --- |
| `OrdinateIntervals` | 0 | 5.85 s | 3,670,004 kB | 15 |
| `FourierConvention` | 0 | 3.15 s | 3,512,504 kB | 10 |
| `IntervalBridgeLemmas` | 0 | 2.80 s | 3,470,736 kB | 0 |
| `IntervalBridgeData` | 0 | 1 min 31.24 s | 7,044,672 kB | 0 |
| `IntervalBridge` | 0 | 3.34 s | 3,786,328 kB | 5 |

## Axiom audit

Every one of the 30 audited declarations across the three named modules reports exactly
`[propext, Classical.choice, Quot.sound]`. No `sorryAx`, no `Lean.ofReduceBool`, no
`Lean.trustCompiler`, no `native_decide`.

The axiom lines were compared declaration by declaration against the 2026-12-17 logs committed in this
repository under `experiments/EF-COMPAT-001/logs/`. **All five modules are identical, line for line**:
15, 10, 0, 0 and 5 declarations respectively, same names, same axiom sets.

`IntervalBridge.lean` carries `#assert_trust kernel` on all five of its theorems. Those commands
produced no output and the file compiled with exit 0 and zero errors, so none of them failed.

## Two findings about the recorded procedure

**The documented 5 GB per-module cage is not in effect.** `build-bridges.sh` wraps each module in
`systemd-run --user --scope -p MemoryMax=5G -p MemorySwapMax=0`, and the experiment's own status ledger
describes the build that way. But `IntervalBridgeData` peaked at 7,044,672 kB, about 6.72 GiB, well
above that cap, and was not killed. The same contradiction sits in the recorded run, which logged
7,052,656 kB under the same nominal 5 GB cap. The nested user scope is not enforcing the limit. The
build is correct either way, but the memory bound in the ledger should not be read as enforced. The
9 GB outer cage used here is what actually bounded this run.

**The recorded log hashes cannot be checked from this repository.** The status ledger lists a SHA-256
for each of the five bridge logs. None of the five matches the hash of the corresponding log committed
here, because the committed copies were sanitised during the migration. Nothing is wrong with either
file, but a reader of this tree cannot verify that chain, and the hashes should not be presented as if
they could. Log hashes are also useless for comparing runs, since paths and timings differ; the
comparison that carries weight is the declaration-and-axiom comparison above.

## How close the reproduction is

| Module | Peak RSS here | Peak RSS recorded 2026-12-17 | Wall here | Wall recorded |
| --- | --- | --- | --- | --- |
| `OrdinateIntervals` | 3,670,004 kB | 3,621,700 kB | 5.85 s | 6.29 s |
| `FourierConvention` | 3,512,504 kB | 3,518,692 kB | 3.15 s | 3.20 s |
| `IntervalBridgeLemmas` | 3,470,736 kB | 3,473,288 kB | 2.80 s | 2.85 s |
| `IntervalBridgeData` | 7,044,672 kB | 7,052,656 kB | 1 min 31.24 s | 1 min 31.50 s |
| `IntervalBridge` | 3,786,328 kB | 3,779,792 kB | 3.34 s | 3.24 s |

Peaks agree within 0.2 percent and wall times within a second, from an environment rebuilt from
nothing. That is strong evidence the recorded build is what it says it is.

## Claim-level status

| Claim | Status | Evidence |
| --- | --- | --- |
| The pinned environment rebuilds from source to the recorded 316 modules | `REPLICATED` | stage logs, `logs/stages-summary.txt` |
| The 29 certified height-100 zeros rebuild from upstream source | `REPLICATED` | stage 1, 102 modules, exit 0 |
| The three G3 modules compile on the pinned toolchain | `REPLICATED` | stage 4, exit 0 |
| Their 30 declarations depend only on the three standard axioms | `KERNEL_VERIFIED` (this environment) | `logs/*.log`, receipts G31, G32, G33C |
| The axiom output matches the 2026-12-17 record | `REPLICATED` | line-for-line diff, this report |
| The bound `0.003688227 <= S_pos <= 0.003814122` holds at `a = 4/5` | `KERNEL_VERIFIED` (this environment) | receipt G33C |
| The frozen EF-001A statement at `a = 1/2` | `NOT_TESTED` | not proved by this or any run here; see below |
| Gate G3 closed for the frozen statement | `NOT_TESTED` | the statement gap is unchanged |
| An independent, outside replay | not achieved | see limitations |

## Limitations

- **This does not close G3.** `IntervalBridge` proves the enclosure at `a = 4/5`, not at the frozen
  statement's `a = 1/2`. That is the known statement gap in the capsule, and the checkout's own commit
  message names `h_{4/5}`. A clean rebuild confirms the recorded result *and* its recorded gap. Reading
  "G3 rebuilt cleanly" as "EF-001A is proved" would be wrong.
- **This is not an independent replay in the sense the capsule means.** It is a same-project AI session
  on the maintainer's own machine, level 1 to 2 of `docs/research-standards.md`. The open replay gate
  asks for a human or another family, and this is neither. What it does establish is that the
  environment and the bridges rebuild from source, which no run recorded here had shown.
- The pinned branch lives in the maintainer's private engine repository, so `provenance.commit` in each
  receipt cannot be resolved from this public tree. Reproducing this needs that branch plus the three
  upstream clones at the pinned commits.
- Mathlib came from the upstream olean cache, so those binaries are trusted as distributed. Everything
  above Mathlib was compiled here.
- Committed logs are sanitised copies, with the checkout path written `<checkout>` and the home
  directory `<home>`; each receipt's `log_sha256` is the hash of the committed copy. Hashes are in
  [logs.sha256](logs.sha256).
- The clone, the environment and the build output stay outside this repository and outside git.
- `IntervalBridgeLemmas` and `IntervalBridgeData` export no audited declarations of their own; they are
  dependencies. The 30 audited declarations all come from the three modules the assignment names.

## Files

- [`../../receipts/ef-compat-001-g31.json`](../../receipts/ef-compat-001-g31.json),
  [`g32`](../../receipts/ef-compat-001-g32.json),
  [`g33c`](../../receipts/ef-compat-001-g33c.json), each validating with
  `node tools/research/cert-receipt.mjs`
- `logs/` the five bridge logs and the stage summary, sanitised, with `logs.sha256`
