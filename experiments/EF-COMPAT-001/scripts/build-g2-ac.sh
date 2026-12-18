#!/usr/bin/env bash
# EF-COMPAT-001 Gate G2.1: compile vendored Zeta23 WeilEF + Final closure on v4.35.0-rc2
# into experiments/EF-COMPAT-001/environments/unified/out, reusing the 102 .olean modules
# already built in environments/zero-native/rh100-out (read-only).
# Strictly sequential, CPU-only, nice -n 10, -j 2, MemAvailable >= 2 GiB gate.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
EXP="$ROOT/experiments/EF-COMPAT-001"
TREE_LEAN="$ROOT/sources/zeta-lab/lean"
Z23="$TREE_LEAN/vendor/zeta23"
LAKE_DIR="$TREE_LEAN/.lake"
RH100_OUT="$EXP/environments/zero-native/rh100-out"
OUT="${1:-$EXP/environments/unified/out}"

LEAN="$(cd "$TREE_LEAN" && elan which lean)"
mkdir -p "$OUT"

# Mirror already-built RHHeight100 + Zeta23 (38 modules) artifacts from rh100-out
# as read-only symlinks inside $OUT so Lean sees a single coherent Zeta23 root.
(
  cd "$RH100_OUT"
  find . -type f \( -name '*.olean*' -o -name '*.ir*' \) | while read -r f; do
    rel="${f#./}"
    mkdir -p "$OUT/$(dirname "$rel")"
    if [ ! -e "$OUT/$rel" ]; then
      ln -s "$RH100_OUT/$rel" "$OUT/$rel"
    fi
  done
)

LP="$OUT"
for p in "$LAKE_DIR"/packages/*/.lake/build/lib/lean; do
  LP="$LP:$p"
done
export LEAN_PATH="$LP"

mem_gate() {
  [ -r /proc/meminfo ] || return 0
  local waited=0
  while [ "$(awk '/^MemAvailable/ {print int($2 / 1048576)}' /proc/meminfo)" -lt 2 ]; do
    echo "== waiting: MemAvailable below 2 GiB (waited=${waited}s)"
    sleep 15
    waited=$((waited + 15))
    if [ "$waited" -ge 1800 ]; then
      echo "== ABORT: MemAvailable stayed below 2 GiB for 30 minutes" >&2
      exit 124
    fi
  done
}

compile_z23() {
  local mod="$1"
  local rel="${mod//.//}"
  if [ -f "$RH100_OUT/$rel.olean" ]; then
    echo "== [reused-rh100] $mod"
    return 0
  fi
  local target="$OUT/$rel.olean"
  if [ -f "$target" ] && [ "${FORCE_REBUILD:-0}" != "1" ]; then
    echo "== [cached-unified] $mod"
    return 0
  fi
  mkdir -p "$(dirname "$target")"
  mem_gate
  local t0 t1
  t0=$(date +%s)
  echo "== $mod $(date -u +%H:%M:%S)"
  ( cd "$Z23" && nice -n 10 "$LEAN" -j 2 --root="$Z23" \
      -DrelaxedAutoImplicit=false -Dpp.unicode.fun=true \
      "$rel.lean" -o "$target" )
  t1=$(date +%s)
  echo "== ok $mod ($((t1 - t0))s)"
}

echo "=== G2.1 Zeta23 WeilEF + Final build start $(date -Is) OUT=$OUT LEAN=$LEAN"

# Stage 1: minimal missing closure for Zeta23.WeilEF.Main (28 modules)
WEILEF_MODS=(
  Zeta23.LinAlg.PosIndex
  Zeta23.LinAlg.HermitianPosPart
  Zeta23.LinAlg.Sylvester
  Zeta23.LinAlg.Inertia
  Zeta23.LinAlg.VonNeumann
  Zeta23.LinAlg.RankTrace
  Zeta23.LinAlg.Weyl
  Zeta23.LinAlg
  Zeta23.Assembly.Inputs
  Zeta23.Tail.Basic
  Zeta23.Tail.Grid
  Zeta23.Tail.Count
  Zeta23.Tail.RankOne
  Zeta23.Tail
  Zeta23.ExplicitFormula
  Zeta23.Poisson.PaperFT
  Zeta23.WeilEF.ZeroSummability
  Zeta23.ExplicitFormula.Bridge
  Zeta23.WeilEF.GammaRBracket
  Zeta23.WeilEF.VerticalLine
  Zeta23.WeilEF.Landau
  Zeta23.WeilEF.GoodHeights
  Zeta23.WeilEF.Contour
  Zeta23.WeilEF.FullLine
  Zeta23.WeilEF.Horizontal
  Zeta23.WeilEF.ZeroSumLimit
  Zeta23.WeilEF.FullLineAssembly
  Zeta23.WeilEF.Main
)

# Stage 2: additional modules needed for Zeta23.Final (Zeta23.zetaEF, Zeta23.paperInputs_zeta) (51 modules)
FINAL_EXTRA_MODS=(
  Zeta23.PrimeSideTemp
  Zeta23.TracesBoundsE
  Zeta23.Assembly
  Zeta23.Hypotheses.GzGp
  Zeta23.Defs.Profile
  Zeta23.Taper.Basic
  Zeta23.Taper.Norms
  Zeta23.Taper.Strip
  Zeta23.Taper.Params
  Zeta23.Taper.Decay
  Zeta23.Taper.Fourier
  Zeta23.Taper
  Zeta23.Tail.Package
  Zeta23.ZeroSide
  Zeta23.Poisson
  Zeta23.FromPNTPlus.Mertens
  Zeta23.Chebyshev
  Zeta23.Main
  Zeta23.PrimeSideB
  Zeta23.PrimeSideA.Defs
  Zeta23.PrimeSideA.Basic
  Zeta23.PrimeSideB.Concrete
  Zeta23.PrimeSideB.PPKernel
  Zeta23.PrimeSideA.MuMu
  Zeta23.PrimeSideA.CrossMuPCore
  Zeta23.PrimeSideA.CrossMuP
  Zeta23.PiFacts
  Zeta23.PrimeSideA.EndsCore
  Zeta23.Defs.LeafIntegrals
  Zeta23.PrimeSideA.EndsE1
  Zeta23.PrimeSideA.EndsWeighted
  Zeta23.PrimeSideA.EndsNu
  Zeta23.PrimeSideA.EndsE2
  Zeta23.PrimeSideA.Ends
  Zeta23.PrimeSideA
  Zeta23.PrimeSideB.PPOffDiag
  Zeta23.PrimeSideB.PP
  Zeta23.PrimeSideB.Traces
  Zeta23.PrimeSideA.Bridge
  Zeta23.PrimeSideB.Final
  Zeta23.MV
  Zeta23.MV.Spacing
  Zeta23.MV.Quadratic
  Zeta23.MV.EigenIdentity
  Zeta23.MV.Eigen
  Zeta23.MV.Duality
  Zeta23.MV.Final
  Zeta23.GammaFacts.IntMu
  Zeta23.GammaFacts.Complete
  Zeta23.RvM.Statement
  Zeta23.Final
)

for m in "${WEILEF_MODS[@]}"; do
  compile_z23 "$m"
done
echo "=== G2.1 Stage 1 (Zeta23.WeilEF.Main) complete $(date -Is)"

if [ "${ONLY_WEILEF:-0}" != "1" ]; then
  for m in "${FINAL_EXTRA_MODS[@]}"; do
    compile_z23 "$m"
  done
  echo "=== G2.1 Stage 2 (Zeta23.Final) complete $(date -Is)"
fi

echo "=== G2.1 build done $(date -Is)"
