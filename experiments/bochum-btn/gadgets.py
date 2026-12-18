"""BTN gadgets: Lemma 2 (basic ops), Theorem 3 (two-stage FFT mul), Lemma 8 (mod arithmetic)."""

from __future__ import annotations

import math
from typing import Sequence

from btn import BTN, bits_to_int, int_to_bits, make_functional_propagator


def add_const_bit(btn: BTN, edge: int, val: int, label: str = "const") -> None:
    """Fix a single edge to `val` (0 or 1)."""
    v = val & 1
    btn.add_vertex(f"{label}={v}", (edge,), lambda bits, v=v: 1 if bits[0] == v else 0)


def add_const_word(btn: BTN, edges: Sequence[int], val: int, label: str = "const") -> None:
    """Fix a word of edges to `val`."""
    bits = int_to_bits(val, len(edges))
    for i, (e, b) in enumerate(zip(edges, bits)):
        add_const_bit(btn, e, b, f"{label}[{i}]")


def add_eq(btn: BTN, a_edges: Sequence[int], b_edges: Sequence[int], label: str = "eq") -> None:
    """Enforce a = b bit-by-bit."""
    assert len(a_edges) == len(b_edges)
    for i, (ea, eb) in enumerate(zip(a_edges, b_edges)):
        btn.add_vertex(f"{label}[{i}]", (ea, eb), lambda bits: 1 if bits[0] == bits[1] else 0)


def add_gated_eq(
    btn: BTN,
    sigma_edge: int,
    a_edges: Sequence[int],
    b_edges: Sequence[int],
    label: str = "gated_eq",
) -> None:
    """Enforce sigma => (a = b) using a binary equality tree for sigma (Lemma 2)."""
    d = len(a_edges)
    assert len(b_edges) == d
    if d == 0:
        return
    # Build a binary tree of equality vertices to fan out sigma to d copies.
    copies = [sigma_edge]
    while len(copies) < d:
        next_layer: list[int] = []
        for idx, s_e in enumerate(copies):
            if len(next_layer) + (len(copies) - idx) >= d:
                next_layer.append(s_e)
                continue
            s_l, s_r = btn.alloc_edges(2)
            btn.add_vertex(
                f"{label}_fanout_{len(copies)}_{idx}",
                (s_e, s_l, s_r),
                lambda bits: 1 if bits[0] == bits[1] == bits[2] else 0,
            )
            next_layer.extend((s_l, s_r))
        copies = next_layer
    for i, (s_i, ea, eb) in enumerate(zip(copies[:d], a_edges, b_edges)):
        btn.add_vertex(
            f"{label}[{i}]",
            (s_i, ea, eb),
            lambda bits: 1 if (bits[0] == 0 or bits[1] == bits[2]) else 0,
        )


def add_int_add(
    btn: BTN,
    a_edges: Sequence[int],
    b_edges: Sequence[int],
    z_edges: Sequence[int],
    label: str = "add",
) -> None:
    """Parsimonious d-bit integer addition a + b = z (z has d+1 bits, Lemma 2)."""
    d = len(a_edges)
    assert len(b_edges) == d
    assert len(z_edges) == d + 1
    carries = btn.alloc_edges(d - 1) if d > 1 else ()
    for i in range(d):
        cin = None if i == 0 else carries[i - 1]
        cout = z_edges[d] if i == d - 1 else carries[i]
        if cin is None:
            btn.add_vertex(
                f"{label}[{i}]",
                (a_edges[i], b_edges[i], z_edges[i], cout),
                lambda bits: 1 if bits[0] + bits[1] == bits[2] + 2 * bits[3] else 0,
            )
        else:
            btn.add_vertex(
                f"{label}[{i}]",
                (a_edges[i], b_edges[i], cin, z_edges[i], cout),
                lambda bits: 1 if bits[0] + bits[1] + bits[2] == bits[3] + 2 * bits[4] else 0,
            )


def add_lt_const(btn: BTN, a_edges: Sequence[int], bound: int, label: str = "lt_const") -> None:
    """Parsimoniously enforce a < bound for a d-bit word a (Lemma 2 ripple)."""
    d = len(a_edges)
    if bound <= 0:
        # Impossible: add contradicting vertex
        btn.add_vertex(f"{label}_false", (a_edges[0],), lambda _: 0)
        return
    if bound >= (1 << d):
        return  # Always true
    bound_bits = int_to_bits(bound, d)
    # Propagate lt_i = [a_{0..i} < bound_{0..i}] from LSB to MSB.
    if d == 1:
        # a_0 < bound_0 => bound_0 == 1 and a_0 == 0
        add_const_bit(btn, a_edges[0], 0, f"{label}_b0")
        return
    lt_edges = btn.alloc_edges(d - 1)
    for i in range(d):
        bi = bound_bits[i]
        if i == 0:
            # lt_0 = (a_0 < b_0)
            btn.add_vertex(
                f"{label}[0]",
                (a_edges[0], lt_edges[0]),
                lambda bits, bi=bi: 1 if bits[1] == (1 if bits[0] < bi else 0) else 0,
            )
        elif i < d - 1:
            btn.add_vertex(
                f"{label}[{i}]",
                (a_edges[i], lt_edges[i - 1], lt_edges[i]),
                lambda bits, bi=bi: 1
                if bits[2] == (1 if (bits[0] < bi or (bits[0] == bi and bits[1] == 1)) else 0)
                else 0,
            )
        else:
            # Final bit: must evaluate to lt_{d-1} = 1
            btn.add_vertex(
                f"{label}[{i}]",
                (a_edges[i], lt_edges[i - 1]),
                lambda bits, bi=bi: 1
                if (bits[0] < bi or (bits[0] == bi and bits[1] == 1))
                else 0,
            )


def mul_params(d: int) -> tuple[int, int, int, int, int, int]:
    """Compute (J, k, n, L, L1, L2) for Theorem 3 integer multiplication."""
    assert d >= 1
    J = 16
    while J * J < 64 * (d + 1):
        J *= 2
    k = J // 4
    n = math.ceil(d / k)
    mu = 1
    while (1 << mu) < 2 * n:
        mu += 1
    L = 1 << mu
    L1 = 1 << (mu // 2)
    L2 = 1 << ((mu + 1) // 2)
    return J, k, n, L, L1, L2


def add_int_mul(
    btn: BTN,
    a_edges: Sequence[int],
    b_edges: Sequence[int],
    z_edges: Sequence[int],
    label: str = "mul",
    const_b: int | None = None,
) -> dict[str, int]:
    """Parsimonious Theorem 3 integer multiplication ab = z (d-bit a,b -> 2d-bit z).

    If `const_b` is provided, `b_edges` is ignored and `DFT(const_b)` is folded into
    the pointwise product vertices, saving the forward transform of `b`.
    """
    d = len(a_edges)
    assert const_b is not None or len(b_edges) == d
    assert len(z_edges) == 2 * d
    J, k, n, L, L1, L2 = mul_params(d)
    M = (1 << J) + 1  # Ring Z/(2^J + 1)
    w_bits = J + 1
    omega = pow(2, (2 * J) // L, M)
    omega_inv = pow(omega, M - 2, M)  # Wait: M may not be prime! Use -omega^{L-1} or pow(2, ...).
    # In Z/(2^J + 1), 2^{2J} = 1, so omega^{-1} = omega^{L-1} mod M.
    omega_inv = pow(omega, L - 1, M)
    # L = 2^mu is a unit in Z/(2^J + 1): 2^{-1} = (M+1)//2 = 2^{J-1} + 1? No, 2 * (2^{J-1} + 1/2)?
    # 2 * (2^{J-1} + 1) = 2^J + 2 = 1 mod (2^J + 1)! Wait: 2^J = -1, so 2 * (-2^{J-1}) = -2^J = 1 mod M.
    # Equivalently pow(L, -1, M) works in Python 3.8+ for any coprime L, M!
    L_inv = pow(L, -1, M)

    def _split_limbs(word_edges: Sequence[int], total_limbs: int) -> list[tuple[int, ...]]:
        limbs: list[tuple[int, ...]] = []
        for i in range(total_limbs):
            start = i * k
            end = min(start + k, len(word_edges))
            if start < len(word_edges):
                limbs.append(tuple(word_edges[start:end]))
            else:
                limbs.append(())
        return limbs

    a_limbs = _split_limbs(a_edges, L)
    b_limbs = _split_limbs(b_edges, L) if const_b is None else []

    def _add_forward_dft(
        limbs: list[tuple[int, ...]], tag: str
    ) -> list[tuple[int, ...]]:
        # Stage 1: y[j2, t1] for j2 < L2, t1 < L1
        y_words: list[list[tuple[int, ...]]] = [
            [btn.alloc_edges(w_bits) for _ in range(L1)] for _ in range(L2)
        ]
        for j2 in range(L2):
            in_limbs_j2 = [limbs[L2 * j1 + j2] for j1 in range(L1)]
            in_edges = [e for lmb in in_limbs_j2 for e in lmb]
            out_edges = [e for t1 in range(L1) for e in y_words[j2][t1]]

            def _eval_s1(
                in_bits: tuple[int, ...],
                in_limbs_j2=in_limbs_j2,
                j2=j2,
            ) -> list[int]:
                vals: list[int] = []
                offset = 0
                for lmb in in_limbs_j2:
                    ln = len(lmb)
                    vals.append(bits_to_int(in_bits[offset : offset + ln]) if ln > 0 else 0)
                    offset += ln
                res: list[int] = []
                for t1 in range(L1):
                    s = 0
                    for j1 in range(L1):
                        s = (s + vals[j1] * pow(omega, L2 * j1 * t1, M)) % M
                    res.append((s * pow(omega, j2 * t1, M)) % M)
                return res

            def _pred_s1(bits: tuple[int, ...], n_in=len(in_edges), _eval=_eval_s1) -> int:
                expected = _eval(bits[:n_in])
                off = n_in
                for val in expected:
                    got = bits_to_int(bits[off : off + w_bits])
                    if got != val:
                        return 0
                    off += w_bits
                return 1

            def _func_s1(in_bits: tuple[int, ...], _eval=_eval_s1) -> tuple[int, ...]:
                out: list[int] = []
                for val in _eval(in_bits):
                    out.extend(int_to_bits(val, w_bits))
                return tuple(out)

            btn.add_vertex(
                f"{tag}_s1_{j2}",
                in_edges + out_edges,
                _pred_s1,
                make_functional_propagator(in_edges, out_edges, _func_s1),
            )

        # Stage 2: a_tilde[t1 + L1 * t2] for t1 < L1, t2 < L2
        tilde = [btn.alloc_edges(w_bits) for _ in range(L)]
        for t1 in range(L1):
            in_edges = [e for j2 in range(L2) for e in y_words[j2][t1]]
            out_edges = [e for t2 in range(L2) for e in tilde[t1 + L1 * t2]]

            def _eval_s2(in_bits: tuple[int, ...]) -> list[int]:
                y_vals = [
                    bits_to_int(in_bits[j2 * w_bits : (j2 + 1) * w_bits])
                    for j2 in range(L2)
                ]
                res: list[int] = []
                for t2 in range(L2):
                    s = 0
                    for j2 in range(L2):
                        s = (s + y_vals[j2] * pow(omega, L1 * j2 * t2, M)) % M
                    res.append(s)
                return res

            def _pred_s2(bits: tuple[int, ...], n_in=len(in_edges), _eval=_eval_s2) -> int:
                expected = _eval(bits[:n_in])
                off = n_in
                for val in expected:
                    if bits_to_int(bits[off : off + w_bits]) != val:
                        return 0
                    off += w_bits
                return 1

            def _func_s2(in_bits: tuple[int, ...], _eval=_eval_s2) -> tuple[int, ...]:
                out: list[int] = []
                for val in _eval(in_bits):
                    out.extend(int_to_bits(val, w_bits))
                return tuple(out)

            btn.add_vertex(
                f"{tag}_s2_{t1}",
                in_edges + out_edges,
                _pred_s2,
                make_functional_propagator(in_edges, out_edges, _func_s2),
            )
        return tilde

    a_tilde = _add_forward_dft(a_limbs, f"{label}_fwd_a")

    # Pointwise products
    c_tilde = [btn.alloc_edges(w_bits) for _ in range(L)]
    if const_b is not None:
        # Precompute DFT_omega(const_b)
        b_pad = [((const_b >> (i * k)) & ((1 << k) - 1)) if i < n else 0 for i in range(L)]
        b_tilde_const = [
            sum(b_pad[j] * pow(omega, j * t, M) for j in range(L)) % M
            for t in range(L)
        ]
        for t in range(L):
            in_e = list(a_tilde[t])
            out_e = list(c_tilde[t])
            bt = b_tilde_const[t]

            def _pred_prod_c(bits: tuple[int, ...], bt=bt) -> int:
                va = bits_to_int(bits[:w_bits])
                vc = bits_to_int(bits[w_bits:])
                if va >= M:
                    return 0
                return 1 if vc == (va * bt) % M else 0

            def _func_prod_c(in_bits: tuple[int, ...], bt=bt) -> tuple[int, ...]:
                va = bits_to_int(in_bits[:w_bits])
                return int_to_bits((va * bt) % M, w_bits)

            btn.add_vertex(
                f"{label}_prod_{t}",
                in_e + out_e,
                _pred_prod_c,
                make_functional_propagator(in_e, out_e, _func_prod_c),
            )
    else:
        b_tilde = _add_forward_dft(b_limbs, f"{label}_fwd_b")
        for t in range(L):
            in_e = list(a_tilde[t]) + list(b_tilde[t])
            out_e = list(c_tilde[t])

            def _pred_prod(bits: tuple[int, ...]) -> int:
                va = bits_to_int(bits[:w_bits])
                vb = bits_to_int(bits[w_bits : 2 * w_bits])
                vc = bits_to_int(bits[2 * w_bits :])
                if va >= M or vb >= M:
                    return 0
                return 1 if vc == (va * vb) % M else 0

            def _func_prod(in_bits: tuple[int, ...]) -> tuple[int, ...]:
                va = bits_to_int(in_bits[:w_bits])
                vb = bits_to_int(in_bits[w_bits:])
                return int_to_bits((va * vb) % M, w_bits)

            btn.add_vertex(
                f"{label}_prod_{t}",
                in_e + out_e,
                _pred_prod,
                make_functional_propagator(in_e, out_e, _func_prod),
            )

    # Inverse transform (omega_inv, scaled by L_inv) -> c[0..2n-2]
    inv_y = [[btn.alloc_edges(w_bits) for _ in range(L1)] for _ in range(L2)]
    for j2 in range(L2):
        in_edges = [e for j1 in range(L1) for e in c_tilde[L2 * j1 + j2]]
        out_edges = [e for t1 in range(L1) for e in inv_y[j2][t1]]

        def _eval_inv1(in_bits: tuple[int, ...], j2=j2) -> list[int]:
            vals = [
                bits_to_int(in_bits[j1 * w_bits : (j1 + 1) * w_bits])
                for j1 in range(L1)
            ]
            res: list[int] = []
            for t1 in range(L1):
                s = 0
                for j1 in range(L1):
                    s = (s + vals[j1] * pow(omega_inv, L2 * j1 * t1, M)) % M
                res.append((s * pow(omega_inv, j2 * t1, M)) % M)
            return res

        def _pred_inv1(bits: tuple[int, ...], n_in=len(in_edges), _eval=_eval_inv1) -> int:
            for idx, val in enumerate(_eval(bits[:n_in])):
                if bits_to_int(bits[n_in + idx * w_bits : n_in + (idx + 1) * w_bits]) != val:
                    return 0
            return 1

        def _func_inv1(in_bits: tuple[int, ...], _eval=_eval_inv1) -> tuple[int, ...]:
            out: list[int] = []
            for val in _eval(in_bits):
                out.extend(int_to_bits(val, w_bits))
            return tuple(out)

        btn.add_vertex(
            f"{label}_inv1_{j2}",
            in_edges + out_edges,
            _pred_inv1,
            make_functional_propagator(in_edges, out_edges, _func_inv1),
        )

    c_words = [btn.alloc_edges(w_bits) for _ in range(2 * n - 1)]
    for t1 in range(L1):
        in_edges = [e for j2 in range(L2) for e in inv_y[j2][t1]]
        out_indices = [t1 + L1 * t2 for t2 in range(L2)]
        active_out = [idx for idx in out_indices if idx < 2 * n - 1]
        out_edges = [e for idx in active_out for e in c_words[idx]]

        def _eval_inv2(in_bits: tuple[int, ...], out_indices=out_indices) -> list[int]:
            y_vals = [
                bits_to_int(in_bits[j2 * w_bits : (j2 + 1) * w_bits])
                for j2 in range(L2)
            ]
            res: list[int] = []
            for t2 in range(L2):
                s = 0
                for j2 in range(L2):
                    s = (s + y_vals[j2] * pow(omega_inv, L1 * j2 * t2, M)) % M
                res.append((s * L_inv) % M)
            return res

        def _pred_inv2(
            bits: tuple[int, ...],
            n_in=len(in_edges),
            out_indices=out_indices,
            _eval=_eval_inv2,
        ) -> int:
            vals = _eval(bits[:n_in])
            off = n_in
            for t2, idx in enumerate(out_indices):
                if idx < 2 * n - 1:
                    if bits_to_int(bits[off : off + w_bits]) != vals[t2]:
                        return 0
                    off += w_bits
                else:
                    if vals[t2] != 0:
                        return 0
            return 1

        def _func_inv2(
            in_bits: tuple[int, ...],
            out_indices=out_indices,
            _eval=_eval_inv2,
        ) -> tuple[int, ...]:
            vals = _eval(in_bits)
            out: list[int] = []
            for t2, idx in enumerate(out_indices):
                if idx < 2 * n - 1:
                    out.extend(int_to_bits(vals[t2], w_bits))
            return tuple(out)

        btn.add_vertex(
            f"{label}_inv2_{t1}",
            in_edges + out_edges,
            _pred_inv2,
            make_functional_propagator(in_edges, out_edges, _func_inv2),
        )

    # Carries: kappa[1..2n-1]
    z_limbs = _split_limbs(z_edges, 2 * n)
    kappas = [None] + [btn.alloc_edges(w_bits) for _ in range(2 * n - 1)] + [None]
    for ell in range(2 * n):
        c_e = list(c_words[ell]) if ell < 2 * n - 1 else []
        kin_e = list(kappas[ell]) if kappas[ell] is not None else []
        z_e = list(z_limbs[ell])
        kout_e = list(kappas[ell + 1]) if kappas[ell + 1] is not None else []
        in_e = c_e + kin_e
        out_e = z_e + kout_e
        n_c = len(c_e)
        n_kin = len(kin_e)
        n_z = len(z_e)

        def _pred_carry(
            bits: tuple[int, ...],
            n_c=n_c,
            n_kin=n_kin,
            n_z=n_z,
            has_kout=(kappas[ell + 1] is not None),
        ) -> int:
            c_val = bits_to_int(bits[:n_c]) if n_c > 0 else 0
            kin_val = bits_to_int(bits[n_c : n_c + n_kin]) if n_kin > 0 else 0
            z_val = bits_to_int(bits[n_c + n_kin : n_c + n_kin + n_z]) if n_z > 0 else 0
            kout_val = (
                bits_to_int(bits[n_c + n_kin + n_z :]) if has_kout else 0
            )
            if c_val >= M or kin_val >= M or kout_val >= M:
                return 0
            return 1 if (c_val + kin_val == z_val + (kout_val << k)) else 0

        def _func_carry(
            in_bits: tuple[int, ...],
            n_c=n_c,
            n_z=n_z,
            has_kout=(kappas[ell + 1] is not None),
        ) -> tuple[int, ...]:
            c_val = bits_to_int(in_bits[:n_c]) if n_c > 0 else 0
            kin_val = bits_to_int(in_bits[n_c:]) if len(in_bits) > n_c else 0
            tot = c_val + kin_val
            z_val = tot & ((1 << k) - 1)
            kout_val = tot >> k
            # If n_z < k, high bits of z_val must be 0; if they aren't, clamp/let pred reject.
            z_bits = int_to_bits(z_val & ((1 << n_z) - 1), n_z) if n_z > 0 else ()
            if has_kout:
                return z_bits + int_to_bits(kout_val % (1 << w_bits), w_bits)
            return z_bits

        btn.add_vertex(
            f"{label}_carry_{ell}",
            in_e + out_e,
            _pred_carry,
            make_functional_propagator(in_e, out_e, _func_carry),
        )

    return {"J": J, "k": k, "n": n, "L": L, "L1": L1, "L2": L2}


def add_mod_add(
    btn: BTN,
    x_edges: Sequence[int],
    y_edges: Sequence[int],
    z_edges: Sequence[int],
    q: int,
    label: str = "mod_add",
) -> None:
    """Parsimonious x + y = z (mod q) on canonical d-bit words (Lemma 8)."""
    d = len(x_edges)
    assert len(y_edges) == d and len(z_edges) == d
    add_lt_const(btn, x_edges, q, f"{label}_lt_x")
    add_lt_const(btn, y_edges, q, f"{label}_lt_y")
    add_lt_const(btn, z_edges, q, f"{label}_lt_z")

    beta = btn.alloc_edges(1)[0]
    s_edges = btn.alloc_edges(d + 1)
    # x + y = s (on d-bit x, y -> d+1-bit s)
    add_int_add(btn, x_edges, y_edges, s_edges, f"{label}_sum")

    # bq word of length d: bit i is (beta & q_i)
    q_bits = int_to_bits(q, d)
    bq_edges = btn.alloc_edges(d)
    for i, qb in enumerate(q_bits):
        if qb == 0:
            add_const_bit(btn, bq_edges[i], 0, f"{label}_bq0_{i}")
        else:
            btn.add_vertex(
                f"{label}_bq1_{i}",
                (beta, bq_edges[i]),
                lambda bits: 1 if bits[0] == bits[1] else 0,
            )
    add_int_add(btn, z_edges, bq_edges, s_edges, f"{label}_sub")


def add_mod_mul(
    btn: BTN,
    x_edges: Sequence[int],
    y_edges: Sequence[int],
    z_edges: Sequence[int],
    q: int,
    label: str = "mod_mul",
    const_y: int | None = None,
) -> None:
    """Parsimonious xy = z (mod q) on canonical d-bit words (Lemma 8)."""
    d = len(x_edges)
    assert const_y is not None or len(y_edges) == d
    assert len(z_edges) == d
    add_lt_const(btn, x_edges, q, f"{label}_lt_x")
    if const_y is None:
        add_lt_const(btn, y_edges, q, f"{label}_lt_y")
    else:
        assert 0 <= const_y < q
    add_lt_const(btn, z_edges, q, f"{label}_lt_z")

    theta_edges = btn.alloc_edges(d)
    xy_edges = btn.alloc_edges(2 * d)
    tq_edges = btn.alloc_edges(2 * d)
    add_int_mul(btn, x_edges, y_edges, xy_edges, f"{label}_xy", const_b=const_y)
    add_int_mul(btn, theta_edges, (), tq_edges, f"{label}_tq", const_b=q)

    # xy = tq + z (pad z to 2d bits, sum is 2d+1 bits with top bit 0)
    z_pad = list(z_edges) + list(btn.alloc_edges(d))
    add_const_word(btn, z_pad[d:], 0, f"{label}_zpad")
    top_carry = btn.alloc_edges(1)[0]
    add_const_bit(btn, top_carry, 0, f"{label}_top0")
    add_int_add(btn, tq_edges, z_pad, list(xy_edges) + [top_carry], f"{label}_eq")
    out_tz = tuple(theta_edges) + tuple(z_edges)
    if const_y is None:
        in_xy = tuple(x_edges) + tuple(y_edges)
        btn.aux_propagators.append(
            (
                in_xy,
                make_functional_propagator(
                    in_xy,
                    out_tz,
                    lambda ib, d=d, q=q: (
                        int_to_bits((bits_to_int(ib[:d]) * bits_to_int(ib[d:])) // q, d)
                        + int_to_bits((bits_to_int(ib[:d]) * bits_to_int(ib[d:])) % q, d)
                    ),
                ),
            )
        )
    else:
        in_x = tuple(x_edges)
        btn.aux_propagators.append(
            (
                in_x,
                make_functional_propagator(
                    in_x,
                    out_tz,
                    lambda ib, d=d, q=q, cy=const_y: (
                        int_to_bits((bits_to_int(ib) * cy) // q, d)
                        + int_to_bits((bits_to_int(ib) * cy) % q, d)
                    ),
                ),
            )
        )
