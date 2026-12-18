#!/usr/bin/env bash
# EF-COMPAT-001 Gate G2.2(a): compile the minimal LeanCert kernel-only tactic subset
# (LeanCert.Tactic.IntervalAuto + LeanCert.Tactic.FinSumBound + LeanCert.Tactic.LeanCert,
# 135 modules, providing `leancert`, `interval_decide`, `certify_bound`, `finsum_bound`,
# and `#assert_trust kernel`) on v4.35.0-rc2 / Mathlib 065356127b1d into
# experiments/EF-COMPAT-001/environments/unified/out.
# Never modifies sources/leancert.
# Strictly sequential, CPU-only, nice -n 10, -j 2, MemAvailable >= 2 GiB gate.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
EXP="$ROOT/experiments/EF-COMPAT-001"
TREE_LEAN="$ROOT/sources/zeta-lab/lean"
LC_ORIG="$ROOT/sources/leancert"
LAKE_DIR="$TREE_LEAN/.lake"
OUT="${1:-$EXP/environments/unified/out}"
if [ "${UNMODIFIED:-0}" = "1" ]; then
  LC_SRC="$LC_ORIG"
else
  LC_SRC="${LC_SRC:-$EXP/environments/unified/leancert-src}"
  if [ ! -d "$LC_SRC/LeanCert" ] || [ "${FORCE_RESTAGE:-0}" = "1" ]; then
    rm -rf "$LC_SRC"
    mkdir -p "$LC_SRC"
    cp -a "$LC_ORIG/LeanCert" "$LC_SRC/"
    patch -d "$LC_SRC" -p1 < "$EXP/patches/leancert-fe6aa49-to-v435.patch"
  fi
fi

LEAN="$(cd "$TREE_LEAN" && elan which lean)"
LP="$OUT"
for p in "$LAKE_DIR"/packages/*/.lake/build/lib/lean; do
  LP="$LP:$p"
done
export LEAN_PATH="$LP"
mkdir -p "$OUT"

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

compile_lc() {
  local mod="$1"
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
  ( cd "$LC_SRC" && nice -n 10 "$LEAN" -j 2 --root="$LC_SRC" \
      "$rel.lean" -o "$target" )
  t1=$(date +%s)
  echo "== ok $mod ($((t1 - t0))s)"
}

echo "=== G2.2(a) LeanCert subset build start $(date -Is) LC_SRC=$LC_SRC OUT=$OUT LEAN=$LEAN"

MODS=(
  LeanCert.Core.Interval
  LeanCert.Core.IntervalRat.Basic
  LeanCert.Tactic.IntervalAuto.Types
  LeanCert.Tactic.IntervalAuto.Norm
  LeanCert.Core.Expr
  LeanCert.Meta.Numeral
  LeanCert.Tactic.IntervalAuto.Extract
  LeanCert.Meta.ToExpr
  LeanCert.Tactic.IntervalAuto.Parse
  LeanCert.Tactic.IntervalAuto.Diagnostic
  LeanCert.Core.Support
  LeanCert.Core.IntervalRat.Transcendental
  LeanCert.Core.IntervalRat.LogReduction
  LeanCert.Core.DerivativeIntervals
  LeanCert.Core.Taylor
  LeanCert.Core.IntervalRat.Taylor
  LeanCert.Core.IntervalReal
  LeanCert.Core.IntervalRealEndpoints
  LeanCert.Core.TrigReduction
  LeanCert.Core.IntervalRat.TrigReduced
  LeanCert.Engine.Eval.Core
  LeanCert.Engine.Eval.Result
  LeanCert.Engine.Eval.Extended
  LeanCert.Engine.Bounds.Lemmas
  LeanCert.Engine.IntervalEval
  LeanCert.Engine.AD.Basic
  LeanCert.Engine.AD.Transcendental
  LeanCert.Engine.AD.Eval
  LeanCert.Engine.AD.Correctness
  LeanCert.Contrib.Sinc
  LeanCert.Engine.AD.PartialCorrectness
  LeanCert.Engine.AD.Computable
  LeanCert.Engine.AD.DomainChecked
  LeanCert.Core.Dyadic
  LeanCert.Core.IntervalDyadic
  LeanCert.Engine.IntervalEvalDyadic
  LeanCert.Engine.AD.Dyadic
  LeanCert.Engine.AD
  LeanCert.Meta.ProveSupported
  LeanCert.Tactic.Verification
  LeanCert.Tactic.LeanCert.Bridge.Environment
  LeanCert.Tactic.LeanCert.Normalize
  LeanCert.Tactic.IntervalAuto.ProveCommon
  LeanCert.Tactic.IntervalAuto.Basic
  LeanCert.Tactic.NumericalRefinement
  LeanCert.Engine.TaylorModel.Core
  LeanCert.Engine.TaylorModel.Trig
  LeanCert.Engine.TaylorModel.ExpLog
  LeanCert.Engine.TaylorModel.Hyperbolic
  LeanCert.Engine.TaylorModel.Special
  LeanCert.Engine.TaylorModel.Functions
  LeanCert.Engine.TaylorModel.Expr
  LeanCert.Engine.Integrate
  LeanCert.Engine.TaylorModel.Integral
  LeanCert.Engine.TaylorModel
  LeanCert.Engine.IntervalEvalRefined
  LeanCert.Engine.Affine.Basic
  LeanCert.Engine.Affine.Nonlinear
  LeanCert.Engine.Affine.Transcendental
  LeanCert.Engine.IntervalEvalAffine
  LeanCert.Engine.Affine.Environment
  LeanCert.Engine.Optimization.Box
  LeanCert.Engine.Optimize
  LeanCert.Engine.Optimization.Gradient
  LeanCert.Engine.Optimization.Global
  LeanCert.Engine.RootFinding.Basic
  LeanCert.Engine.RootFinding.Bisection
  LeanCert.Engine.RootFinding.Newton
  LeanCert.Engine.RootFinding.MVTBounds
  LeanCert.Engine.RootFinding.Contraction
  LeanCert.Engine.RootFinding.Krawczyk
  LeanCert.Engine.RootFinding.Main
  LeanCert.Meta.ProveContinuous
  LeanCert.Validity.Bounds.Core
  LeanCert.Validity.Bounds.Checked
  LeanCert.Validity.Bounds.Smart
  LeanCert.Validity.Bounds.Bridge
  LeanCert.Validity.Bounds.Basic
  LeanCert.Validity.Integration
  LeanCert.Validity.Bounds
  LeanCert.Validity.DyadicBounds
  LeanCert.Engine.Optimization.BoundVerify
  LeanCert.Tactic.IntervalAuto.Bound
  LeanCert.Engine.Algebra.QPoly
  LeanCert.Engine.Algebra.QPolyBernstein
  LeanCert.Engine.Algebra.QPolyIntegral
  LeanCert.Validity.Bernstein
  LeanCert.Tactic.IntervalAuto.Bernstein
  LeanCert.Tactic.IntervalAuto.Multivariate
  LeanCert.Tactic.IntervalAuto.OptBound
  LeanCert.Tactic.IntervalAuto.RootBound
  LeanCert.Tactic.IntervalAuto.PointIneq
  LeanCert.Core.DyadicCell
  LeanCert.Core.DyadicFrontier
  LeanCert.Tactic.IntervalAuto.Subdiv
  LeanCert.Tactic.IntervalAuto.Adaptive
  LeanCert.Tactic.IntervalAuto
  LeanCert.Engine.FinSumDyadic
  LeanCert.Tactic.FinsetParse
  LeanCert.Engine.WitnessSum
  LeanCert.Tactic.BridgeNative
  LeanCert.Tactic.FinSumWitness
  LeanCert.Tactic.FinSumBound
  LeanCert.Tactic.LeanCert.Semantic.Domain
  LeanCert.Tactic.LeanCert.Semantic.Goal
  LeanCert.Tactic.LeanCert.Semantic.Parse.Comparison
  LeanCert.Tactic.LeanCert.Semantic.Parse.Bound
  LeanCert.Validity.Krawczyk
  LeanCert.Tactic.LeanCert.Semantic.Parse
  LeanCert.Tactic.Extension.Protocol
  LeanCert.Tactic.Extension.Registry
  LeanCert.Tactic.LeanCert.Bridge.ReifiedFunction
  LeanCert.Tactic.LeanCert.Semantic.Prepare
  LeanCert.Tactic.LeanCert.Diagnostic.Evidence
  LeanCert.Tactic.LeanCert.Config
  LeanCert.Tactic.LeanCert.Solver.Protocol
  LeanCert.Tactic.LeanCert.Diagnostic.Render
  LeanCert.Tactic.LeanCert.Integral
  LeanCert.Tactic.Extension.Execute
  LeanCert.Validity.Types
  LeanCert.Discovery.Find
  LeanCert.Engine.FloatEval
  LeanCert.Engine.Search.Heuristic
  LeanCert.Engine.Optimization.Guided
  LeanCert.Tactic.Discovery
  LeanCert.Tactic.VecUtil
  LeanCert.Tactic.FinsetIntervalSimproc
  LeanCert.Tactic.FinSumExpand
  LeanCert.Validity.Eventual
  LeanCert.Tactic.EventualBound
  LeanCert.Engine.RootFinding.KrawczykCandidate
  LeanCert.Tactic.Krawczyk
  LeanCert.Engine.Search.CounterExample
  LeanCert.Tactic.LeanCert.Router
  LeanCert.Tactic.LeanCert
)

for m in "${MODS[@]}"; do
  compile_lc "$m"
done

echo "=== G2.2(a) LeanCert subset build done $(date -Is)"
