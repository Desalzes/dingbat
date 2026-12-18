"""The finite compression of Weil's explicit-formula matrix (Anthropic paper, section 2.3),
rebuilt from the paper's definitions.  numpy only.

Window: [T, 2T), l = log(T/2pi), L = lam*l, d = floor(L T / 2pi), grid alpha_k = T + 2 pi k / L.
Taper (the appendix's referee-D taper): phi = 1 on |u| <= (1-eta) L/2, a C^2 ramp of width
eta L/2 to zero at |u| = L/2, ramp shape h(t) = t - sin(2 pi t)/(2 pi).  It is 1_[-c,c] * Hann_w
with w = eta L/2, c = (L-w)/2, and its Fourier transform is closed-form (valid for complex z).
Vector of a zero rho with gamma = (rho - 1/2)/i = t - i*delta:  v_k = phihat(gamma - alpha_k).
G = (1/(a L^2)) sum_rho m_rho v v^T over zeros (both members of an off-line pair).
"""
import numpy as np

TWO_PI = 2 * np.pi


def _sinc(z):
    """sin(pi z)/(pi z) for complex z."""
    z = np.asarray(z, dtype=complex)
    small = np.abs(z) < 1e-8
    zz = np.where(small, 1.0, z)
    return np.where(small, 1.0, np.sin(np.pi * zz) / (np.pi * zz))


def _hann_ft(x):
    """FT of the unit-mass Hann bump in the variable x = r w/(2 pi): sinc(x)/(1-x^2), x = +-1 limit 1/2."""
    x = np.asarray(x, dtype=complex)
    xp = np.where(x.real < 0, -x, x)          # even function
    far = np.abs(xp) > 0.5
    e = np.where(far, xp - 1, 0.0)
    xs = np.where(far, xp, 1.0)
    exact_far = _sinc(e) / (xs * (1 + xs))     # exact for xp != 0 (see notes in file header of derivation)
    near = _sinc(np.where(far, 0.0, xp)) / (1 - np.where(far, 0.0, xp) ** 2)
    return np.where(far, exact_far, near)


def phihat(z, L, eta):
    """Fourier transform  int phi(u) e^{-i u z} du  of the taper, z real or complex (array)."""
    z = np.asarray(z, dtype=complex)
    w = eta * L / 2
    c = (L - w) / 2
    first = 2 * c * _sinc(z * c / np.pi)       # 2 sin(zc)/z
    return first * _hann_ft(z * w / TWO_PI)


def taper_a(L, eta):
    """a = ||phi||_2^2 / L, closed form."""
    return (1 - eta) + eta * (1.0 / 3 + 5 / (8 * np.pi ** 2))


def taper_phi(u, L, eta):
    u = np.abs(np.asarray(u, dtype=float))
    out = np.zeros_like(u)
    core = (1 - eta) * L / 2
    out[u <= core] = 1.0
    ramp = (u > core) & (u < L / 2)
    t = (L / 2 - u[ramp]) / (eta * L / 2)
    out[ramp] = t - np.sin(TWO_PI * t) / TWO_PI
    return out


class Window:
    def __init__(self, T, lam=1.0, eta=0.1):
        self.T, self.lam, self.eta = float(T), lam, eta
        self.l = np.log(T / TWO_PI)
        self.L = lam * self.l
        self.d = int(np.floor(self.L * T / TWO_PI))
        self.alpha = T + TWO_PI * np.arange(self.d) / self.L
        self.a = taper_a(self.L, eta)
        self.norm = self.a * self.L ** 2
        self.D0 = np.sqrt(T)
        self.lo, self.hi = T - self.D0, 2 * T + self.D0      # I' = [lo, hi)

    def vectors(self, t, delta):
        """Rows v_j = phihat(t_j - i delta_j - alpha_k); complex (J, d)."""
        t = np.asarray(t, dtype=float)
        delta = np.asarray(delta, dtype=float)
        out = np.empty((len(t), self.d), dtype=complex)
        for a in range(0, len(t), 256):
            z = (t[a:a + 256] - 1j * delta[a:a + 256])[:, None] - self.alpha[None, :]
            out[a:a + 256] = phihat(z, self.L, self.eta)
        return out


class World:
    """A zero configuration inside I' and its matrices.

    t, delta (>=0), m: one entry per on-line point (delta == 0) or per off-line PAIR
    {rho, 1 - conj(rho)} (delta > 0, counted as two zeros of multiplicity m each).
    """

    def __init__(self, win, t, delta, m=None, name=""):
        self.win, self.name = win, name
        t = np.asarray(t, float); delta = np.asarray(delta, float)
        m = np.ones(len(t)) if m is None else np.asarray(m, float)
        keep = (t >= win.lo) & (t < win.hi)
        self.t, self.delta, self.m = t[keep], delta[keep], m[keep]
        on = self.delta == 0
        self.on = on
        V = win.vectors(self.t, self.delta) / np.sqrt(win.norm)
        Von = V[on].real
        Vp = V[~on]
        mon, mp = self.m[on], self.m[~on]
        self.P = (Von * mon[:, None]).T @ Von
        self.Q = 2 * ((Vp * mp[:, None]).T @ Vp).real
        # simple on-line part (multiplicity 1) for the paper's regrouped assembly
        simple = on & (self.m == 1)
        Vs = V[simple].real
        self.P1 = Vs.T @ Vs
        self.G = self.P + self.Q
        self.Nprime = float(self.m[on].sum() + 2 * self.m[~on].sum())   # zeros with multiplicity
        self.s1 = int(simple.sum())
        self.s2 = int((on & (self.m >= 2)).sum())
        self.p = int((~on).sum())
        self.n_on_dist = self.s1 + self.s2

    # ---- numbers
    def stats(self):
        G = self.G
        trG = np.trace(G); fro2 = float(np.sum(G * G))
        trP, trQ = np.trace(self.P), np.trace(self.Q)
        new = 2 * trP + 4 * trQ - 4 * self.p - fro2          # Lemma 3.2 with r = rank P, b = p
        Qp = G - self.P1
        new1 = 2 * np.trace(self.P1) + 4 * np.trace(Qp) - 4 * (self.s2 + self.p) - fro2
        simple_cert = 4 * trG - 2 * self.Nprime - fro2        # paper section 6: <= s1
        distinct_cert = (4 * trG - fro2 - self.Nprime) / 2    # <= s1 + s2 + p
        old = 2 * trG ** 2 / fro2 - self.Nprime               # Theorem-4 Cauchy-Schwarz count, <= n_on_dist
        return dict(N=self.Nprime, trG=trG, fro2=fro2, ratio=fro2 / trG, trP=trP, trQ=trQ,
                    NEW=new, NEW1=new1, simple_cert=simple_cert, distinct_cert=distinct_cert, OLD=old,
                    s1=self.s1, s2=self.s2, p=self.p, n_on_dist=self.n_on_dist)

    def positive_index_Q(self):
        ev = np.linalg.eigvalsh(self.Q)
        return int(np.sum(ev > 1e-9 * max(1.0, np.trace(self.G))))
