import Lean

/-!
# CalcAudit

`#audit_project Root` (optionally followed by `strict`) checks a project laid out as

* `Root.Statements.X : Prop`, a frozen statement written by a human, and
* `Root.Proofs.X : Root.Statements.X`, a theorem proving it.

It fails the file (so `lake env lean` exits nonzero) when

* any declaration made in a module under `Root`, or in the current file, depends on an axiom
  other than `propext`, `Quot.sound` and `Classical.choice` (this catches `sorry` via
  `sorryAx`, `native_decide` via `_native.native_decide` / `Lean.ofReduceBool`, and any custom `axiom`),
* a proof's type is not literally its statement constant,
* no statements are found (usually a misspelt root), or
* in `strict` mode, some statement is still unproved.

Scanning by module rather than by namespace means a helper lemma declared outside `Root`
is still checked.
-/

open Lean Elab Command

namespace CalcAudit

/-- The axioms a finished classical Mathlib proof may use. -/
def allowedAxioms : List Name := [``propext, ``Quot.sound, ``Classical.choice]

/-- Declarations from imported modules under `root`, plus those made in the current file. -/
def auditedNames (env : Environment) (root : Name) : Array Name := Id.run do
  let mut out := #[]
  for h : i in [0:env.header.moduleNames.size] do
    if root.isPrefixOf env.header.moduleNames[i] then
      if let some data := env.header.moduleData[i]? then
        out := out ++ data.constNames
  return env.constants.foldStage2 (fun acc n _ => acc.push n) out

/-- Prefer user-facing names when reporting; fall back to internal ones if that is all. -/
def displayNames (names : Array Name) : Array Name :=
  let visible := names.filter (!·.isInternal)
  if visible.isEmpty then names else visible

/-- Run the audit for `root`. -/
def run (root : Name) (strict : Bool) : CommandElabM Unit := do
  let env ← getEnv
  let names := auditedNames env root
  let stmtNs := root ++ `Statements
  let proofNs := root ++ `Proofs
  let mut errors : Array MessageData := #[]
  -- 1. Axiom check on every audited declaration.
  let mut badAxioms : Array (Name × Array Name) := #[]
  for n in names do
    let extra := (← collectAxioms n).filter (!allowedAxioms.contains ·)
    unless extra.isEmpty do badAxioms := badAxioms.push (n, extra)
  for n in displayNames (badAxioms.map (·.1)) do
    if let some (_, extra) := badAxioms.find? (·.1 == n) then
      errors := errors.push m!"'{n}' depends on non-standard axioms {extra.toList}"
  -- 2. Statement to proof matching.
  let mut proved : Array Name := #[]
  let mut openStmts : Array Name := #[]
  let mut statementCount := 0
  for n in names do
    unless stmtNs.isPrefixOf n && !n.isInternal do continue
    let some (.defnInfo d) := env.find? n | continue
    unless d.type.isProp do continue
    statementCount := statementCount + 1
    let proofName := n.replacePrefix stmtNs proofNs
    match env.find? proofName with
    | none => openStmts := openStmts.push n
    | some (.thmInfo t) =>
      if t.type.isConstOf n then
        proved := proved.push n
      else
        errors := errors.push
          m!"'{proofName}' does not have type '{n}'; it proves{indentExpr t.type}"
    | some _ => errors := errors.push m!"'{proofName}' must be a theorem"
  if statementCount == 0 then
    errors := errors.push m!"no statements found under '{stmtNs}'"
  if strict then
    for n in openStmts do
      errors := errors.push m!"'{n}' is still open (no '{n.replacePrefix stmtNs proofNs}')"
  -- 3. Report.
  let summary :=
    m!"audit of '{root}': {proved.size} proved, {openStmts.size} open, " ++
    m!"{names.size} declarations checked"
  if errors.isEmpty then
    let openList := if openStmts.isEmpty then m!"" else m!"\nopen: {openStmts.toList}"
    logInfo (summary ++ openList)
  else
    for e in errors do logError e
    throwError (summary ++ m!"\naudit failed with {errors.size} problem(s)")

/-- `#audit_project Root` or `#audit_project Root strict`. See the module docstring. -/
syntax (name := auditProject) "#audit_project " ident (&" strict")? : command

@[command_elab auditProject] def elabAuditProject : CommandElab
  | `(#audit_project $root:ident $[strict%$s]?) => run root.getId s.isSome
  | _ => throwUnsupportedSyntax

end CalcAudit
