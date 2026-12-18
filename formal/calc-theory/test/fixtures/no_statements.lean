-- expect: fail no statements
import CalcAudit

theorem Fx.Proofs.orphan : 1 = 1 := rfl

#audit_project Fx
