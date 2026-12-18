#!/usr/bin/env bash
# Replay a Lean fixture against the built unified EF-COMPAT-001 v4.35.0-rc2 .olean store
# (environments/unified/out, 316 modules: Zeta23 + RHHeight100 + LeanCert subset) with zero rebuild.
set -euo pipefail

if [ "$#" -lt 1 ]; then
  echo "Usage: $0 <fixture.lean> [extra lean args...]" >&2
  exit 2
fi

FIXTURE="$1"
shift

ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
TREE_LEAN="$ROOT/sources/zeta-lab/lean"
UNIFIED_OUT="$ROOT/experiments/EF-COMPAT-001/environments/unified/out"

if [ ! -d "$UNIFIED_OUT" ]; then
  echo "Missing unified .olean directory: $UNIFIED_OUT" >&2
  exit 1
fi

LP="$UNIFIED_OUT"
for p in "$TREE_LEAN"/.lake/packages/*/.lake/build/lib/lean; do
  LP="$LP:$p"
done

LEAN="$(cd "$TREE_LEAN" && elan which lean)"
exec env LEAN_PATH="$LP" nice -n 10 "$LEAN" -j 2 -DautoImplicit=false -DrelaxedAutoImplicit=false "$FIXTURE" "$@"
