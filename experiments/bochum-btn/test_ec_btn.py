"""Tests for Corollary 2 (EC point addition) and Section 3.4 (end-to-end ECDL via BTN)."""

import random

from btn import BTN, contract, find_witness, int_to_bits
from ec_btn import (
    EllipticCurve,
    add_point_add,
    add_point_valid,
    build_decomposition_btn,
    encode_point_int,
)


CURVE_7 = EllipticCurve(p=7, a=0, b=3, r=13)


def _fix_point(pt_edges, pt: tuple[int, int] | None, b: int) -> dict[int, int]:
    iota_e, x_e, y_e = pt_edges
    if pt is None:
        fixed = {iota_e: 1}
        xv, yv = 0, 0
    else:
        fixed = {iota_e: 0}
        xv, yv = pt
    for e, bit in zip(x_e, int_to_bits(xv, b)):
        fixed[e] = bit
    for e, bit in zip(y_e, int_to_bits(yv, b)):
        fixed[e] = bit
    return fixed


def test_corollary2_point_add_all_5_cases_parsimonious():
    curve = CURVE_7
    b = curve.b_bits
    btn = BTN()
    p1 = (btn.alloc_word("p1_i", 1)[0], btn.alloc_word("p1_x", b), btn.alloc_word("p1_y", b))
    p2 = (btn.alloc_word("p2_i", 1)[0], btn.alloc_word("p2_x", b), btn.alloc_word("p2_y", b))
    p3 = (btn.alloc_word("p3_i", 1)[0], btn.alloc_word("p3_x", b), btn.alloc_word("p3_y", b))
    add_point_valid(btn, *p1, curve, allow_infinity=True, label="v1")
    add_point_valid(btn, *p2, curve, allow_infinity=True, label="v2")
    add_point_valid(btn, *p3, curve, allow_infinity=True, label="v3")
    add_point_add(btn, p1, p2, p3, curve)

    G = (1, 2)
    G2 = curve.add(G, G)
    neg_G = (1, curve.p - 2)
    assert curve.add(G, neg_G) is None

    cases = [
        ("sigma1: O + G = G", None, G, G),
        ("sigma2: G + O = G", G, None, G),
        ("sigma3: G + (-G) = O", G, neg_G, None),
        ("sigma4: G + 2G = 3G", G, G2, curve.add(G, G2)),
        ("sigma5: G + G = 2G", G, G, G2),
    ]
    for name, pt1, pt2, pt3 in cases:
        fixed = {
            **_fix_point(p1, pt1, b),
            **_fix_point(p2, pt2, b),
            **_fix_point(p3, pt3, b),
        }
        assert contract(btn, fixed) == 1, f"Parsimony failed for {name}"
        # Wrong output must give 0
        bad_pt3 = None if pt3 is not None else G
        fixed_bad = {
            **_fix_point(p1, pt1, b),
            **_fix_point(p2, pt2, b),
            **_fix_point(p3, bad_pt3, b),
        }
        assert contract(btn, fixed_bad) == 0, f"Soundness failed for {name}"


def _solve_linear_dep_mod_r(rows: list[list[int]], r: int) -> list[int] | None:
    """Find a nonzero vector c in F_r^{len(rows)} such that sum_j c_j * rows[j] == 0 (mod r)."""
    num_rows = len(rows)
    num_cols = len(rows[0])
    # Transpose to num_cols x num_rows and row-reduce over F_r to find right nullspace.
    mat = [[rows[j][c] % r for j in range(num_rows)] for c in range(num_cols)]
    pivots: list[tuple[int, int]] = []
    cur_r = 0
    for col in range(num_rows):
        if cur_r >= num_cols:
            break
        piv = None
        for rr in range(cur_r, num_cols):
            if mat[rr][col] % r != 0:
                piv = rr
                break
        if piv is None:
            continue
        mat[cur_r], mat[piv] = mat[piv], mat[cur_r]
        inv = pow(mat[cur_r][col], -1, r)
        mat[cur_r] = [(v * inv) % r for v in mat[cur_r]]
        for rr in range(num_cols):
            if rr != cur_r and mat[rr][col] != 0:
                factor = mat[rr][col]
                mat[rr] = [(mat[rr][k] - factor * mat[cur_r][k]) % r for k in range(num_rows)]
        pivots.append((cur_r, col))
        cur_r += 1

    pivot_cols = {col for _, col in pivots}
    free_cols = [col for col in range(num_rows) if col not in pivot_cols]
    if not free_cols:
        return None
    free_c = free_cols[0]
    vec = [0] * num_rows
    vec[free_c] = 1
    for rr, pcol in pivots:
        vec[pcol] = (-mat[rr][free_c]) % r
    return vec


def test_section3_4_end_to_end_ecdl_via_btn():
    """Run the full 4-step Section 3.4 ECDL reduction using the Lemma 11 BTN."""
    curve = CURVE_7
    P = (1, 2)
    xi_true = 7
    Q = curve.mul(xi_true, P)

    m = 2
    s_prime = 17  # 2p=14 <= 17 <= 28=4p
    tau = 6
    rng = random.Random(42)

    # Enumerate non-identity points to build ground-truth F_i index for matrix columns
    all_pts = [curve.mul(k, P) for k in range(1, curve.r)]
    seed = [(rng.randrange(1, s_prime), rng.randrange(0, s_prime)) for _ in range(m)]

    factor_bases: list[list[tuple[int, int]]] = []
    for alpha_i, beta_i in seed:
        fb = [
            pt for pt in all_pts
            if ((alpha_i * encode_point_int(pt[0], pt[1]) + beta_i) % s_prime) < tau
        ]
        factor_bases.append(fb)

    N = sum(len(fb) for fb in factor_bases)
    assert N >= 2

    btn, R_pt, A_pts = build_decomposition_btn(curve, m, s_prime, tau, seed)
    stats = btn.stats()
    assert stats["edges"] > 0
    assert stats["max_degree"] > 0

    # Branch first on A_pts interface bits
    branch_order = [
        e for _, ax, ay in A_pts for e in (*ax, *ay)
    ]

    relations_uv: list[tuple[int, int]] = []
    rows: list[list[int]] = []
    col_offset = [0]
    for fb in factor_bases[:-1]:
        col_offset.append(col_offset[-1] + len(fb))
    fb_index = [{pt: idx for idx, pt in enumerate(fb)} for fb in factor_bases]

    attempts = 0
    while len(rows) < N + 1 and attempts < 40 * (N + 1):
        attempts += 1
        u = rng.randrange(0, curve.r)
        v = rng.randrange(0, curve.r)
        R = curve.add(curve.mul(u, P), curve.mul(v, Q))
        fixed_R = _fix_point(R_pt, R, curve.b_bits)
        w = find_witness(btn, fixed_R, branch_order=branch_order)
        if w is None:
            continue
        # Decode A_0, ..., A_{m-1}
        row = [0] * N
        decomposed_sum = None
        for i, (_, ax, ay) in enumerate(A_pts):
            xv = sum((w[e] << k) for k, e in enumerate(ax))
            yv = sum((w[e] << k) for k, e in enumerate(ay))
            pt = (xv, yv)
            assert pt in fb_index[i]
            decomposed_sum = curve.add(decomposed_sum, pt)
            row[col_offset[i] + fb_index[i][pt]] += 1
        assert decomposed_sum == R
        relations_uv.append((u, v))
        rows.append(row)

    assert len(rows) == N + 1
    coeffs = _solve_linear_dep_mod_r(rows, curve.r)
    assert coeffs is not None
    U = sum(c * u for c, (u, _) in zip(coeffs, relations_uv)) % curve.r
    V = sum(c * v for c, (_, v) in zip(coeffs, relations_uv)) % curve.r
    assert V != 0
    xi_recovered = (-U * pow(V, -1, curve.r)) % curve.r
    assert xi_recovered == xi_true
