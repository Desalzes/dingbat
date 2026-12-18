"""Unit and adversarial negative-control test suite for EF-003 Step 3a.

Covers:
  1. Exact rational symmetric linear algebra and Bunch-Kaufman pivoted LDL^T
     (including 0x0, 1x1, identity, rank-deficient PSD, pure 2x2 zero-diagonal
     [[0, 1], [1, 0]], multi-block indefinite matrices, and tamper detection).
  2. Exact rational Lemma 3.2 positive controls (tight saturation, rank-deficient PSD,
     indefinite 2x2 zero-diagonal Q, seeded exact rational stress suite).
  3. Rationalized small d = 6..12 Weil matrices mirroring weil_matrix.py and
     check1_planted.py (on-line simple, mixed multiplicities, planted off-line pairs,
     adversary lattice, all-doubled, all-off-line).
  4. Five explicit negative controls (all strictly rejected):
     (1) Non-PSD P with tiny negative eigenvalue -1/1000000.
     (2) n_pos(Q) > b exceeding positive-index budget by 1.
     (3) Mutated / inflated lower-bound claim (including check1_planted's broken bound).
     (4) Asymmetric input matrix (P or Q).
     (5) Planted off-line / all-doubled adversarial configuration violating an on-line
         simple-zero certificate claim.
  5. End-to-end cert-receipt/v1 emission and validation via node tools/research/cert-receipt.mjs
     (plus rejection of tampered receipts).
"""

from __future__ import annotations

import cmath
from fractions import Fraction
import json
import math
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

THIS_DIR = Path(__file__).resolve().parent
REPO_ROOT = THIS_DIR.parents[3]
CERT_RECEIPT_MJS = REPO_ROOT / "tools" / "research" / "cert-receipt.mjs"

if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from rational_linalg import (  # noqa: E402
    ZERO,
    LDLTFactorization,
    as_rational_matrix,
    exact_rank,
    frobenius_norm_sq,
    gram_matrix,
    identity_matrix,
    is_psd,
    is_symmetric,
    ldlt_factorize,
    mat_add,
    mat_mul,
    mat_scale,
    mat_sub,
    matrices_equal,
    rationalize_float,
    sylvester_inertia,
    to_fraction,
    trace,
    transpose,
    verify_ldlt_factorization,
    zero_matrix,
)
from verify_lemma32 import (  # noqa: E402
    NegativeControlRecord,
    build_cert_receipt,
    fraction_interval,
    run_builtin_exact_selfcheck,
    verify_lemma32,
    verify_weil_certificate,
    write_cert_receipt,
)


# ---------------------------------------------------------------------------
# Stdlib-only Weil taper formulas matching weil_matrix.py for small d = 6..12
# ---------------------------------------------------------------------------

TWO_PI = 2.0 * math.pi


def _sinc_c(z: complex) -> complex:
    if abs(z) < 1e-8:
        return 1.0 + 0.0j
    pz = math.pi * z
    return cmath.sin(pz) / pz


def _hann_ft_c(x: complex) -> complex:
    xp = -x if x.real < 0 else x
    if abs(xp) > 0.5:
        return _sinc_c(xp - 1.0) / (xp * (1.0 + xp))
    return _sinc_c(xp) / (1.0 - xp * xp)


def _phihat_c(z: complex, L: float, eta: float) -> complex:
    w = eta * L / 2.0
    c = (L - w) / 2.0
    first = 2.0 * c * _sinc_c(z * c / math.pi)
    return first * _hann_ft_c(z * w / TWO_PI)


def _taper_a(L: float, eta: float) -> float:
    return (1.0 - eta) + eta * (1.0 / 3.0 + 5.0 / (8.0 * math.pi * math.pi))


def build_rationalized_weil_world(
    T: float,
    t_vals: list[float],
    delta_vals: list[float],
    m_vals: list[int] | None = None,
    *,
    lam: float = 1.0,
    eta: float = 0.1,
    denom: int = 1000,
) -> dict[str, object]:
    """Construct an exact rationalized Weil world matching weil_matrix.py on window [T, 2T).

    Factor vectors Von and (Re Vp, Im Vp) are rationalized toward zero onto k / denom,
    preserving exact PSD of P, exact n_pos(Q) <= p, and ||v_on||_2^2 <= 1.
    """
    l_val = math.log(T / TWO_PI)
    L = lam * l_val
    d = int(math.floor(L * T / TWO_PI))
    alpha = [T + TWO_PI * k / L for k in range(d)]
    a_val = _taper_a(L, eta)
    inv_sqrt_norm = 1.0 / math.sqrt(a_val * L * L)
    d0 = math.sqrt(T)
    lo, hi = T - d0, 2.0 * T + d0

    mults = [1] * len(t_vals) if m_vals is None else list(m_vals)

    von_rows: list[list[Fraction]] = []
    von_weights: list[Fraction] = []
    vsimple_rows: list[list[Fraction]] = []
    u_rows: list[list[Fraction]] = []
    w_rows: list[list[Fraction]] = []
    off_weights: list[Fraction] = []

    s1 = 0
    s2 = 0
    p = 0
    nprime = 0

    for tj, dj, mj in zip(t_vals, delta_vals, mults):
        if not (lo <= tj < hi):
            continue
        if dj == 0.0:
            row = [
                rationalize_float(
                    _phihat_c(complex(tj - ak, 0.0), L, eta).real * inv_sqrt_norm,
                    toward_zero_denom=denom,
                )
                for ak in alpha
            ]
            von_rows.append(row)
            von_weights.append(Fraction(mj))
            nprime += mj
            if mj == 1:
                vsimple_rows.append(row)
                s1 += 1
            else:
                s2 += 1
        else:
            u_row: list[Fraction] = []
            w_row: list[Fraction] = []
            for ak in alpha:
                z = complex(tj - ak, -dj)
                val = _phihat_c(z, L, eta) * inv_sqrt_norm
                u_row.append(rationalize_float(val.real, toward_zero_denom=denom))
                w_row.append(rationalize_float(val.imag, toward_zero_denom=denom))
            u_rows.append(u_row)
            w_rows.append(w_row)
            off_weights.append(Fraction(mj))
            p += 1
            nprime += 2 * mj

    P = gram_matrix(von_rows, weights=von_weights, dim=d)
    P1 = gram_matrix(vsimple_rows, dim=d)
    Q_pos = gram_matrix(u_rows, weights=off_weights, dim=d)
    Q_neg = gram_matrix(w_rows, weights=off_weights, dim=d)
    Q = mat_scale(2, mat_sub(Q_pos, Q_neg))
    G = mat_add(P, Q)

    return {
        "d": d,
        "L": L,
        "lo": lo,
        "hi": hi,
        "P": P,
        "Q": Q,
        "P1": P1,
        "G": G,
        "s1": s1,
        "s2": s2,
        "p": p,
        "Nprime": Fraction(nprime),
    }


def _lattice_sites(T: float, lam: float = 1.0) -> list[float]:
    L = lam * math.log(T / TWO_PI)
    d0 = math.sqrt(T)
    lo, hi = T - d0, 2.0 * T + d0
    step = TWO_PI / L
    n_sites = int((hi - lo) / step)
    return [lo + j * step for j in range(n_sites)]


# ---------------------------------------------------------------------------
# 1. Exact rational linear algebra & Bunch-Kaufman LDL^T tests
# ---------------------------------------------------------------------------


class TestRationalLinalg(unittest.TestCase):
    def test_to_fraction_rejects_float_and_bool(self) -> None:
        self.assertEqual(to_fraction(3), Fraction(3))
        self.assertEqual(to_fraction("7/11"), Fraction(7, 11))
        self.assertEqual(to_fraction(Fraction(-5, 6)), Fraction(-5, 6))
        with self.assertRaises(TypeError):
            to_fraction(0.5)  # type: ignore[arg-type]
        with self.assertRaises(TypeError):
            to_fraction(True)  # type: ignore[arg-type]

    def test_empty_and_scalar_matrices(self) -> None:
        f0 = ldlt_factorize([])
        self.assertTrue(f0.residual_verified)
        self.assertEqual(f0.inertia, (0, 0, 0))
        self.assertEqual(f0.rank, 0)
        self.assertTrue(f0.is_psd)

        for val, expected in [
            (Fraction(5, 3), (1, 0, 0)),
            (ZERO, (0, 1, 0)),
            (Fraction(-1, 1_000_000), (0, 0, 1)),
        ]:
            fac = ldlt_factorize([[val]])
            self.assertTrue(fac.residual_verified)
            self.assertEqual(fac.inertia, expected)
            self.assertEqual(fac.rank, expected[0] + expected[2])

    def test_identity_and_zero_matrices(self) -> None:
        I5 = identity_matrix(5)
        fI = ldlt_factorize(I5)
        self.assertTrue(fI.residual_verified)
        self.assertEqual(fI.inertia, (5, 0, 0))
        self.assertEqual(fI.rank, 5)
        self.assertTrue(fI.is_psd)
        self.assertEqual(trace(I5), Fraction(5))
        self.assertEqual(frobenius_norm_sq(I5), Fraction(5))

        Z4 = zero_matrix(4)
        fZ = ldlt_factorize(Z4)
        self.assertTrue(fZ.residual_verified)
        self.assertEqual(fZ.inertia, (0, 4, 0))
        self.assertEqual(fZ.rank, 0)
        self.assertTrue(fZ.is_psd)

    def test_pure_2x2_zero_diagonal_pivot(self) -> None:
        # Must exercise a 2x2 Bunch-Kaufman pivot with det = -1 < 0 and inertia (1, 0, 1).
        A = as_rational_matrix([[0, 1], [1, 0]])
        fac = ldlt_factorize(A)
        self.assertTrue(fac.residual_verified)
        self.assertEqual(len(fac.blocks), 1)
        self.assertEqual(fac.blocks[0].size, 2)
        self.assertEqual(fac.inertia, (1, 0, 1))
        self.assertEqual(fac.rank, 2)
        self.assertFalse(fac.is_psd)

    def test_higher_dim_zero_diagonal_and_mixed_blocks(self) -> None:
        # 3x3 zero-diagonal matrix with det = 12 > 0, trace = 0 => inertia (1, 0, 2)
        A3 = as_rational_matrix([[0, 1, 2], [1, 0, 3], [2, 3, 0]])
        f3 = ldlt_factorize(A3)
        self.assertTrue(f3.residual_verified)
        self.assertEqual(f3.inertia, (1, 0, 2))
        self.assertEqual(f3.rank, 3)
        self.assertTrue(any(b.size == 2 for b in f3.blocks))

        # 5x5 matrix with a 2x2 zero-diagonal block, a 1x1 positive block, and a 2D nullspace
        A5 = as_rational_matrix([
            [0, 0, 0, 0, 0],
            [0, 0, 3, 0, 3],
            [0, 3, 0, 0, 0],
            [0, 0, 0, 5, 0],
            [0, 3, 0, 0, 0],
        ])
        f5 = ldlt_factorize(A5)
        self.assertTrue(f5.residual_verified)
        self.assertEqual(f5.inertia, (2, 2, 1))
        self.assertEqual(f5.rank, 3)

    def test_rank_deficient_psd_gram_matrix(self) -> None:
        V = as_rational_matrix([
            [1, 2, -1, 0, Fraction(1, 3)],
            [0, -1, 3, 2, Fraction(-2, 5)],
            [2, 3, 1, 2, Fraction(4, 15)],  # 2*row0 + row1 -> linearly dependent!
        ])
        P = gram_matrix(V)
        fac = ldlt_factorize(P)
        self.assertTrue(fac.residual_verified)
        self.assertEqual(fac.inertia, (2, 3, 0))
        self.assertEqual(fac.rank, 2)
        self.assertTrue(is_psd(P))
        self.assertEqual(exact_rank(P), 2)

    def test_verify_ldlt_detects_tampered_factor(self) -> None:
        A = as_rational_matrix([[2, 1, 0], [1, 3, 1], [0, 1, 2]])
        fac = ldlt_factorize(A)
        ok, errs = verify_ldlt_factorization(A, fac)
        self.assertTrue(ok)
        self.assertEqual(errs, [])

        # Tamper inertia claim
        tampered_inertia = LDLTFactorization(
            n=fac.n,
            perm=fac.perm,
            L=fac.L,
            D=fac.D,
            blocks=fac.blocks,
            n_pos=fac.n_pos - 1,
            n_zero=fac.n_zero + 1,
            n_neg=fac.n_neg,
            rank=fac.rank - 1,
            residual_verified=True,
        )
        ok2, errs2 = verify_ldlt_factorization(A, tampered_inertia)
        self.assertFalse(ok2)
        self.assertTrue(any("inertia mismatch" in e for e in errs2))

        # Tamper D entry
        D_bad = [list(row) for row in fac.D]
        D_bad[0][0] += Fraction(1, 1000)
        tampered_D = LDLTFactorization(
            n=fac.n,
            perm=fac.perm,
            L=fac.L,
            D=tuple(tuple(r) for r in D_bad),
            blocks=fac.blocks,
            n_pos=fac.n_pos,
            n_zero=fac.n_zero,
            n_neg=fac.n_neg,
            rank=fac.rank,
            residual_verified=True,
        )
        ok3, errs3 = verify_ldlt_factorization(A, tampered_D)
        self.assertFalse(ok3)
        self.assertTrue(any("residual mismatch" in e or "entries mismatch" in e for e in errs3))


# ---------------------------------------------------------------------------
# 2. Lemma 3.2 exact rational positive controls
# ---------------------------------------------------------------------------


class TestLemma32PositiveControls(unittest.TestCase):
    def test_identity_tight_saturation(self) -> None:
        # P = I_4, Q = 0, b = 0 => tr(P)=4, ||G||_F^2=4, rhs=2*4-4=4 == rank(P), slack=0.
        P = identity_matrix(4)
        Q = zero_matrix(4)
        res = verify_lemma32(P, Q, b=0)
        self.assertTrue(res.passed, res.failures)
        self.assertTrue(res.p_residual_verified)
        self.assertTrue(res.q_residual_verified)
        self.assertEqual(res.rank_p, 4)
        self.assertEqual(res.rhs, Fraction(4))
        self.assertEqual(res.slack, ZERO)

    def test_exact_saturation_with_Q_positive_eigenvalue_two(self) -> None:
        # P = diag(1, 1, 0, 0), Q = diag(0, 0, 2, 0), b = 1:
        # rhs = 2*2 + 4*2 - 4*1 - (1 + 1 + 4) = 4 + 8 - 4 - 6 = 2 == rank(P), slack = 0!
        P = as_rational_matrix([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]])
        Q = as_rational_matrix([[0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 2, 0], [0, 0, 0, 0]])
        res = verify_lemma32(P, Q, b=1)
        self.assertTrue(res.passed, res.failures)
        self.assertEqual(res.rank_p, 2)
        self.assertEqual(res.q_inertia, (1, 3, 0))
        self.assertEqual(res.rhs, Fraction(2))
        self.assertEqual(res.slack, ZERO)

    def test_2x2_zero_diagonal_Q_inside_lemma32(self) -> None:
        # P rank-1 PSD, Q = [[0, 1], [1, 0]] with inertia (1, 0, 1), b = 1.
        P = as_rational_matrix([[Fraction(1, 2), Fraction(1, 2)], [Fraction(1, 2), Fraction(1, 2)]])
        Q = as_rational_matrix([[0, 1], [1, 0]])
        res = verify_lemma32(P, Q, b=1)
        self.assertTrue(res.passed, res.failures)
        self.assertEqual(res.p_inertia, (1, 1, 0))
        self.assertEqual(res.q_inertia, (1, 0, 1))
        self.assertEqual(res.rank_p, 1)
        # tr(P)=1, tr(Q)=0, G=[[1/2, 3/2], [3/2, 1/2]], ||G||_F^2 = 1/4 + 9/4 + 9/4 + 1/4 = 5
        # rhs = 2*1 + 0 - 4 - 5 = -7 <= 1
        self.assertEqual(res.fro2_g, Fraction(5))
        self.assertEqual(res.rhs, Fraction(-7))
        self.assertEqual(res.slack, Fraction(8))

    def test_rank_deficient_psd_and_indefinite_Q_stress(self) -> None:
        rng = random.Random(20261213)
        min_slack: Fraction | None = None
        for _ in range(80):
            d = rng.randint(2, 7)
            r = rng.randint(0, d)
            b = rng.randint(0, d)

            # Build exact PSD P = A^T A of rank <= r
            A_rows = [
                [Fraction(rng.randint(-3, 3), rng.choice([1, 2, 3])) for _ in range(d)]
                for _ in range(r)
            ]
            P = gram_matrix(A_rows, dim=d)

            # Build exact Q = U^T diag(w+) U - W^T diag(w-) W with at most b positive terms
            n_pos_terms = rng.randint(0, b)
            n_neg_terms = rng.randint(0, d)
            U_rows = [
                [Fraction(rng.randint(-2, 2), rng.choice([1, 2])) for _ in range(d)]
                for _ in range(n_pos_terms)
            ]
            W_rows = [
                [Fraction(rng.randint(-2, 2), rng.choice([1, 2])) for _ in range(d)]
                for _ in range(n_neg_terms)
            ]
            Q = mat_sub(gram_matrix(U_rows, dim=d), gram_matrix(W_rows, dim=d))

            # Occasionally add a 2x2 zero-diagonal block if budget allows
            if b >= 1 and d >= 2 and n_pos_terms < b and rng.random() < 0.25:
                B2 = zero_matrix(d)
                B2[0][1] = Fraction(1, 2)
                B2[1][0] = Fraction(1, 2)
                Q = mat_add(Q, B2)

            res = verify_lemma32(P, Q, b=b)
            self.assertTrue(res.passed, f"Unexpected Lemma 3.2 failure: {res.failures}")
            self.assertTrue(res.p_residual_verified)
            self.assertTrue(res.q_residual_verified)
            self.assertGreaterEqual(res.slack, ZERO)
            if min_slack is None or res.slack < min_slack:
                min_slack = res.slack

        self.assertIsNotNone(min_slack)
        self.assertGreaterEqual(min_slack, ZERO)


# ---------------------------------------------------------------------------
# 3. Rationalized small d = 6..12 Weil-matrix positive controls
# ---------------------------------------------------------------------------


class TestRationalizedWeilMatrices(unittest.TestCase):
    def test_online_simple_lattice_d6_to_d12(self) -> None:
        # Windows producing d in {6, 7, 8, 10, 12}
        observed_dims: list[int] = []
        for T in (27.0, 30.0, 33.0, 36.0, 41.0):
            sites = _lattice_sites(T, lam=1.0)
            # Keep well-spaced subset inside [T, 2T) so certificates are positive and sharp
            t_vals = [s for s in sites if T <= s < 2.0 * T]
            d_vals = [0.0] * len(t_vals)
            world = build_rationalized_weil_world(T, t_vals, d_vals, denom=1000)
            dim = int(world["d"])
            observed_dims.append(dim)
            self.assertGreaterEqual(dim, 6)
            self.assertLessEqual(dim, 12)

            res = verify_weil_certificate(
                world["P"],
                world["Q"],
                s1=world["s1"],
                s2=world["s2"],
                p=world["p"],
                Nprime=world["Nprime"],
                P1=world["P1"],
            )
            self.assertTrue(res.passed, f"T={T}, d={dim}: {res.failures}")
            self.assertEqual(res.lemma32.q_inertia, (0, dim, 0))
            self.assertGreater(res.NEW, ZERO)
            self.assertGreater(res.simple_cert, ZERO)
            self.assertGreater(res.distinct_cert, ZERO)
            self.assertGreater(res.OLD, ZERO)

        self.assertEqual(observed_dims, [6, 7, 8, 10, 12])

    def test_planted_offline_pair_every_4th_d8_and_d12(self) -> None:
        # Mirrors check1_planted.py's pair_every_4th pattern at d = 8 and d = 12
        for T in (33.0, 41.0):
            sites = [s for s in _lattice_sites(T, lam=1.0) if T <= s < 2.0 * T]
            for delta0 in (0.01, 0.2):
                t_vals: list[float] = []
                d_vals: list[float] = []
                for idx, s in enumerate(sites):
                    if idx % 4 == 1:
                        continue
                    t_vals.append(s)
                    d_vals.append(delta0 if idx % 4 == 0 else 0.0)
                world = build_rationalized_weil_world(T, t_vals, d_vals, denom=2000)
                self.assertGreater(world["p"], 0)
                res = verify_weil_certificate(
                    world["P"],
                    world["Q"],
                    s1=world["s1"],
                    s2=world["s2"],
                    p=world["p"],
                    Nprime=world["Nprime"],
                    P1=world["P1"],
                )
                self.assertTrue(res.passed, f"T={T}, delta={delta0}: {res.failures}")
                self.assertLessEqual(res.lemma32.q_inertia[0], world["p"])

    def test_mixed_simple_double_and_offline_d10(self) -> None:
        # Mix of simple on-line (m=1), double on-line (m=2), and off-line pairs at d = 10
        T = 36.0
        sites = [s for s in _lattice_sites(T, lam=1.0) if T <= s < 2.0 * T]
        t_vals: list[float] = []
        d_vals: list[float] = []
        m_vals: list[int] = []
        for idx, s in enumerate(sites):
            mod = idx % 5
            if mod == 4:
                continue
            t_vals.append(s)
            if mod == 3:
                d_vals.append(0.08)
                m_vals.append(1)
            elif mod == 2:
                d_vals.append(0.0)
                m_vals.append(2)
            else:
                d_vals.append(0.0)
                m_vals.append(1)
        world = build_rationalized_weil_world(T, t_vals, d_vals, m_vals, denom=2000)
        self.assertEqual(world["d"], 10)
        self.assertGreater(world["s1"], 0)
        self.assertGreater(world["s2"], 0)
        self.assertGreater(world["p"], 0)

        res = verify_weil_certificate(
            world["P"],
            world["Q"],
            s1=world["s1"],
            s2=world["s2"],
            p=world["p"],
            Nprime=world["Nprime"],
            P1=world["P1"],
        )
        self.assertTrue(res.passed, res.failures)
        self.assertIsNotNone(res.lemma32_p1)
        self.assertTrue(res.lemma32_p1.passed)


# ---------------------------------------------------------------------------
# 4. Five explicit adversarial negative controls (all MUST be rejected)
# ---------------------------------------------------------------------------


class TestAdversarialNegativeControls(unittest.TestCase):
    def test_nc1_non_psd_P_tiny_negative_eigenvalue(self) -> None:
        # (a) Diagonal tiny negative eigenvalue -1/1000000
        P_diag = as_rational_matrix([
            [1, 0, 0],
            [0, 1, 0],
            [0, 0, Fraction(-1, 1_000_000)],
        ])
        Q_zero = zero_matrix(3)
        res1 = verify_lemma32(P_diag, Q_zero, b=0)
        self.assertFalse(res1.passed)
        self.assertTrue(any("P_not_psd" in f for f in res1.failures), res1.failures)

        # (b) Rotated rank-deficient PSD perturbed by (-1/1000000) u u^T
        v = [[Fraction(3, 5), Fraction(4, 5), ZERO]]
        u = [[Fraction(-4, 5), Fraction(3, 5), ZERO]]
        P_rot = mat_sub(gram_matrix(v, dim=3), mat_scale(Fraction(1, 1_000_000), gram_matrix(u, dim=3)))
        res2 = verify_lemma32(P_rot, Q_zero, b=0)
        self.assertFalse(res2.passed)
        self.assertEqual(res2.p_inertia, (1, 1, 1))
        self.assertTrue(any("P_not_psd" in f for f in res2.failures), res2.failures)

    def test_nc2_Q_positive_index_exceeds_b_by_one(self) -> None:
        # (a) 2x2 zero-diagonal Q has n_pos(Q) = 1 > b = 0
        P = identity_matrix(2)
        Q = as_rational_matrix([[0, 1], [1, 0]])
        res1 = verify_lemma32(P, Q, b=0)
        self.assertFalse(res1.passed)
        self.assertEqual(res1.q_inertia, (1, 0, 1))
        self.assertTrue(any("Q_positive_index_exceeds_budget" in f for f in res1.failures), res1.failures)

        # (b) 4x4 Q with n_pos(Q) = 2 > b = 1
        P4 = identity_matrix(4)
        Q4 = as_rational_matrix([
            [2, 0, 0, 0],
            [0, Fraction(1, 1000), 0, 0],
            [0, 0, -1, 0],
            [0, 0, 0, 0],
        ])
        res2 = verify_lemma32(P4, Q4, b=1)
        self.assertFalse(res2.passed)
        self.assertEqual(res2.q_inertia, (2, 1, 1))
        self.assertTrue(any("Q_positive_index_exceeds_budget" in f for f in res2.failures), res2.failures)

    def test_nc3_mutated_inflated_lower_bound_claim(self) -> None:
        # Mirrors check1_planted.py's broken-bound control: 2 * 3 * tr(G) - ||G||_F^2 > n_on_dist
        T = 33.0  # d = 8
        t_vals = [s for s in _lattice_sites(T, lam=1.0) if T <= s < 2.0 * T]
        world = build_rationalized_weil_world(T, t_vals, [0.0] * len(t_vals), denom=1000)
        tr_g = trace(world["G"])
        fro2_g = frobenius_norm_sq(world["G"])
        broken_bound = 2 * 3 * tr_g - fro2_g

        # Confirm the broken bound strictly exceeds the true on-line count and rank(P)
        self.assertGreater(broken_bound, Fraction(world["s1"]))

        res_l32 = verify_lemma32(world["P"], world["Q"], b=0, claimed_rank_lower_bound=broken_bound)
        self.assertFalse(res_l32.passed)
        self.assertTrue(
            any("claimed_rank_lower_bound_violated" in f for f in res_l32.failures),
            res_l32.failures,
        )

        res_weil = verify_weil_certificate(
            world["P"],
            world["Q"],
            s1=world["s1"],
            s2=0,
            p=0,
            Nprime=world["Nprime"],
            P1=world["P1"],
            claimed_new_lower_bound=broken_bound,
        )
        self.assertFalse(res_weil.passed)
        self.assertTrue(
            any("claimed_new_lower_bound_exceeds_n_on_dist" in f for f in res_weil.failures),
            res_weil.failures,
        )

    def test_nc4_asymmetric_input_matrix(self) -> None:
        P_asym = as_rational_matrix([
            [1, Fraction(1, 1_000_000), 0],
            [0, 1, 0],
            [0, 0, 1],
        ])
        Q_sym = zero_matrix(3)
        self.assertFalse(is_symmetric(P_asym))
        res_p = verify_lemma32(P_asym, Q_sym, b=0)
        self.assertFalse(res_p.passed)
        self.assertFalse(res_p.p_symmetric)
        self.assertTrue(any("P_not_symmetric" in f for f in res_p.failures), res_p.failures)

        P_sym = identity_matrix(3)
        Q_asym = as_rational_matrix([
            [0, 0, 0],
            [0, 0, Fraction(1, 100)],
            [0, Fraction(-1, 100), 0],
        ])
        res_q = verify_lemma32(P_sym, Q_asym, b=1)
        self.assertFalse(res_q.passed)
        self.assertFalse(res_q.q_symmetric)
        self.assertTrue(any("Q_not_symmetric" in f for f in res_q.failures), res_q.failures)

    def test_nc5_planted_offline_and_all_doubled_violate_online_simple_claim(self) -> None:
        # (5a) Planted off-line configuration (p = 3 pairs at d = 8, off-grid by 1/4 step)
        # where each pair adds 1 positive and 1 negative direction: inertia(Q) = (3, 2, 3).
        T = 33.0
        L = math.log(T / TWO_PI)
        sites = [s for s in _lattice_sites(T, lam=1.0) if T <= s < 2.0 * T]
        off_t = [s + 0.25 * (TWO_PI / L) for s in sites[::3]]
        off_world = build_rationalized_weil_world(T, off_t, [0.25] * len(off_t), denom=1000)
        self.assertEqual(off_world["s1"], 0)
        self.assertEqual(off_world["p"], 3)
        self.assertEqual(sylvester_inertia(off_world["Q"]), (3, 2, 3))

        # Claiming G is purely on-line PSD fails because off-line -2 W^T W makes G indefinite
        res_fake_online = verify_lemma32(off_world["G"], zero_matrix(off_world["d"]), b=0)
        self.assertFalse(res_fake_online.passed)
        self.assertTrue(any("P_not_psd" in f for f in res_fake_online.failures), res_fake_online.failures)

        # Claiming b = 0 on (P, Q) fails because n_pos(Q) = 3 > 0
        res_zero_budget = verify_lemma32(off_world["P"], off_world["Q"], b=0)
        self.assertFalse(res_zero_budget.passed)
        self.assertTrue(
            any("Q_positive_index_exceeds_budget" in f for f in res_zero_budget.failures),
            res_zero_budget.failures,
        )

        # Claiming a positive simple-zero certificate on an all-off-line world fails
        res_off_claim = verify_weil_certificate(
            off_world["P"],
            off_world["Q"],
            s1=0,
            s2=0,
            p=off_world["p"],
            Nprime=off_world["Nprime"],
            P1=off_world["P1"],
            min_simple_cert_claim=Fraction(1, 10),
        )
        self.assertFalse(res_off_claim.passed)
        self.assertLessEqual(res_off_claim.simple_cert, ZERO)
        self.assertTrue(any("simple_cert_below_claim" in f for f in res_off_claim.failures), res_off_claim.failures)

        # (5b) Planted all-doubled configuration (m = 2) at d = 8 violating an on-line simple-zero claim
        dbl_world = build_rationalized_weil_world(
            T,
            sites,
            [0.0] * len(sites),
            [2] * len(sites),
            denom=1000,
        )
        self.assertEqual(dbl_world["s1"], 0)
        self.assertGreater(dbl_world["s2"], 0)

        # Truth holds: simple_cert <= 0 = s1
        res_dbl_truth = verify_weil_certificate(
            dbl_world["P"],
            dbl_world["Q"],
            s1=0,
            s2=dbl_world["s2"],
            p=0,
            Nprime=dbl_world["Nprime"],
            P1=dbl_world["P1"],
        )
        self.assertTrue(res_dbl_truth.passed, res_dbl_truth.failures)
        self.assertLessEqual(res_dbl_truth.simple_cert, ZERO)

        # Adversarial claim that this all-doubled matrix certifies >= 1/10 simple zeros MUST be rejected
        res_dbl_claim = verify_weil_certificate(
            dbl_world["P"],
            dbl_world["Q"],
            s1=0,
            s2=dbl_world["s2"],
            p=0,
            Nprime=dbl_world["Nprime"],
            P1=dbl_world["P1"],
            min_simple_cert_claim=Fraction(1, 10),
        )
        self.assertFalse(res_dbl_claim.passed)
        self.assertTrue(any("simple_cert_below_claim" in f for f in res_dbl_claim.failures), res_dbl_claim.failures)


# ---------------------------------------------------------------------------
# 5. cert-receipt/v1 emission and node validator integration
# ---------------------------------------------------------------------------


class TestCertReceiptIntegration(unittest.TestCase):
    def test_emit_and_validate_cert_receipt_with_node_validator(self) -> None:
        self.assertTrue(CERT_RECEIPT_MJS.is_file(), f"Missing validator: {CERT_RECEIPT_MJS}")

        pos, intervals, controls = run_builtin_exact_selfcheck()
        self.assertTrue(pos.passed)
        self.assertEqual(len(controls), 5)
        self.assertTrue(all(c.expected_rejected and c.observed_rejected for c in controls))

        receipt = build_cert_receipt(
            cert_id="EF-003-STEP3A-TEST",
            problem_id="EF-003",
            statement_summary=(
                "Exact rational Bunch-Kaufman LDL^T Sylvester inertia verification of "
                "Lemma 3.2 and Weil-matrix certificate bounds with zero-error residual checks."
            ),
            witness_summary=(
                f"Verified exact 7x7 Weil-type matrix with rank(P)={pos.lemma32.rank_p}, "
                f"NEW={pos.NEW}, simple_cert={pos.simple_cert}, 5/5 negative controls rejected."
            ),
            intervals=intervals,
            negative_controls=controls,
            replay_command="python3 -m unittest discover -s riemann-study/checks/weil_instrument/ef003_cert -v",
            replay_exit_code=0,
            repo_root=REPO_ROOT,
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            good_path = write_cert_receipt(receipt, Path(tmpdir) / "good_receipt.json")
            proc = subprocess.run(
                ["node", str(CERT_RECEIPT_MJS), str(good_path)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, f"Validator rejected valid receipt: {proc.stderr}")
            self.assertIn("OK: EF-003-STEP3A-TEST (EMPIRICAL_NUMERIC)", proc.stdout)

            # Negative control on receipt validator: inverted rational interval must fail
            bad_receipt = json.loads(good_path.read_text(encoding="utf-8"))
            bad_receipt["witness"]["intervals"].append(
                fraction_interval("inverted_control", Fraction(10, 1), Fraction(1, 1))
            )
            bad_path = write_cert_receipt(bad_receipt, Path(tmpdir) / "bad_interval.json")
            proc_bad = subprocess.run(
                ["node", str(CERT_RECEIPT_MJS), str(bad_path)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(proc_bad.returncode, 0)
            self.assertIn("inverted rational interval", proc_bad.stderr)

            # Negative control on receipt validator: failed negative control must fail
            bad_nc = json.loads(good_path.read_text(encoding="utf-8"))
            bad_nc["witness"]["negative_controls"][0]["observed_rejected"] = False
            bad_nc_path = write_cert_receipt(bad_nc, Path(tmpdir) / "bad_nc.json")
            proc_bad_nc = subprocess.run(
                ["node", str(CERT_RECEIPT_MJS), str(bad_nc_path)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(proc_bad_nc.returncode, 0)
            self.assertIn("failed negative control", proc_bad_nc.stderr)


if __name__ == "__main__":
    unittest.main()
