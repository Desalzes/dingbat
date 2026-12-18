-- expect: fail _native.native_decide
import CalcAudit

namespace Fx.Statements
def arith : Prop := 123 * 456 = 56088
end Fx.Statements

theorem Fx.Proofs.arith : Fx.Statements.arith := by
  show 123 * 456 = 56088
  native_decide

#audit_project Fx
