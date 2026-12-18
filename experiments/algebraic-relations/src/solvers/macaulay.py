"""Macaulay / XL and F4-style sparse-matrix Groebner solvers over F_p for AR-020."""
from dataclasses import dataclass
from itertools import combinations_with_replacement
from math import isqrt
import random
import time

from src.curve.ops import InstrumentedCurve, OpCounters
from src.curve.tiny import Curve
from src.relations.two_point import negate
from src.solvers.groebner import (
    Exponents,
    SparsePoly,
    _divides,
    _gm_update,
    _interreduce,
    _lcm_exp,
    cubic_roots_fp,
    fglm_grevlex_to_lex,
    grevlex_key,
    leading_term,
    make_monic,
    poly_mul_term,
    poly_reduce,
    poly_sub,
    s4_sym_target_poly,
    solve_lex_variety,
    sym_factor_base_polys,
)
from src.solvers.incremental_rank import IncrementalModularMatrix
from src.solvers.modular_rank import scalar_mul
from src.solvers.tensor_contraction import s4_sylvester_resultant


@dataclass(frozen=True)
class MacaulayResult:
    """Execution trace and reduced grevlex basis (or timeout state) of Macaulay/F4."""

    basis: list[SparsePoly]
    method: str
    timed_out: bool
    solving_degree: int
    steps: int
    s_polynomials: int
    discarded_pairs: int
    basis_size: int
    peak_matrix_rows: int
    peak_matrix_cols: int
    peak_matrix_nnz: int
    final_matrix_rows: int
    final_matrix_cols: int
    final_matrix_nnz: int
    op_counts: OpCounters
    elapsed_ns: int


def _monomials_of_degree_le(nvars: int, max_deg: int) -> list[Exponents]:
    """Generate all exponent tuples of total degree <= max_deg."""
    exps: list[Exponents] = []

    def rec(idx: int, rem: int, cur: list[int]) -> None:
        if idx == nvars - 1:
            for d in range(rem + 1):
                cur[idx] = d
                exps.append(tuple(cur))
            return
        for d in range(rem + 1):
            cur[idx] = d
            rec(idx + 1, rem - d, cur)

    if max_deg >= 0:
        rec(0, max_deg, [0] * nvars)
    return exps


def _shift_poly(poly: SparsePoly, shift: Exponents) -> SparsePoly:
    """Multiply polynomial by monomial x^shift (zero field operations)."""
    if all(s == 0 for s in shift):
        return dict(poly)
    return {tuple(a + b for a, b in zip(e, shift)): c for e, c in poly.items()}


def _make_monic_counted(poly: SparsePoly, key_fn, mod: int, counts: OpCounters) -> SparsePoly:
    if not poly:
        return {}
    lt = leading_term(poly, key_fn)
    lead = poly[lt]
    if lead == 1:
        return dict(poly)
    inv = pow(lead, -1, mod)
    counts.field_inv += 1
    if len(poly) > 1:
        counts.field_mul += len(poly) - 1
    out: SparsePoly = {}
    for exp, coef in poly.items():
        if exp == lt:
            out[exp] = 1
        else:
            out[exp] = (coef * inv) % mod
    return out


def _normalize_row(row: dict[int, int], lead_col: int, mod: int, counts: OpCounters) -> None:
    lead = row[lead_col]
    if lead == 1:
        return
    inv = pow(lead, -1, mod)
    counts.field_inv += 1
    if len(row) > 1:
        counts.field_mul += len(row) - 1
    for col in list(row):
        if col == lead_col:
            row[col] = 1
        else:
            row[col] = (row[col] * inv) % mod


def _eliminate_with_pivot(
    row: dict[int, int],
    piv_row: dict[int, int],
    col: int,
    mod: int,
    counts: OpCounters,
) -> None:
    """Eliminate ``col`` from ``row`` using monic ``piv_row`` (piv_row[col] == 1)."""
    factor = row.pop(col, 0)
    if not factor:
        return
    for pc, pv in piv_row.items():
        if pc == col:
            continue
        counts.field_mul += 1
        counts.field_add += 1
        nv = (row.get(pc, 0) - factor * pv) % mod
        if nv:
            row[pc] = nv
        else:
            row.pop(pc, None)


def _tail_reduce_row(
    row: dict[int, int],
    lead_col: int,
    pivots: dict[int, dict[int, int]],
    ncols: int,
    mod: int,
    counts: OpCounters,
) -> None:
    """Back-substitute every reducible column > lead_col in ``row`` using ``pivots``."""
    for col in range(lead_col + 1, ncols):
        if col in row and col in pivots:
            _eliminate_with_pivot(row, pivots[col], col, mod, counts)


def _row_to_poly(row: dict[int, int], cols: list[Exponents]) -> SparsePoly:
    return {cols[col]: coef for col, coef in row.items() if coef}


def _interreduce_counted(
    basis: list[SparsePoly], key_fn, mod: int, counts: OpCounters
) -> list[SparsePoly]:
    """Return minimal, tail-reduced monic Groebner basis with OpCounters accounting."""
    monics = [_make_monic_counted(g, key_fn, mod, counts) for g in basis if g]
    lts = [leading_term(g, key_fn) for g in monics]
    minimal: list[SparsePoly] = []
    minimal_lts: list[Exponents] = []
    for i, (lt_i, g_i) in enumerate(zip(lts, monics)):
        if any(_divides(lt_j, lt_i) and (lt_j != lt_i or j < i) for j, lt_j in enumerate(lts)):
            continue
        minimal.append(g_i)
        minimal_lts.append(lt_i)

    reduced_basis: list[SparsePoly] = []
    for i in range(len(minimal)):
        others = [(minimal_lts[j], minimal[j]) for j in range(len(minimal)) if j != i]
        rem, _, _ = poly_reduce(minimal[i], others, key_fn, mod, counts=counts)
        reduced_basis.append(_make_monic_counted(rem, key_fn, mod, counts))
    reduced_basis.sort(key=lambda g: key_fn(leading_term(g, key_fn)))
    return reduced_basis


def _verify_zero_dim_gb_grevlex(
    basis: list[SparsePoly],
    clean_gens: list[SparsePoly],
    mod: int,
    nvars: int,
    counts: OpCounters,
) -> tuple[bool, int, int]:
    """Verify whether a minimal tail-reduced grevlex basis is a zero-dimensional GB of <clean_gens>."""
    zero = (0,) * nvars
    if any(len(g) == 1 and zero in g for g in basis):
        return True, 0, 0

    lts = [leading_term(g, grevlex_key) for g in basis]
    pure_powers = [False] * nvars
    for lt in lts:
        nz = [i for i, v in enumerate(lt) if v > 0]
        if len(nz) == 1:
            pure_powers[nz[0]] = True
    if not all(pure_powers):
        return False, 0, 0

    basis_with_lts = list(zip(lts, basis))
    for gen in clean_gens:
        rem, _, _ = poly_reduce(gen, basis_with_lts, grevlex_key, mod, counts=counts)
        if rem:
            return False, 0, 0

    pairs: list[tuple[int, int]] = []
    built_lts: list[Exponents] = []
    discarded = 0
    for lt in lts:
        pairs, disc = _gm_update(built_lts, pairs, lt)
        discarded += disc
        built_lts.append(lt)

    checked = 0
    for i, j in pairs:
        checked += 1
        lt_i, lt_j = lts[i], lts[j]
        lcm_e = _lcm_exp(lt_i, lt_j)
        d1 = tuple(a - b for a, b in zip(lcm_e, lt_i))
        d2 = tuple(a - b for a, b in zip(lcm_e, lt_j))
        spoly = poly_sub(_shift_poly(basis[i], d1), _shift_poly(basis[j], d2), mod)
        if spoly:
            counts.field_add += len(spoly)
        rem, _, _ = poly_reduce(spoly, basis_with_lts, grevlex_key, mod, counts=counts)
        if rem:
            return False, checked, discarded
    return True, checked, discarded


def macaulay_xl_grevlex_basis(
    generators: list[SparsePoly],
    mod: int,
    nvars: int = 3,
    timeout_s: float = 5.0,
    max_degree: int | None = None,
) -> MacaulayResult:
    """Solve <generators> via degree-D Macaulay matrix RREF over F_mod in grevlex."""
    start_ns = time.perf_counter_ns()
    deadline = start_ns + int(timeout_s * 1_000_000_000)
    counts = OpCounters()

    clean_gens = [_make_monic_counted(g, grevlex_key, mod, counts) for g in generators if g]
    if not clean_gens:
        return MacaulayResult(
            basis=[],
            method="macaulay_xl",
            timed_out=False,
            solving_degree=0,
            steps=0,
            s_polynomials=0,
            discarded_pairs=0,
            basis_size=0,
            peak_matrix_rows=0,
            peak_matrix_cols=0,
            peak_matrix_nnz=0,
            final_matrix_rows=0,
            final_matrix_cols=0,
            final_matrix_nnz=0,
            op_counts=counts,
            elapsed_ns=time.perf_counter_ns() - start_ns,
        )

    gen_degs = [max(sum(e) for e in g) for g in clean_gens]
    deg = max(gen_degs)
    limit = max_degree if max_degree is not None else deg + 32
    shift_cache: dict[int, list[Exponents]] = {}

    peak_rows = peak_cols = peak_nnz = 0
    final_rows = final_cols = final_nnz = 0
    steps = total_spolys = total_discarded = 0

    while deg <= limit:
        if time.perf_counter_ns() > deadline:
            return MacaulayResult(
                basis=[],
                method="macaulay_xl",
                timed_out=True,
                solving_degree=deg,
                steps=steps,
                s_polynomials=total_spolys,
                discarded_pairs=total_discarded,
                basis_size=0,
                peak_matrix_rows=peak_rows,
                peak_matrix_cols=peak_cols,
                peak_matrix_nnz=peak_nnz,
                final_matrix_rows=final_rows,
                final_matrix_cols=final_cols,
                final_matrix_nnz=final_nnz,
                op_counts=counts,
                elapsed_ns=time.perf_counter_ns() - start_ns,
            )

        steps += 1
        shifted_polys: list[SparsePoly] = []
        monomials: set[Exponents] = set()
        for g, g_deg in zip(clean_gens, gen_degs):
            rem_deg = deg - g_deg
            if rem_deg < 0:
                continue
            if rem_deg not in shift_cache:
                shift_cache[rem_deg] = _monomials_of_degree_le(nvars, rem_deg)
            for s in shift_cache[rem_deg]:
                sp = _shift_poly(g, s)
                shifted_polys.append(sp)
                monomials.update(sp.keys())

        cols = sorted(monomials, key=grevlex_key, reverse=True)
        col_idx = {m: idx for idx, m in enumerate(cols)}
        ncols = len(cols)
        nrows = len(shifted_polys)
        nnz = sum(len(sp) for sp in shifted_polys)
        peak_rows = max(peak_rows, nrows)
        peak_cols = max(peak_cols, ncols)
        peak_nnz = max(peak_nnz, nnz)
        final_rows, final_cols, final_nnz = nrows, ncols, nnz

        # Sort rows by leading column (smallest col index = highest grevlex) then sparsity.
        encoded = [
            {col_idx[e]: c for e, c in sp.items()}
            for sp in shifted_polys
        ]
        encoded.sort(key=lambda r: (min(r), len(r)))

        pivots: dict[int, dict[int, int]] = {}
        for row in encoded:
            if time.perf_counter_ns() > deadline:
                return MacaulayResult(
                    basis=[],
                    method="macaulay_xl",
                    timed_out=True,
                    solving_degree=deg,
                    steps=steps,
                    s_polynomials=total_spolys,
                    discarded_pairs=total_discarded,
                    basis_size=0,
                    peak_matrix_rows=peak_rows,
                    peak_matrix_cols=peak_cols,
                    peak_matrix_nnz=peak_nnz,
                    final_matrix_rows=final_rows,
                    final_matrix_cols=final_cols,
                    final_matrix_nnz=final_nnz,
                    op_counts=counts,
                    elapsed_ns=time.perf_counter_ns() - start_ns,
                )
            while row:
                lead_col = min(row)
                if lead_col in pivots:
                    _eliminate_with_pivot(row, pivots[lead_col], lead_col, mod, counts)
                else:
                    _normalize_row(row, lead_col, mod, counts)
                    pivots[lead_col] = row
                    break

        # Extract minimal leading-term pivot rows and tail-reduce only those rows.
        piv_cols_desc = sorted(pivots)  # ascending col index = descending grevlex monomial
        minimal_cols: list[int] = []
        minimal_lts: list[Exponents] = []
        for pcol in reversed(piv_cols_desc):  # increasing grevlex monomial order
            mon = cols[pcol]
            if any(_divides(lt, mon) for lt in minimal_lts):
                continue
            minimal_cols.append(pcol)
            minimal_lts.append(mon)

        candidate_basis: list[SparsePoly] = []
        for pcol in minimal_cols:
            row = pivots[pcol]
            _tail_reduce_row(row, pcol, pivots, ncols, mod, counts)
            candidate_basis.append(_row_to_poly(row, cols))

        ok, checked, discarded = _verify_zero_dim_gb_grevlex(
            candidate_basis, clean_gens, mod, nvars, counts
        )
        total_spolys += checked
        total_discarded += discarded
        if ok:
            candidate_basis.sort(key=lambda g: grevlex_key(leading_term(g, grevlex_key)))
            return MacaulayResult(
                basis=candidate_basis,
                method="macaulay_xl",
                timed_out=False,
                solving_degree=deg,
                steps=steps,
                s_polynomials=total_spolys,
                discarded_pairs=total_discarded,
                basis_size=len(candidate_basis),
                peak_matrix_rows=peak_rows,
                peak_matrix_cols=peak_cols,
                peak_matrix_nnz=peak_nnz,
                final_matrix_rows=final_rows,
                final_matrix_cols=final_cols,
                final_matrix_nnz=final_nnz,
                op_counts=counts,
                elapsed_ns=time.perf_counter_ns() - start_ns,
            )
        deg += 1

    raise RuntimeError(f"Macaulay XL exceeded max_degree={limit} without a complete basis")


def f4_grevlex_basis(
    generators: list[SparsePoly],
    mod: int,
    nvars: int = 3,
    timeout_s: float = 5.0,
) -> MacaulayResult:
    """Compute reduced grevlex Groebner basis over F_mod via F4 degree-batch matrix RREF."""
    start_ns = time.perf_counter_ns()
    deadline = start_ns + int(timeout_s * 1_000_000_000)
    counts = OpCounters()

    basis: list[SparsePoly] = []
    basis_lts: list[Exponents] = []
    pairs: list[tuple[int, int]] = []
    solving_degree = 0
    s_polynomials = 0
    discarded_pairs = 0
    steps = 0
    peak_rows = peak_cols = peak_nnz = 0
    final_rows = final_cols = final_nnz = 0

    for gen in generators:
        if not gen:
            continue
        monic = _make_monic_counted(gen, grevlex_key, mod, counts)
        solving_degree = max(solving_degree, max(sum(e) for e in monic))
        lt_new = leading_term(monic, grevlex_key)
        pairs, disc = _gm_update(basis_lts, pairs, lt_new)
        discarded_pairs += disc
        basis.append(monic)
        basis_lts.append(lt_new)

    while pairs:
        if time.perf_counter_ns() > deadline:
            return MacaulayResult(
                basis=basis,
                method="f4_grevlex",
                timed_out=True,
                solving_degree=solving_degree,
                steps=steps,
                s_polynomials=s_polynomials,
                discarded_pairs=discarded_pairs,
                basis_size=len(basis),
                peak_matrix_rows=peak_rows,
                peak_matrix_cols=peak_cols,
                peak_matrix_nnz=peak_nnz,
                final_matrix_rows=final_rows,
                final_matrix_cols=final_cols,
                final_matrix_nnz=final_nnz,
                op_counts=counts,
                elapsed_ns=time.perf_counter_ns() - start_ns,
            )

        steps += 1
        pair_degs = [sum(_lcm_exp(basis_lts[i], basis_lts[j])) for i, j in pairs]
        min_deg = min(pair_degs)
        solving_degree = max(solving_degree, min_deg)

        selected: list[tuple[int, int]] = []
        remaining: list[tuple[int, int]] = []
        for pair, pdeg in zip(pairs, pair_degs):
            if pdeg == min_deg:
                selected.append(pair)
            else:
                remaining.append(pair)
        pairs = remaining

        # Build S-polynomial rows and run F4 symbolic preprocessing.
        spoly_rows: list[SparsePoly] = []
        todo: set[Exponents] = set()
        for i, j in selected:
            lt_i, lt_j = basis_lts[i], basis_lts[j]
            lcm_e = _lcm_exp(lt_i, lt_j)
            d1 = tuple(a - b for a, b in zip(lcm_e, lt_i))
            d2 = tuple(a - b for a, b in zip(lcm_e, lt_j))
            spoly = poly_sub(_shift_poly(basis[i], d1), _shift_poly(basis[j], d2), mod)
            s_polynomials += 1
            if spoly:
                counts.field_add += len(spoly)
                spoly_rows.append(spoly)
                todo.update(spoly.keys())

        if not spoly_rows:
            continue

        done: set[Exponents] = set()
        reducers: dict[Exponents, SparsePoly] = {}
        while todo:
            mon = todo.pop()
            if mon in done:
                continue
            done.add(mon)
            # Pick sparsest basis reducer dividing mon to limit matrix fill-in.
            best_idx: int | None = None
            best_len = 1 << 30
            for idx, lt_k in enumerate(basis_lts):
                if _divides(lt_k, mon) and len(basis[idx]) < best_len:
                    best_idx = idx
                    best_len = len(basis[idx])
            if best_idx is not None:
                diff = tuple(a - b for a, b in zip(mon, basis_lts[best_idx]))
                rpoly = _shift_poly(basis[best_idx], diff)
                reducers[mon] = rpoly
                for term_exp in rpoly:
                    if term_exp not in done:
                        todo.add(term_exp)

        cols = sorted(done, key=grevlex_key, reverse=True)
        col_idx = {m: idx for idx, m in enumerate(cols)}
        ncols = len(cols)
        nrows = len(reducers) + len(spoly_rows)
        nnz = sum(len(p) for p in reducers.values()) + sum(len(p) for p in spoly_rows)
        peak_rows = max(peak_rows, nrows)
        peak_cols = max(peak_cols, ncols)
        peak_nnz = max(peak_nnz, nnz)
        final_rows, final_cols, final_nnz = nrows, ncols, nnz

        pivots: dict[int, dict[int, int]] = {}
        reducer_cols: set[int] = set()
        for lead_mon, rpoly in reducers.items():
            lcol = col_idx[lead_mon]
            reducer_cols.add(lcol)
            pivots[lcol] = {col_idx[e]: c for e, c in rpoly.items()}

        new_pivot_cols: list[int] = []
        encoded_spolys = [{col_idx[e]: c for e, c in sp.items()} for sp in spoly_rows]
        encoded_spolys.sort(key=lambda r: (min(r), len(r)))
        for row in encoded_spolys:
            while row:
                lead_col = min(row)
                if lead_col in pivots:
                    _eliminate_with_pivot(row, pivots[lead_col], lead_col, mod, counts)
                else:
                    _normalize_row(row, lead_col, mod, counts)
                    pivots[lead_col] = row
                    new_pivot_cols.append(lead_col)
                    break

        # Tail-reduce new rows only, then register new basis elements.
        for pcol in new_pivot_cols:
            row = pivots[pcol]
            _tail_reduce_row(row, pcol, pivots, ncols, mod, counts)
            g_new = _row_to_poly(row, cols)
            solving_degree = max(solving_degree, max(sum(e) for e in g_new))
            lt_new = leading_term(g_new, grevlex_key)
            pairs, disc = _gm_update(basis_lts, pairs, lt_new)
            discarded_pairs += disc
            basis.append(g_new)
            basis_lts.append(lt_new)

    interreduced = _interreduce_counted(basis, grevlex_key, mod, counts)
    return MacaulayResult(
        basis=interreduced,
        method="f4_grevlex",
        timed_out=False,
        solving_degree=solving_degree,
        steps=steps,
        s_polynomials=s_polynomials,
        discarded_pairs=discarded_pairs,
        basis_size=len(interreduced),
        peak_matrix_rows=peak_rows,
        peak_matrix_cols=peak_cols,
        peak_matrix_nnz=peak_nnz,
        final_matrix_rows=final_rows,
        final_matrix_cols=final_cols,
        final_matrix_nnz=final_nnz,
        op_counts=counts,
        elapsed_ns=time.perf_counter_ns() - start_ns,
    )


def _lift_s4_triple_counted(
    ic: InstrumentedCurve,
    x_triple: tuple[int, int, int],
    base_reps: dict[int, tuple[int, int]],
    target: tuple[int, int],
) -> list[dict[int, int]]:
    """Find coefficient maps {x: coeff} for P1 + P2 + P3 == target using InstrumentedCurve."""
    p = ic.curve.p
    reps = [base_reps[x] for x in x_triple]
    out: list[dict[int, int]] = []
    seen: set[tuple[tuple[int, int], ...]] = set()
    for s1 in (1, -1):
        p1 = reps[0] if s1 == 1 else negate(p, reps[0])
        for s2 in (1, -1):
            p2 = reps[1] if s2 == 1 else negate(p, reps[1])
            p3 = reps[2]
            total = ic.add(ic.add(p1, p2), p3)
            if total == target:
                signs = (s1, s2, 1)
            elif total == negate(p, target):
                signs = (-s1, -s2, -1)
            else:
                continue
            coeffs: dict[int, int] = {}
            for x, s in zip(x_triple, signs):
                coeffs[x] = coeffs.get(x, 0) + s
            cleaned = {x: c for x, c in coeffs.items() if c}
            key = tuple(sorted(cleaned.items()))
            if cleaned and key not in seen:
                seen.add(key)
                out.append(cleaned)
    return out


class SymMacaulay3PtSolver:
    """Three-point factor-base ECDLP solver backed by F4 / Macaulay symmetric S4 solving."""

    def __init__(
        self,
        curve: Curve,
        order: int,
        generator: tuple[int, int],
        base_reps: dict[int, tuple[int, int]],
        method: str = "f4_grevlex",
    ):
        if order <= 2 or any(order % d == 0 for d in range(2, isqrt(order) + 1)):
            raise ValueError(f"expected an odd prime order, got {order}")
        if not base_reps or len(base_reps) < 3:
            raise ValueError("SymMacaulay3PtSolver requires at least 3 base points")
        if method not in ("f4_grevlex", "macaulay_xl"):
            raise ValueError(f"unsupported Macaulay method: {method}")
        self.curve = curve
        self.order = order
        self.generator = generator
        self.base_reps = dict(base_reps)
        self.base_xs = sorted(self.base_reps)
        self.base_idx = {x: i for i, x in enumerate(self.base_xs)}
        self.method = method
        self.fb_sym: list[SparsePoly] | None = None
        self.base_dlogs: dict[int, int] | None = None

    def _solve_probe_decomps(
        self,
        ic: InstrumentedCurve,
        target: tuple[int, int],
        first_only: bool = False,
    ) -> list[dict[int, int]]:
        if self.fb_sym is None:
            raise RuntimeError("fb_sym not initialized")
        p = self.curve.p
        tx = target[0]
        s4_sym = s4_sym_target_poly(p, self.curve.a, self.curve.b, tx)
        solver_fn = f4_grevlex_basis if self.method == "f4_grevlex" else macaulay_xl_grevlex_basis
        mac = solver_fn([s4_sym] + self.fb_sym, p, 3, timeout_s=30.0)
        if mac.timed_out:
            raise RuntimeError(f"{self.method} timed out during probe")
        ic.counts.field_add += mac.op_counts.field_add
        ic.counts.field_mul += mac.op_counts.field_mul
        ic.counts.field_inv += mac.op_counts.field_inv

        fglm_counts = OpCounters()
        lex_basis = fglm_grevlex_to_lex(mac.basis, p, 3, counts=fglm_counts)
        ic.counts.field_add += fglm_counts.field_add
        ic.counts.field_mul += fglm_counts.field_mul
        ic.counts.field_inv += fglm_counts.field_inv

        variety = solve_lex_variety(lex_basis, p, 3)
        decomps: list[dict[int, int]] = []
        seen: set[tuple[tuple[int, int], ...]] = set()
        for e1, e2, e3 in variety:
            roots = cubic_roots_fp(e1, e2, e3, p)
            if len(roots) != 3 or any(r not in self.base_reps for r in roots):
                raise ValueError(f"invalid distinct factor-base cubic roots {roots}")
            for coeffs in _lift_s4_triple_counted(ic, (roots[0], roots[1], roots[2]), self.base_reps, target):
                key = tuple(sorted(coeffs.items()))
                if key not in seen:
                    seen.add(key)
                    decomps.append(coeffs)
                    if first_only:
                        return decomps

        # Scan diagonal (x1, x1, x3) pairs with degree-drop-aware Sylvester resultant.
        for x1 in self.base_xs:
            for x3 in self.base_xs:
                if x3 == tx or s4_sylvester_resultant(p, self.curve.a, self.curve.b, x1, x1, x3, tx, counts=ic.counts) == 0:
                    for coeffs in _lift_s4_triple_counted(ic, (x1, x1, x3), self.base_reps, target):
                        key = tuple(sorted(coeffs.items()))
                        if key not in seen:
                            seen.add(key)
                            decomps.append(coeffs)
                            if first_only:
                                return decomps
        return decomps

    def precompute(self, seed: int, max_attempts: int = 8) -> dict:
        """Build symmetric factor-base remainder equations and solve base dlogs mod order."""
        ic = InstrumentedCurve(self.curve)
        m = len(self.base_xs)
        rng = random.Random(seed)

        fb_start = ic.counts.copy()
        self.fb_sym = sym_factor_base_polys(self.base_xs, self.curve.p)
        # Charge prod_{k=1}^m (X - b_k) polynomial expansion: k-1 mul/add per step.
        ic.counts.field_mul += m * (m - 1) // 2
        ic.counts.field_add += m * (m - 1) // 2
        fb_counts = ic.counts.delta_since(fb_start)

        rel_start = ic.counts.copy()
        matrix = IncrementalModularMatrix(m, self.order)
        probes = hits = rows_collected = zero_rows = duplicate_rows = retries = 0
        probe_cap = max(256, 40 * self.order // max(1, m))

        for _ in range(max_attempts):
            alpha = rng.randrange(1, self.order)
            delta = rng.randrange(1, self.order)
            target = ic.scalar_mul(alpha, self.generator)
            step_pt = ic.scalar_mul(delta, self.generator)
            attempt_probes = 0

            while matrix.rank < m and attempt_probes < probe_cap:
                probes += 1
                attempt_probes += 1
                if target is not None:
                    decomps = self._solve_probe_decomps(ic, target, first_only=False)
                    if decomps:
                        hits += 1
                    for coeffs in decomps:
                        row = [0] * m
                        for x, c in coeffs.items():
                            row[self.base_idx[x]] = c % self.order
                        outcome = matrix.add_row(row, rhs=alpha)
                        rows_collected += 1
                        zero_rows += int(outcome.is_zero)
                        duplicate_rows += int(outcome.is_sign_duplicate)
                        if matrix.rank == m:
                            break
                if matrix.rank == m:
                    break
                target = ic.add(target, step_pt)
                alpha = (alpha + delta) % self.order

            if matrix.rank == m:
                break
            retries += 1

        if matrix.rank != m:
            raise RuntimeError(f"sym_{self.method}_3pt precompute failed to reach rank {m}")

        recovered = matrix.solve()
        ic.counts.linalg_ops += matrix.ops
        self.base_dlogs = {x: d for x, d in zip(self.base_xs, recovered)}
        for x, d in self.base_dlogs.items():
            if scalar_mul(self.curve, d, self.generator) != self.base_reps[x]:
                raise ValueError(f"sym_{self.method}_3pt scalar_mul verification failed at x={x}")

        rel_counts = ic.counts.delta_since(rel_start)
        return dict(
            mode=f"sym_{self.method}_3pt",
            base_size=m,
            probes=probes,
            hits=hits,
            rows_collected=rows_collected,
            zero_rows=zero_rows,
            duplicate_rows=duplicate_rows,
            retries=retries,
            verified_base_logs=True,
            fb_counts=fb_counts.to_dict(),
            relation_counts=rel_counts.to_dict(),
            total_counts=ic.counts.to_dict(),
        )

    def solve_target(self, target: tuple[int, int], seed: int, max_attempts: int = 16) -> dict:
        """Recover log_generator(target) mod order via symmetrized Macaulay/F4 3-point probes."""
        if self.base_dlogs is None or self.fb_sym is None:
            raise RuntimeError("precompute() must be called before solve_target()")
        if target is None:
            raise ValueError("expected nonidentity target point")

        ic = InstrumentedCurve(self.curve)
        rng = random.Random(seed)
        probes = retries = 0
        probe_cap = max(256, 40 * self.order // max(1, len(self.base_xs)))

        for _ in range(max_attempts):
            alpha = rng.randrange(self.order)
            beta = rng.randrange(1, self.order)
            delta = rng.randrange(1, self.order)
            cur = ic.add(ic.scalar_mul(alpha, self.generator), ic.scalar_mul(beta, target))
            step_pt = ic.scalar_mul(delta, self.generator)
            attempt_probes = 0

            while attempt_probes < probe_cap:
                probes += 1
                attempt_probes += 1
                if cur is None:
                    recovered = (-alpha * pow(beta, -1, self.order)) % self.order
                    if scalar_mul(self.curve, recovered, self.generator) != target:
                        raise ValueError("sym_macaulay_3pt identity verification failed")
                    return dict(
                        recovered_scalar=recovered,
                        verified=True,
                        probes=probes,
                        retries=retries,
                        counts=ic.counts.to_dict(),
                    )

                decomps = self._solve_probe_decomps(ic, cur, first_only=True)
                if decomps:
                    coeffs = decomps[0]
                    rhs = sum(c * self.base_dlogs[x] for x, c in coeffs.items()) % self.order
                    recovered = ((rhs - alpha) * pow(beta, -1, self.order)) % self.order
                    if scalar_mul(self.curve, recovered, self.generator) != target:
                        raise ValueError("sym_macaulay_3pt target verification failed")
                    return dict(
                        recovered_scalar=recovered,
                        verified=True,
                        probes=probes,
                        retries=retries,
                        counts=ic.counts.to_dict(),
                    )

                cur = ic.add(cur, step_pt)
                alpha = (alpha + delta) % self.order

            retries += 1

        raise RuntimeError(f"sym_{self.method}_3pt query failed after {max_attempts} attempts")
