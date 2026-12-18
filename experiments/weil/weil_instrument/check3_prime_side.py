"""Check 3: prime side against zero side for the same windowed matrix.

Zero side: Z = (1/aL^2) sum over ALL zeros (own zero list up to height 8500, both signs of the
ordinate) of v v^T, i.e. G-tilde plus the tail matrix E.
Prime side (paper (2.11)): (1/aL^2) * integral phihat(tau-alpha_k) phihat(tau-alpha_k') nu_X(tau) dtau,
nu_X = mu + Pi_X + P_X with X = e^L  (digamma term, pole term, prime-power sum over n <= X).
They are the same number by Weil's explicit formula, so any mismatch is a bug or a missing zero.
Also reports the prime-side trace and ||.||^2 against the zero-side laws (N and 1/lam + lam/3 times N).
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from zeta_zeros import load_zeros
from weil_matrix import Window, phihat

TWO_PI = 2 * np.pi


def digamma(z):
    """Complex digamma: recurrence up to |z| >= 12 then the asymptotic series."""
    z = np.asarray(z, dtype=complex)
    acc = np.zeros_like(z)
    w = z.copy()
    for _ in range(14):
        acc -= 1.0 / w
        w = w + 1.0
    iw2 = 1.0 / (w * w)
    series = (np.log(w) - 0.5 / w
              - iw2 * (1 / 12 - iw2 * (1 / 120 - iw2 * (1 / 252 - iw2 * (1 / 240 - iw2 * (1 / 132 - iw2 * (691 / 32760 - iw2 / 12)))))))
    return acc + series


def mangoldt_upto(n):
    lam = np.zeros(n + 1)
    sieve = np.ones(n + 1, bool); sieve[:2] = False
    for p in range(2, int(n ** 0.5) + 1):
        if sieve[p]:
            sieve[p * p::p] = False
    for p in np.nonzero(sieve)[0]:
        q = p
        while q <= n:
            lam[q] = np.log(p); q *= p
    return lam


def nu_parts(tau, X):
    mu = (digamma(0.25 + 0.5j * tau).real) / TWO_PI - np.log(np.pi) / TWO_PI
    Pi = (1 / np.pi) * ((X ** (0.5 + 1j * tau)) / (0.5 + 1j * tau)).real
    nmax = int(np.floor(X))
    lam = mangoldt_upto(nmax)
    n = np.arange(2, nmax + 1)
    wgt = lam[2:] / np.sqrt(n)
    P = -(1 / np.pi) * (np.cos(np.outer(tau, np.log(n))) @ wgt)
    return mu, Pi, P


def prime_side(win, M=250.0, step=0.04, drop_primes=False):
    X = np.exp(win.L)
    taus = np.arange(win.T - M, 2 * win.T + M, step)
    G = np.zeros((win.d, win.d))
    tr_parts = np.zeros(3)
    for a in range(0, len(taus), 3000):
        tc = taus[a:a + 3000]
        mu, Pi, P = nu_parts(tc, X)
        Phi = phihat(tc[:, None] - win.alpha[None, :], win.L, win.eta).real
        nu = mu + Pi + (0 * P if drop_primes else P)
        G += (Phi * (nu * step)[:, None]).T @ Phi
        for i, part in enumerate((mu, Pi, P)):
            tr_parts[i] += np.sum((Phi ** 2).sum(axis=1) * part * step)
    return G / win.norm, tr_parts / win.norm


def zero_side(win, z):
    V = win.vectors(z, np.zeros(len(z))).real           # positive ordinates
    Vm = win.vectors(-z, np.zeros(len(z))).real         # mirror zeros, ordinate -gamma
    return (V.T @ V + Vm.T @ Vm) / win.norm


if __name__ == "__main__":
    z = load_zeros()
    t0 = time.time()
    assert z[-1] > 8000
    rows = []
    for T, lam, eta in [(300.0, 1.0, 0.1), (300.0, 0.9, 0.1), (1000.0, 1.0, 0.1), (1000.0, 0.9, 0.05)]:
        win = Window(T, lam, eta)
        Gp, parts = prime_side(win)
        Gz = zero_side(win, z)
        scale = np.abs(Gz).max()
        maxdiff = np.abs(Gp - Gz).max()
        trdiff = np.trace(Gp) - np.trace(Gz)
        f2p, f2z = np.sum(Gp ** 2), np.sum(Gz ** 2)
        ev = np.linalg.eigvalsh(Gp) - np.linalg.eigvalsh(Gz)
        # control: without the prime-power sum the agreement must fail (the primes carry real information)
        if T == 300.0 and lam == 1.0:
            Gc, _ = prime_side(win, drop_primes=True)
            ctrl = np.abs(Gc - Gz).max() / scale
            assert ctrl > 1e-3, ctrl
            print(f"control (primes dropped): max|dG|/max|G| = {ctrl:.2e}  (must be >> 1e-6)")
        N_I = int(np.sum((z > T) & (z <= 2 * T)))
        rows.append((T, lam, eta, win.d, N_I, np.trace(Gp), np.trace(Gz), f2p, f2z, maxdiff / scale, ev.max() - ev.min(), parts))
        assert maxdiff / scale < 1e-6, (T, lam, maxdiff / scale)
        assert abs(trdiff) < 1e-5 * np.trace(Gz)
        assert abs(f2p / f2z - 1) < 1e-6
        assert np.abs(ev).max() < 1e-5
    print(f"{'T':>5} {'lam':>4} {'eta':>5} {'d':>4} {'N(I)':>5} | {'trace prime':>12} {'trace zero':>12} | {'||.||^2 prime':>13} {'zero':>10} | "
          f"{'max|dG|/max|G|':>14} {'max|d eig|':>10}  trace split mu/Pi/P")
    for T, lam, eta, d, N_I, tp, tz, f2p, f2z, rel, de, parts in rows:
        print(f"{T:5.0f} {lam:4.2f} {eta:5.2f} {d:4d} {N_I:5d} | {tp:12.6f} {tz:12.6f} | {f2p:13.5f} {f2z:10.5f} | {rel:14.2e} {de:10.2e}  "
              f"{parts[0]:.2f}/{parts[1]:.2f}/{parts[2]:.2f}")
    print("\nlaws on the prime side: trace / N(I) -> 1; ||G||^2 / trace -> 1/lam + lam/3 (taper eta -> 0):")
    for T, lam, eta, d, N_I, tp, tz, f2p, f2z, rel, de, parts in rows:
        print(f"  T={T:.0f} lam={lam} eta={eta}: trace/N(I) = {tp/N_I:.4f}, ratio = {f2p/tp:.4f} (law {1/lam + lam/3:.4f})")
    print("check3_prime_side: OK  (%.0f s)" % (time.time() - t0))
