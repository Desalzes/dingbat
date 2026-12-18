# Unified Environment Build Notes (EF-COMPAT-001 Gate G2)

- Selected route: **P1+P3** on Lean `v4.35.0-rc2` / Mathlib `065356127b1dc0016f66b7283ce0ce2c4055aa55` (the `sources/zeta-lab/lean` toolchain and Mathlib cache).
- Output store (git-ignored): `experiments/EF-COMPAT-001/environments/unified/out/` (316 `.olean` modules total).
  - 102 modules reused read-only via symlinks from `environments/zero-native/rh100-out/` (`RHHeight100`: 28, `RHHeight`: 14, `HardyTenZeros`: 12, `HardyFirstZero`: 6, `ZetaLean`: 4, `Zeta23`: 38).
  - 79 modules compiled from unmodified `sources/zeta-lab/lean/vendor/zeta23/` completing the full `Zeta23.WeilEF.Main` (57 modules) and `Zeta23.Final` (117 modules) closures.
  - 135 modules compiled from `sources/leancert` (`fe6aa49`) staged into git-ignored `environments/unified/leancert-src/` with the tracked 3-line compatibility patch `experiments/EF-COMPAT-001/patches/leancert-fe6aa49-to-v435.patch` (zero statement changes, upstream `sources/leancert` untouched).

## Rebuild from scratch (strictly sequential, CPU-only, MemAvailable >= 2 GiB)

```bash
# Prerequisite: C1 built in environments/zero-native/rh100-out/
bash experiments/EF-COMPAT-001/scripts/build-g2-ac.sh
bash experiments/EF-COMPAT-001/scripts/build-g2-leancert.sh
```

## Single-command replay (no rebuild)

```bash
bash experiments/EF-COMPAT-001/scripts/replay-unified.sh experiments/EF-COMPAT-001/fixtures/G2_1_ACJoint.lean
bash experiments/EF-COMPAT-001/scripts/replay-unified.sh experiments/EF-COMPAT-001/fixtures/G2_2_ABCJoint.lean
```
