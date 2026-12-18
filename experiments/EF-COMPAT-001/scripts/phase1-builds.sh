#!/usr/bin/env bash
# EF-COMPAT-001 Phase 1 sequential builds (A1 zeta23, C1 zeta-lab RHHeight100, B1 leancert).
# CPU only, no GPU lock needed. Runs strictly sequentially to respect host RAM (29 GiB).
# Usage:
#   bash experiments/EF-COMPAT-001/scripts/phase1-builds.sh [a1] [c1] [b1]
# Default (no args): runs a1, c1, b1 sequentially.
set -u
ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
EXP="$ROOT/experiments/EF-COMPAT-001"
mkdir -p "$EXP/logs"

Z23="$HOME/projects/Calc_Theory/riemann-study/sources/zeta-23-lean/zeta23"
ZL="$ROOT/sources/zeta-lab/lean"
LC="$ROOT/sources/leancert"

run_lake() {
  local name="$1" dir="$2" target="${3:-}"
  local log="$EXP/logs/$name.log"
  local rc=0
  {
    echo "=== $name start $(date -Is) dir=$dir target=${target:-<default>}"
    (cd "$dir" && lake exe cache get!) || echo "cache get failed (building from source)"
    if [ -n "$target" ]; then
      (cd "$dir" && lake build "$target")
      rc=$?
    else
      (cd "$dir" && lake build)
      rc=$?
    fi
    echo "=== $name exit=$rc end $(date -Is)"
  } >> "$log" 2>&1
  tail -2 "$log" >> "$EXP/logs/phase1.log"
  return "$rc"
}

run_c1() {
  local log="$EXP/logs/c1.log"
  local rc=0
  {
    echo "=== c1 start $(date -Is) dir=$ZL target=RHHeight100"
    (cd "$ZL" && lake exe cache get!) || echo "cache get failed (building from source)"
    bash "$EXP/scripts/build-rh100.sh"
    rc=$?
    echo "=== c1 exit=$rc end $(date -Is)"
  } >> "$log" 2>&1
  tail -2 "$log" >> "$EXP/logs/phase1.log"
  return "$rc"
}

targets=("$@")
if [ ${#targets[@]} -eq 0 ]; then
  targets=(a1 c1 b1)
fi

echo "phase1 builds start $(date -Is) targets=${targets[*]}" >> "$EXP/logs/phase1.log"
for t in "${targets[@]}"; do
  case "$t" in
    a1) run_lake a1 "$Z23" ;;
    c1) run_c1 ;;
    b1) run_lake b1 "$LC" LeanCert ;;
    *) echo "Unknown target: $t" >&2; exit 2 ;;
  esac
done
echo "phase1 requested targets done $(date -Is)" >> "$EXP/logs/phase1.log"
