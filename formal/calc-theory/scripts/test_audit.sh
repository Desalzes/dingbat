#!/usr/bin/env bash
# Runs every fixture in test/fixtures through `lake env lean` and checks the
# audit's verdict. Each fixture's first line is `-- expect: pass|fail <text>`:
# the run must succeed (pass) or fail (fail), and its output must contain <text>.
set -u
cd "$(dirname "$0")/.."

if ! lake build CalcAudit >/tmp/calc_audit_build.$$ 2>&1; then
  cat /tmp/calc_audit_build.$$; rm -f /tmp/calc_audit_build.$$
  echo "FAIL: CalcAudit did not build"; exit 1
fi
rm -f /tmp/calc_audit_build.$$

passed=0; failed=0
for f in test/fixtures/*.lean; do
  spec=$(head -1 "$f" | sed -n 's/^-- expect: //p')
  want=${spec%% *}
  needle=${spec#"$want"}; needle=${needle# }
  out=$(lake env lean "$f" 2>&1); code=$?
  if [[ $want == pass ]]; then ok_code=$(( code == 0 )); else ok_code=$(( code != 0 )); fi
  if (( ok_code )) && [[ -z $needle || $out == *"$needle"* ]]; then
    echo "ok    $f"; passed=$((passed + 1))
  else
    echo "FAIL  $f (expected $want '$needle', exit $code)"
    printf '%s\n' "$out" | sed 's/^/      /' | head -20
    failed=$((failed + 1))
  fi
done
echo "$passed passed, $failed failed"
(( failed == 0 ))
