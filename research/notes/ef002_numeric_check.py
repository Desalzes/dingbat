"""EF-002 numerical (not certified) check of Weil's explicit formula for k_a(u) = (1 - u^2/a^2)^3, a = 4/5.

Convention: h(r) = int g(u) e^{iru} du, g(u) = (1/2pi) int h(r) e^{-iru} dr.
sum_rho h(gamma) = h(i/2) + h(-i/2) - g(0) log(pi)
                   + (1/2pi) int_R h(r) Re psi(1/4 + i r/2) dr
                   - 2 sum_{n>=2} Lambda(n) g(log n) / sqrt(n).
Only n = 2 survives because log 2 < 4/5 < log 3. Zero side assumes RH for the first M zeros.
Run:  uv run --with mpmath python3 ef002_numeric_check.py [M] [R]
"""
import sys
import mpmath as mp

mp.mp.dps = 30
a = mp.mpf(4) / 5
M = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
R = mp.mpf(sys.argv[2]) if len(sys.argv) > 2 else mp.mpf(2000)


def g(u):
    return mp.mpf(0) if abs(u) >= a else (1 - (u / a) ** 2) ** 3


def h(r):
    z = a * r
    if abs(z) < mp.mpf("0.02"):
        # Taylor: h = 2a sum_j (-1)^j z^(2j)/(2j)! * int_0^1 (1-s^2)^3 s^(2j) ds
        return 2 * a * mp.fsum(
            (-1) ** j * z ** (2 * j) / mp.factorial(2 * j)
            * mp.beta(j + mp.mpf(1) / 2, 4) / 2
            for j in range(30)
        )
    return 96 * ((z**3 - 15 * z) * mp.cos(z) + (15 - 6 * z**2) * mp.sin(z)) / (a**6 * r**7)


# sanity: h(0) = 128/175 and h agrees with direct quadrature at a few r
assert abs(h(0) - mp.mpf(128) / 175) < mp.mpf(10) ** -25
for r in (mp.mpf("0.5"), mp.mpf(3), mp.mpf(11.3)):
    direct = mp.quad(lambda u: g(u) * mp.cos(r * u), [-a, 0, a])
    assert abs(h(r) - direct) < mp.mpf(10) ** -20, (r, h(r), direct)

pole_closed = 2 * h(1j / 2)
pole_direct = 2 * mp.quad(lambda u: g(u) * mp.cosh(u / 2), [-a, 0, a])  # h(i/2)+h(-i/2)
norm = -g(0) * mp.log(mp.pi)
prime = -2 * mp.log(2) * g(mp.log(2)) / mp.sqrt(2)

# archimedean integral: (1/pi) int_0^R h(r) Re psi(1/4 + i r/2) dr, cut at multiples of pi/a
step = mp.pi / a
edges = [mp.mpf(0)]
while edges[-1] < R:
    edges.append(edges[-1] + step)
f = lambda r: h(r) * mp.re(mp.digamma(mp.mpf(1) / 4 + 1j * r / 2))
arch = mp.fsum(mp.quad(f, [edges[k], edges[k + 1]]) for k in range(len(edges) - 1)) / mp.pi
arch_tail_bound = (200 / (3 * edges[-1] ** 3)) * mp.log(edges[-1]) / mp.pi * 2  # crude, |h|<=200/r^4

# zero side, positive ordinates, doubled (RH assumed)
zs = mp.fsum(h(mp.zetazero(k).imag) for k in range(1, M + 1)) * 2
gam_M = mp.zetazero(M).imag
# conservative tail: sum_{gamma>gam_M} |h| <= int_{gam_M}^inf Hbound(t) dN, dN <= (log t) dt/(2pi)+ O(log t)... use 1/pi * log t
Hb = lambda t: 96 / a**6 * (a**3 / t**4 + 6 * a**2 / t**5 + 15 * a / t**6 + 15 / t**7)
zero_tail = 2 * mp.quad(lambda t: Hb(t) * mp.log(t) / mp.pi, [gam_M, 10 * gam_M, mp.inf])

rhs = pole_direct + norm + arch + prime
print("M", M, "gamma_M", mp.nstr(gam_M, 8), "R", R)
print("pole closed", mp.nstr(pole_closed.real, 20), "direct", mp.nstr(pole_direct, 20))
print("norm", mp.nstr(norm, 20))
print("arch", mp.nstr(arch, 20), "(tail bound", mp.nstr(arch_tail_bound, 3), ")")
print("prime", mp.nstr(prime, 20))
print("zero side (first M zeros, doubled)", mp.nstr(zs, 20))
print("RHS", mp.nstr(rhs, 20))
print("diff zero - RHS", mp.nstr(zs - rhs, 6), " conservative zero-tail bound", mp.nstr(zero_tail, 3))
