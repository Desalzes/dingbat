import ctypes
import math
import random
import time
from pathlib import Path

_LIB_PATH = Path(__file__).resolve().parent / "_extfield.so"
_lib = ctypes.CDLL(str(_LIB_PATH))

_lib.s4_solver_create.argtypes = [ctypes.c_uint64] * 9
_lib.s4_solver_create.restype = ctypes.c_void_p

_lib.s4_solver_free.argtypes = [ctypes.c_void_p]
_lib.s4_solver_free.restype = None

_lib.s4_decompose.argtypes = [
    ctypes.c_void_p,
    ctypes.c_uint64, ctypes.c_uint64, ctypes.c_uint64,
    ctypes.c_uint64, ctypes.c_uint64, ctypes.c_uint64,
    ctypes.POINTER(ctypes.c_uint64),
    ctypes.POINTER(ctypes.c_int),
    ctypes.POINTER(ctypes.c_uint64),
]
_lib.s4_decompose.restype = ctypes.c_int

_lib.pollard_rho_fp3.argtypes = [
    ctypes.c_uint64, ctypes.c_uint64, ctypes.c_uint64,
    ctypes.c_uint64, ctypes.c_uint64, ctypes.c_uint64,
    ctypes.c_uint64, ctypes.c_uint64, ctypes.c_uint64,
    ctypes.c_uint64, ctypes.c_uint64, ctypes.c_uint64,
    ctypes.c_uint64, ctypes.c_uint64, ctypes.c_uint64,
    ctypes.c_uint64, ctypes.c_uint64, ctypes.c_uint64,
    ctypes.c_uint64, ctypes.c_uint64, ctypes.c_uint64,
    ctypes.POINTER(ctypes.c_uint64), ctypes.POINTER(ctypes.c_uint64),
]
_lib.pollard_rho_fp3.restype = ctypes.c_int


def is_prime(n: int) -> bool:
    if n < 2:
        return False
    if n in (2, 3):
        return True
    if n % 2 == 0 or n % 3 == 0:
        return False
    d = n - 1
    s = 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for a in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if a >= n:
            continue
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(s - 1):
            x = (x * x) % n
            if x == n - 1:
                break
        else:
            return False
    return True


def find_irreducible_cubic(p: int):
    """Find c0, c1 in F_p such that t^3 + c1*t + c0 has no roots in F_p."""
    for c1 in range(0, p):
        for c0 in range(1, p):
            if all((x * x * x + c1 * x + c0) % p != 0 for x in range(p)):
                return c0, c1
    raise RuntimeError(f"No irreducible cubic found for p={p}")


class Fp3Field:
    def __init__(self, p: int, c0: int, c1: int):
        self.p = p
        self.c0 = c0
        self.c1 = c1
        self.q = p ** 3

    def add(self, a, b):
        p = self.p
        return ((a[0] + b[0]) % p, (a[1] + b[1]) % p, (a[2] + b[2]) % p)

    def sub(self, a, b):
        p = self.p
        return ((a[0] - b[0]) % p, (a[1] - b[1]) % p, (a[2] - b[2]) % p)

    def neg(self, a):
        p = self.p
        return ((-a[0]) % p, (-a[1]) % p, (-a[2]) % p)

    def mul(self, a, b):
        p, c0, c1 = self.p, self.c0, self.c1
        r0 = a[0] * b[0]
        r1 = a[0] * b[1] + a[1] * b[0]
        r2 = a[0] * b[2] + a[1] * b[1] + a[2] * b[0]
        r3 = a[1] * b[2] + a[2] * b[1]
        r4 = a[2] * b[2]
        r2 -= r4 * c1
        r1 -= r4 * c0
        r1 -= r3 * c1
        r0 -= r3 * c0
        return (r0 % p, r1 % p, r2 % p)

    def pow(self, a, e: int):
        res = (1, 0, 0)
        base = a
        while e > 0:
            if e & 1:
                res = self.mul(res, base)
            base = self.mul(base, base)
            e >>= 1
        return res

    def inv(self, a):
        return self.pow(a, self.q - 2)

    def sqrt(self, a):
        if a == (0, 0, 0):
            return (0, 0, 0)
        q = self.q
        if self.pow(a, (q - 1) // 2) != (1, 0, 0):
            return None
        if q % 4 == 3:
            return self.pow(a, (q + 1) // 4)
        s = q - 1
        e = 0
        while s % 2 == 0:
            s //= 2
            e += 1
        n = (2, 1, 0)
        seed = 1
        while self.pow(n, (q - 1) // 2) != (self.p - 1, 0, 0):
            seed += 1
            n = (seed % self.p, (seed // self.p + 1) % self.p, (seed * 3 + 1) % self.p)
        c = self.pow(n, s)
        x = self.pow(a, (s + 1) // 2)
        b = self.pow(a, s)
        r = e
        while b != (1, 0, 0):
            m = 1
            t = self.mul(b, b)
            while m < r and t != (1, 0, 0):
                t = self.mul(t, t)
                m += 1
            gs = c
            for _ in range(r - m - 1):
                gs = self.mul(gs, gs)
            x = self.mul(x, gs)
            c = self.mul(gs, gs)
            b = self.mul(b, c)
            r = m
        return x


class CurveFp3:
    def __init__(self, F: Fp3Field, A, B):
        self.F = F
        self.A = A
        self.B = B

    def is_on_curve(self, P):
        if P is None:
            return True
        x, y = P
        F = self.F
        lhs = F.mul(y, y)
        rhs = F.add(F.add(F.mul(F.mul(x, x), x), F.mul(self.A, x)), self.B)
        return lhs == rhs

    def add(self, P, Q):
        if P is None:
            return Q
        if Q is None:
            return P
        F = self.F
        x1, y1 = P
        x2, y2 = Q
        if x1 == x2:
            if y1 != y2 or y1 == (0, 0, 0):
                return None
            x2_sq = F.mul(x1, x1)
            num = F.add(F.mul((3 % F.p, 0, 0), x2_sq), self.A)
            den = F.mul((2 % F.p, 0, 0), y1)
            lam = F.mul(num, F.inv(den))
        else:
            lam = F.mul(F.sub(y2, y1), F.inv(F.sub(x2, x1)))
        rx = F.sub(F.sub(F.mul(lam, lam), x1), x2)
        ry = F.sub(F.mul(lam, F.sub(x1, rx)), y1)
        return (rx, ry)

    def neg(self, P):
        if P is None:
            return None
        return (P[0], self.F.neg(P[1]))

    def mul(self, P, k: int):
        res = None
        cur = P
        while k > 0:
            if k & 1:
                res = self.add(res, cur)
            cur = self.add(cur, cur)
            k >>= 1
        return res


def find_prime_order_curve(p: int, seed: int = 1):
    """Find a prime-order curve E(F_{p^3}) using Hasse-interval BSGS."""
    c0, c1 = find_irreducible_cubic(p)
    F = Fp3Field(p, c0, c1)
    q = F.q
    lo = int(q + 1 - 2 * math.isqrt(q)) - 1
    hi = int(q + 1 + 2 * math.isqrt(q)) + 1
    rng = random.Random(seed)
    while True:
        A = (rng.randrange(p), rng.randrange(p), rng.randrange(p))
        B = (rng.randrange(p), rng.randrange(p), rng.randrange(p))
        # Check discriminant 4A^3 + 27B^2 != 0
        disc = F.add(F.mul((4 % p, 0, 0), F.pow(A, 3)), F.mul((27 % p, 0, 0), F.mul(B, B)))
        if disc == (0, 0, 0):
            continue
        E = CurveFp3(F, A, B)
        # Pick random point P
        P = None
        for _ in range(50):
            x = (rng.randrange(p), rng.randrange(p), rng.randrange(p))
            rhs = F.add(F.add(F.pow(x, 3), F.mul(A, x)), B)
            y = F.sqrt(rhs)
            if y is not None and y != (0, 0, 0):
                P = (x, y)
                break
        if P is None:
            continue
        # BSGS in [lo, hi] for m*P == O
        span = hi - lo + 1
        m_step = math.isqrt(span) + 1
        baby = {}
        cur = None
        for j in range(m_step):
            if cur not in baby:
                baby[cur] = j
            cur = E.add(cur, P)
        # giant step: +m_step * P
        giant_unit = E.mul(P, m_step)
        cur = E.mul(P, lo)
        orders = []
        for i in range(m_step + 2):
            if cur in baby:
                cand = lo + i * m_step - baby[cur]
                if lo <= cand <= hi and E.mul(P, cand) is None:
                    orders.append(cand)
            cur = E.add(cur, giant_unit)
        if len(orders) == 1 and is_prime(orders[0]):
            n = orders[0]
            return E, n, P


def solve_pollard_rho(E: CurveFp3, G, Q_pt, n: int, seed: int = 1, max_steps: int = 10_000_000):
    out_k = ctypes.c_uint64()
    out_ops = ctypes.c_uint64()
    ok = _lib.pollard_rho_fp3(
        E.F.p, E.F.c0, E.F.c1,
        E.A[0], E.A[1], E.A[2],
        G[0][0], G[0][1], G[0][2], G[1][0], G[1][1], G[1][2],
        Q_pt[0][0], Q_pt[0][1], Q_pt[0][2], Q_pt[1][0], Q_pt[1][1], Q_pt[1][2],
        n, max_steps, seed, ctypes.byref(out_k), ctypes.byref(out_ops),
    )
    return bool(ok), int(out_k.value), int(out_ops.value)


def sparse_gauss_solve_for_k(rows, rhs_vec, m_fb: int, n: int):
    """Eliminate factor-base columns 0..m_fb-1 mod n and solve for k (column m_fb)."""
    m_vars = m_fb + 1
    mat = []
    for r_dict, b_val in zip(rows, rhs_vec):
        row = [0] * (m_vars + 1)
        for c, v in r_dict.items():
            row[c] = (row[c] + v) % n
        row[m_vars] = b_val % n
        mat.append(row)

    piv_row = 0
    for col in range(m_fb):
        piv = None
        for r in range(piv_row, len(mat)):
            if mat[r][col] % n != 0:
                piv = r
                break
        if piv is None:
            continue
        mat[piv_row], mat[piv] = mat[piv], mat[piv_row]
        inv = pow(mat[piv_row][col], -1, n)
        mat[piv_row] = [(v * inv) % n for v in mat[piv_row]]
        for r in range(len(mat)):
            if r != piv_row and mat[r][col] != 0:
                f = mat[r][col]
                p_row = mat[piv_row]
                cur = mat[r]
                for c in range(col, m_vars + 1):
                    if p_row[c]:
                        cur[c] = (cur[c] - f * p_row[c]) % n
        piv_row += 1

    # Any row r >= piv_row has 0 in all factor-base columns 0..m_fb-1!
    for r in range(piv_row, len(mat)):
        c_k = mat[r][m_fb] % n
        if c_k != 0:
            return (mat[r][m_vars] * pow(c_k, -1, n)) % n
    return None


def solve_index_calculus_f4(E: CurveFp3, G, Q_pt, n: int, fb_size: int = None, seed: int = 1):
    """Gaudry (2009) S4 Weil-descent + F4/Macaulay solver on E(F_{p^3})."""
    F = E.F
    p = F.p
    # 1. Build factor base: P_i with x(P_i) in F_p (up to +-P)
    fb_pts = []
    x_to_idx = {}
    for x in range(p):
        rhs = F.add(F.add(F.pow((x, 0, 0), 3), F.mul(E.A, (x, 0, 0))), E.B)
        y = F.sqrt(rhs)
        if y is not None:
            pt = ((x, 0, 0), y)
            x_to_idx[x] = len(fb_pts)
            fb_pts.append(pt)
            if fb_size is not None and len(fb_pts) >= fb_size:
                break

    m = len(fb_pts)
    solver = _lib.s4_solver_create(
        p, F.c0, F.c1,
        E.A[0], E.A[1], E.A[2],
        E.B[0], E.B[1], E.B[2],
    )
    rng = random.Random(seed)
    out_x = (ctypes.c_uint64 * 3)()
    out_sign = (ctypes.c_int * 3)()
    out_ops = ctypes.c_uint64()

    total_fp_ops = 0
    rows_a = []
    rows_b = []
    alphas = []
    betas = []
    probes = 0
    rels = 0
    target_rels = m + 8

    try:
        for _round in range(5):
            while rels < target_rels:
                probes += 1
                alpha = rng.randrange(1, n)
                beta = rng.randrange(1, n)
                R = E.add(E.mul(G, alpha), E.mul(Q_pt, beta))
                if R is None:
                    continue
                ok = _lib.s4_decompose(
                    solver,
                    R[0][0], R[0][1], R[0][2],
                    R[1][0], R[1][1], R[1][2],
                    out_x, out_sign, ctypes.byref(out_ops),
                )
                total_fp_ops += int(out_ops.value)
                if ok:
                    xs = [int(out_x[0]), int(out_x[1]), int(out_x[2])]
                    if not all(x in x_to_idx for x in xs):
                        continue
                    signs = [int(out_sign[0]), int(out_sign[1]), int(out_sign[2])]
                    row = {}
                    for x_val, s_val in zip(xs, signs):
                        idx = x_to_idx[x_val]
                        row[idx] = (row.get(idx, 0) + s_val) % n
                    rows_a.append(row)
                    alphas.append(alpha)
                    betas.append(beta)
                    rels += 1

            aug_rows = []
            for row, b_val in zip(rows_a, betas):
                r = dict(row)
                r[m] = (-b_val) % n
                aug_rows.append(r)

            k_cand = sparse_gauss_solve_for_k(aug_rows, alphas, m, n)
            if k_cand is not None:
                ok_chk = (E.mul(G, k_cand) == Q_pt)
                return ok_chk, k_cand, {"probes": probes, "rels": rels, "fp_ops": total_fp_ops, "m": m}
            target_rels += 4
    finally:
        _lib.s4_solver_free(solver)

    return False, None, {"probes": probes, "rels": rels, "fp_ops": total_fp_ops, "m": m}
