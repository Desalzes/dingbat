"""Apéry numbers and accelerated zeta(3) using exact arithmetic.

References:
https://mathworld.wolfram.com/AperyNumber.html
https://www.mdpi.com/2227-7390/11/2/262
"""
from math import comb
from fractions import Fraction

def direct(n):
    if n < 0: raise ValueError("n must be nonnegative")
    return sum(comb(n,k)**2*comb(n+k,k)**2 for k in range(n+1))

def recurrence(N):
    if N < 0: raise ValueError("N must be nonnegative")
    if N == 0: return [1]
    a=[1,5]
    for n in range(1,N):
        numerator=(34*n**3+51*n*n+27*n+5)*a[n]-n**3*a[n-1]
        assert numerator%(n+1)**3==0
        a.append(numerator//(n+1)**3)
    return a

def zeta3_apery(N):
    if N < 1: raise ValueError("N must be positive")
    a=recurrence(N)
    return sum((Fraction(6,n**3*a[n]*a[n-1]) for n in range(1,N+1)),Fraction())

def self_check():
    a=recurrence(60)
    assert a[:6]==[1,5,73,1445,33001,819005]
    assert all(direct(n)==a[n] for n in range(61))
    for n in (1,2,3,5,10,20):
        v=zeta3_apery(n)
        print(n, v.numerator, "/", v.denominator)
    print("PASS: 61 exact binomial/recurrence comparisons")

if __name__=="__main__":
    self_check()
