#!/usr/bin/env bash
# Compile bridge modules (in dependency order) to .olean files under bridges/out, using the
# unified EF-COMPAT-001 environment, one lean process at a time, caged and niced.
# Usage: bridges/build-bridges.sh Module1 Module2 ...   (files bridges/<Module>.lean)
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
B="$ROOT/experiments/EF-COMPAT-001/bridges"
TREE_LEAN="$ROOT/sources/zeta-lab/lean"
LP="$B/out:$ROOT/experiments/EF-COMPAT-001/environments/unified/out"
for p in "$TREE_LEAN"/.lake/packages/*/.lake/build/lib/lean; do LP="$LP:$p"; done
LEAN="$(cd "$TREE_LEAN" && elan which lean)"
mkdir -p "$B/out"
for m in "$@"; do
  [ "$(awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo)" -ge 2 ] || { echo "MemAvailable < 2 GiB" >&2; exit 3; }
  echo "== $m"
  LEAN_PATH="$LP" systemd-run --user --scope -q -p MemoryMax=5G -p MemorySwapMax=0 \
    /usr/bin/time -v nice -n 10 "$LEAN" -j 2 -DautoImplicit=false -DrelaxedAutoImplicit=false \
    --root="$B" -o "$B/out/$m.olean" -i "$B/out/$m.ilean" "$B/$m.lean" > "$B/out/$m.log" 2>&1
  rc=$?
  grep -E "error|warning|Elapsed|Maximum resident" "$B/out/$m.log" | head -${ERRLINES:-40}
  [ $rc -eq 0 ] || { echo "FAILED $m (exit $rc)"; exit $rc; }
done
