#!/usr/bin/env bash
# Replay one G3 bridge file in the unified environment, caged, with wall time and peak RSS.
# Usage: bridges/replay-bridge.sh <file.lean> <logfile>
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
[ "$(awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo)" -ge 2 ] || { echo "MemAvailable < 2 GiB" >&2; exit 3; }
systemd-run --user --scope -q -p MemoryMax=5G -p MemorySwapMax=0 \
  /usr/bin/time -v bash "$ROOT/experiments/EF-COMPAT-001/scripts/replay-unified.sh" "$1" > "$2" 2>&1
rc=$?
grep -E "Elapsed|Maximum resident" "$2"
echo "exit $rc"
exit $rc
