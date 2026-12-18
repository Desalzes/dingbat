-- expect: fail Fx.cheat
import CalcAudit

axiom Fx.cheat : ∀ p : Prop, p

namespace Fx.Statements
def goal : Prop := ∀ x : Nat, x = x + 1
end Fx.Statements

theorem Fx.Proofs.goal : Fx.Statements.goal := Fx.cheat _

#audit_project Fx
