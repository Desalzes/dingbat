-- expect: pass 1 proved, 1 open
import CalcAudit

namespace Fx.Statements
def easy : Prop := 0 = 0
def later : Prop := ∀ n : Nat, 0 ≤ n
end Fx.Statements

theorem Fx.Proofs.easy : Fx.Statements.easy := show 0 = 0 from rfl

#audit_project Fx
