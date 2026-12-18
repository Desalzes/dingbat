-- expect: fail still open
import CalcAudit

namespace Fx.Statements
def later : Prop := ∀ n : Nat, 0 ≤ n
end Fx.Statements

#audit_project Fx strict
