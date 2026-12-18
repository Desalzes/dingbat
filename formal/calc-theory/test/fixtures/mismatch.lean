-- expect: fail does not have type
import CalcAudit

namespace Fx.Statements
def target : Prop := ∀ n : Nat, n ≤ n * n
end Fx.Statements

-- Proves something easier and gives it the statement's name.
theorem Fx.Proofs.target : 1 = 1 := rfl

#audit_project Fx
