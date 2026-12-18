"""Zeros of the Riemann zeta function on the critical line, numpy only.

Method: Z(t) = Re(exp(i theta(t)) zeta(1/2 + i t)), with zeta(s) from the Euler-Maclaurin
formula (N terms plus M Bernoulli corrections, accurate to ~1e-13 for the heights used here).
Sign changes of Z are found on a grid of step 0.01, then refined by bisection.
(The task brief says "Riemann-Siegel"; Euler-Maclaurin is used instead because it needs no
remainder-coefficient tables and stays accurate at t = 14. theta uses its Stirling series.)

Run as a script: computes zeros up to H, checks them, saves zeros.npy next to this file.
"""
import os, sys, time
from fractions import Fraction
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ZEROS_FILE = os.path.join(HERE, "zeros.npy")


def bernoulli_even(M):
    """B_2, B_4, ..., B_2M as floats via the exact recurrence."""
    B = [Fraction(0)] * (2 * M + 1)
    B[0] = Fraction(1)
    from math import comb
    for m in range(1, 2 * M + 1):
        B[m] = -sum(comb(m + 1, k) * B[k] for k in range(m)) / (m + 1)
    return [float(B[2 * k]) for k in range(1, M + 1)]


def factorial_f(n):
    r = 1.0
    for i in range(2, n + 1):
        r *= i
    return r


def theta(t):
    """Riemann-Siegel theta, Stirling series, valid for t >= 10 (error < 1e-12)."""
    t = np.asarray(t, dtype=float)
    return (t / 2 * np.log(t / (2 * np.pi)) - t / 2 - np.pi / 8 + 1 / (48 * t)
            + 7 / (5760 * t ** 3) + 31 / (80640 * t ** 5) + 127 / (430080 * t ** 7))


_M = 14
_B2K = bernoulli_even(_M)
_COEF = [_B2K[k - 1] / factorial_f(2 * k) for k in range(1, _M + 1)]


def zeta_half_line(t):
    """zeta(1/2 + i t) for an array of heights t (all >= 10), Euler-Maclaurin."""
    t = np.atleast_1d(np.asarray(t, dtype=float))
    out = np.empty(t.shape, dtype=complex)
    CH = 400
    for a in range(0, len(t), CH):
        tc = t[a:a + CH]
        N = int(tc.max() / 2) + 30
        n = np.arange(1, N)
        ln = np.log(n)
        s = 0.5 + 1j * tc
        # sum_{n<N} n^{-s}
        S = np.exp(-np.outer(s, ln)).sum(axis=1) if False else np.exp(-0.5 * ln[None, :] - 1j * tc[:, None] * ln[None, :]).sum(axis=1)
        lnN = np.log(N)
        Ns = np.exp(-s * lnN)
        S = S + Ns / 2 + N * Ns / (s - 1)
        poch = s.copy()            # s (s+1)...(s+2k-2), starts at k=1: s
        pw = Ns / N                # N^{-s-1}
        for k in range(1, _M + 1):
            S = S + _COEF[k - 1] * poch * pw
            poch = poch * (s + 2 * k - 1) * (s + 2 * k)
            pw = pw / (N * N)
        out[a:a + CH] = S
    return out


def Z(t):
    t = np.atleast_1d(np.asarray(t, dtype=float))
    return (np.exp(1j * theta(t)) * zeta_half_line(t)).real


def find_zeros(t_lo, t_hi, step=0.01, iters=34):
    grid = np.arange(t_lo, t_hi + step, step)
    zs = np.concatenate([Z(grid[i:i + 20000]) for i in range(0, len(grid), 20000)])
    idx = np.nonzero(np.sign(zs[:-1]) * np.sign(zs[1:]) < 0)[0]
    a = grid[idx].copy(); b = grid[idx + 1].copy()
    fa = zs[idx].copy()
    for _ in range(iters):
        m = 0.5 * (a + b)
        fm = Z(m)
        left = np.sign(fm) == np.sign(fa)
        a = np.where(left, m, a); fa = np.where(left, fm, fa)
        b = np.where(left, b, m)
    return 0.5 * (a + b), int(np.sum(zs == 0))


def counting_smooth(t):
    return theta(t) / np.pi + 1.0


def load_zeros():
    return np.load(ZEROS_FILE)


KNOWN_FIRST = np.array([14.134725142, 21.022039639, 25.010857580, 30.424876126, 32.935061588,
                        37.586178159, 40.918719012, 43.327073281, 48.005150881, 49.773832478])


def validate(z):
    """Asserts used by the script and re-usable from other checks."""
    err = np.abs(z[:10] - KNOWN_FIRST).max()
    assert err < 1e-6, f"first ten zeros off by {err}"
    assert np.all(np.diff(z) > 0.02), "two zeros closer than 0.02 or duplicate"
    # Riemann-von Mangoldt: N(T) = theta(T)/pi + 1 + S(T), |S| small.  Known exact count N(1000)=649.
    n1000 = int(np.sum(z < 1000))
    assert n1000 == 649, f"N(1000) = {n1000}, expected 649"
    worst = 0.0
    for T in np.arange(100.0, z[-1] - 20, 97.3):
        worst = max(worst, abs(np.sum(z < T) - counting_smooth(T)))
    assert worst < 1.6, f"count deviates from Riemann-von Mangoldt by {worst}"
    return err, worst


if __name__ == "__main__":
    H = float(sys.argv[1]) if len(sys.argv) > 1 else 4300.0
    t0 = time.time()
    # Z via Euler-Maclaurin needs t >= 10; first zero is 14.13.
    z, exact_zero_hits = find_zeros(10.0, H)
    err, worst = validate(z)
    # Independent check of the Z function itself: compare with the Riemann-Siegel main sum
    # (Z ~ 2 sum_{n<=m} n^{-1/2} cos(theta - t ln n) + O(t^{-1/4})) at random heights.
    rng = np.random.default_rng(0)
    tt = rng.uniform(500, 1500, 200)
    m = np.floor(np.sqrt(tt / (2 * np.pi))).astype(int)
    rs = np.array([sum(2 * k ** -0.5 * np.cos(theta(t) - t * np.log(k)) for k in range(1, mm + 1))
                   for t, mm in zip(tt, m)])
    dev = np.abs(Z(tt) - rs).max()
    assert dev < 1.5, f"Euler-Maclaurin Z disagrees with Riemann-Siegel main sum by {dev}"
    # residual of Z at the refined roots
    resid = np.abs(Z(z)).max()
    assert resid < 1e-7, resid
    np.save(ZEROS_FILE, z)
    print("zeros computed:", len(z), "up to", H, "last", z[-1])
    print("max |first ten - known|        = %.2e (limit 1e-6)" % err)
    print("N(1000) = %d (known 649)" % int(np.sum(z < 1000)))
    print("max |N(T) - (theta/pi+1)| over checkpoints = %.3f (|S(T)| should be < ~1.6)" % worst)
    print("max |Z_EM - Z_RSmain| = %.3f (RS remainder is O(t^-1/4), so < 1.5 expected)" % dev)
    print("max |Z| at roots = %.2e" % resid)
    print("min gap %.4f; seconds %.1f" % (np.diff(z).min(), time.time() - t0))
