# formal/

Lean 4 projects. `calc-theory/` is one Lake project (`lean-toolchain` `v4.36.0`, Mathlib pinned in
`lake-manifest.json`). Each statement lives in `CalcTheory.Statements` and its proof in
`CalcTheory.Proofs`; `#audit_project CalcTheory strict` (in `CalcAudit.lean`) fails on `sorry`,
`native_decide`, custom axioms, a proof whose type is not its statement, or an unproved statement.
Run `bash scripts/lean-check` inside `calc-theory/`. Other formal developments (for example the
EF-COMPAT-001 bridges under `experiments/EF-COMPAT-001/bridges`) use their own toolchains and say so.
