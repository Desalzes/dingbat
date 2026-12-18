"""Exact rational reproduction of Gao's Ramanujan Machine continued fraction."""
from fractions import Fraction
from decimal import Decimal, localcontext

def convergent(n: int) -> Fraction:
    """n-th convergent, a0=4; a_k=3k²+7k+4, b_k=-2k²(k+1)²."""
    if n < 0:
        raise ValueError("n must be nonnegative")
    p0, p1 = 1, 4
    q0, q1 = 0, 1
    for k in range(1, n + 1):
        a = 3*k*k + 7*k + 4
        b = -2*k*k*(k+1)*(k+1)
        p0, p1 = p1, a*p1 + b*p0
        q0, q1 = q1, a*q1 + b*q0
    return Fraction(p1, q1)

def main():
    with localcontext() as ctx:
        ctx.prec = 70
        target = 1/(1-Decimal(2).ln())
        print("target", target)
        for n in (1, 2, 5, 10, 20, 50, 100, 200):
            c = convergent(n)
            value = Decimal(c.numerator)/Decimal(c.denominator)
            print(n, f"{abs(value-target):.5E}")
        assert abs(value-target) < Decimal("1e-60")

if __name__ == "__main__":
    main()
