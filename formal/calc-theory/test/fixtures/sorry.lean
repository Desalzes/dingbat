-- expect: fail sorryAx
import CalcAudit

namespace Fx.Statements
def hard : Prop := ∀ n : Nat, n + 0 = n
end Fx.Statements

theorem Fx.Proofs.hard : Fx.Statements.hard := sorry

#audit_project Fx
