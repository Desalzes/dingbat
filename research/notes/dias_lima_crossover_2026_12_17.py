import math

# --- 1. Reproduce Dias-Lima Proposition 4.1 constants ---
K0 = 2*math.pi*math.sqrt(24*2**17)/math.log(2)
print("K0 = 2*pi*sqrt(24*2^17)/ln2 =", round(K0,1), " (paper: ~16,077)")
print("(2*K0)^2 =", f"{(2*K0)**2:.3e}", " (paper: ~1.034e9)")
alpha = 4.26
coef = K0*(12*alpha-6)+1+alpha
print("3-CNF alpha=4.26 coefficient =", f"{coef:,.0f}", " (paper: 725,416)")
print("lambda threshold =", f"{coef**2:.3e}", " (paper: 5.26e11)")
print("C in 2^(Cn/sqrt(ln n)) =", f"{coef*math.sqrt(math.log(2)):.3e}", " (paper: ~6.0e5)")
print("(D.5) needs log2 lambda >= 85, i.e. log2 s >= 2^85 =", f"{2.0**85:.3e}")
print()

# --- 2. Review's ECDLP crossover conditions, section 3 ---
# beats rho when, for some m>=2:  1/m + K*c*m/sqrt(log2(c*m*b)) < 1/2  and  lin/m < 1/2
# Lemma 11 range cap: m <= ceil((log2 b)^(1/4))
def beats(log2b, K, c, lin):
    for m in range(2, 400):
        if lin/m >= 0.5:                      # linear algebra exponent
            continue
        if m > math.ceil(log2b**0.25):        # Lemma 11 range cap
            continue
        s_log2 = math.log2(c*m) + log2b       # log2 of edge count
        if s_log2 <= 1:
            continue
        if 1.0/m + K*c*m/math.sqrt(s_log2) < 0.5:
            return m
    return None

def crossover(K, c, lin):
    lo, hi = 1.0, 1e40
    if beats(hi, K, c, lin) is None:
        return None
    for _ in range(400):
        mid = math.sqrt(lo*hi)
        if beats(mid, K, c, lin) is None: lo = mid
        else: hi = mid
    return hi

c = 2300.0   # review's measured edges per bit per point, after bipartite subdivision
for label, K in [("K=1 (review reading 2, optimistic)", 1.0),
                 ("K=K0=16,077 (Dias-Lima Prop 4.1)", K0)]:
    for lin, ln in [(3.0,"Gaussian"), (2.0,"sparse")]:
        x = crossover(K, c, lin)
        print(f"{label:38s} {ln:9s} log2(b) = " + (f"{x:.3e}  m={beats(x*1.0001,K,c,lin)}" if x else "none"))
print()
print("review's scaling check: 384*(K*c)^2 at K=1,c=2300 =", f"{384*(1*2300)**2:.3e}", "(review says ~2.0e9)")
print("same scaling at K=K0            =", f"{384*(K0*2300)**2:.3e}")

# --- 3. Remark B.1 corrections: theta factor (1+pi^2)/(2pi) and +15% from deeper levels ---
theta = (1+math.pi**2)/(2*math.pi)
Kadj = K0*theta*1.15
print()
print("Remark B.1 theta factor (1+pi^2)/(2pi) =", round(theta,3), " (paper: ~1.7)")
print("K adjusted (theta and +15% deeper levels) =", f"{Kadj:,.0f}")
x = crossover(Kadj, c, 3.0)
print("  adjusted Gaussian log2(b) =", f"{x:.3e}", " m=", beats(x*1.0001, Kadj, c, 3.0))

# --- 4. The (D.5) floor, which dominates everything above ---
print()
print("(D.5) requires log2(lambda) >= 85, i.e. log2(s) >= 2^85 =", f"{2.0**85:.4e}")
print("  with s = 2300*m*b and m = 7, log2(b) >=", f"{2.0**85 - math.log2(2300*7):.4e}")
print("  that is", f"{(2.0**85)/(384*(K0*c)**2):.3e}", "times further out than the K0 crossover")
