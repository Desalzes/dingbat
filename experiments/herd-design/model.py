"""Idealized hazard model for multi-herd interval discrete-log start designs.

See PROJECT.md ("Model") for the derivation. Units: the interval length N is 1; the secret k is
uniform on [k_lo, k_hi) (length 1) and its residue class rho = k mod m is uniform. Herd i starts
its walkers at d_i - a_i k where d_i has a piecewise-constant density f_i; all jumps are
multiples of m and herd i's offsets are congruent to r_i mod m (r_i None = unrestricted).

Per step pair the useful-collision hazard q_rho(k) is

    sum_i   w_i^2 F_ii^+ (f_i * f_i)(2 a_i k)                    (a_i > 0, opposite sign)
  + sum_i<j 2 w_i w_j [ F_ij^- (f_i corr f_j)((a_i - a_j) k)      (same sign, a_i != a_j)
                      + F_ij^+ (f_i * f_j)((a_i + a_j) k) ]       (opposite sign, a_i + a_j > 0)

with F = m when both herds are residue-restricted and the residue congruence holds for rho,
0 when it fails, 1 when either herd is unrestricted. The expected cost at (rho, k) is
sqrt(pi / (2 q_rho(k))) sqrt(N) and the constant is its mean over rho and k.

numpy only (scipy is not installed).
"""
from __future__ import annotations

import itertools
import json
import math
from dataclasses import dataclass, field

import numpy as np

DEFAULT_STEP = 1.0 / 1600


@dataclass
class Herd:
    a: int                      # multiplier: start at d - a k (a = 0 is a tame herd)
    r: int | None               # residue of the offsets mod m (None = unrestricted)
    w: float                    # fraction of the walkers
    edges: np.ndarray           # bin edges of the offset density, units of N
    p: np.ndarray               # bin probabilities (sum 1)

    def __post_init__(self):
        self.edges = np.asarray(self.edges, dtype=float)
        self.p = np.asarray(self.p, dtype=float)
        if len(self.p) != len(self.edges) - 1:
            raise ValueError("p must have one entry per bin")
        if np.any(np.diff(self.edges) <= 0):
            raise ValueError("edges must increase")
        s = self.p.sum()
        if s <= 0:
            raise ValueError("p must have positive mass")
        self.p = self.p / s

    @property
    def lo(self) -> float:
        return float(self.edges[0])

    @property
    def hi(self) -> float:
        return float(self.edges[-1])

    def density(self, xs: np.ndarray) -> np.ndarray:
        b = np.searchsorted(self.edges, xs, side="right") - 1
        inside = (b >= 0) & (b < len(self.p))
        out = np.zeros_like(xs, dtype=float)
        widths = np.diff(self.edges)
        out[inside] = self.p[b[inside]] / widths[b[inside]]
        return out

    def to_json(self) -> dict:
        return {"a": self.a, "r": self.r, "w": self.w,
                "edges": [float(e) for e in self.edges], "p": [float(v) for v in self.p]}


@dataclass
class Design:
    name: str
    m: int
    herds: list[Herd]
    k_lo: float = 0.0
    k_hi: float = 1.0
    wild_self: bool = True      # count opposite-sign self collisions of a > 0 herds
    notes: dict = field(default_factory=dict)

    def __post_init__(self):
        ws = sum(h.w for h in self.herds)
        for h in self.herds:
            h.w = h.w / ws
        if self.m < 1:
            raise ValueError("m must be >= 1")
        for h in self.herds:
            if h.r is not None and not (0 <= h.r < self.m):
                raise ValueError("residue out of range")

    def to_json(self) -> dict:
        return {"name": self.name, "m": self.m, "k_lo": self.k_lo, "k_hi": self.k_hi,
                "wild_self": self.wild_self, "herds": [h.to_json() for h in self.herds],
                "notes": self.notes}

    def save(self, path) -> None:
        with open(path, "w") as f:
            json.dump(self.to_json(), f, indent=1)

    @staticmethod
    def from_json(obj: dict) -> "Design":
        herds = [Herd(h["a"], h["r"], h["w"], h["edges"], h["p"]) for h in obj["herds"]]
        return Design(obj["name"], obj["m"], herds, obj.get("k_lo", 0.0), obj.get("k_hi", 1.0),
                      obj.get("wild_self", True), obj.get("notes", {}))

    @staticmethod
    def load(path) -> "Design":
        with open(path) as f:
            return Design.from_json(json.load(f))


# ---------------------------------------------------------------------------------------------
# Residue factors

def f_self(h: Herd, m: int, rho: int) -> int:
    if h.r is None:
        return 1
    return m if (2 * (h.r - h.a * rho)) % m == 0 else 0


def f_same(hi: Herd, hj: Herd, m: int, rho: int) -> int:
    if hi.r is None or hj.r is None:
        return 1
    return m if ((hj.a - hi.a) * rho - (hj.r - hi.r)) % m == 0 else 0


def f_opp(hi: Herd, hj: Herd, m: int, rho: int) -> int:
    if hi.r is None or hj.r is None:
        return 1
    return m if (hi.r - hi.a * rho + hj.r - hj.a * rho) % m == 0 else 0


# ---------------------------------------------------------------------------------------------
# Densities on a grid and their convolutions

def _sample(h: Herd, step: float):
    n = max(1, int(round((h.hi - h.lo) / step)))
    xs = h.lo + (np.arange(n) + 0.5) * step
    v = h.density(xs)
    s = v.sum() * step
    if s > 0:
        v = v / s
    return h.lo, v


def _conv(lo1, v1, lo2, v2, step):
    """Density of d1 + d2 sampled at xs (midpoint convention)."""
    n = len(v1) + len(v2) - 1
    nfft = 1 << max(1, (n - 1).bit_length())
    c = np.fft.irfft(np.fft.rfft(v1, nfft) * np.fft.rfft(v2, nfft), nfft)[:n] * step
    xs = lo1 + lo2 + (np.arange(n) + 1) * step
    return xs, np.maximum(c, 0.0)


def _corr(lo1, v1, lo2, v2, step):
    """Density of d1 - d2."""
    hi2 = lo2 + len(v2) * step
    return _conv(lo1, v1, -hi2, v2[::-1], step)


def hazard(design: Design, step: float = DEFAULT_STEP):
    """Return (K, Q): K the k grid (midpoints), Q[rho, i] the hazard q_rho(K[i])."""
    m = design.m
    nk = int(round((design.k_hi - design.k_lo) / step))
    K = design.k_lo + (np.arange(nk) + 0.5) * step
    Q = np.zeros((m, nk))
    samples = [_sample(h, step) for h in design.herds]
    H = design.herds
    for i, h in enumerate(H):
        if h.a > 0 and design.wild_self:
            lo, v = samples[i]
            xs, c = _conv(lo, v, lo, v, step)
            S = np.interp(2 * h.a * K, xs, c, left=0.0, right=0.0)
            fac = np.array([f_self(h, m, rho) for rho in range(m)], dtype=float)
            Q += np.outer(fac, h.w * h.w * S)
    for i, j in itertools.combinations(range(len(H)), 2):
        hi, hj = H[i], H[j]
        loi, vi = samples[i]
        loj, vj = samples[j]
        if hi.a != hj.a:
            xs, c = _corr(loi, vi, loj, vj, step)
            D = np.interp((hi.a - hj.a) * K, xs, c, left=0.0, right=0.0)
            fac = np.array([f_same(hi, hj, m, rho) for rho in range(m)], dtype=float)
            Q += np.outer(fac, 2 * hi.w * hj.w * D)
        if hi.a + hj.a > 0:
            xs, c = _conv(loi, vi, loj, vj, step)
            C = np.interp((hi.a + hj.a) * K, xs, c, left=0.0, right=0.0)
            fac = np.array([f_opp(hi, hj, m, rho) for rho in range(m)], dtype=float)
            Q += np.outer(fac, 2 * hi.w * hj.w * C)
    return K, Q


def constant(design: Design, step: float = DEFAULT_STEP) -> float:
    """Idealized constant c: mean over rho and k of sqrt(pi / (2 q))."""
    _, Q = hazard(design, step)
    return float(np.mean(np.sqrt(math.pi / (2.0 * np.maximum(Q, 1e-12)))))


def constant_by_class(design: Design, step: float = DEFAULT_STEP) -> np.ndarray:
    _, Q = hazard(design, step)
    return np.mean(np.sqrt(math.pi / (2.0 * np.maximum(Q, 1e-12))), axis=1)


def jensen_floor(design: Design, step: float = DEFAULT_STEP) -> float:
    """Jensen on the actual hazard: c >= mean_rho sqrt(pi / (2 E_k q_rho))."""
    _, Q = hazard(design, step)
    Eq = np.maximum(Q.mean(axis=1), 1e-12)
    return float(np.mean(np.sqrt(math.pi / (2.0 * Eq))))


# ---------------------------------------------------------------------------------------------
# Family floors (density-free): replace each density term by its mass bound 1 / coefficient

def family_hazard(m: int, types: list[tuple[int, int | None]], W: np.ndarray,
                  wild_self: bool = True, cross_same: str = "bound") -> np.ndarray:
    """Upper bound on E_k q_rho for herd types (a, r) and weight rows W (n, h). Returns (n, m).

    cross_same="bound": the same-sign cross term between herds with different multipliers uses
    the mass bound 1/|a_i - a_j| (the brainstorm's ceil.py). "uniform": it uses 1/max(a_i, a_j),
    the value for uniform offset densities on [0, a]; the difference d_i - d_j of two independent
    offsets spans a width a_i + a_j window while only a width |a_i - a_j| of it is usable, so the
    mass bound is not attainable when both multipliers are positive (Stage A finding)."""
    W = np.atleast_2d(np.asarray(W, dtype=float))
    h = len(types)
    Q = np.zeros((W.shape[0], m))
    herds = [Herd(a, r, 1.0, [0.0, 1.0], [1.0]) for a, r in types]
    for rho in range(m):
        q = np.zeros(W.shape[0])
        for i, hi in enumerate(herds):
            if hi.a > 0 and wild_self:
                q += W[:, i] ** 2 * f_self(hi, m, rho) / (2.0 * hi.a)
            for j in range(i + 1, h):
                hj = herds[j]
                if hi.a != hj.a:
                    den = abs(hi.a - hj.a) if (cross_same == "bound" or min(hi.a, hj.a) == 0) \
                        else max(hi.a, hj.a)
                    q += 2 * W[:, i] * W[:, j] * f_same(hi, hj, m, rho) / den
                if hi.a + hj.a > 0:
                    q += 2 * W[:, i] * W[:, j] * f_opp(hi, hj, m, rho) / (hi.a + hj.a)
        Q[:, rho] = q
    return Q


def family_floor(m: int, types: list[tuple[int, int | None]], weights, wild_self: bool = True,
                 cross_same: str = "bound") -> float:
    Q = family_hazard(m, types, np.asarray(weights)[None, :], wild_self, cross_same)
    with np.errstate(divide="ignore"):
        return float(np.mean(np.sqrt(math.pi / (2.0 * np.maximum(Q, 1e-300))), axis=1)[0])


def _weight_grid(h: int, step: float) -> np.ndarray:
    if h == 1:
        return np.array([[1.0]])
    pts = np.arange(step, 1, step)
    rows = [list(w) + [1 - sum(w)] for w in itertools.product(pts, repeat=h - 1) if sum(w) < 1 - 1e-9]
    return np.array(rows)


def floor_table(m_values=(1, 2, 3, 4, 5, 6, 7, 8), max_herds: int = 4, max_mult: int = 4,
                step: float = 0.05, top: int = 5, cross_same: str = "bound"):
    """Best family floors per (m, herd count), as in the brainstorm's ceil.py, extended to four
    herds and m <= 8. Returns a list of dicts sorted by floor."""
    out = []
    grids = {h: _weight_grid(h, step) for h in range(1, max_herds + 1)}
    for m in m_values:
        opts = [(a, r) for a in range(0, max_mult + 1) for r in (list(range(m)) + [None])] if m > 1 \
            else [(a, None) for a in range(0, max_mult + 1)]
        for h in range(1, max_herds + 1):
            W = grids[h]
            best = []
            for types in itertools.combinations(opts, h):
                if all(a == 0 for a, _ in types):
                    continue
                Q = family_hazard(m, list(types), W, True, cross_same)
                with np.errstate(divide="ignore"):
                    fl = np.mean(np.sqrt(math.pi / (2.0 * np.maximum(Q, 1e-300))), axis=1)
                k = int(np.argmin(fl))
                best.append((float(fl[k]), list(types), [float(x) for x in W[k]]))
            best.sort(key=lambda t: t[0])
            for fl, types, w in best[:top]:
                out.append({"m": m, "herds": h, "floor": fl, "types": types, "weights": w})
    out.sort(key=lambda d: d["floor"])
    return out


# ---------------------------------------------------------------------------------------------
# Reference designs

def sotav2_design() -> Design:
    """RetiredC SOTAv2: tame 1/3 uniform on [0, N/32), wild 2/3 even offsets uniform on
    [0, 34 N/32) relative to the secret shifted by N/32; here in unshifted coordinates."""
    x = 1.0 / 32
    return Design("sotav2", 2, [
        Herd(0, None, 1 / 3, [0.0, x], [1.0]),
        Herd(1, 0, 2 / 3, [-x, 33 * x], [1.0]),
    ])


def gs_centered_design(tame_width: float = 0.1) -> Design:
    """Gaudry-Schost with negation, half wild set, tame set centered at N1/2 with half-width
    tame_width N1 (kangaroo-n gs_equiv_centered). Secret n1 on [-N1, N1]; wild offsets on
    [-N1/2, N1/2]; only tame-wild collisions are used."""
    hw = tame_width * 0.5
    return Design("gs_centered", 1, [
        Herd(0, None, 0.5, [0.25 - hw, 0.25 + hw], [1.0]),
        Herd(1, None, 0.5, [-0.25, 0.25], [1.0]),
    ], k_lo=-0.5, k_hi=0.5, wild_self=False)


if __name__ == "__main__":
    s = sotav2_design()
    print("SOTAv2 model constant", round(constant(s), 5), "Jensen floor", round(jensen_floor(s), 5),
          "family floor", round(family_floor(2, [(0, None), (1, 0)], [1 / 3, 2 / 3]), 5))
    g = gs_centered_design(0.1)
    print("GS centered (tw 0.1) model constant", round(constant(g), 5))
