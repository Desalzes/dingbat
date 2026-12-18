import math
lg = lambda x: math.log2(x)

# Anthropic, "A 2^{o(n)} Time Algorithm for 3-SAT", Hexagon:2610.00577v1, paper.pdf
# sha256 7af518b0...  Theorem A (40) and the paragraph after it ("The bound is purely asymptotic").
#
# Theorem A ladder, with rho = 1/sqrt(2) from Theorem B, so alpha' = log(1/rho) = 1/2:
#   K_0 = 2^x0,  x0 >= 18 integer with 2^x0 >= c+5
#   log K_l = (3*x0+6)*2^l - 6*l - 2*x0 - 6                      [Theorem A(a)]
#   (1/2)*rho^l <= e_l <= 0.85*rho^l
# Main term of the exponent for a k-CNF with m = r*n clauses is 2*e_l*k*m; it is below n only if
#   e_l < 1/(2*k*r)  =>  rho^l < 1/(k*r)  =>  2^l > (k*r)^2   (at rho = 1/sqrt 2)
# The algorithm takes the largest l with K_l <= m^(1/9), so log m >= 9*log K_l.

x0 = 18
logK = lambda l: (3*x0+6)*2**l - 6*l - 2*x0 - 6
print("log K_l = %d*2^l - 6l - %d   (x0 = %d)" % (3*x0+6, 2*x0+6, x0))
print()
print(f"{'k':>2} {'r':>3} {'(kr)^2':>8} {'min l':>6} {'log K_l':>9} {'log m >=':>11} {'paper says':>14}")
for k, r, says in [(3,1,"8000"), (3,5,"1.3e5")]:
    l = next(L for L in range(1,40) if 2**L > (k*r)**2)
    lm = 9*logK(l)
    print(f"{k:>2} {r:>3} {(k*r)**2:>8} {l:>6} {logK(l):>9} {lm:>11,} {says:>14}")
print()

# Back-solve the paper's own threshold into MainResults.lean's constant C.
# Clause branch of MainTheorem: 2^(C*k*m/sqrt(lg m)) < 2^n with m = r*n  <=>  lg m > (C*k*r)^2
print("Effective C implied by the paper's own thresholds (clause branch, lg m > (C*k*r)^2):")
for k, r in [(3,1), (3,5)]:
    l = next(L for L in range(1,40) if 2**L > (k*r)**2)
    lm = 9*logK(l)
    C = math.sqrt(lm)/(k*r)
    print(f"  k={k}, r={r}: lg m >= {lm:,}  =>  C = sqrt(lg m)/(k*r) = {C:.1f}")
print()

# Cross-check against the e_l route: C = 2*e_l*sqrt(lg m), with e_l in [0.5*rho^l, 0.85*rho^l]
rho = 1/math.sqrt(2)
for k, r in [(3,1), (3,5)]:
    l = next(L for L in range(1,40) if 2**L > (k*r)**2)
    lm = 9*logK(l)
    lo, hi = 0.5*rho**l, 0.85*rho**l
    print(f"  k={k}, r={r}, l={l}: e_l in [{lo:.4f}, {hi:.4f}] => C = 2*e_l*sqrt(lg m) in [{2*lo*math.sqrt(lm):.1f}, {2*hi*math.sqrt(lm):.1f}]")
print()
print("Comparison with OpenAI's certified threshold (Dias-Lima Prop 4.1): lg(n+m) > 1.034e9")
print("  Anthropic's own k=3, r=1 threshold lg m > %s is %.3g times smaller." % (f"{9*logK(4):,}", 1.034e9/(9*logK(4))))
