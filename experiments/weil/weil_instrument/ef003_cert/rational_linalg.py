"""Exact rational symmetric linear algebra using Python stdlib Fraction only.

Provides exact symmetric matrix arithmetic, trace, squared Frobenius norm,
and exact Bunch-Kaufman pivoted block LDL^T congruence factorization:

    A = P^T L D L^T P

where P is a permutation matrix (P[i, perm[i]] = 1), L is unit lower triangular,
and D is symmetric block-diagonal with 1x1 and 2x2 diagonal blocks.
By Sylvester's law of inertia, inertia(A) == inertia(D) and rank(A) == n_pos + n_neg.
Every factorization is independently audited by reconstructing P^T L D L^T P
entrywise in exact rational arithmetic with zero allowed error.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
import math
from typing import Sequence

RationalLike = Fraction | int | str
Matrix = list[list[Fraction]]

# Complete Bunch-Kaufman threshold in (0, 1):
# alpha = 16/25 = 0.64 approx (1 + sqrt(17)) / 8.
# Whenever d_max < ALPHA * off_max, the chosen 2x2 pivot block E = [[a, b], [b, c]]
# satisfies |a*c| <= d_max^2 < ALPHA^2 * off_max^2 < b^2, so det(E) = a*c - b^2 < 0
# strictly, guaranteeing invertibility and exact inertia (1, 0, 1).
BUNCH_KAUFMAN_ALPHA = Fraction(16, 25)
ZERO = Fraction(0)
ONE = Fraction(1)


def to_fraction(value: RationalLike) -> Fraction:
    """Convert an exact rational value (Fraction, int, or rational string) to Fraction.

    Floats and booleans are explicitly rejected to prevent silent floating-point
    contamination inside exact verification paths.
    """
    if isinstance(value, bool):
        raise TypeError("bool is not a valid exact rational value")
    if isinstance(value, Fraction):
        return value
    if isinstance(value, int):
        return Fraction(value)
    if isinstance(value, str):
        return Fraction(value.strip())
    raise TypeError(f"Expected exact rational (Fraction, int, or str), got {type(value).__name__}")


def rationalize_float(
    x: float,
    *,
    max_denominator: int | None = None,
    toward_zero_denom: int | None = None,
) -> Fraction:
    """Explicit opt-in conversion from finite float to Fraction for test construction.

    If toward_zero_denom is provided, truncates toward zero onto the lattice k / D,
    guaranteeing |q| <= |x| componentwise (useful for preserving ||v||_2^2 <= 1).
    """
    if not isinstance(x, (int, float)) or isinstance(x, bool):
        raise TypeError(f"Expected real number, got {type(x).__name__}")
    if not math.isfinite(float(x)):
        raise ValueError(f"Cannot rationalize non-finite float: {x!r}")
    if toward_zero_denom is not None:
        if isinstance(toward_zero_denom, bool) or not isinstance(toward_zero_denom, int) or toward_zero_denom <= 0:
            raise ValueError("toward_zero_denom must be a positive integer")
        return Fraction(math.trunc(float(x) * toward_zero_denom), toward_zero_denom)
    q = Fraction(float(x))
    if max_denominator is not None:
        if isinstance(max_denominator, bool) or not isinstance(max_denominator, int) or max_denominator <= 0:
            raise ValueError("max_denominator must be a positive integer")
        return q.limit_denominator(max_denominator)
    return q


def as_rational_matrix(matrix: Sequence[Sequence[RationalLike]]) -> Matrix:
    """Convert a 2D sequence of exact rationals into a fresh list[list[Fraction]]."""
    if isinstance(matrix, (str, bytes)):
        raise TypeError("Matrix must be a 2D sequence, not a string or bytes")
    rows = list(matrix)
    if not rows:
        return []
    out: Matrix = []
    width: int | None = None
    for idx, row in enumerate(rows):
        if isinstance(row, (str, bytes)):
            raise TypeError(f"Matrix row {idx} must be a sequence, not string/bytes")
        r = [to_fraction(v) for v in row]
        if width is None:
            width = len(r)
        elif len(r) != width:
            raise ValueError(f"Ragged matrix: row 0 has length {width}, row {idx} has length {len(r)}")
        out.append(r)
    return out


def shape(A: Sequence[Sequence[Fraction]]) -> tuple[int, int]:
    """Return (nrows, ncols) of a rectangular matrix."""
    nrows = len(A)
    ncols = len(A[0]) if nrows > 0 else 0
    return (nrows, ncols)


def is_square(A: Sequence[Sequence[Fraction]]) -> bool:
    """Return True iff A is an n x n square matrix (including 0 x 0)."""
    nrows, ncols = shape(A)
    return nrows == ncols


def first_asymmetry(A: Sequence[Sequence[Fraction]]) -> tuple[int, int, Fraction, Fraction] | None:
    """Return the first (i, j, A[i][j], A[j][i]) where A[i][j] != A[j][i], or None if symmetric."""
    if not is_square(A):
        raise ValueError(f"Matrix is not square: shape={shape(A)}")
    n = len(A)
    for i in range(n):
        row_i = A[i]
        for j in range(i + 1, n):
            if row_i[j] != A[j][i]:
                return (i, j, row_i[j], A[j][i])
    return None


def is_symmetric(A: Sequence[Sequence[Fraction]]) -> bool:
    """Return True iff A is square and A[i][j] == A[j][i] exactly for all i, j."""
    if not is_square(A):
        return False
    return first_asymmetry(A) is None


def zero_matrix(rows: int, cols: int | None = None) -> Matrix:
    """Return an all-zero rational matrix of size rows x cols."""
    c = rows if cols is None else cols
    if rows < 0 or c < 0:
        raise ValueError("Matrix dimensions must be non-negative")
    return [[ZERO for _ in range(c)] for _ in range(rows)]


def identity_matrix(n: int) -> Matrix:
    """Return the n x n exact rational identity matrix."""
    if n < 0:
        raise ValueError("Dimension must be non-negative")
    M = zero_matrix(n, n)
    for i in range(n):
        M[i][i] = ONE
    return M


def transpose(A: Sequence[Sequence[Fraction]]) -> Matrix:
    """Return the transpose of rectangular matrix A."""
    nrows, ncols = shape(A)
    if nrows == 0 or ncols == 0:
        return zero_matrix(ncols, nrows)
    return [[A[i][j] for i in range(nrows)] for j in range(ncols)]


def mat_add(A: Sequence[Sequence[Fraction]], B: Sequence[Sequence[Fraction]]) -> Matrix:
    """Exact entrywise matrix addition A + B."""
    if shape(A) != shape(B):
        raise ValueError(f"Shape mismatch in mat_add: {shape(A)} vs {shape(B)}")
    nrows, ncols = shape(A)
    return [[A[i][j] + B[i][j] for j in range(ncols)] for i in range(nrows)]


def mat_sub(A: Sequence[Sequence[Fraction]], B: Sequence[Sequence[Fraction]]) -> Matrix:
    """Exact entrywise matrix subtraction A - B."""
    if shape(A) != shape(B):
        raise ValueError(f"Shape mismatch in mat_sub: {shape(A)} vs {shape(B)}")
    nrows, ncols = shape(A)
    return [[A[i][j] - B[i][j] for j in range(ncols)] for i in range(nrows)]


def mat_scale(scalar: RationalLike, A: Sequence[Sequence[Fraction]]) -> Matrix:
    """Exact scalar multiplication c * A."""
    c = to_fraction(scalar)
    nrows, ncols = shape(A)
    return [[c * A[i][j] for j in range(ncols)] for i in range(nrows)]


def mat_mul(A: Sequence[Sequence[Fraction]], B: Sequence[Sequence[Fraction]]) -> Matrix:
    """Exact matrix multiplication A @ B."""
    m, k1 = shape(A)
    k2, n = shape(B)
    if k1 != k2:
        raise ValueError(f"Shape mismatch in mat_mul: {shape(A)} vs {shape(B)}")
    if m == 0 or n == 0:
        return zero_matrix(m, n)
    BT = transpose(B)
    out: Matrix = []
    for i in range(m):
        row_a = A[i]
        out_row: list[Fraction] = []
        for j in range(n):
            col_b = BT[j]
            acc = ZERO
            for t in range(k1):
                a_it = row_a[t]
                if a_it:
                    b_tj = col_b[t]
                    if b_tj:
                        acc += a_it * b_tj
            out_row.append(acc)
        out.append(out_row)
    return out


def matrices_equal(A: Sequence[Sequence[Fraction]], B: Sequence[Sequence[Fraction]]) -> bool:
    """Exact entrywise equality check."""
    if shape(A) != shape(B):
        return False
    nrows, ncols = shape(A)
    for i in range(nrows):
        for j in range(ncols):
            if A[i][j] != B[i][j]:
                return False
    return True


def trace(A: Sequence[Sequence[Fraction]]) -> Fraction:
    """Exact trace sum_i A[i][i] of a square matrix."""
    if not is_square(A):
        raise ValueError(f"trace requires a square matrix, got shape={shape(A)}")
    acc = ZERO
    for i in range(len(A)):
        acc += A[i][i]
    return acc


def frobenius_norm_sq(A: Sequence[Sequence[Fraction]]) -> Fraction:
    """Exact squared Frobenius norm ||A||_F^2 = sum_{i,j} A[i][j]^2."""
    acc = ZERO
    for row in A:
        for val in row:
            if val:
                acc += val * val
    return acc


def gram_matrix(
    V: Sequence[Sequence[RationalLike]],
    weights: Sequence[RationalLike] | None = None,
    *,
    dim: int | None = None,
) -> Matrix:
    """Compute exact weighted Gram matrix V^T diag(weights) V in Fraction arithmetic.

    V has shape (m, d) where each row is a vector in Q^d. If m == 0, dim must be
    supplied to return the d x d zero matrix.
    """
    rows = as_rational_matrix(V)
    m = len(rows)
    if m == 0:
        if dim is None:
            raise ValueError("dim must be provided when V has 0 rows")
        return zero_matrix(dim, dim)
    d = len(rows[0])
    if dim is not None and dim != d:
        raise ValueError(f"dim={dim} does not match V column count {d}")
    if weights is None:
        w = [ONE] * m
    else:
        w = [to_fraction(val) for val in weights]
        if len(w) != m:
            raise ValueError(f"weights length {len(w)} does not match V row count {m}")
    out = zero_matrix(d, d)
    for r in range(m):
        wr = w[r]
        if not wr:
            continue
        vr = rows[r]
        for i in range(d):
            vi = vr[i]
            if not vi:
                continue
            wvi = wr * vi
            out[i][i] += wvi * vi
            for j in range(i + 1, d):
                vj = vr[j]
                if vj:
                    val = wvi * vj
                    out[i][j] += val
                    out[j][i] += val
    return out


def permutation_matrix(perm: Sequence[int]) -> Matrix:
    """Construct permutation matrix P with (P x)_i = x_{perm[i]}, i.e. P[i][perm[i]] = 1."""
    n = len(perm)
    if sorted(perm) != list(range(n)):
        raise ValueError(f"Invalid permutation: {perm!r}")
    P = zero_matrix(n, n)
    for i, target in enumerate(perm):
        P[i][target] = ONE
    return P


@dataclass(frozen=True)
class PivotBlock:
    """One 1x1 or 2x2 diagonal block of D in A = P^T L D L^T P."""

    index: int
    size: int
    entries: tuple[tuple[Fraction, ...], ...]
    n_pos: int
    n_zero: int
    n_neg: int


@dataclass(frozen=True)
class LDLTFactorization:
    """Exact rational pivoted block LDL^T factorization A = P^T L D L^T P."""

    n: int
    perm: tuple[int, ...]
    L: tuple[tuple[Fraction, ...], ...]
    D: tuple[tuple[Fraction, ...], ...]
    blocks: tuple[PivotBlock, ...]
    n_pos: int
    n_zero: int
    n_neg: int
    rank: int
    residual_verified: bool

    @property
    def inertia(self) -> tuple[int, int, int]:
        return (self.n_pos, self.n_zero, self.n_neg)

    @property
    def is_psd(self) -> bool:
        return self.n_neg == 0

    @property
    def is_pd(self) -> bool:
        return self.n_neg == 0 and self.n_zero == 0


def _block_inertia_1x1(d: Fraction) -> tuple[int, int, int]:
    if d > ZERO:
        return (1, 0, 0)
    if d < ZERO:
        return (0, 0, 1)
    return (0, 1, 0)


def _block_inertia_2x2(a: Fraction, b: Fraction, c: Fraction) -> tuple[int, int, int]:
    """Exact Sylvester inertia of symmetric 2x2 block [[a, b], [b, c]]."""
    det = a * c - b * b
    tr = a + c
    if det < ZERO:
        return (1, 0, 1)
    if det > ZERO:
        if tr > ZERO:
            return (2, 0, 0)
        return (0, 0, 2)
    # det == 0: rank <= 1, eigenvalues are 0 and tr
    if tr > ZERO:
        return (1, 1, 0)
    if tr < ZERO:
        return (0, 1, 1)
    return (0, 2, 0)


def verify_ldlt_factorization(
    A: Sequence[Sequence[RationalLike]],
    factor: LDLTFactorization,
) -> tuple[bool, list[str]]:
    """Independently verify structural properties, inertia, and zero residual P^T L D L^T P == A."""
    errors: list[str] = []
    try:
        M = as_rational_matrix(A)
    except (TypeError, ValueError) as exc:
        return (False, [f"invalid matrix A: {exc}"])

    if not is_square(M):
        return (False, [f"matrix A is not square: shape={shape(M)}"])
    n = len(M)
    if factor.n != n:
        errors.append(f"dimension mismatch: factor.n={factor.n}, len(A)={n}")
        return (False, errors)

    asym = first_asymmetry(M)
    if asym is not None:
        i, j, aij, aji = asym
        errors.append(f"matrix A is not symmetric at ({i}, {j}): {aij} != {aji}")

    # 1. Permutation check
    if len(factor.perm) != n or sorted(factor.perm) != list(range(n)):
        errors.append(f"perm is not a valid bijection on 0..{n - 1}")
        return (False, errors)

    # 2. L unit lower triangular check
    if shape(factor.L) != (n, n):
        errors.append(f"L has wrong shape {shape(factor.L)}, expected ({n}, {n})")
        return (False, errors)
    for i in range(n):
        if factor.L[i][i] != ONE:
            errors.append(f"L[{i}][{i}] = {factor.L[i][i]} != 1")
            break
        for j in range(i + 1, n):
            if factor.L[i][j] != ZERO:
                errors.append(f"L[{i}][{j}] = {factor.L[i][j]} != 0 (not lower triangular)")
                break

    # 3. D symmetric block-diagonal check + independent inertia sum
    if shape(factor.D) != (n, n):
        errors.append(f"D has wrong shape {shape(factor.D)}, expected ({n}, {n})")
        return (False, errors)

    if not is_symmetric(factor.D):
        errors.append("D is not symmetric")

    covered_mask = [[False] * n for _ in range(n)]
    cursor = 0
    total_pos = 0
    total_zero = 0
    total_neg = 0

    for blk in factor.blocks:
        if blk.index != cursor:
            errors.append(f"block index mismatch: expected {cursor}, got {blk.index}")
            break
        if blk.size == 1:
            if cursor >= n:
                errors.append("block exceeds matrix dimension")
                break
            d00 = factor.D[cursor][cursor]
            if blk.entries != ((d00,),):
                errors.append(f"1x1 block entries mismatch at {cursor}")
            bp, bz, bn = _block_inertia_1x1(d00)
            if (bp, bz, bn) != (blk.n_pos, blk.n_zero, blk.n_neg):
                errors.append(f"1x1 block inertia mismatch at {cursor}")
            covered_mask[cursor][cursor] = True
            total_pos += bp
            total_zero += bz
            total_neg += bn
            cursor += 1
        elif blk.size == 2:
            if cursor + 1 >= n:
                errors.append("2x2 block exceeds matrix dimension")
                break
            a = factor.D[cursor][cursor]
            b = factor.D[cursor][cursor + 1]
            b2 = factor.D[cursor + 1][cursor]
            c = factor.D[cursor + 1][cursor + 1]
            if b != b2:
                errors.append(f"2x2 block at {cursor} is not symmetric")
            if blk.entries != ((a, b), (b2, c)):
                errors.append(f"2x2 block entries mismatch at {cursor}")
            bp, bz, bn = _block_inertia_2x2(a, b, c)
            if (bp, bz, bn) != (blk.n_pos, blk.n_zero, blk.n_neg):
                errors.append(f"2x2 block inertia mismatch at {cursor}")
            for di in (0, 1):
                for dj in (0, 1):
                    covered_mask[cursor + di][cursor + dj] = True
            total_pos += bp
            total_zero += bz
            total_neg += bn
            cursor += 2
        else:
            errors.append(f"invalid block size {blk.size} at {blk.index} (must be 1 or 2)")
            break

    if cursor != n:
        errors.append(f"blocks cover {cursor} indices, expected {n}")

    for i in range(n):
        for j in range(n):
            if not covered_mask[i][j] and factor.D[i][j] != ZERO:
                errors.append(f"D[{i}][{j}] = {factor.D[i][j]} is nonzero outside declared blocks")
                break

    if (total_pos, total_zero, total_neg) != (factor.n_pos, factor.n_zero, factor.n_neg):
        errors.append(
            f"inertia mismatch: blocks sum to {(total_pos, total_zero, total_neg)}, "
            f"factor claims {(factor.n_pos, factor.n_zero, factor.n_neg)}"
        )
    if factor.n_pos + factor.n_zero + factor.n_neg != n:
        errors.append("inertia components do not sum to matrix dimension")
    if factor.rank != total_pos + total_neg:
        errors.append(f"rank mismatch: expected {total_pos + total_neg}, got {factor.rank}")

    # 4. Independent exact reconstruction: P^T L D L^T P == A
    P = permutation_matrix(factor.perm)
    PT = transpose(P)
    LT = transpose(factor.L)
    LD = mat_mul(factor.L, factor.D)
    LDLT = mat_mul(LD, LT)
    reconstructed = mat_mul(mat_mul(PT, LDLT), P)

    for i in range(n):
        for j in range(n):
            if reconstructed[i][j] != M[i][j]:
                errors.append(
                    f"residual mismatch at ({i}, {j}): reconstructed={reconstructed[i][j]} != A={M[i][j]}"
                )
                return (False, errors)

    return (len(errors) == 0, errors)


def ldlt_factorize(
    A: Sequence[Sequence[RationalLike]],
    *,
    verify_residual: bool = True,
) -> LDLTFactorization:
    """Compute exact Bunch-Kaufman pivoted LDL^T congruence A = P^T L D L^T P.

    Works for every symmetric rational matrix A (positive definite, positive semidefinite,
    indefinite, zero-diagonal, rank-deficient, or 0x0). Raises ValueError if A is not
    square symmetric. If verify_residual is True (default), runs independent exact
    reconstruction P^T L D L^T P == A and raises RuntimeError on any discrepancy.
    """
    M = as_rational_matrix(A)
    if not is_square(M):
        raise ValueError(f"ldlt_factorize requires a square matrix, got shape={shape(M)}")
    asym = first_asymmetry(M)
    if asym is not None:
        i, j, aij, aji = asym
        raise ValueError(f"Matrix is not symmetric at ({i}, {j}): {aij} != {aji}")

    n = len(M)
    W: Matrix = [row[:] for row in M]
    L: Matrix = identity_matrix(n)
    D: Matrix = zero_matrix(n, n)
    perm: list[int] = list(range(n))
    blocks: list[PivotBlock] = []

    def symmetric_swap(k_bound: int, i: int, j: int) -> None:
        if i == j:
            return
        perm[i], perm[j] = perm[j], perm[i]
        # Swap rows i and j of W, then columns i and j of W
        W[i], W[j] = W[j], W[i]
        for row in W:
            row[i], row[j] = row[j], row[i]
        # Swap rows i and j of already-computed columns 0..k_bound-1 of L
        for col in range(k_bound):
            L[i][col], L[j][col] = L[j][col], L[i][col]

    n_pos = 0
    n_zero = 0
    n_neg = 0
    k = 0

    while k < n:
        # Search active trailing submatrix W[k:n, k:n]
        p_diag = k
        d_max = abs(W[k][k])
        for i in range(k + 1, n):
            val = abs(W[i][i])
            if val > d_max:
                d_max = val
                p_diag = i

        off_r = -1
        off_c = -1
        off_max = ZERO
        for i in range(k, n):
            row_i = W[i]
            for j in range(i + 1, n):
                val = abs(row_i[j])
                if val > off_max:
                    off_max = val
                    off_r = i
                    off_c = j

        # Case 1: Active trailing submatrix is identically zero
        if d_max == ZERO and off_max == ZERO:
            for idx in range(k, n):
                D[idx][idx] = ZERO
                blocks.append(
                    PivotBlock(
                        index=idx,
                        size=1,
                        entries=((ZERO,),),
                        n_pos=0,
                        n_zero=1,
                        n_neg=0,
                    )
                )
                n_zero += 1
            break

        # Case 2: 1x1 Bunch-Kaufman pivot
        if d_max >= BUNCH_KAUFMAN_ALPHA * off_max:
            symmetric_swap(k, k, p_diag)
            piv = W[k][k]
            D[k][k] = piv
            bp, bz, bn = _block_inertia_1x1(piv)
            blocks.append(
                PivotBlock(
                    index=k,
                    size=1,
                    entries=((piv,),),
                    n_pos=bp,
                    n_zero=bz,
                    n_neg=bn,
                )
            )
            n_pos += bp
            n_zero += bz
            n_neg += bn

            col0 = [W[i][k] for i in range(n)]
            for i in range(k + 1, n):
                li = col0[i] / piv
                L[i][k] = li
            for i in range(k + 1, n):
                li = L[i][k]
                if not li:
                    continue
                row_i = W[i]
                for j in range(i, n):
                    cj = col0[j]
                    if cj:
                        updated = row_i[j] - li * cj
                        row_i[j] = updated
                        if j != i:
                            W[j][i] = updated
            k += 1
            continue

        # Case 3: 2x2 Bunch-Kaufman pivot at (off_r, off_c) with k <= off_r < off_c < n.
        # Since off_c > off_r >= k, swapping (k, off_r) never moves off_c, and then
        # swapping (k + 1, off_c) never moves k.
        symmetric_swap(k, k, off_r)
        symmetric_swap(k, k + 1, off_c)

        a = W[k][k]
        b = W[k][k + 1]
        c = W[k + 1][k + 1]
        det = a * c - b * b
        if det == ZERO:
            raise RuntimeError("Unexpected singular 2x2 Bunch-Kaufman pivot")

        D[k][k] = a
        D[k][k + 1] = b
        D[k + 1][k] = b
        D[k + 1][k + 1] = c
        bp, bz, bn = _block_inertia_2x2(a, b, c)
        blocks.append(
            PivotBlock(
                index=k,
                size=2,
                entries=((a, b), (b, c)),
                n_pos=bp,
                n_zero=bz,
                n_neg=bn,
            )
        )
        n_pos += bp
        n_zero += bz
        n_neg += bn

        col0 = [W[i][k] for i in range(n)]
        col1 = [W[i][k + 1] for i in range(n)]
        for i in range(k + 2, n):
            b0 = col0[i]
            b1 = col1[i]
            l0 = (b0 * c - b1 * b) / det
            l1 = (-b0 * b + b1 * a) / det
            L[i][k] = l0
            L[i][k + 1] = l1

        for i in range(k + 2, n):
            l0 = L[i][k]
            l1 = L[i][k + 1]
            if not l0 and not l1:
                continue
            row_i = W[i]
            for j in range(i, n):
                delta = ZERO
                if l0 and col0[j]:
                    delta += l0 * col0[j]
                if l1 and col1[j]:
                    delta += l1 * col1[j]
                if delta:
                    updated = row_i[j] - delta
                    row_i[j] = updated
                    if j != i:
                        W[j][i] = updated
        k += 2

    factor = LDLTFactorization(
        n=n,
        perm=tuple(perm),
        L=tuple(tuple(row) for row in L),
        D=tuple(tuple(row) for row in D),
        blocks=tuple(blocks),
        n_pos=n_pos,
        n_zero=n_zero,
        n_neg=n_neg,
        rank=n_pos + n_neg,
        residual_verified=False,
    )

    if verify_residual:
        ok, errs = verify_ldlt_factorization(M, factor)
        if not ok:
            raise RuntimeError(f"LDL^T residual/structural verification failed: {errs}")
        factor = LDLTFactorization(
            n=factor.n,
            perm=factor.perm,
            L=factor.L,
            D=factor.D,
            blocks=factor.blocks,
            n_pos=factor.n_pos,
            n_zero=factor.n_zero,
            n_neg=factor.n_neg,
            rank=factor.rank,
            residual_verified=True,
        )

    return factor


def sylvester_inertia(A: Sequence[Sequence[RationalLike]]) -> tuple[int, int, int]:
    """Return exact Sylvester inertia (n_pos, n_zero, n_neg) of symmetric rational matrix A."""
    return ldlt_factorize(A, verify_residual=True).inertia


def exact_rank(A: Sequence[Sequence[RationalLike]]) -> int:
    """Return exact rank of symmetric rational matrix A via verified LDL^T inertia."""
    return ldlt_factorize(A, verify_residual=True).rank


def is_psd(A: Sequence[Sequence[RationalLike]]) -> bool:
    """Return True iff symmetric rational matrix A is positive semidefinite (n_neg == 0)."""
    return ldlt_factorize(A, verify_residual=True).is_psd
