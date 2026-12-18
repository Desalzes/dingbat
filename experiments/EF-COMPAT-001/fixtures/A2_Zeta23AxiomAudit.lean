import Zeta23.WeilEF.Main
import Zeta23.Final

-- Check exact types of the headline explicit-formula declarations
#check @Zeta23.WeilEF.EF_lit_zetaZeroConfig
#check @Zeta23.zetaEF
#check @Zeta23.EF.EF_lit
#check @Zeta23.zetaZeroConfig
#check @Zeta23.paperInputs_zeta

-- Print full axiom closure for each headline declaration
#print axioms Zeta23.WeilEF.EF_lit_zetaZeroConfig
#print axioms Zeta23.zetaEF
#print axioms Zeta23.paperInputs_zeta
