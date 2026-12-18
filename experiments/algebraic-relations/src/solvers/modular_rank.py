"""Modular linear algebra and relation-rank validation over prime-order groups."""

from src.relations.two_point import polynomial_relations


def scalar_mul(curve, scalar, point):
    """Double-and-add scalar multiplication on a small Weierstrass curve."""
    if scalar < 0:
        raise ValueError("expected non-negative scalar")
    result = None
    addend = point
    k = scalar
    while k:
        if k & 1:
            result = curve.add(result, addend)
        addend = curve.add(addend, addend)
        k >>= 1
    return result


def rref_mod(rows, modulus, num_cols=None):
    """Return reduced row echelon form and pivot columns over F_modulus."""
    if modulus <= 1:
        raise ValueError("expected modulus > 1")
    if num_cols is None:
        num_cols = len(rows[0]) if rows else 0
    matrix = [[value % modulus for value in row] for row in rows]
    pivots = []
    row_idx = 0
    for col in range(num_cols):
        pivot = next((r for r in range(row_idx, len(matrix)) if matrix[r][col] != 0), None)
        if pivot is None:
            continue
        matrix[row_idx], matrix[pivot] = matrix[pivot], matrix[row_idx]
        inv = pow(matrix[row_idx][col], -1, modulus)
        matrix[row_idx] = [(val * inv) % modulus for val in matrix[row_idx]]
        for r in range(len(matrix)):
            if r != row_idx and matrix[r][col] != 0:
                factor = matrix[r][col]
                matrix[r] = [
                    (matrix[r][c] - factor * matrix[row_idx][c]) % modulus
                    for c in range(num_cols)
                ]
        pivots.append(col)
        row_idx += 1
    return matrix[:row_idx], pivots


def nullspace_basis_mod(rows, modulus, num_cols):
    """Return a basis for {x in F_modulus^num_cols : rows @ x == 0}."""
    rref, pivots = rref_mod(rows, modulus, num_cols)
    pivot_set = set(pivots)
    free_cols = [col for col in range(num_cols) if col not in pivot_set]
    basis = []
    for free in free_cols:
        vec = [0] * num_cols
        vec[free] = 1
        for r, pcol in enumerate(pivots):
            vec[pcol] = (-rref[r][free]) % modulus
        basis.append(vec)
    return basis


def recover_relative_logs(rows, modulus, num_cols):
    """Recover base logs normalized by d[0] = 1 when rank equals num_cols - 1."""
    if num_cols == 0:
        return None
    if num_cols == 1:
        rref, pivots = rref_mod(rows, modulus, 1)
        return [1] if not pivots else None
    basis = nullspace_basis_mod(rows, modulus, num_cols)
    if len(basis) != 1:
        return None
    vec = basis[0]
    if vec[0] % modulus == 0:
        return None
    inv0 = pow(vec[0], -1, modulus)
    return [(val * inv0) % modulus for val in vec]


def sparse_pair_to_dense(pair, representatives, base_index):
    """Convert a signed pair (P, Q) into a dense coefficient vector over base_index."""
    vec = [0] * len(base_index)
    for x, y in pair:
        idx = base_index[x]
        vec[idx] += 1 if (x, y) == representatives[x] else -1
    return vec


def canonical_sign(row):
    """Normalize a non-zero integer vector so its first non-zero entry is positive."""
    for val in row:
        if val != 0:
            return tuple(row) if val > 0 else tuple(-v for v in row)
    return tuple(row)


def pure_three_point_matrix(curve, representatives):
    """Collect pure internal 3-point base relations sum(c_i P_i) = O from S3 lifts."""
    base_xs = list(representatives)
    base_index = {x: idx for idx, x in enumerate(base_xs)}
    base_targets = [representatives[x] for x in base_xs]
    target_pairs, _ = polynomial_relations(curve, representatives, base_targets)
    raw_rows = []
    unique_rows = set()
    for target in base_targets:
        t_idx = base_index[target[0]]
        for pair in sorted(target_pairs[target]):
            vec = sparse_pair_to_dense(pair, representatives, base_index)
            vec[t_idx] -= 1
            raw_rows.append(tuple(vec))
            unique_rows.add(canonical_sign(vec))
    return raw_rows, sorted(unique_rows)


def collision_matrix(curve, representatives, canonical_targets):
    """Collect pure base relations from 2-point collisions on the same target sign class."""
    base_xs = list(representatives)
    base_index = {x: idx for idx, x in enumerate(base_xs)}
    target_pairs, _ = polynomial_relations(curve, representatives, canonical_targets)
    raw_rows = []
    unique_rows = set()
    for target in canonical_targets:
        pairs = sorted(target_pairs[target])
        if len(pairs) < 2:
            continue
        anchor = sparse_pair_to_dense(pairs[0], representatives, base_index)
        for pair in pairs[1:]:
            other = sparse_pair_to_dense(pair, representatives, base_index)
            diff = [a - b for a, b in zip(other, anchor)]
            raw_rows.append(tuple(diff))
            unique_rows.add(canonical_sign(diff))
    return raw_rows, sorted(unique_rows), target_pairs
