#!/usr/bin/env python3
"""
Standalone pure-Python constructor and exact verifier for Francesco Naccarato's
rank >= 23 elliptic curve family over Q(C) from FNacc/High-ranks (rank_23/rank23.py).

Requires only Python 3.9+ standard library (no SageMath, PARI/GP, or third-party packages).

Usage:
    python3 verify_rank23_pure_python.py --rank23 path/to/rank23.py
    python3 verify_rank23_pure_python.py --download
"""

import argparse
import ast
import math
import os
import sys
import time
import urllib.request
from fractions import Fraction

RAW_RANK23_URL = "https://raw.githubusercontent.com/FNacc/High-ranks/main/rank_23/rank23.py"

# 30 * D(r) = 30 * r * (r + 1) * (r + 319/30) = 319*r + 349*r^2 + 30*r^3
D_NUM = [0, 319, 349, 30]


def download_rank23(dest_path: str) -> None:
    print(f"[0] Downloading rank23.py from {RAW_RANK23_URL} -> {dest_path} ...")
    req = urllib.request.Request(RAW_RANK23_URL, headers={"User-Agent": "python-urllib/3"})
    with urllib.request.urlopen(req, timeout=60) as resp, open(dest_path, "wb") as out:
        out.write(resp.read())
    print(f"    Downloaded {os.path.getsize(dest_path):,} bytes.")


def load_data_from_rank23(path: str) -> dict:
    """Parse only the data constants (A0, A1, B0, B1, PRIMES, TORSION_PRIME, POINTS) via AST."""
    t0 = time.perf_counter()
    with open(path, "r", encoding="utf-8") as f:
        src = f.read()
    tree = ast.parse(src, filename=path)
    targets = {"A0", "A1", "B0", "B1", "PRIMES", "TORSION_PRIME", "POINTS"}
    data = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            tgt = node.targets[0]
            if isinstance(tgt, ast.Name) and tgt.id in targets:
                data[tgt.id] = ast.literal_eval(node.value)
    missing = targets - data.keys()
    if missing:
        raise ValueError(f"Missing expected constants in {path}: {sorted(missing)}")
    dt = time.perf_counter() - t0
    print(f"[1] Loaded data from {os.path.basename(path)} in {dt:.2f}s")
    print(
        f"    deg(A0)={len(data['A0'])-1}, deg(A1)={len(data['A1'])-1}, "
        f"deg(B0)={len(data['B0'])-1}, deg(B1)={len(data['B1'])-1}"
    )
    print(
        f"    len(POINTS)={len(data['POINTS'])}, len(PRIMES)={len(data['PRIMES'])}, "
        f"TORSION_PRIME={data['TORSION_PRIME']}"
    )
    return data


# --- Exact polynomial arithmetic over Z[r] (ascending powers) ---


def poly_trim(p: list[int]) -> list[int]:
    i = len(p)
    while i > 0 and p[i - 1] == 0:
        i -= 1
    return p[:i]


def poly_add(a: list[int], b: list[int]) -> list[int]:
    n = max(len(a), len(b))
    res = [0] * n
    for i, v in enumerate(a):
        res[i] += v
    for i, v in enumerate(b):
        res[i] += v
    return poly_trim(res)


def poly_scale(a: list[int], k: int) -> list[int]:
    if k == 0 or not a:
        return []
    return [c * k for c in a]


def poly_mul(a: list[int], b: list[int]) -> list[int]:
    if not a or not b:
        return []
    res = [0] * (len(a) + len(b) - 1)
    for i, ai in enumerate(a):
        if ai:
            for j, bj in enumerate(b):
                if bj:
                    res[i + j] += ai * bj
    return poly_trim(res)


def poly_eval_frac(p: list[int], x: Fraction) -> Fraction:
    acc = Fraction(0)
    for c in reversed(p):
        acc = acc * x + c
    return acc


# --- Exact arithmetic in Q[r][s] / (s^2 - D(r)) where 30*s^2 = D_NUM(r) ---


def quad_mul(u, v):
    """Multiply (f1, g1, d1) and (f2, g2, d2) representing (f + s*g)/d."""
    f1, g1, d1 = u
    f2, g2, d2 = v
    f1f2 = poly_mul(f1, f2)
    g1g2D = poly_mul(poly_mul(g1, g2), D_NUM)
    f_out = poly_add(poly_scale(f1f2, 30), g1g2D)
    g_out = poly_scale(poly_add(poly_mul(f1, g2), poly_mul(f2, g1)), 30)
    d_out = d1 * d2 * 30
    if d_out % 30 == 0 and all(c % 30 == 0 for c in f_out) and all(c % 30 == 0 for c in g_out):
        f_out = [c // 30 for c in f_out]
        g_out = [c // 30 for c in g_out]
        d_out //= 30
    return (f_out, g_out, d_out)


def quad_add(u, v):
    f1, g1, d1 = u
    f2, g2, d2 = v
    g = math.gcd(d1, d2)
    m1 = d2 // g
    m2 = d1 // g
    f_out = poly_add(poly_scale(f1, m1), poly_scale(f2, m2))
    g_out = poly_add(poly_scale(g1, m1), poly_scale(g2, m2))
    return (f_out, g_out, d1 * m1)


def quad_sub(u, v):
    f2, g2, d2 = v
    return quad_add(u, (poly_scale(f2, -1), poly_scale(g2, -1), d2))


def verify_all_23_sections_exact(data: dict) -> None:
    t0 = time.perf_counter()
    A = (data["A0"], data["A1"], 1)
    B = (data["B0"], data["B1"], 1)
    max_x_deg = max_y_deg = max_z_deg = 0

    for idx, (X, Y, Z) in enumerate(data["POINTS"], 1):
        X0, X1 = X
        Y0, Y1 = Y
        max_x_deg = max(max_x_deg, len(X0) - 1, len(X1) - 1)
        max_y_deg = max(max_y_deg, len(Y0) - 1, len(Y1) - 1)
        max_z_deg = max(max_z_deg, len(Z) - 1)

        Xq = (X0, X1, 1)
        Yq = (Y0, Y1, 1)
        Z2 = poly_mul(Z, Z)
        Z4 = poly_mul(Z2, Z2)
        Z6 = poly_mul(Z4, Z2)

        lhs = quad_mul(Yq, Yq)
        X2 = quad_mul(Xq, Xq)
        X3 = quad_mul(X2, Xq)
        AX = quad_mul(A, Xq)
        AXZ4 = (poly_mul(AX[0], Z4), poly_mul(AX[1], Z4), AX[2])
        BZ6 = (poly_mul(B[0], Z6), poly_mul(B[1], Z6), B[2])
        rhs = quad_add(quad_add(X3, AXZ4), BZ6)
        diff = quad_sub(lhs, rhs)
        if diff[0] or diff[1]:
            raise AssertionError(f"Section {idx} FAILED exact polynomial identity over Q(C)!")

    dt = time.perf_counter() - t0
    print(
        f"[2] EXACT polynomial identity Y^2 = X^3 + A*X*Z^4 + B*Z^6 verified over Q(C) "
        f"for all 23 sections in {dt:.2f}s"
    )
    print(
        f"    Max polynomial degrees across sections: "
        f"deg(X)<={max_x_deg}, deg(Y)<={max_y_deg}, deg(Z)<={max_z_deg}"
    )


# --- Finite-field polynomial arithmetic for j-invariant degree verification ---


def fp_trim(a: list[int], p: int) -> list[int]:
    i = len(a)
    while i > 0 and a[i - 1] % p == 0:
        i -= 1
    return [c % p for c in a[:i]]


def fp_add(a: list[int], b: list[int], p: int) -> list[int]:
    n = max(len(a), len(b))
    r = [0] * n
    for i, v in enumerate(a):
        r[i] = (r[i] + v) % p
    for i, v in enumerate(b):
        r[i] = (r[i] + v) % p
    return fp_trim(r, p)


def fp_sub(a: list[int], b: list[int], p: int) -> list[int]:
    n = max(len(a), len(b))
    r = [0] * n
    for i, v in enumerate(a):
        r[i] = (r[i] + v) % p
    for i, v in enumerate(b):
        r[i] = (r[i] - v) % p
    return fp_trim(r, p)


def fp_mul(a: list[int], b: list[int], p: int) -> list[int]:
    if not a or not b:
        return []
    r = [0] * (len(a) + len(b) - 1)
    for i, ai in enumerate(a):
        if ai:
            for j, bj in enumerate(b):
                if bj:
                    r[i + j] = (r[i + j] + ai * bj) % p
    return fp_trim(r, p)


def fp_divmod(a: list[int], b: list[int], p: int):
    a = fp_trim(a, p)
    b = fp_trim(b, p)
    if not b:
        raise ZeroDivisionError
    db = len(b) - 1
    inv_lb = pow(b[-1], p - 2, p)
    if len(a) - 1 < db:
        return [], a
    q = [0] * (len(a) - db)
    rem = list(a)
    for i in range(len(a) - 1, db - 1, -1):
        coeff = (rem[i] * inv_lb) % p
        q[i - db] = coeff
        if coeff:
            for j in range(db + 1):
                rem[i - db + j] = (rem[i - db + j] - coeff * b[j]) % p
    return fp_trim(q, p), fp_trim(rem, p)


def fp_gcd(a: list[int], b: list[int], p: int) -> list[int]:
    a = fp_trim(a, p)
    b = fp_trim(b, p)
    while b:
        _, r = fp_divmod(a, b, p)
        a, b = b, r
    if a:
        inv = pow(a[-1], p - 2, p)
        a = [(c * inv) % p for c in a]
    return a


def j_degree_mod_p(data: dict, p: int) -> int:
    """Compute deg(j: C -> P^1) reduced modulo a large prime p."""
    inv30 = pow(30, p - 2, p)
    D_p = [(c * inv30) % p for c in D_NUM]

    def qmul(u, v):
        f1, g1 = u
        f2, g2 = v
        f = fp_add(fp_mul(f1, f2, p), fp_mul(fp_mul(g1, g2, p), D_p, p), p)
        g = fp_add(fp_mul(f1, g2, p), fp_mul(f2, g1, p), p)
        return (f, g)

    A = (fp_trim(data["A0"], p), fp_trim(data["A1"], p))
    B = (fp_trim(data["B0"], p), fp_trim(data["B1"], p))
    A3 = qmul(qmul(A, A), A)
    B2 = qmul(B, B)
    num = ([(6912 * c) % p for c in A3[0]], [(6912 * c) % p for c in A3[1]])
    den = (
        fp_add([(4 * c) % p for c in A3[0]], [(27 * c) % p for c in B2[0]], p),
        fp_add([(4 * c) % p for c in A3[1]], [(27 * c) % p for c in B2[1]], p),
    )
    conj_den = (den[0], [(-c) % p for c in den[1]])
    j_num = qmul(num, conj_den)
    norm_den = fp_sub(fp_mul(den[0], den[0], p), fp_mul(fp_mul(den[1], den[1], p), D_p, p), p)

    c2 = fp_mul(norm_den, norm_den, p)
    c1 = [(-2 * c) % p for c in fp_mul(j_num[0], norm_den, p)]
    c0 = fp_sub(fp_mul(j_num[0], j_num[0], p), fp_mul(fp_mul(j_num[1], j_num[1], p), D_p, p), p)
    g = fp_gcd(fp_gcd(c0, c1, p), c2, p)
    max_deg = max(len(c0) - 1, len(c1) - 1, len(c2) - 1)
    return max_deg - (len(g) - 1)


# --- Elliptic curve arithmetic over F_p and Q ---


def ec_add_fp(P, Q, a2: int, a4: int, p: int):
    if P is None:
        return Q
    if Q is None:
        return P
    x1, y1 = P
    x2, y2 = Q
    if x1 == x2:
        if (y1 + y2) % p == 0:
            return None
        num = (3 * x1 * x1 + 2 * a2 * x1 + a4) % p
        den = (2 * y1) % p
    else:
        num = (y2 - y1) % p
        den = (x2 - x1) % p
    lam = (num * pow(den, p - 2, p)) % p
    x3 = (lam * lam - a2 - x1 - x2) % p
    y3 = (lam * (x1 - x3) - y1) % p
    return (x3, y3)


def ec_mul_fp(k: int, P, a2: int, a4: int, p: int):
    R = None
    Q = P
    while k > 0:
        if k & 1:
            R = ec_add_fp(R, Q, a2, a4, p)
        Q = ec_add_fp(Q, Q, a2, a4, p)
        k >>= 1
    return R


def ec_order_fp(a2: int, a4: int, a6: int, p: int) -> int:
    count = 1  # point at infinity
    exp = (p - 1) // 2
    for x in range(p):
        rhs = (((x + a2) * x + a4) * x + a6) % p
        if rhs == 0:
            count += 1
        elif pow(rhs, exp, p) == 1:
            count += 2
    return count


def ec_point_order_fp(P, group_order: int, a2: int, a4: int, p: int) -> int:
    ord_p = group_order
    n = group_order
    d = 2
    primes = []
    while d * d <= n:
        if n % d == 0:
            primes.append(d)
            while n % d == 0:
                n //= d
        d += 1
    if n > 1:
        primes.append(n)
    for q in primes:
        while ord_p % q == 0 and ec_mul_fp(ord_p // q, P, a2, a4, p) is None:
            ord_p //= q
    return ord_p


def ec_add_Q(P, Q, a2: Fraction, a4: Fraction):
    if P is None:
        return Q
    if Q is None:
        return P
    x1, y1 = P
    x2, y2 = Q
    if x1 == x2:
        if y1 + y2 == 0:
            return None
        lam = (3 * x1 * x1 + 2 * a2 * x1 + a4) / (2 * y1)
    else:
        lam = (y2 - y1) / (x2 - x1)
    x3 = lam * lam - a2 - x1 - x2
    y3 = lam * (x1 - x3) - y1
    return (x3, y3)


def valuation_p(q: Fraction, p: int) -> int:
    if q == 0:
        return 10**9
    v = 0
    num = abs(q.numerator)
    den = q.denominator
    while num % p == 0:
        num //= p
        v += 1
    while den % p == 0:
        den //= p
        v -= 1
    return v


def frac_mod_p(q: Fraction, p: int) -> int:
    return (q.numerator * pow(q.denominator, p - 2, p)) % p


def matrix_rank_mod_p(rows: list[list[int]], p: int) -> int:
    M = [[x % p for x in row] for row in rows]
    nrows, ncols = len(M), len(M[0])
    rank = 0
    for col in range(ncols):
        pivot = next((r for r in range(rank, nrows) if M[r][col] != 0), None)
        if pivot is None:
            continue
        M[rank], M[pivot] = M[pivot], M[rank]
        inv = pow(M[rank][col], p - 2, p)
        M[rank] = [(x * inv) % p for x in M[rank]]
        for r in range(nrows):
            if r != rank and M[r][col] != 0:
                factor = M[r][col]
                M[r] = [(M[r][c] - factor * M[rank][c]) % p for c in range(ncols)]
        rank += 1
    return rank


def specialize_at(data: dict, r0: Fraction, s0: Fraction):
    c = Fraction(319, 30)
    assert s0 * s0 == r0 * (r0 + 1) * (r0 + c), "Point not on base curve C!"
    A_val = poly_eval_frac(data["A0"], r0) + s0 * poly_eval_frac(data["A1"], r0)
    B_val = poly_eval_frac(data["B0"], r0) + s0 * poly_eval_frac(data["B1"], r0)
    disc = -16 * (4 * A_val**3 + 27 * B_val**2)
    assert disc != 0, "Singular specialization!"
    j_inv = Fraction(1728) * (4 * A_val**3) / (4 * A_val**3 + 27 * B_val**2)
    pts = []
    denoms = []
    for idx, (X, Y, Z) in enumerate(data["POINTS"], 1):
        z = poly_eval_frac(Z, r0)
        assert z != 0, f"Zero denominator at section {idx}"
        denoms.append(z)
        x = (poly_eval_frac(X[0], r0) + s0 * poly_eval_frac(X[1], r0)) / (z * z)
        y = (poly_eval_frac(Y[0], r0) + s0 * poly_eval_frac(Y[1], r0)) / (z * z * z)
        assert y * y == x * x * x + A_val * x + B_val, f"Specialized point {idx} not on E!"
        pts.append((x, y))
    return A_val, B_val, disc, j_inv, pts, denoms


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Pure-Python exact verifier for Naccarato's rank >= 23 elliptic curve family."
    )
    parser.add_argument(
        "--rank23",
        default="rank23.py",
        help="Path to rank23.py from FNacc/High-ranks (default: ./rank23.py).",
    )
    parser.add_argument(
        "--download",
        action="store_true",
        help="Download rank23.py from GitHub if not present at --rank23.",
    )
    args = parser.parse_args()

    if not os.path.exists(args.rank23):
        if args.download:
            download_rank23(args.rank23)
        else:
            print(
                f"Error: {args.rank23} not found. Pass --rank23 <path> or --download.",
                file=sys.stderr,
            )
            sys.exit(1)

    t_total = time.perf_counter()
    data = load_data_from_rank23(args.rank23)

    # 1. Base curve C: s^2 = r(r+1)(r + 319/30)
    c = Fraction(319, 30)
    a2_C = 1 + c  # 349/30
    a4_C = c      # 319/30
    T = (Fraction(264, 25), Fraction(-6358, 125))
    assert T[1] ** 2 == T[0] * (T[0] + 1) * (T[0] + c)

    # Integral model v^2 = u(u+900)(u+9570) via u = 900*r, v = 27000*s
    T2 = ec_add_Q(T, T, a2_C, a4_C)
    u_2T = 900 * T2[0]
    assert u_2T.denominator > 1
    print(f"[1b] Base curve C: s^2 = r(r+1)(r+319/30), T = ({T[0]}, {T[1]}) in C(Q).")
    print(
        f"     On integral model v^2 = u(u+900)(u+9570): 2T has u-denom={u_2T.denominator} > 1,\n"
        f"     so by Lutz-Nagell, 2T is non-torsion => T has INFINITE ORDER in C(Q)."
    )

    # 2. Exact polynomial identity over Q(C)
    verify_all_23_sections_exact(data)

    # 3. j-invariant degree over multiple large primes
    t0 = time.perf_counter()
    test_primes = [1000000007, 1000000009, 1000000021]
    j_degs = [j_degree_mod_p(data, p) for p in test_primes]
    assert all(d == 384 for d in j_degs), f"Unexpected j degrees: {j_degs}"
    print(f"[3] Verified deg(j: C -> P^1) = 384 (mod {test_primes}) in {time.perf_counter()-t0:.2f}s.")

    # 4. Specialize at T over Q
    t0 = time.perf_counter()
    A_T, B_T, disc_T, j_T, pts_T, denoms_T = specialize_at(data, T[0], T[1])
    print(f"[4] Specialized at T = ({T[0]}, {T[1]}) over Q in {time.perf_counter()-t0:.2f}s:")
    print("    All 23 rational points verified on E_T(Q) exactly.")
    print(
        f"    bit_length(A_T)={A_T.numerator.bit_length()}/{A_T.denominator.bit_length()}, "
        f"bit_length(B_T)={B_T.numerator.bit_length()}/{B_T.denominator.bit_length()}, "
        f"bit_length(j_T)={j_T.numerator.bit_length()}/{j_T.denominator.bit_length()}"
    )

    # 5. Reduction mod PRIMES + TORSION_PRIME (rank 23 proof + progression period M)
    t0 = time.perf_counter()
    primes = data["PRIMES"]
    torsion_p = data["TORSION_PRIME"]
    rows = []
    orders = []
    cardinalities = {}
    disc_C = 16 * a4_C**2 * (a2_C**2 - 4 * a4_C)

    for p in primes + (torsion_p,):
        assert p > 5 and valuation_p(a2_C, p) >= 0 and valuation_p(a4_C, p) >= 0
        assert valuation_p(disc_C, p) == 0, f"C has bad reduction at {p}"
        assert valuation_p(A_T, p) >= 0 and valuation_p(B_T, p) >= 0
        assert valuation_p(disc_T, p) == 0, f"E_T has bad reduction at {p}"
        for idx, z in enumerate(denoms_T, 1):
            assert valuation_p(z, p) == 0, f"Section {idx} denom not a unit at {p}"

        a2_p = frac_mod_p(a2_C, p)
        a4_p = frac_mod_p(a4_C, p)
        ord_C_p = ec_order_fp(a2_p, a4_p, 0, p)
        T_p = (frac_mod_p(T[0], p), frac_mod_p(T[1], p))
        ord_T_p = ec_point_order_fp(T_p, ord_C_p, a2_p, a4_p, p)
        orders.append(ord_T_p)

        A_p = frac_mod_p(A_T, p)
        B_p = frac_mod_p(B_T, p)
        ord_E_p = ec_order_fp(0, A_p, B_p, p)
        cardinalities[p] = ord_E_p

        if p == torsion_p:
            assert ord_E_p % 5 != 0, f"5 divides #E_T(F_{p})={ord_E_p}"
        else:
            m, rem = divmod(ord_E_p, 5)
            assert rem == 0 and m % 5 != 0, f"5 does not exactly divide #E_T(F_{p})={ord_E_p}"
            images = [
                ec_mul_fp(m, (frac_mod_p(x, p), frac_mod_p(y, p)), 0, A_p, p) for x, y in pts_T
            ]
            gen = next((Q for Q in images if Q is not None), None)
            if gen is None:
                rows.append([0] * 23)
            else:
                multiples = {ec_mul_fp(k, gen, 0, A_p, p): k for k in range(5)}
                rows.append([multiples[Q] for Q in images])

    rk = matrix_rank_mod_p(rows, 5)
    assert rk == 23, f"Expected rank 23 over F_5, got {rk}"
    period_M = math.lcm(*orders)
    print(f"[5] Independence proof completed in {time.perf_counter()-t0:.2f}s:")
    print(
        f"    At p={torsion_p}: #E_T(F_{torsion_p}) = {cardinalities[torsion_p]} "
        f"(not div by 5 => E_T(Q)[5] = 0)."
    )
    print("    Across all 23 primes in PRIMES: 5 || #E_T(F_p) for every p, and")
    print(f"    23x23 reduction matrix over F_5 has FULL RANK = {rk}.")
    print(f"    Progression period M = lcm(ord_{{C(F_p)}}(T)) = {period_M}")
    print(f"    => For every integer n, E_{{(1 + n*{period_M})T}} has rank >= 23 over Q.")

    # 6. Concrete second specialization at 2T
    t0 = time.perf_counter()
    _, _, _, j_2T, _, _ = specialize_at(data, T2[0], T2[1])
    assert j_2T != j_T
    print(
        f"[6] Concrete second specialization at 2T = ({T2[0]}, {T2[1]}) verified in "
        f"{time.perf_counter()-t0:.2f}s:"
    )
    print(
        f"    All 23 points lie on E_{{2T}}(Q), and j(E_{{2T}}) != j(E_T) "
        f"(bit_length(j_2T)={j_2T.numerator.bit_length()}/{j_2T.denominator.bit_length()})."
    )
    print(f"Total runtime: {time.perf_counter() - t_total:.2f}s")


if __name__ == "__main__":
    main()
