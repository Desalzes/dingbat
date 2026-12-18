"""Sparse modular linear algebra (SGE + Wiedemann) and dense RREF comparator over F_n."""
from dataclasses import dataclass, field
import random

from src.solvers.incremental_rank import is_prime


@dataclass
class ModOpCounters:
    """Modular arithmetic operation counters over F_n."""

    mod_add: int = 0
    mod_mul: int = 0
    mod_inv: int = 0

    @property
    def total_mod_ops(self) -> int:
        return self.mod_add + self.mod_mul + self.mod_inv

    def copy(self) -> "ModOpCounters":
        return ModOpCounters(mod_add=self.mod_add, mod_mul=self.mod_mul, mod_inv=self.mod_inv)

    def to_dict(self) -> dict[str, int]:
        return {
            "mod_add": self.mod_add,
            "mod_mul": self.mod_mul,
            "mod_inv": self.mod_inv,
            "total_mod_ops": self.total_mod_ops,
        }


@dataclass(frozen=True)
class SparseSystem:
    """Sparse linear system A*x = b (mod modulus) represented as row dicts."""

    ncols: int
    modulus: int
    rows: tuple[tuple[dict[int, int], int], ...]

    @classmethod
    def from_rows(
        cls,
        ncols: int,
        modulus: int,
        rows: list[tuple[dict[int, int], int]],
    ) -> "SparseSystem":
        if ncols < 0:
            raise ValueError(f"expected nonnegative column count, got {ncols}")
        if not is_prime(modulus):
            raise ValueError(f"expected prime modulus, got {modulus}")
        normalized: list[tuple[dict[int, int], int]] = []
        for row_dict, rhs in rows:
            clean = {
                int(col): int(val) % modulus
                for col, val in row_dict.items()
                if int(val) % modulus != 0
            }
            for col in clean:
                if not 0 <= col < ncols:
                    raise ValueError(f"column index {col} out of range [0, {ncols})")
            normalized.append((clean, int(rhs) % modulus))
        return cls(ncols=ncols, modulus=modulus, rows=tuple(normalized))

    @property
    def nrows(self) -> int:
        return len(self.rows)

    @property
    def nnz(self) -> int:
        return sum(len(row) for row, _ in self.rows)


def verify_solution(system: SparseSystem, solution: list[int]) -> bool:
    """Return True iff len(solution) == ncols and A*solution == b (mod modulus)."""
    if len(solution) != system.ncols:
        return False
    mod = system.modulus
    for row, rhs in system.rows:
        acc = 0
        for col, coeff in row.items():
            acc = (acc + coeff * solution[col]) % mod
        if acc != rhs % mod:
            return False
    return True


def dense_rref_solve(system: SparseSystem) -> tuple[list[int], dict]:
    """Solve a full-rank sparse system using dense RREF with ModOpCounters."""
    ncols = system.ncols
    mod = system.modulus
    counters = ModOpCounters()
    if ncols == 0:
        for _, rhs in system.rows:
            if rhs % mod != 0:
                raise ValueError("inconsistent modular linear system")
        return [], {"solver": "dense_rref", "rank": 0, **counters.to_dict()}

    pivots: dict[int, list[int]] = {}
    pivot_rhs: dict[int, int] = {}

    for row_dict, rhs in system.rows:
        if not row_dict:
            if rhs % mod != 0:
                raise ValueError("inconsistent modular linear system")
            continue
        reduced = [0] * ncols
        for col, val in row_dict.items():
            reduced[col] = val % mod
        reduced_rhs = rhs % mod

        for col in sorted(pivots):
            factor = reduced[col]
            if factor:
                prow = pivots[col]
                for j in range(col, ncols):
                    reduced[j] = (reduced[j] - factor * prow[j]) % mod
                span = ncols - col
                counters.mod_mul += span + 1
                counters.mod_add += span + 1
                reduced_rhs = (reduced_rhs - factor * pivot_rhs[col]) % mod

        pivot_col = next((col for col, val in enumerate(reduced) if val), None)
        if pivot_col is None:
            if reduced_rhs != 0:
                raise ValueError("inconsistent modular linear system")
            continue

        inv = pow(reduced[pivot_col], -1, mod)
        counters.mod_inv += 1
        span = ncols - pivot_col
        counters.mod_mul += span + 1
        pivots[pivot_col] = [
            (reduced[j] * inv) % mod if j >= pivot_col else 0 for j in range(ncols)
        ]
        pivot_rhs[pivot_col] = (reduced_rhs * inv) % mod
        if len(pivots) == ncols:
            break

    if len(pivots) != ncols:
        raise ValueError(f"system is underdetermined: rank {len(pivots)} < {ncols}")

    solution = [0] * ncols
    for col in range(ncols - 1, -1, -1):
        prow = pivots[col]
        acc = pivot_rhs[col]
        for j in range(col + 1, ncols):
            if prow[j]:
                acc = (acc - prow[j] * solution[j]) % mod
                counters.mod_mul += 1
                counters.mod_add += 1
        solution[col] = acc

    if not verify_solution(system, solution):
        raise ValueError("inconsistent modular linear system")

    return solution, {"solver": "dense_rref", "rank": len(pivots), **counters.to_dict()}


@dataclass
class SgeReduction:
    """Result of Structured Gaussian Elimination on a SparseSystem."""

    original_ncols: int
    modulus: int
    core_system: SparseSystem
    core_cols: tuple[int, ...]
    solved: dict[int, int]
    elim_stack: list[tuple[int, dict[int, int], int, int]]
    counters: ModOpCounters
    stats: dict


def sge_reduce(system: SparseSystem, max_markowitz: int = 3) -> SgeReduction:
    """Reduce a sparse modular system via singleton peeling and bounded Markowitz pivots."""
    mod = system.modulus
    counters = ModOpCounters()
    active_rows: dict[int, tuple[dict[int, int], int]] = {}
    col_rows: dict[int, set[int]] = {col: set() for col in range(system.ncols)}

    next_row_id = 0
    for row_dict, rhs in system.rows:
        if not row_dict:
            if rhs % mod != 0:
                raise ValueError("inconsistent modular linear system")
            continue
        r_copy = dict(row_dict)
        active_rows[next_row_id] = (r_copy, rhs % mod)
        for col in r_copy:
            col_rows[col].add(next_row_id)
        next_row_id += 1

    solved: dict[int, int] = {}
    elim_stack: list[tuple[int, dict[int, int], int, int]] = []
    unit_eliminations = 0
    singleton_eliminations = 0
    markowitz_eliminations = 0

    def remove_row(rid: int) -> tuple[dict[int, int], int]:
        row_dict, rhs = active_rows.pop(rid)
        for c in row_dict:
            if c in col_rows:
                col_rows[c].discard(rid)
        return row_dict, rhs

    def substitute_solved(col: int, val: int) -> None:
        affected = list(col_rows.pop(col, ()))
        for rid in affected:
            row_dict, rhs = active_rows[rid]
            coeff = row_dict.pop(col)
            if val:
                rhs = (rhs - coeff * val) % mod
                counters.mod_mul += 1
                counters.mod_add += 1
            active_rows[rid] = (row_dict, rhs)

    progress = True
    while progress and active_rows:
        progress = False

        # 1. Clean empty rows and resolve weight-1 rows.
        for rid in list(active_rows):
            if rid not in active_rows:
                continue
            row_dict, rhs = active_rows[rid]
            if not row_dict:
                if rhs != 0:
                    raise ValueError("inconsistent modular linear system")
                active_rows.pop(rid)
                progress = True
            elif len(row_dict) == 1:
                col, coeff = next(iter(row_dict.items()))
                remove_row(rid)
                inv = pow(coeff, -1, mod)
                val = (rhs * inv) % mod
                counters.mod_inv += 1
                counters.mod_mul += 1
                if col in solved:
                    if solved[col] != val:
                        raise ValueError("inconsistent modular linear system")
                else:
                    solved[col] = val
                    substitute_solved(col, val)
                unit_eliminations += 1
                progress = True

        if progress:
            continue

        # 2. Peel singleton columns (appear in exactly one active row, 0 fill-in).
        singleton_col = next(
            (col for col, rids in col_rows.items() if len(rids) == 1),
            None,
        )
        if singleton_col is not None:
            rid = next(iter(col_rows[singleton_col]))
            row_dict, rhs = remove_row(rid)
            pivot_coeff = row_dict.pop(singleton_col)
            col_rows.pop(singleton_col, None)
            elim_stack.append((singleton_col, row_dict, rhs, pivot_coeff))
            singleton_eliminations += 1
            progress = True
            continue

        # 3. Bounded Markowitz pivot: pick (col, rid) with (w_c - 1)*(w_r - 1) <= max_markowitz.
        best: tuple[int, int, int, int] | None = None
        for col, rids in col_rows.items():
            wc = len(rids)
            if wc < 2:
                continue
            for rid in rids:
                wr = len(active_rows[rid][0])
                score = (wc - 1) * (wr - 1)
                if score <= max_markowitz:
                    cand = (score, wc, wr, col, rid)
                    if best is None or cand < best:
                        best = cand
        if best is not None:
            _, _, _, pivot_col, pivot_rid = best
            pivot_row, pivot_rhs = remove_row(pivot_rid)
            pivot_coeff = pivot_row.pop(pivot_col)
            inv_pivot = pow(pivot_coeff, -1, mod)
            counters.mod_inv += 1
            elim_stack.append((pivot_col, dict(pivot_row), pivot_rhs, pivot_coeff))

            targets = list(col_rows.pop(pivot_col, ()))
            for rid in targets:
                t_row, t_rhs = active_rows[rid]
                t_coeff = t_row.pop(pivot_col)
                scale = (t_coeff * inv_pivot) % mod
                counters.mod_mul += 1
                if pivot_rhs:
                    t_rhs = (t_rhs - scale * pivot_rhs) % mod
                    counters.mod_mul += 1
                    counters.mod_add += 1
                for j, p_val in pivot_row.items():
                    old_val = t_row.get(j, 0)
                    new_val = (old_val - scale * p_val) % mod
                    counters.mod_mul += 1
                    counters.mod_add += 1
                    if new_val:
                        if old_val == 0:
                            col_rows[j].add(rid)
                        t_row[j] = new_val
                    elif old_val != 0:
                        t_row.pop(j)
                        col_rows[j].discard(rid)
                active_rows[rid] = (t_row, t_rhs)
            markowitz_eliminations += 1
            progress = True

    core_cols = tuple(sorted(col for col, rids in col_rows.items() if rids))
    # Any remaining variable not in solved, elim_stack, or core_cols has zero column weight.
    eliminated_cols = set(solved) | {col for col, _, _, _ in elim_stack} | set(core_cols)
    if len(eliminated_cols) < system.ncols:
        missing = sorted(set(range(system.ncols)) - eliminated_cols)
        raise ValueError(f"system is underdetermined: zero-weight columns {missing[:5]}")

    col_map = {orig: idx for idx, orig in enumerate(core_cols)}
    core_rows = [
        ({col_map[c]: v for c, v in row_dict.items()}, rhs)
        for row_dict, rhs in active_rows.values()
        if row_dict
    ]
    core_system = SparseSystem.from_rows(len(core_cols), mod, core_rows)
    if core_system.nrows < core_system.ncols:
        raise ValueError(
            f"system is underdetermined in core: {core_system.nrows} < {core_system.ncols}"
        )

    stats = {
        "initial_nrows": system.nrows,
        "initial_ncols": system.ncols,
        "initial_nnz": system.nnz,
        "core_nrows": core_system.nrows,
        "core_ncols": core_system.ncols,
        "core_nnz": core_system.nnz,
        "unit_eliminations": unit_eliminations,
        "singleton_eliminations": singleton_eliminations,
        "markowitz_eliminations": markowitz_eliminations,
        "sge_mod_ops": counters.total_mod_ops,
    }
    return SgeReduction(
        original_ncols=system.ncols,
        modulus=mod,
        core_system=core_system,
        core_cols=core_cols,
        solved=solved,
        elim_stack=elim_stack,
        counters=counters,
        stats=stats,
    )


def back_substitute(
    reduction: SgeReduction,
    core_solution: list[int],
    counters: ModOpCounters,
) -> list[int]:
    """Reconstruct full solution from SGE solved values, stack, and core solution."""
    if len(core_solution) != len(reduction.core_cols):
        raise ValueError("core solution length mismatch")
    mod = reduction.modulus
    full: dict[int, int] = dict(reduction.solved)
    for col, val in zip(reduction.core_cols, core_solution):
        full[col] = val % mod

    for col, row_dict, rhs, pivot_coeff in reversed(reduction.elim_stack):
        acc = rhs
        for j, coeff in row_dict.items():
            acc = (acc - coeff * full[j]) % mod
            counters.mod_mul += 1
            counters.mod_add += 1
        inv = pow(pivot_coeff, -1, mod)
        counters.mod_inv += 1
        counters.mod_mul += 1
        full[col] = (acc * inv) % mod

    return [full[i] for i in range(reduction.original_ncols)]


def berlekamp_massey_mod(
    seq: list[int],
    modulus: int,
    counters: ModOpCounters,
) -> list[int]:
    """Compute minimal connection polynomial C(z) = [1, c_1, ..., c_L] over F_modulus."""
    p = modulus
    C = [1]
    B = [1]
    L = 0
    m = 1
    b = 1
    for n, s_n in enumerate(seq):
        d = s_n % p
        for i in range(1, L + 1):
            d = (d + C[i] * seq[n - i]) % p
            counters.mod_mul += 1
            counters.mod_add += 1
        if d == 0:
            m += 1
            continue
        T = list(C)
        coef = (d * pow(b, -1, p)) % p
        counters.mod_inv += 1
        counters.mod_mul += 1
        need = len(B) + m
        if len(C) < need:
            C.extend([0] * (need - len(C)))
        for i, b_val in enumerate(B):
            if b_val:
                C[i + m] = (C[i + m] - coef * b_val) % p
                counters.mod_mul += 1
                counters.mod_add += 1
        if 2 * L <= n:
            L = n + 1 - L
            B = T
            b = d
            m = 1
        else:
            m += 1
    return C[: L + 1]


def _matvec_sparse(
    rows: tuple[tuple[dict[int, int], int], ...],
    vec: list[int],
    mod: int,
    counters: ModOpCounters,
) -> list[int]:
    out = [0] * len(rows)
    for idx, (row, _) in enumerate(rows):
        acc = 0
        for col, coeff in row.items():
            acc = (acc + coeff * vec[col]) % mod
            counters.mod_mul += 1
            counters.mod_add += 1
        out[idx] = acc
    return out


def _matvec_transpose_sparse(
    rows: tuple[tuple[dict[int, int], int], ...],
    ncols: int,
    vec: list[int],
    mod: int,
    counters: ModOpCounters,
) -> list[int]:
    out = [0] * ncols
    for r_idx, (row, _) in enumerate(rows):
        vr = vec[r_idx]
        if vr == 0:
            continue
        for col, coeff in row.items():
            out[col] = (out[col] + coeff * vr) % mod
            counters.mod_mul += 1
            counters.mod_add += 1
    return out


def _krylov_solve_m(
    apply_m,
    v_vec: list[int],
    u_vec: list[int],
    k: int,
    mod: int,
    counters: ModOpCounters,
) -> tuple[list[int] | None, int]:
    """Run scalar Wiedemann Krylov + Berlekamp-Massey for M*y = v_vec."""
    seq: list[int] = []
    w_vec = list(v_vec)
    for t in range(2 * k):
        dot = 0
        for ui, wi in zip(u_vec, w_vec):
            dot = (dot + ui * wi) % mod
            counters.mod_mul += 1
            counters.mod_add += 1
        seq.append(dot)
        if t + 1 < 2 * k:
            w_vec = apply_m(w_vec)

    conn = berlekamp_massey_mod(seq, mod, counters)
    deg = len(conn) - 1
    if deg == 0 or conn[deg] == 0:
        return None, deg

    inv_neg_g0 = (-pow(conn[deg], -1, mod)) % mod
    counters.mod_inv += 1
    y_accum = [0] * k
    w_vec = list(v_vec)
    for j in range(1, deg + 1):
        gj = conn[deg - j]
        if gj:
            for idx in range(k):
                y_accum[idx] = (y_accum[idx] + gj * w_vec[idx]) % mod
                counters.mod_mul += 1
                counters.mod_add += 1
        if j < deg:
            w_vec = apply_m(w_vec)

    y_vec = [(val * inv_neg_g0) % mod for val in y_accum]
    counters.mod_mul += k
    return y_vec, deg


def wiedemann_solve(
    system: SparseSystem,
    seed: int = 20261117,
    max_attempts: int = 24,
    counters: ModOpCounters | None = None,
) -> tuple[list[int], dict]:
    """Solve full-column-rank sparse system A*x = b (mod p) via scalar Wiedemann."""
    k = system.ncols
    mod = system.modulus
    if counters is None:
        counters = ModOpCounters()

    if k == 0:
        for _, rhs in system.rows:
            if rhs % mod != 0:
                raise ValueError("inconsistent modular linear system")
        return [], {
            "solver": "pure_wiedemann",
            "attempts": 0,
            "retries": 0,
            "poly_degree": 0,
            **counters.to_dict(),
        }

    if system.nrows < k:
        raise ValueError(f"system is underdetermined: {system.nrows} < {k}")

    if all(rhs % mod == 0 for _, rhs in system.rows):
        return [0] * k, {
            "solver": "pure_wiedemann",
            "attempts": 0,
            "retries": 0,
            "poly_degree": 0,
            **counters.to_dict(),
        }

    rng = random.Random(seed)
    rows = system.rows
    rhs_vec = [rhs % mod for _, rhs in rows]
    is_square = system.nrows == k
    kernel_witnesses = 0

    for attempt in range(max_attempts):
        d_left = [rng.randrange(1, mod) for _ in range(system.nrows)]
        d_right = [rng.randrange(1, mod) for _ in range(k)]
        u_vec = [rng.randrange(mod) for _ in range(k)]
        if not any(u_vec):
            u_vec[0] = 1

        if is_square:
            v_vec = [(d_left[i] * rhs_vec[i]) % mod for i in range(k)]
            counters.mod_mul += k

            def apply_m(vec: list[int]) -> list[int]:
                scaled = [(d_right[j] * vec[j]) % mod for j in range(k)]
                counters.mod_mul += k
                prod = _matvec_sparse(rows, scaled, mod, counters)
                counters.mod_mul += k
                return [(d_left[i] * prod[i]) % mod for i in range(k)]
        else:
            dl_b = [(d_left[i] * rhs_vec[i]) % mod for i in range(system.nrows)]
            counters.mod_mul += system.nrows
            v_vec = _matvec_transpose_sparse(rows, k, dl_b, mod, counters)
            if not any(v_vec):
                continue

            def apply_m(vec: list[int]) -> list[int]:
                scaled = [(d_right[j] * vec[j]) % mod for j in range(k)]
                counters.mod_mul += k
                ax = _matvec_sparse(rows, scaled, mod, counters)
                dl_ax = [(d_left[i] * ax[i]) % mod for i in range(system.nrows)]
                counters.mod_mul += system.nrows
                return _matvec_transpose_sparse(rows, k, dl_ax, mod, counters)

        y_vec, deg = _krylov_solve_m(apply_m, v_vec, u_vec, k, mod, counters)
        if y_vec is None:
            continue

        x_cand = [(y_vec[idx] * d_right[idx]) % mod for idx in range(k)]
        counters.mod_mul += k
        if not verify_solution(system, x_cand):
            continue

        # If deg == k and g_0 != 0, Cayley-Hamilton guarantees M is invertible (full rank).
        # Otherwise check a random r_vec to detect a nonzero kernel vector of M.
        if deg < k:
            checks = 2 if mod < 1000 else 1
            rank_ok = True
            witness_found = False
            for _ in range(checks):
                r_vec = [rng.randrange(mod) for _ in range(k)]
                if not any(r_vec):
                    r_vec[0] = 1
                mr_vec = apply_m(r_vec)
                if not any(mr_vec):
                    witness_found = True
                    rank_ok = False
                    break
                y2, _ = _krylov_solve_m(apply_m, mr_vec, u_vec, k, mod, counters)
                if y2 is None or apply_m(y2) != mr_vec:
                    rank_ok = False
                    break
                if y2 != r_vec:
                    witness_found = True
                    rank_ok = False
                    break
            if witness_found:
                kernel_witnesses += 1
                if is_square or kernel_witnesses >= 2:
                    raise ValueError("system is underdetermined (rank-deficient core)")
            if not rank_ok:
                continue

        return x_cand, {
            "solver": "pure_wiedemann",
            "attempts": attempt + 1,
            "retries": attempt,
            "poly_degree": deg,
            **counters.to_dict(),
        }

    raise ValueError(f"Wiedemann failed to solve system after {max_attempts} attempts")


def sge_dense_solve(system: SparseSystem, max_markowitz: int = 3) -> tuple[list[int], dict]:
    """Solve sparse system by SGE reduction followed by dense RREF on the core."""
    reduction = sge_reduce(system, max_markowitz=max_markowitz)
    counters = reduction.counters.copy()
    core_sol, core_stats = dense_rref_solve(reduction.core_system)
    counters.mod_add += core_stats["mod_add"]
    counters.mod_mul += core_stats["mod_mul"]
    counters.mod_inv += core_stats["mod_inv"]
    solution = back_substitute(reduction, core_sol, counters)
    if not verify_solution(system, solution):
        raise ValueError("inconsistent modular linear system after SGE back-substitution")
    return solution, {
        "solver": "sge_dense",
        **reduction.stats,
        "core_mod_ops": core_stats["total_mod_ops"],
        "attempts": 1,
        "retries": 0,
        **counters.to_dict(),
    }


def sge_wiedemann_solve(
    system: SparseSystem,
    seed: int = 20261117,
    max_markowitz: int = 3,
    max_attempts: int = 24,
) -> tuple[list[int], dict]:
    """Solve sparse system by SGE reduction followed by scalar Wiedemann on the core."""
    reduction = sge_reduce(system, max_markowitz=max_markowitz)
    counters = reduction.counters.copy()
    core_counters = ModOpCounters()
    core_sol, core_stats = wiedemann_solve(
        reduction.core_system,
        seed=seed,
        max_attempts=max_attempts,
        counters=core_counters,
    )
    counters.mod_add += core_counters.mod_add
    counters.mod_mul += core_counters.mod_mul
    counters.mod_inv += core_counters.mod_inv
    solution = back_substitute(reduction, core_sol, counters)
    if not verify_solution(system, solution):
        raise ValueError("inconsistent modular linear system after SGE + Wiedemann")
    return solution, {
        "solver": "sge_wiedemann",
        **reduction.stats,
        "core_mod_ops": core_counters.total_mod_ops,
        "attempts": core_stats["attempts"],
        "retries": core_stats["retries"],
        "poly_degree": core_stats["poly_degree"],
        **counters.to_dict(),
    }
