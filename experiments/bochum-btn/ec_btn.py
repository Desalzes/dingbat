"""Elliptic-curve point addition, hashed factor bases, and ECDL BTN (Section 3)."""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Sequence

from btn import BTN, bits_to_int, find_witness, int_to_bits
from gadgets import (
    add_const_bit,
    add_const_word,
    add_eq,
    add_gated_eq,
    add_lt_const,
    add_mod_add,
    add_mod_mul,
)


@dataclass(frozen=True)
class EllipticCurve:
    """Short Weierstrass curve y^2 = x^3 + a*x + b over F_p (p > 3) with prime order r."""

    p: int
    a: int
    b: int
    r: int

    @property
    def b_bits(self) -> int:
        return self.p.bit_length()

    def is_on_curve(self, pt: tuple[int, int] | None) -> bool:
        if pt is None:
            return True
        x, y = pt
        return (y * y - (x * x * x + self.a * x + self.b)) % self.p == 0

    def add(self, p1: tuple[int, int] | None, p2: tuple[int, int] | None) -> tuple[int, int] | None:
        if p1 is None:
            return p2
        if p2 is None:
            return p1
        x1, y1 = p1
        x2, y2 = p2
        p = self.p
        if x1 == x2:
            if (y1 + y2) % p == 0:
                return None
            lam = ((3 * x1 * x1 + self.a) * pow(2 * y1, -1, p)) % p
        else:
            lam = ((y2 - y1) * pow(x2 - x1, -1, p)) % p
        x3 = (lam * lam - x1 - x2) % p
        y3 = (lam * (x1 - x3) - y1) % p
        return (x3, y3)

    def mul(self, k: int, pt: tuple[int, int] | None) -> tuple[int, int] | None:
        k %= self.r
        res: tuple[int, int] | None = None
        cur = pt
        while k > 0:
            if k & 1:
                res = self.add(res, cur)
            cur = self.add(cur, cur)
            k >>= 1
        return res


def _add_bit_not(btn: BTN, in_bit: int, out_bit: int, label: str) -> None:
    btn.add_vertex(
        f"{label}_not",
        (in_bit, out_bit),
        lambda bits: 1 if bits[1] == (1 - bits[0]) else 0,
    )


def _add_bit_and(btn: BTN, a_bit: int, b_bit: int, out_bit: int, label: str) -> None:
    btn.add_vertex(
        f"{label}_and",
        (a_bit, b_bit, out_bit),
        lambda bits: 1 if bits[2] == (bits[0] & bits[1]) else 0,
    )


def _add_zero_test_mod(
    btn: BTN, a_edges: Sequence[int], q: int, label: str
) -> int:
    """Return bit edge zeta = [a == 0 mod q] using gated equality + inverse witness (parsimonious)."""
    d = len(a_edges)
    zeta = btn.alloc_edges(1)[0]
    e_edges = btn.alloc_edges(d)

    zero_word = btn.alloc_edges(d)
    add_const_word(btn, zero_word, 0, f"{label}_zero")

    one_minus_zeta = btn.alloc_edges(d)
    _add_bit_not(btn, zeta, one_minus_zeta[0], f"{label}_omz")
    add_const_word(btn, one_minus_zeta[1:], 0, f"{label}_omz_hi")

    # 1. zeta => (a = 0)  [equivalent to a * zeta = 0 mod q]
    add_gated_eq(btn, zeta, a_edges, zero_word, f"{label}_az")
    # 2. a * e = 1 - zeta (mod q)
    add_mod_mul(btn, a_edges, e_edges, one_minus_zeta, q, f"{label}_ae")
    # 3. zeta => (e = 0)  [equivalent to zeta * e = 0 mod q]
    add_gated_eq(btn, zeta, e_edges, zero_word, f"{label}_ze")
    return zeta


def add_point_valid(
    btn: BTN,
    iota: int,
    x_edges: Sequence[int],
    y_edges: Sequence[int],
    curve: EllipticCurve,
    allow_infinity: bool = True,
    label: str = "pt_valid",
) -> None:
    """Parsimoniously enforce (iota, x, y) is a valid point on `curve`."""
    p = curve.p
    d = len(x_edges)
    assert len(y_edges) == d
    add_lt_const(btn, x_edges, p, f"{label}_ltx")
    add_lt_const(btn, y_edges, p, f"{label}_lty")
    if not allow_infinity:
        add_const_bit(btn, iota, 0, f"{label}_no_inf")
    else:
        # If iota == 1 => x = 0 and y = 0
        zero_w = btn.alloc_edges(d)
        add_const_word(btn, zero_w, 0, f"{label}_z")
        add_gated_eq(btn, iota, x_edges, zero_w, f"{label}_ix0")
        add_gated_eq(btn, iota, y_edges, zero_w, f"{label}_iy0")

    # Compute y^2 and x^3 + a*x + b unconditionally, then gate equality on (1 - iota)
    y2 = btn.alloc_edges(d)
    x2 = btn.alloc_edges(d)
    x3 = btn.alloc_edges(d)
    ax = btn.alloc_edges(d)
    a_const = btn.alloc_edges(d)
    b_const = btn.alloc_edges(d)
    x3_ax = btn.alloc_edges(d)
    rhs = btn.alloc_edges(d)
    add_const_word(btn, a_const, curve.a % p, f"{label}_a")
    add_const_word(btn, b_const, curve.b % p, f"{label}_b")

    add_mod_mul(btn, y_edges, y_edges, y2, p, f"{label}_y2")
    add_mod_mul(btn, x_edges, x_edges, x2, p, f"{label}_x2")
    add_mod_mul(btn, x2, x_edges, x3, p, f"{label}_x3")
    add_mod_mul(btn, x_edges, (), ax, p, f"{label}_ax", const_y=curve.a % p)
    add_mod_add(btn, x3, ax, x3_ax, p, f"{label}_x3ax")
    add_mod_add(btn, x3_ax, b_const, rhs, p, f"{label}_rhs")

    if allow_infinity:
        not_iota = btn.alloc_edges(1)[0]
        _add_bit_not(btn, iota, not_iota, f"{label}_ni")
        add_gated_eq(btn, not_iota, y2, rhs, f"{label}_curve_eq")
    else:
        add_eq(btn, y2, rhs, f"{label}_curve_eq")


def add_point_add(
    btn: BTN,
    p1: tuple[int, Sequence[int], Sequence[int]],
    p2: tuple[int, Sequence[int], Sequence[int]],
    p3: tuple[int, Sequence[int], Sequence[int]],
    curve: EllipticCurve,
    label: str = "ec_add",
) -> None:
    """Parsimonious Corollary 2 encoding of P1 + P2 = P3 on `curve`."""
    p = curve.p
    iota1, x1, y1 = p1
    iota2, x2, y2 = p2
    iota3, x3, y3 = p3
    d = len(x1)

    # Zero tests: x1 - x2 == 0 and y1 + y2 == 0 (mod p)
    dx = btn.alloc_edges(d)
    dy_sum = btn.alloc_edges(d)
    add_mod_add(btn, x2, dx, x1, p, f"{label}_dx")  # x2 + dx = x1 => dx = x1 - x2
    add_mod_add(btn, y1, y2, dy_sum, p, f"{label}_ysum")
    zeta_x = _add_zero_test_mod(btn, dx, p, f"{label}_zx")
    zeta_y = _add_zero_test_mod(btn, dy_sum, p, f"{label}_zy")

    # Selectors sigma1..sigma5
    not_i1, not_i2, not_zx, not_zy = btn.alloc_edges(4)
    _add_bit_not(btn, iota1, not_i1, f"{label}_ni1")
    _add_bit_not(btn, iota2, not_i2, f"{label}_ni2")
    _add_bit_not(btn, zeta_x, not_zx, f"{label}_nzx")
    _add_bit_not(btn, zeta_y, not_zy, f"{label}_nzy")

    ni1_ni2 = btn.alloc_edges(1)[0]
    _add_bit_and(btn, not_i1, not_i2, ni1_ni2, f"{label}_ni12")

    sigma1 = iota1
    sigma2, sigma3, sigma4, sigma5 = btn.alloc_edges(4)
    _add_bit_and(btn, not_i1, iota2, sigma2, f"{label}_s2")
    zx_zy = btn.alloc_edges(1)[0]
    _add_bit_and(btn, zeta_x, zeta_y, zx_zy, f"{label}_zxzy")
    _add_bit_and(btn, ni1_ni2, zx_zy, sigma3, f"{label}_s3")
    _add_bit_and(btn, ni1_ni2, not_zx, sigma4, f"{label}_s4")
    zx_nzy = btn.alloc_edges(1)[0]
    _add_bit_and(btn, zeta_x, not_zy, zx_nzy, f"{label}_zxnzy")
    _add_bit_and(btn, ni1_ni2, zx_nzy, sigma5, f"{label}_s5")

    # sigma45 = sigma4 OR sigma5 (= ni1_ni2 & (not_zx | nzy) = 1 - sigma1 - sigma2 - sigma3)
    # Since sigma4 and sigma5 are mutually exclusive, sigma45 = sigma4 + sigma5.
    sigma45 = btn.alloc_edges(1)[0]
    btn.add_vertex(
        f"{label}_s45",
        (sigma4, sigma5, sigma45),
        lambda bits: 1 if bits[2] == (bits[0] | bits[1]) else 0,
    )

    # Case 1: sigma1 => P3 = P2
    add_gated_eq(btn, sigma1, [iota3], [iota2], f"{label}_c1_i")
    add_gated_eq(btn, sigma1, x3, x2, f"{label}_c1_x")
    add_gated_eq(btn, sigma1, y3, y2, f"{label}_c1_y")

    # Case 2: sigma2 => P3 = P1
    add_gated_eq(btn, sigma2, [iota3], [iota1], f"{label}_c2_i")
    add_gated_eq(btn, sigma2, x3, x1, f"{label}_c2_x")
    add_gated_eq(btn, sigma2, y3, y1, f"{label}_c2_y")

    # Case 3: sigma3 => P3 = O (iota3=1, x3=0, y3=0)
    one_b = btn.alloc_edges(1)[0]
    zero_b = btn.alloc_edges(1)[0]
    add_const_bit(btn, one_b, 1, f"{label}_one")
    add_const_bit(btn, zero_b, 0, f"{label}_zero_b")
    zero_w = btn.alloc_edges(d)
    add_const_word(btn, zero_w, 0, f"{label}_zero_w")
    add_gated_eq(btn, sigma3, [iota3], [one_b], f"{label}_c3_i")
    add_gated_eq(btn, sigma3, x3, zero_w, f"{label}_c3_x")
    add_gated_eq(btn, sigma3, y3, zero_w, f"{label}_c3_y")

    # Slope lambda for Cases 4 & 5
    lam = btn.alloc_edges(d)
    add_lt_const(btn, lam, p, f"{label}_lt_lam")
    # If sigma45 == 0 => lambda = 0
    not_s45 = btn.alloc_edges(1)[0]
    _add_bit_not(btn, sigma45, not_s45, f"{label}_ns45")
    add_gated_eq(btn, not_s45, lam, zero_w, f"{label}_lam0")
    # If sigma45 == 1 => iota3 = 0
    add_gated_eq(btn, sigma45, [iota3], [zero_b], f"{label}_s45_i3")

    # Case 4: lam * (x2 - x1) = y2 - y1
    x2_m_x1 = btn.alloc_edges(d)
    y2_m_y1 = btn.alloc_edges(d)
    lam_dx = btn.alloc_edges(d)
    add_mod_add(btn, x1, x2_m_x1, x2, p, f"{label}_x2mx1")
    add_mod_add(btn, y1, y2_m_y1, y2, p, f"{label}_y2my1")
    add_mod_mul(btn, lam, x2_m_x1, lam_dx, p, f"{label}_lam_dx")
    add_gated_eq(btn, sigma4, lam_dx, y2_m_y1, f"{label}_c4_slope")

    # Case 5: lam * (2*y1) = 3*x1^2 + a_E
    two_y1 = btn.alloc_edges(d)
    lam_2y1 = btn.alloc_edges(d)
    x1_sq = btn.alloc_edges(d)
    two_x1_sq = btn.alloc_edges(d)
    three_x1_sq = btn.alloc_edges(d)
    a_const = btn.alloc_edges(d)
    rhs_dbl = btn.alloc_edges(d)
    add_const_word(btn, a_const, curve.a % p, f"{label}_a")
    add_mod_add(btn, y1, y1, two_y1, p, f"{label}_2y1")
    add_mod_mul(btn, lam, two_y1, lam_2y1, p, f"{label}_lam2y1")
    add_mod_mul(btn, x1, x1, x1_sq, p, f"{label}_x1sq")
    add_mod_add(btn, x1_sq, x1_sq, two_x1_sq, p, f"{label}_2x1sq")
    add_mod_add(btn, two_x1_sq, x1_sq, three_x1_sq, p, f"{label}_3x1sq")
    add_mod_add(btn, three_x1_sq, a_const, rhs_dbl, p, f"{label}_rhsdbl")
    add_gated_eq(btn, sigma5, lam_2y1, rhs_dbl, f"{label}_c5_slope")

    # Shared (12): x3 = lam^2 - x1 - x2, y3 = lam*(x1 - x3) - y1
    lam2 = btn.alloc_edges(d)
    x1_p_x2 = btn.alloc_edges(d)
    x3_rhs = btn.alloc_edges(d)
    x1_m_x3 = btn.alloc_edges(d)
    lam_x1mx3 = btn.alloc_edges(d)
    y3_rhs = btn.alloc_edges(d)
    add_mod_mul(btn, lam, lam, lam2, p, f"{label}_lam2")
    add_mod_add(btn, x1, x2, x1_p_x2, p, f"{label}_x1px2")
    add_mod_add(btn, x3_rhs, x1_p_x2, lam2, p, f"{label}_x3rhs")
    add_mod_add(btn, x3, x1_m_x3, x1, p, f"{label}_x1mx3")
    add_mod_mul(btn, lam, x1_m_x3, lam_x1mx3, p, f"{label}_lamx1mx3")
    add_mod_add(btn, y3_rhs, y1, lam_x1mx3, p, f"{label}_y3rhs")

    add_gated_eq(btn, sigma45, x3, x3_rhs, f"{label}_s45_x3")
    add_gated_eq(btn, sigma45, y3, y3_rhs, f"{label}_s45_y3")


def encode_point_int(x: int, y: int) -> int:
    """Section 3.2: enc(A) = 2*x + (y mod 2)."""
    return 2 * x + (y & 1)


def add_factor_base_check(
    btn: BTN,
    x_edges: Sequence[int],
    y_edges: Sequence[int],
    alpha: int,
    beta: int,
    s_prime: int,
    tau: int,
    label: str = "fb",
) -> None:
    """Enforce H_i(enc(A)) < tau where H_i(z) = (alpha*z + beta) mod s_prime."""
    d_s = s_prime.bit_length()
    # enc(A) = (y[0], x[0], ..., x[b-1]) padded with 0s to d_s bits
    z_edges = [y_edges[0], *x_edges]
    if len(z_edges) < d_s:
        pad = btn.alloc_edges(d_s - len(z_edges))
        add_const_word(btn, pad, 0, f"{label}_zpad")
        z_edges.extend(pad)
    elif len(z_edges) > d_s:
        # High bits must be 0 if enc(A) < 2p <= s < 2^{d_s}
        for k_idx, e in enumerate(z_edges[d_s:]):
            add_const_bit(btn, e, 0, f"{label}_zhi{k_idx}")
        z_edges = z_edges[:d_s]

    beta_w = btn.alloc_edges(d_s)
    az_w = btn.alloc_edges(d_s)
    h_w = btn.alloc_edges(d_s)
    add_const_word(btn, beta_w, beta % s_prime, f"{label}_beta")
    add_mod_mul(btn, z_edges, (), az_w, s_prime, f"{label}_az", const_y=alpha % s_prime)
    add_mod_add(btn, az_w, beta_w, h_w, s_prime, f"{label}_h")
    add_lt_const(btn, h_w, tau, f"{label}_tau")


def build_decomposition_btn(
    curve: EllipticCurve,
    m: int,
    s_prime: int,
    tau: int,
    seed: Sequence[tuple[int, int]],
) -> tuple[BTN, tuple[int, tuple[int, ...], tuple[int, ...]], list[tuple[int, tuple[int, ...], tuple[int, ...]]]]:
    """Build Lemma 11 BTN for A_1 + ... + A_m = R with A_i in F_i."""
    assert len(seed) == m
    b = curve.b_bits
    btn = BTN()

    # Target R (closure under add_point_add guarantees R and intermediate S_i are valid)
    r_iota = btn.alloc_word("R_iota", 1)[0]
    r_x = btn.alloc_word("R_x", b)
    r_y = btn.alloc_word("R_y", b)
    R_pt = (r_iota, r_x, r_y)

    A_pts: list[tuple[int, tuple[int, ...], tuple[int, ...]]] = []
    for i in range(m):
        ai = btn.alloc_word(f"A{i}_iota", 1)[0]
        ax = btn.alloc_word(f"A{i}_x", b)
        ay = btn.alloc_word(f"A{i}_y", b)
        add_point_valid(btn, ai, ax, ay, curve, allow_infinity=False, label=f"A{i}_valid")
        alpha_i, beta_i = seed[i]
        add_factor_base_check(btn, ax, ay, alpha_i, beta_i, s_prime, tau, label=f"A{i}_fb")
        A_pts.append((ai, ax, ay))

    # Sum A_0 + ... + A_{m-1} = R
    cur = A_pts[0]
    for i in range(1, m):
        if i == m - 1:
            nxt = R_pt
        else:
            ni = btn.alloc_edges(1)[0]
            nx = btn.alloc_edges(b)
            ny = btn.alloc_edges(b)
            nxt = (ni, nx, ny)
        add_point_add(btn, cur, A_pts[i], nxt, curve, label=f"sum_{i}")
        cur = nxt

    return btn, R_pt, A_pts
