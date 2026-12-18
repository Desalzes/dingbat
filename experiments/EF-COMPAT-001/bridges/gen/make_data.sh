#!/usr/bin/env bash
# Regenerate bridges/IntervalBridgeData.lean (per-bracket enclosure data) and print the vector block
# that is pasted into bridges/IntervalBridge.lean (Ls, Us, hbracket_all). Untrusted helper: Lean
# checks every constant.
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"
{ cat "$D/data_header.lean.txt"; echo; python3 "$D/gen_interval_bridge.py"; printf '\nend EFCompat.Bridge\n'; } > "$D/../IntervalBridgeData.lean"
python3 "$D/gen_interval_bridge.py" --vectors > "$D/vectors.generated.txt"
echo "wrote IntervalBridgeData.lean and gen/vectors.generated.txt"
