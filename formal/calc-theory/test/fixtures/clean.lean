-- expect: pass 2 proved, 0 open
import CalcAudit

namespace Fx.Statements
def two_add_two : Prop := 2 + 2 = 4
def em_holds : Prop := ∀ p : Prop, p ∨ ¬p
end Fx.Statements

namespace Fx.Proofs
theorem two_add_two : Fx.Statements.two_add_two := show 2 + 2 = 4 from rfl
theorem em_holds : Fx.Statements.em_holds := fun p => Classical.em p
end Fx.Proofs

#audit_project Fx strict
