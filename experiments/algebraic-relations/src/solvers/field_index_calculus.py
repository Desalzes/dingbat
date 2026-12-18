"""Gaussian-integer index calculus for the discrete logarithm in F_{p^2}^* (p == 3 mod 4).

Solves g^k = h where g, h have prime order ell | p + 1. Everything is done mod ell, which is well
defined because ell | (p^2 - 1) and g has order ell.

Factor base: split rational primes q <= B with q == 1 (mod 4), each q = a_q^2 + b_q^2 giving a
Gaussian prime pi_q = a_q + b_q i. Relations come from B-smooth powers of a full-group generator
G of F_{p^2}^* (order p^2 - 1), not from the norm-1 subgroup <g>: a B-smooth lift z = G^a = u + v i
has z^{(p^2-1)/ell} = gtilde^a where gtilde = G^{(p^2-1)/ell}, giving

    a == sum_q (m_q + p n_q) x_q  (mod ell),  x_q = log_{gtilde}(pi_q^{(p^2-1)/ell}).

The inert primes (q == 3 mod 4), the units, and the ramified 2-part all project to 1 and drop out.
Since p == -1 (mod ell), m_q + p n_q == m_q - n_q (mod ell). Walking the full group (rather than
g^r, which is norm-1 and whose conjugate gives the same relation, capping rank and smooth count at
ell ~ p/12) is what lets the linear system reach full rank. This is Adleman's index calculus; it
runs in subexponential time L_{p^2}[1/2], asymptotically below Pollard rho's L_p[1].
"""
from __future__ import annotations

import random
from math import isqrt

from src.curves.cm_supersingular import Fp2, is_prime, sqrt_mod

try:
    import numpy  # noqa: F401 - optional accelerator for the dense RREF
    _HAS_NUMPY = True
except Exception:
    _HAS_NUMPY = False


def primes_up_to(bound: int) -> list[int]:
    """Sieve of Eratosthenes: all primes <= bound."""
    if bound < 2:
        return []
    sieve = bytearray(b"\x01") * (bound + 1)
    sieve[0:2] = b"\x00\x00"
    for i in range(2, isqrt(bound) + 1):
        if sieve[i]:
            sieve[i * i:: i] = b"\x00" * len(sieve[i * i:: i])
    return [i for i in range(2, bound + 1) if sieve[i]]


def sum_of_two_squares(q: int) -> tuple[int, int]:
    """Cornacchia: represent the prime q == 1 (mod 4) as a^2 + b^2 with a > 0, b > 0."""
    if not is_prime(q) or q % 4 != 1:
        raise ValueError(f"expected a prime q == 1 (mod 4), got {q}")
    r = sqrt_mod(q - 1, q)  # sqrt(-1) mod q
    a, b = q, r
    while b * b > q:
        a, b = b, a % b
    other = isqrt(q - b * b)
    if other * other + b * b != q:
        raise ValueError(f"Cornacchia failed for q = {q}")
    return b, other


class FieldIndexCalculus:
    """Solve g^k = h in F_{p^2}^* for g, h of prime order ell | p + 1."""

    def __init__(self, p: int, ell: int, g: Fp2):
        if not is_prime(p) or p % 4 != 3:
            raise ValueError(f"expected p == 3 (mod 4) prime, got {p}")
        if not is_prime(ell) or (p + 1) % ell != 0:
            raise ValueError(f"expected prime ell | p + 1, got {ell}")
        if g ** ell != Fp2(p, -1, 1, 0):
            raise ValueError("g must have order dividing ell")
        self.p = p
        self.ell = ell
        self.g = g
        self.N = p * p - 1
        self.G = self._full_generator()
        self.gtilde = self.G ** (self.N // ell)  # a generator of the order-ell subgroup <g>
        self._lg: int | None = None  # cached log_{gtilde}(g)
        self.split: list[tuple[int, int, int]] = []
        self.base_idx: dict[int, int] = {}
        self.base_logs: list[int] | None = None
        self.primes: list[int] = []

    def _full_generator(self) -> Fp2:
        """A generator of the full multiplicative group F_{p^2}^* of order N = p^2 - 1.

        Relations are collected from powers of this generator rather than from g^r: g has order
        ell | p + 1, so every g^r is norm-1 and its conjugate g^{-r} yields the same relation
        (rank ~ halved and smooth count capped at ell ~ p/12). Walking the full group instead
        samples ~p^2 elements, which is enough to reach full rank.
        """
        from src.curves.cm_supersingular import factor
        factors = list(factor(self.N).keys())
        one = Fp2(self.p, -1, 1, 0)
        rng = random.Random(0xC0FFEE ^ self.p)
        for _ in range(10000):
            x = Fp2(self.p, -1, rng.randrange(1, self.p), rng.randrange(self.p))
            if x.u == 0 and x.v == 0:
                continue
            if all((x ** (self.N // q)) != one for q in factors):
                return x
        raise RuntimeError(f"could not find a generator of F_{p^2}^* for p = {self.p}")

    def _choose_B(self) -> int:
        """The L_{p^2}[1/2] smoothness bound B = exp(sqrt(log(p^2) log log(p^2))).

        The index calculus runs in the quadratic extension F_{p^2} (field size N = p^2), so
        the subexponential factor base is L_N[1/2], not L_p[1/2].
        """
        from math import exp, log, sqrt
        ln2 = 2.0 * log(self.p)  # log(p^2)
        if ln2 < 4:
            return 29
        return max(29, min(self.p - 1, int(exp(sqrt(ln2 * log(ln2))))))

    def _smooth_coeffs(self, z: Fp2) -> dict[int, int] | None:
        """Factor z = u + v i over the factor base; return {base_index: coeff} or None."""
        u, v = z.u, z.v
        # Lift to the centered Gaussian-integer representative (coordinates in
        # [-(p-1)/2, (p-1)/2]); the raw [0, p) representative overstates the integer
        # norm u^2 + v^2 and hides B-smoothness.
        if u * 2 > self.p:
            u -= self.p
        if v * 2 > self.p:
            v -= self.p
        norm = u * u + v * v
        if norm == 0:
            return None
        rem = norm
        exps: dict[int, int] = {}
        for q in self.primes:
            if q * q > rem:
                break
            if rem % q == 0:
                e = 0
                while rem % q == 0:
                    rem //= q
                    e += 1
                exps[q] = e
        if rem > 1:
            # After the trial division above, rem has no factor <= sqrt(rem), so it is a prime.
            # It is B-smooth exactly when this last prime is <= the largest factor-base prime;
            # record it (the split-prime loop below ignores inert primes q == 3 mod 4 and 2).
            if rem > self.primes[-1]:
                return None  # a prime factor above B, so not B-smooth
            exps[rem] = 1
        coeff: dict[int, int] = {}
        for q, a, b in self.split:
            e = exps.get(q, 0)
            if e == 0:
                continue
            uu, vv = u, v
            m = 0
            while m < e and (uu * a + vv * b) % q == 0 and (vv * a - uu * b) % q == 0:
                uu, vv = (uu * a + vv * b) // q, (vv * a - uu * b) // q
                m += 1
            n = e - m
            c = (m + self.p * n) % self.ell
            if c:
                coeff[self.base_idx[q]] = c
        return coeff

    def _try_solve(self, rows: list[dict[int, int]], rhss: list[int]) -> list[int] | None:
        """Dense RREF over F_ell on all rows; returns a solution when rank == s, else None."""
        s = len(self.split)
        mod = self.ell
        if len(rows) < s:
            return None
        M = [[0] * (s + 1) for _ in rows]
        for i, row in enumerate(rows):
            M[i][s] = rhss[i] % mod
            for col, val in row.items():
                M[i][col] = val % mod
        r = 0
        for col in range(s):
            pivot = next((i for i in range(r, len(M)) if M[i][col] % mod), None)
            if pivot is None:
                continue
            M[r], M[pivot] = M[pivot], M[r]
            inv = pow(M[r][col], -1, mod)
            M[r] = [(v * inv) % mod for v in M[r]]
            for i in range(len(M)):
                if i != r and M[i][col] % mod:
                    f = M[i][col] % mod
                    M[i] = [(M[i][j] - f * M[r][j]) % mod for j in range(s + 1)]
            r += 1
            if r == s:
                break
        if r < s:
            return None
        return [M[i][s] for i in range(s)]

    def _solve_linear(self, rows: list[dict[int, int]], rhss: list[int]) -> list[int] | None:
        """Solve the relation system mod ell; return x (one log per split prime) when rank == s."""
        if len(rows) < len(self.split):
            return None
        if _HAS_NUMPY:
            try:
                solution = self._solve_linear_numpy(rows, rhss)
                if solution is not None:
                    return solution
            except Exception:
                pass
        return self._try_solve(rows, rhss)

    def _solve_linear_numpy(self, rows: list[dict[int, int]], rhss: list[int]) -> list[int] | None:
        """Vectorized dense RREF over F_ell via numpy int64 (mod-ell products fit int64 for p < 2^30)."""
        import numpy as np
        s = len(self.split)
        mod = self.ell
        M = np.zeros((len(rows), s + 1), dtype=np.int64)
        for i, row in enumerate(rows):
            M[i, s] = rhss[i] % mod
            for col, val in row.items():
                M[i, col] = val % mod
        rank = 0
        for col in range(s):
            nz = np.nonzero(M[rank:, col] % mod)[0]
            if nz.size == 0:
                continue
            pivot = rank + int(nz[0])
            if pivot != rank:
                M[[rank, pivot]] = M[[pivot, rank]]
            inv = pow(int(M[rank, col]) % mod, -1, mod)
            M[rank] = (M[rank] * inv) % mod
            factors = M[:, col].copy()
            factors[rank] = 0
            mask = factors != 0
            if mask.any():
                M[mask] = (M[mask] - factors[mask, None] * M[rank][None, :]) % mod
            rank += 1
            if rank == s:
                break
        if rank < s:
            return None
        return [int(x) for x in M[:s, s]]

    def precompute(self, B: int | None = None, seed: int = 0) -> dict:
        """Build the factor base and recover its discrete logs x_q mod ell (setup).

        Relations come from powers G^a of a full-group generator G (order p^2 - 1), not from the
        norm-1 subgroup <g>. For a B-smooth lift z = G^a = u + v i the projection
        z^{(p^2-1)/ell} equals gtilde^a, giving a == sum_q (m_q + p n_q) x_q (mod ell) with
        x_q = log_{gtilde}(pi_q^{(p^2-1)/ell}). Walking the full group lets us collect enough
        smooth relations to reach full rank s even though the Galois pairing of z with its
        conjugate still halves the effective row count.
        """
        if B is None:
            B = self._choose_B()
        self.primes = primes_up_to(B)
        self.split = [(q, *sum_of_two_squares(q)) for q in self.primes if q % 4 == 1]
        self.base_idx = {q: i for i, (q, _, _) in enumerate(self.split)}
        s = len(self.split)
        if s == 0:
            raise ValueError(f"no split primes up to B = {B}")
        rows: list[dict[int, int]] = []
        rhss: list[int] = []
        a = 1
        z = self.G
        trials = 0
        relations = 0
        next_check = s
        cap = max(20 * s, 8 * B, 40000)

        def finish(solution: list[int]) -> dict:
            self.base_logs = solution
            return dict(
                B=B, split_primes=s, trials=trials, relations=relations,
                base_logs_verified=all(
                    sum(coeff[i] * solution[i] for i in coeff) % self.ell == rhss[j] % self.ell
                    for j, coeff in enumerate(rows)
                ),
            )

        for _ in range(cap):
            trials += 1
            coeff = self._smooth_coeffs(z)
            if coeff is not None:
                rows.append(coeff)
                rhss.append(a % self.ell)
                relations += 1
                if len(rows) >= next_check:
                    solution = self._solve_linear(rows, rhss)
                    if solution is not None:
                        return finish(solution)
                    next_check += max(s // 2, 1)
            a = a % self.N + 1
            z = z * self.G
        solution = self._solve_linear(rows, rhss)
        if solution is not None:
            return finish(solution)
        raise RuntimeError(
            f"index-calculus precompute failed at p={self.p} ell={self.ell} B={B}: "
            f"rank < {s} after {trials} trials ({relations} smooth relations); raise B"
        )

    def _individual_log(self, t: Fp2) -> tuple[int, dict]:
        """Return L(t) = log_{gtilde}(t^{(p^2-1)/ell}) and search stats for a target t in <g>.

        Walks t * G^b over b = 0, 1, ... until the lift is B-smooth; then
        L(t) + b == sum_q c_q x_q (mod ell), so L(t) = (sum c_q x_q - b) mod ell.
        """
        ell = self.ell
        trials = 0
        b = 0
        z = t
        while True:
            trials += 1
            coeff = self._smooth_coeffs(z)
            if coeff is not None:
                rhs = sum(coeff[i] * self.base_logs[i] for i in coeff) % ell
                return (rhs - b) % ell, dict(trials=trials)
            b = (b + 1) % ell
            z = z * self.G
            if trials > max(4 * ell, 100000):
                raise RuntimeError(f"individual log stalled after {trials} trials")

    def log(self, h: Fp2, seed: int = 0) -> tuple[int, dict]:
        """Individual log of h: k with g^k = h (query).

        Recovers L(g) and L(h) in base gtilde and divides: k = L(h) / L(g) mod ell.
        """
        if self.base_logs is None:
            raise RuntimeError("precompute() must be called before log()")
        if self._lg is None:
            self._lg, _ = self._individual_log(self.g)
        lg = self._lg
        lh, ind = self._individual_log(h)
        k = (lh * pow(lg, -1, self.ell)) % self.ell
        if self.g ** k != h:
            raise ValueError("field-DLP individual log verification failed")
        return k, dict(lg=lg, lh=lh, individual=ind)


def solve_field_dlp(p: int, ell: int, g: Fp2, h: Fp2, B: int | None = None, seed: int = 0) -> tuple[int, dict]:
    """Convenience: build the solver, precompute, and return (k, stats)."""
    fic = FieldIndexCalculus(p, ell, g)
    pre = fic.precompute(B=B, seed=seed)
    k, ind = fic.log(h, seed=seed)
    return k, dict(precompute=pre, individual=ind)
