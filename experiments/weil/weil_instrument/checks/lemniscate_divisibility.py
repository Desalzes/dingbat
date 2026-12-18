# Check Rubinstein III.12 Theorem Le18: for p = 3 mod 4, v_p(A_n) >= floor(n p/(p^2-1)), A_n = n-th derivative of sl at 0.
# sl'' = -2 sl^3, sl(0)=0, sl'(0)=1.  Work with a_n = A_n/n! exactly (Fractions).
from fractions import Fraction
from math import factorial
import sys
NMAX = int(sys.argv[1]) if len(sys.argv) > 1 else 1001
a = [Fraction(0)]*(NMAX+1)
a[1] = Fraction(1)
# sl^2 and sl^3 coefficients built incrementally: need [z^n] sl^3 to get a_{n+2}.
# keep c2[k] = [z^k] sl^2 , c3[k] = [z^k] sl^3 computed when a_0..a_k are known.
c2 = [Fraction(0)]*(NMAX+1); c3 = [Fraction(0)]*(NMAX+1)
def upd(k):
    c2[k] = sum(a[i]*a[k-i] for i in range(0, k+1))
    c3[k] = sum(c2[i]*a[k-i] for i in range(0, k+1))
for n in range(0, NMAX-1):
    upd(n)  # needs a_0..a_n; a_n known
    a[n+2] = -2*c3[n] / ((n+2)*(n+1))
A = [int(a[n]*factorial(n)) if (a[n]*factorial(n)).denominator==1 else None for n in range(NMAX+1)]
assert all(x is not None for x in A), "non-integer A_n"
print("A1,A5,A9,A13,A17 =", A[1],A[5],A[9],A[13],A[17])
assert A[1]==1 and A[5]==-12 and A[9]==3024 and A[13]==-4390848 and A[17]==21224560896
assert all(A[n]==0 for n in range(NMAX+1) if n%4!=1)
def vp(x,p):
    x=abs(x); v=0
    while x%p==0: x//=p; v+=1
    return v
def isprime(n): return n>1 and all(n%d for d in range(2,int(n**.5)+1))
inert=[p for p in range(3,200) if isprime(p) and p%4==3]
split=[p for p in range(3,200) if isprime(p) and p%4==1]
viol=0; checked=0; eq=0; maxex=0.0
for p in inert:
    for n in range(1,NMAX+1,4):
        if A[n]==0: continue
        v=vp(A[n],p); lb=(n*p)//(p*p-1); checked+=1
        if v<lb: viol+=1; print("VIOLATION",p,n,v,lb)
        if v==lb: eq+=1
        maxex=max(maxex, v-n*p/(p*p-1))
print(f"inert primes {len(inert)}, n<= {NMAX}, n=1 mod 4: {checked} pairs, violations {viol}, equality {eq}, max excess over n p/(p^2-1): {maxex:.3f}")
# also p=3 at n=1945 if in range
if NMAX>=1945: print("p=3,n=1945 excess", vp(A[1945],3)-1945*3/8)
# split-prime claims: p does not divide A_p (p=1 mod 4, A_p nonzero since p=1 mod 4); 5,13,17,29 divide no A_n
bad=[p for p in split if p<=NMAX and vp(A[p],p)!=0]
print("split p<=NMAX with p | A_p:", bad)
print("5,13,17,29 dividing some A_n:", [p for p in (5,13,17,29) if any(A[n]!=0 and A[n]%p==0 for n in range(1,NMAX+1))])
print("157 | A_101:", A[101]%157==0)
# Prop Le20a(i): A_{n+p-1} = A_p A_n (mod p), odd p
ok=all((A[n+p-1]-A[p]*A[n])%p==0 for p in (3,5,7,11,13) for n in range(1,min(NMAX-p+1,400)))
print("A_{n+p-1} = A_p A_n mod p (p=3,5,7,11,13, n<400):", ok)
# the table in I.3, n=17,49,101,201 for p=3,7,11
for n in (17,49,101,201): print(n,[vp(A[n],p) for p in (3,7,11)],[ (n*p)//(p*p-1) for p in (3,7,11)])
for p in (3,7):
    ns=[n for n in range(1,NMAX+1,4)]
    print("p=%d: n=1 mod 4 up to %d: %d values, equality with floor in %d"%(p,NMAX,len(ns),sum(vp(A[n],p)==(n*p)//(p*p-1) for n in ns)))
# negative control: a deliberately wrong bound (floor + 1) should fail; split prime 5 should fail the inert bound
print("control: floor+1 violated for", sum(vp(A[n],3)<(n*3)//8+1 for n in range(1,NMAX+1,4)), "of", len(range(1,NMAX+1,4)), "n at p=3")
print("control: split p=5 bound floor(5n/24) violated for", sum(vp(A[n],5)<(n*5)//24 for n in range(1,NMAX+1,4)), "n")
