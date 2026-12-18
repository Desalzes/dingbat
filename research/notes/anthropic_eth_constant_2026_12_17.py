import math
lg = lambda x: math.log2(x)

# Anthropic MainTheorem (eth/MainResults.lean): one machine, one constant C, time
#   2^(C * min{ k*m/sqrt(lg m),  k^2*n*lg(lg n)/sqrt(lg n) })   (lg = log2)
# Compare against brute force 2^n. Take k=3 (3-SAT) and m = alpha*n clauses.

def n_branch_threshold(C, k=3):
    """smallest u = lg n with C*k^2*lg(u)/sqrt(u) < 1  (variable branch beats 2^n)"""
    lo, hi = 4.0, 1e12
    f = lambda u: C*k*k*lg(u)/math.sqrt(u)
    if f(hi) >= 1: return None
    for _ in range(300):
        mid = math.sqrt(lo*hi)
        if f(mid) >= 1: lo = mid
        else: hi = mid
    return hi

def m_branch_threshold(C, alpha, k=3):
    """smallest m with C*k*alpha/sqrt(lg m) < 1  (clause branch beats 2^n, m=alpha*n)"""
    need = (C*k*alpha)**2          # lg m must exceed this
    return need

print("Anthropic MainTheorem, k=3, against brute force 2^n")
print()
print("VARIABLE branch  C*k^2*n*lg(lg n)/sqrt(lg n) < n:")
print(f"{'C':>4} {'lg n needed':>14} {'=> n has about':>22}")
for C in [1,2,3,10]:
    u = n_branch_threshold(C)
    print(f"{C:>4} {u:>14.4g} {u*math.log10(2):>18.4g} digits")
print()
print("CLAUSE branch  C*k*m/sqrt(lg m) < n  with m = alpha*n:")
print(f"{'C':>4} {'alpha':>6} {'lg m needed':>14} {'=> m has about':>22}")
for C in [1,2,3,10]:
    for alpha in [1.0, 4.26]:
        t = m_branch_threshold(C, alpha)
        print(f"{C:>4} {alpha:>6} {t:>14.6g} {t*math.log10(2):>18.6g} digits")
print()
print("Bochum ECDLP needs a GENERAL tensor-network contraction (OpenAI Thm D.1).")
print("Anthropic's formalized MainTheorem quantifies over k-CNF formulas only.")
