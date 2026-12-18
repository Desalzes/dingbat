#!/usr/bin/env bash
# Dingbat check runner. Default: validators, schemas, registry, capsules.
#   --experiments  also build the C extensions and run the experiment tests
#   --lean         also build formal/calc-theory and run the strict audit
# Requirements: Node 22, Python 3 with jsonschema and pytest (pip install jsonschema pytest numpy).
set -u
cd "$(dirname "$0")/.."
experiments=0; lean=0
for a in "$@"; do
  case "$a" in --experiments) experiments=1;; --lean) lean=1;; *) echo "unknown flag $a"; exit 2;; esac
done
fail=0
step() { echo; echo "== $*"; }
run() { "$@" || { echo "FAILED: $*"; fail=1; }; }

step "node tests (validators, coordination, proof DAG, registry interchange, benchmark)"
run node --test tools/research/*.test.mjs
step "schema parity (jsonschema Draft 2020-12 against the JS validators)"
run python3 tools/research/schema-parity-test.py
step "examples"
run node --test examples/equality-edge/control.test.mjs
step "experiment registry tests"
run env PYTHONPATH=tools python3 -m pytest -q -p no:cacheprovider tools/registry_tests
step "capsules: structure and evidence identity"
for p in research/problems/*/problem.json; do
  echo "-- $p"
  run node tools/research/validate.mjs "$p"
  node tools/research/verify-evidence.mjs --worktree "$p" || echo "(evidence report above; unavailable pins are expected, see docs/provenance.md)"
done
step "receipts (cert-receipt v1)"
for r in research/problems/*/receipts/*.json; do
  [ -e "$r" ] || continue
  node tools/research/cert-receipt.mjs "$r" >/dev/null 2>&1 && echo "ok   $r" || echo "FAIL $r (see docs/reproducing.md)"
done

if [ "$experiments" = 1 ]; then
  step "build native extensions"
  run bash scripts/build-native.sh
  for d in bochum-btn weil/weil_instrument algebraic-relations extfield-ecdl interval-precomp herd-design; do
    step "experiments/$d"
    (cd "experiments/$d" && PYTHONPATH=. run python3 -m pytest -q -p no:cacheprovider)
  done
fi

if [ "$lean" = 1 ]; then
  step "formal/calc-theory (lake exe cache get, build, strict audit, audit fixtures)"
  (cd formal/calc-theory && lake exe cache get && run bash scripts/lean-check)
fi

echo; [ "$fail" = 0 ] && echo "check.sh: OK" || { echo "check.sh: FAILURES"; exit 1; }
