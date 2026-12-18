"""Exact rational convergents of a Ramanujan Machine identity for 4/pi.

Published identity: 1 + K_{n>=1} n(3-2n)/(3n+1) = 4/pi.
Source: https://www.mdpi.com/2227-7390/13/15/2332 (eq. 31).
"""
from fractions import Fraction

def forward(n: int) -> Fraction:
    if n < 0:
        raise ValueError("n must be nonnegative")
    p0, p1, q0, q1 = 1, 1, 0, 1
    for k in range(1, n + 1):
        a, b = 3*k + 1, k*(3-2*k)
        p0, p1 = p1, a*p1 + b*p0
        q0, q1 = q1, a*q1 + b*q0
    return Fraction(p1, q1)

def backward(n: int) -> Fraction:
    if n < 0:
        raise ValueError("n must be nonnegative")
    if n == 0:
        return Fraction(1)
    tail = Fraction(3*n+1)
    for k in range(n-1, 0, -1):
        tail = 3*k+1 + Fraction((k+1)*(3-2*(k+1)), tail)
    return 1 + Fraction(1, tail)

def main():
    import mpmath as mp
    mp.mp.dps = 90
    target = 4/mp.pi
    print("target", mp.nstr(target, 80))
    for n in (1,2,5,10,20,50,100,200):
        value = forward(n)
        error = abs(mp.mpf(value.numerator)/value.denominator-target)
        print(n, mp.nstr(error, 12))
    for n in range(31):
        assert forward(n) == backward(n), n
    assert error < mp.mpf("2e-68")
    print("exact cross-check passed")

if __name__ == "__main__":
    main()
