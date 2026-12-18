#!/usr/bin/env bash
# Kernel-check zeta-lab's RHHeight100 (hunt #137) sequentially against its pinned Mathlib cache.
# Mirrors sources/zeta-lab/hunts/rh_height_lean/lean/build.sh --full100 without modifying upstream,
# adjusting the host memory gate from 30 GiB (unreachable on a 29 GiB workstation) to 2 GiB
# and recording per-module timings.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
TREE_LEAN="$ROOT/sources/zeta-lab/lean"
HERE="$ROOT/sources/zeta-lab/hunts/rh_height_lean/lean"
Z23="$TREE_LEAN/vendor/zeta23"
FIRST="$ROOT/sources/zeta-lab/hunts/hardy_first_zero/lean"
TEN="$ROOT/sources/zeta-lab/hunts/hardy_ten_zeros/lean"
LAKE_DIR="$TREE_LEAN/.lake"
OUT="${1:-$ROOT/experiments/EF-COMPAT-001/environments/zero-native/rh100-out}"

LEAN="$(cd "$TREE_LEAN" && elan which lean)"
LP="$OUT"
for p in "$LAKE_DIR"/packages/*/.lake/build/lib/lean; do
  LP="$LP:$p"
done
export LEAN_PATH="$LP"
mkdir -p "$OUT"

mem_gate() {
  [ -r /proc/meminfo ] || return 0
  while [ "$(awk '/^MemAvailable/ {print int($2 / 1048576)}' /proc/meminfo)" -lt 2 ]; do
    echo "== waiting: MemAvailable below 2 GiB"
    sleep 15
  done
}

compile() {
  local root="$1" mod="$2"
  shift 2
  local rel="${mod//.//}"
  local target="$OUT/$rel.olean"
  if [ -f "$target" ] && [ "${FORCE_REBUILD:-0}" != "1" ]; then
    echo "== [cached] $mod"
    return 0
  fi
  mkdir -p "$(dirname "$target")"
  mem_gate
  local t0 t1
  t0=$(date +%s)
  echo "== $mod $(date -u +%H:%M:%S)"
  ( cd "$root" && nice -n 10 "$LEAN" -j 2 --root="$root" "$@" "$rel.lean" -o "$target" )
  t1=$(date +%s)
  echo "== ok $mod ($((t1 - t0))s)"
}

check() {
  mem_gate
  echo "== check $1 $(date -u +%H:%M:%S)"
  ( cd "$HERE" && nice -n 10 "$LEAN" -j 2 -DautoImplicit=false -DrelaxedAutoImplicit=false "$1" )
}

hunt() {
  compile "$HERE" "$1" -DautoImplicit=false -DrelaxedAutoImplicit=false
}

zeta23() {
  compile "$Z23" "$1" -DrelaxedAutoImplicit=false -Dpp.unicode.fun=true
}

echo "=== RHHeight100 build start $(date -Is) OUT=$OUT LEAN=$LEAN"

for m in Zeta23.Defs Zeta23.Defs.Counting Zeta23.Hypotheses Zeta23.Statement \
    Zeta23.Statement.Seam Zeta23.ZetaReflect Zeta23.Statement.SeamClosed; do
  zeta23 "$m"
done
for m in RHHeight.Statement RHHeight.Skeleton RHHeight; do
  hunt "$m"
done
check CheckAxioms.lean

for m in Rigor IntervalExp IntervalCExp HardyZ; do
  compile "$TREE_LEAN" "ZetaLean.$m"
done
for m in Spine Phase EulerMaclaurin BoxSupport Boxes FirstZero; do
  compile "$FIRST" "HardyFirstZero.$m"
done
for m in PhaseShort TenSupport Box2102 Box2501 Box3042 Box3293 Box3758 Box4091 Box4332 \
    Box4800 Box4977 TenZeros; do
  compile "$TEN" "HardyTenZeros.$m"
done
hunt RHHeight.Assembly
check CheckAssembly.lean

for m in GammaFacts GammaFacts.Series Analytic.Stirling GammaFacts.Mu \
    GammaFacts.StirlingVert; do
  zeta23 "Zeta23.$m"
done
hunt RHHeight.GammaIncrement
check RHHeight/CheckGammaIncrement.lean

for m in LegSupport LegsBottom LegsTop1 LegsTop2 LegsArg HorizontalLegs; do
  hunt "RHHeight.$m"
done
check RHHeight/CheckHorizontalLegs.lean

for m in RvM.Defs Prelude.InstancePriorities FromPNTPlus.StrongPNTPrefix \
    FromPNTPlus.Auxiliary FromPNTPlus.Sobolev FromPNTPlus.Fourier \
    FromPNTPlus.Mathlib.Analysis.SpecialFunctions.Log.Basic FromPNTPlus.Rectangle \
    FromPNTPlus.Tactic.AdditiveCombination FromPNTPlus.ResidueCalcOnRectangles \
    FromPNTPlus.EulerMaclaurin FromPNTPlus.ZetaBounds RvM.ZetaGrowth RvM.Halving \
    RvM.LocalCount WeilEF.XiLogDeriv Analytic.RectangleLogDeriv RvM.GammaSide \
    RvM.BacklundDefs RvM.ReZeroCount RvM.Backlund RvM.CountByIntegral \
    FromPNTPlus.ZetaConj RvM.Fold RvM.NcountWindow RvM.MainTerm; do
  zeta23 "Zeta23.$m"
done
hunt RHHeight.ExactArgument
check RHHeight/CheckExactArgument.lean

hunt RHHeight.LowHeight
check RHHeight/CheckLowHeight.lean

hunt RHHeight.Main
check CheckMain.lean

hunt RHHeight100.Skeleton100
hunt RHHeight100.Support
for tag in 5297 5644 5934 6083 6511 67075 6954 7206 7570 7714 7933 \
    8291 8473 8742 8880 9249 9465 95865 9883; do
  hunt "RHHeight100.Box$tag"
done
hunt RHHeight100.GammaIncrement100
for m in LegsTop100A LegsTop100B LegsArg100 HorizontalLegs100 \
    TwentyNineZeros Main100; do
  hunt "RHHeight100.$m"
done
check CheckMain100.lean
echo "=== RHHeight100 build done $(date -Is)"
