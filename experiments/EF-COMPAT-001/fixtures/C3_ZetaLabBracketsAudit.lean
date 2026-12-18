module

public import RHHeight100.TwentyNineZeros

@[expose] public section

open Complex

-- Verify all 29 explicit rational ordinate bracket theorems and their exact types
#check @HardyFirstZero.first_zero_on_line
#check @HardyTenZeros.zero_in_2102
#check @HardyTenZeros.zero_in_2501
#check @HardyTenZeros.zero_in_3042
#check @HardyTenZeros.zero_in_3293
#check @HardyTenZeros.zero_in_3758
#check @HardyTenZeros.zero_in_4091
#check @HardyTenZeros.zero_in_4332
#check @HardyTenZeros.zero_in_4800
#check @HardyTenZeros.zero_in_4977
#check @RHHeight100.zero_in_5297
#check @RHHeight100.zero_in_5644
#check @RHHeight100.zero_in_5934
#check @RHHeight100.zero_in_6083
#check @RHHeight100.zero_in_6511
#check @RHHeight100.zero_in_67075
#check @RHHeight100.zero_in_6954
#check @RHHeight100.zero_in_7206
#check @RHHeight100.zero_in_7570
#check @RHHeight100.zero_in_7714
#check @RHHeight100.zero_in_7933
#check @RHHeight100.zero_in_8291
#check @RHHeight100.zero_in_8473
#check @RHHeight100.zero_in_8742
#check @RHHeight100.zero_in_8880
#check @RHHeight100.zero_in_9249
#check @RHHeight100.zero_in_9465
#check @RHHeight100.zero_in_95865
#check @RHHeight100.zero_in_9883

-- Axiom audit on the first 10 brackets (the 19 height-50..100 brackets are also audited below)
#print axioms HardyFirstZero.first_zero_on_line
#print axioms HardyTenZeros.zero_in_2102
#print axioms HardyTenZeros.zero_in_2501
#print axioms HardyTenZeros.zero_in_3042
#print axioms HardyTenZeros.zero_in_3293
#print axioms HardyTenZeros.zero_in_3758
#print axioms HardyTenZeros.zero_in_4091
#print axioms HardyTenZeros.zero_in_4332
#print axioms HardyTenZeros.zero_in_4800
#print axioms HardyTenZeros.zero_in_4977
#print axioms RHHeight100.zero_in_5297
#print axioms RHHeight100.zero_in_5644
#print axioms RHHeight100.zero_in_5934
#print axioms RHHeight100.zero_in_6083
#print axioms RHHeight100.zero_in_6511
#print axioms RHHeight100.zero_in_67075
#print axioms RHHeight100.zero_in_6954
#print axioms RHHeight100.zero_in_7206
#print axioms RHHeight100.zero_in_7570
#print axioms RHHeight100.zero_in_7714
#print axioms RHHeight100.zero_in_7933
#print axioms RHHeight100.zero_in_8291
#print axioms RHHeight100.zero_in_8473
#print axioms RHHeight100.zero_in_8742
#print axioms RHHeight100.zero_in_8880
#print axioms RHHeight100.zero_in_9249
#print axioms RHHeight100.zero_in_9465
#print axioms RHHeight100.zero_in_95865
#print axioms RHHeight100.zero_in_9883

end
