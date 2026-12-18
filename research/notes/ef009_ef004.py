from fractions import Fraction as F
from time import perf_counter
import mpmath as mp

# EF-009: exact-rational negative controls
G = tuple(F(i) for i in (1, 2, 4, 7, 11, 16, 22, 29))
rejected = 0

def reject(name, observed, limit):
    global rejected
    assert observed > limit, name
    rejected += 1
    print(f"{name}: REJECT | {observed} > {limit}")

reject("F1 doubled", sum([2] * 8), 8)

betas, ordinates = [], []
for i, gamma in enumerate(G):
    parts = (F(1, 4), F(3, 4)) if i in (3, 7) else (F(1, 2),)
    for beta in parts:
        betas.append(beta)
        ordinates.append(gamma)

assert len(betas) == len(ordinates) == 10
reject("F2 off-line",
       max(abs(b - F(1, 2)) for b in betas), F(0))

reject("F3 lattice",
       max(abs(g - F(i + 1)) for i, g in enumerate(G)), F(0))

reject("F4 dephased",
       abs(F(7) + F(-15, 2)), F(0))

Q, original, mutated = F(3, 16), F(1, 4), F(1, 8)
assert Q <= original
reject("F5 bound", Q, mutated)

assert rejected == 5
print(f"EF-009: PASS ({rejected}/5 rejected)")

# EF-004: numerical reference, not certified quadrature
print("EF-004: reference benchmark (NOT interval-certified)")
mp.mp.dps = 35
a = mp.mpf(4) / 5

def h(r):
    z = a * r
    if abs(z) < mp.mpf("0.5"):
        return mp.fsum([
            a * (-1)**j * z**(2*j)
            * mp.beta(j + mp.mpf(".5"), 4)
            / mp.factorial(2*j)
            for j in range(25)
        ])
    return 96*a * (
        (z**3 - 15*z)*mp.cos(z)
        + (15 - 6*z*z)*mp.sin(z)
    ) / z**7

def f(r):
    return h(r) * mp.re(
        mp.digamma(mp.mpf(1)/4 + mp.j*r/2)
    ) / mp.pi

for T in (100, 300):
    start = perf_counter()
    pieces = [
        mp.quad(f, [k, min(k + 10, T)])
        for k in range(0, T, 10)
    ]
    value = mp.fsum(pieces)
    elapsed = perf_counter() - start
    print(
        f"T={T}: I(T)={mp.nstr(value, 16)}; "
        f"elapsed={elapsed:.2f}s; certified=NO"
    )
