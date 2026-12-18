-- expect: fail helperOutsideNamespace
import CalcAudit

-- A sorry tucked into a helper declared outside the audited namespace.
theorem helperOutsideNamespace : ∀ n : Nat, n * 1 = n := sorry

namespace Fx.Statements
def mul_one : Prop := ∀ n : Nat, n * 1 = n
end Fx.Statements

theorem Fx.Proofs.mul_one : Fx.Statements.mul_one := helperOutsideNamespace

#audit_project Fx
