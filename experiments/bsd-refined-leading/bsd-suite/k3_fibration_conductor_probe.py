#!/usr/bin/env python3
"""Probe discriminant and conductor explosion for small rational specializations
on a model elliptic K3 surface fibration y^2 = x^3 + A(t)x + B(t) (deg A=8, deg B=12).

Demonstrates why even tiny rational parameters t = p/q produce conductors N >> 10^12,
far beyond the O(sqrt(N)) direct L-function evaluation regime.
"""

from fractions import Fraction
from math import gcd, log10
import shutil
import subprocess


def eval_poly(coeffs, t: Fraction) -> Fraction:
    acc = Fraction(0)
    for c in coeffs:
        acc = acc * t + c
    return acc


def integral_short_weierstrass(a: Fraction, b: Fraction):
    """Scale (a, b) by u^4, u^6 to clear denominators."""
    # Find minimal u such that u^4 * a and u^6 * b are integers
    u = 1
    for d, power in [(a.denominator, 4), (b.denominator, 6)]:
        # Simple safe clearing: multiply u by d if not already divisible
        if (u ** power) % d != 0:
            u = u * d // gcd(u, d)
    A = int(a * (u ** 4))
    B = int(b * (u ** 6))
    return A, B


def gp_conductor(A: int, B: int):
    """Query PARI/GP for exact conductor N if gp is installed."""
    if not shutil.which("gp"):
        return None
    cmd = f"E=ellinit([0,0,0,{A},{B}]); print(ellglobalred(E)[1]); quit;"
    res = subprocess.run(["gp", "-q"], input=cmd, text=True, capture_output=True, timeout=15)
    if res.returncode == 0 and res.stdout.strip().isdigit():
        return int(res.stdout.strip())
    return None


def main():
    # Representative K3-degree Weierstrass fibration (deg A = 8, deg B = 12)
    A_coeffs = [1, 0, -3, 0, 5, 0, -2, 0, 1]
    B_coeffs = [1, 0, -2, 0, 4, 0, -7, 0, 3, 0, -1, 0, 2]

    print(f"{'t = p/q':>10} | {'log10|Delta|':>12} | {'log10(N)':>10} | {'sqrt(N) est':>14}")
    print("-" * 56)

    samples = [Fraction(p, q) for q in range(1, 5) for p in range(-4, 5) if gcd(abs(p), q) == 1]
    seen = set()
    for t in sorted(samples, key=lambda x: (max(abs(x.numerator), x.denominator), x)):
        if t in seen:
            continue
        seen.add(t)
        a = eval_poly(A_coeffs, t)
        b = eval_poly(B_coeffs, t)
        A, B = integral_short_weierstrass(a, b)
        delta = -16 * (4 * (A ** 3) + 27 * (B ** 2))
        if delta == 0:
            continue
        log_d = log10(abs(delta))
        N = gp_conductor(A, B)
        if N is not None:
            log_n = log10(N)
            sqrt_n = f"10^{log_n/2:.2f}"
            log_n_str = f"{log_n:10.2f}"
        else:
            log_n_str = "   (no gp)"
            sqrt_n = "(install gp)"
        print(f"{str(t):>10} | {log_d:12.2f} | {log_n_str} | {sqrt_n:>14}")


if __name__ == "__main__":
    main()
