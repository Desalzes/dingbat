"""Basic checks of the taper and the matrix definitions (run before trusting anything else)."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from weil_matrix import phihat, taper_a, taper_phi, Window, World, TWO_PI

# 1. closed-form transform against direct quadrature, real and complex z, incl. the removable points
L, eta = 6.0, 0.2
w = eta * L / 2
u = np.linspace(-L / 2, L / 2, 400001)
phi = taper_phi(u, L, eta)
def quad(z):
    f = phi * np.exp(-1j * u * z)
    return np.sum((f[1:] + f[:-1]) / 2 * np.diff(u))
zs = [0.0, 0.3, -1.7, 2 * np.pi / w, -2 * np.pi / w, 5.1 - 0.4j, 0.3 + 0.9j, 12.0, 1e-9, 2 * np.pi / w + 1e-7]
err = max(abs(phihat(z, L, eta) - quad(z)) for z in zs)
assert err < 2e-9, err
# 2. taper constant a against the appendix's table (eta=0.2: 0.87933, 0.1: 0.93967, 0.05: 0.96983)
for e, ref in [(0.2, 0.87933), (0.1, 0.93967), (0.05, 0.96983)]:
    assert abs(taper_a(L, e) - ref) < 1e-5, (e, taper_a(L, e))
assert abs(np.sum(phi ** 2 * np.gradient(u)) / L - taper_a(L, eta)) < 1e-7
# 3. Poisson identity sum_k phihat(z - tau_k)^2 = L^2 a on the full grid (real and complex z)
tau = 2 * np.pi * np.arange(-6000, 6001) / L
perr = 0
for z in [0.37, 1.9, 0.4 - 0.1j, 2 - 0.6j]:
    s = np.sum(phihat(z - tau, L, eta) ** 2)
    perr = max(perr, abs(s - L ** 2 * taper_a(L, eta)))
assert perr < 1e-8, perr
# 4. on-line v is real; for an off-line point  v^T v = L^2 a (real, delta-independent)  (appendix check)
for t0, de in [(0.3, 0.0), (0.3, 0.05), (1.234, 0.2), (0.77, 0.5), (2.0, 1.0)]:
    v = phihat(t0 - 1j * de - tau, L, eta)
    assert abs(v @ v - L ** 2 * taper_a(L, eta)) < 1e-7
print("test_window_basics: OK  (transform vs quadrature %.1e, Poisson identity %.1e, a(L,eta=0.2)=%.6f)"
      % (err, perr, taper_a(L, 0.2)))
