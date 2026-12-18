"""Pure-Python multivariate Gröbner basis (Buchberger + Gebauer-Möller) and lex solver over F_p."""
from collections import deque
from dataclasses import dataclass
import heapq
import random
import time

from src.algebra.semaev import s3, s4
from src.curve.ops import OpCounters

Exponents = tuple[int, ...]
SparsePoly = dict[Exponents, int]


def grevlex_key(exp: Exponents) -> tuple[int, tuple[int, ...]]:
    """Graded reverse lexicographic monomial order key."""
    return (sum(exp), tuple(-v for v in reversed(exp)))


def lex_key(exp: Exponents) -> Exponents:
    """Pure lexicographic monomial order key (x_0 > x_1 > ...)."""
    return exp


def order_key_fn(order_name: str):
    if order_name == "grevlex":
        return grevlex_key
    if order_name == "lex":
        return lex_key
    raise ValueError(f"unsupported monomial order: {order_name}")


def poly_add(left: SparsePoly, right: SparsePoly, mod: int) -> SparsePoly:
    res = dict(left)
    for exp, coef in right.items():
        res[exp] = (res.get(exp, 0) + coef) % mod
    return {exp: coef for exp, coef in res.items() if coef}


def poly_sub(left: SparsePoly, right: SparsePoly, mod: int) -> SparsePoly:
    res = dict(left)
    for exp, coef in right.items():
        res[exp] = (res.get(exp, 0) - coef) % mod
    return {exp: coef for exp, coef in res.items() if coef}


def poly_mul(left: SparsePoly, right: SparsePoly, mod: int) -> SparsePoly:
    res: SparsePoly = {}
    for e1, c1 in left.items():
        for e2, c2 in right.items():
            exp = tuple(a + b for a, b in zip(e1, e2))
            res[exp] = (res.get(exp, 0) + c1 * c2) % mod
    return {exp: coef for exp, coef in res.items() if coef}


def poly_mul_term(poly: SparsePoly, exp: Exponents, coef: int, mod: int) -> SparsePoly:
    c_mod = coef % mod
    if not c_mod or not poly:
        return {}
    return {
        tuple(a + b for a, b in zip(e, exp)): (c * c_mod) % mod
        for e, c in poly.items()
        if (c * c_mod) % mod
    }


def poly_eval(poly: SparsePoly, point: tuple[int, ...], mod: int) -> int:
    total = 0
    for exp, coef in poly.items():
        term = coef
        for val, power in zip(point, exp):
            if power:
                term = (term * pow(val, power, mod)) % mod
        total = (total + term) % mod
    return total


def leading_term(poly: SparsePoly, key_fn) -> Exponents:
    return max(poly.keys(), key=key_fn)


def make_monic(poly: SparsePoly, key_fn, mod: int) -> SparsePoly:
    if not poly:
        return {}
    lt = leading_term(poly, key_fn)
    inv = pow(poly[lt], -1, mod)
    return {exp: (coef * inv) % mod for exp, coef in poly.items()}


def _lcm_exp(e1: Exponents, e2: Exponents) -> Exponents:
    return tuple(max(a, b) for a, b in zip(e1, e2))


def _divides(divisor: Exponents, target: Exponents) -> bool:
    return all(a <= b for a, b in zip(divisor, target))


def _disjoint(e1: Exponents, e2: Exponents) -> bool:
    return all(a == 0 or b == 0 for a, b in zip(e1, e2))


def _s3_coeffs_poly(
    mod: int, a: int, b: int, var_x: SparsePoly, var_y: SparsePoly, nvars: int
) -> tuple[SparsePoly, SparsePoly, SparsePoly]:
    zero = (0,) * nvars
    const = lambda v: ({zero: v % mod} if v % mod else {})
    dx = poly_sub(var_x, var_y, mod)
    a_poly = poly_mul(dx, dx, mod)
    xpy = poly_add(var_x, var_y, mod)
    xy = poly_mul(var_x, var_y, mod)
    b_poly = poly_sub(
        poly_mul(const(-2), poly_mul(xpy, poly_add(xy, const(a), mod), mod), mod),
        const(4 * b),
        mod,
    )
    xya = poly_sub(xy, const(a), mod)
    c_poly = poly_sub(poly_mul(xya, xya, mod), poly_mul(const(4 * b), xpy, mod), mod)
    return a_poly, b_poly, c_poly


def s3_target_poly(mod: int, a: int, b: int, target_x: int) -> SparsePoly:
    """Symbolic S3(x0, x1, target_x) in F_mod[x0, x1]."""
    x0: SparsePoly = {(1, 0): 1}
    x1: SparsePoly = {(0, 1): 1}
    xt: SparsePoly = {(0, 0): target_x % mod} if target_x % mod else {}
    a_p, b_p, c_p = _s3_coeffs_poly(mod, a, b, x0, x1, 2)
    return poly_add(poly_add(poly_mul(a_p, poly_mul(xt, xt, mod), mod), poly_mul(b_p, xt, mod), mod), c_p, mod)


def s4_target_poly(mod: int, a: int, b: int, target_x: int) -> SparsePoly:
    """Symbolic S4(x0, x1, x2, target_x) in F_mod[x0, x1, x2]."""
    x0: SparsePoly = {(1, 0, 0): 1}
    x1: SparsePoly = {(0, 1, 0): 1}
    x2: SparsePoly = {(0, 0, 1): 1}
    xt: SparsePoly = {(0, 0, 0): target_x % mod} if target_x % mod else {}
    a1, b1, c1 = _s3_coeffs_poly(mod, a, b, x0, x1, 3)
    a2, b2, c2 = _s3_coeffs_poly(mod, a, b, x2, xt, 3)
    t1 = poly_sub(poly_mul(a1, c2, mod), poly_mul(a2, c1, mod), mod)
    t2 = poly_sub(poly_mul(a1, b2, mod), poly_mul(a2, b1, mod), mod)
    t3 = poly_sub(poly_mul(b1, c2, mod), poly_mul(b2, c1, mod), mod)
    return poly_sub(poly_mul(t1, t1, mod), poly_mul(t2, t3, mod), mod)


def univariate_vanishing_poly(var_idx: int, roots: list[int] | tuple[int, ...], mod: int, nvars: int) -> SparsePoly:
    """Construct prod_{r in roots} (x_{var_idx} - r) in F_mod[x_0, ..., x_{nvars-1}]."""
    zero = (0,) * nvars
    unit = tuple(1 if i == var_idx else 0 for i in range(nvars))
    poly: SparsePoly = {zero: 1}
    for root in roots:
        lin: SparsePoly = {unit: 1}
        c = (-root) % mod
        if c:
            lin[zero] = c
        poly = poly_mul(poly, lin, mod)
    return poly


def field_equation_poly(var_idx: int, mod: int, nvars: int) -> SparsePoly:
    """Construct x_{var_idx}^mod - x_{var_idx} in F_mod[x_0, ..., x_{nvars-1}]."""
    high = tuple(mod if i == var_idx else 0 for i in range(nvars))
    low = tuple(1 if i == var_idx else 0 for i in range(nvars))
    return {high: 1, low: mod - 1}


def poly_reduce(
    poly: SparsePoly,
    basis_with_lts: list[tuple[Exponents, SparsePoly]],
    key_fn,
    mod: int,
    counts: OpCounters | None = None,
) -> tuple[SparsePoly, int, int]:
    """Multivariate division modulo monic basis elements; returns (remainder, max_deg, peak_terms)."""
    cur = dict(poly)
    max_deg = max((sum(e) for e in cur), default=0)
    peak_terms = len(cur)
    rem: SparsePoly = {}
    while cur:
        l_cur = leading_term(cur, key_fn)
        d_cur = sum(l_cur)
        if d_cur > max_deg:
            max_deg = d_cur
        reduced = False
        for l_g, g in basis_with_lts:
            if _divides(l_g, l_cur):
                diff = tuple(a - b for a, b in zip(l_cur, l_g))
                lead_coef = cur[l_cur]
                if counts is not None and len(g) > 1:
                    counts.field_mul += len(g) - 1
                    counts.field_add += len(g) - 1
                cur = poly_sub(cur, poly_mul_term(g, diff, lead_coef, mod), mod)
                if len(cur) > peak_terms:
                    peak_terms = len(cur)
                reduced = True
                break
        if not reduced:
            rem[l_cur] = cur.pop(l_cur)
            if len(rem) > peak_terms:
                peak_terms = len(rem)
    return rem, max_deg, peak_terms


def _gm_update(
    basis_lts: list[Exponents],
    pairs: list[tuple[int, int]],
    new_lt: Exponents,
) -> tuple[list[tuple[int, int]], int]:
    """Gebauer-Möller critical pair update; returns (updated_pairs, discarded_count)."""
    t = len(basis_lts)
    lcms = [_lcm_exp(basis_lts[i], new_lt) for i in range(t)]
    discarded = 0

    kept_for_f: list[int] = []
    for i in range(t):
        lcm_i = lcms[i]
        if _disjoint(basis_lts[i], new_lt):
            kept_for_f.append(i)
            continue
        eliminated = False
        for k in range(t):
            if k == i:
                continue
            lcm_k = lcms[k]
            if _divides(lcm_k, lcm_i) and (lcm_k != lcm_i or k < i):
                eliminated = True
                break
        if not eliminated:
            kept_for_f.append(i)
        else:
            discarded += 1

    new_pairs = []
    for i in kept_for_f:
        if _disjoint(basis_lts[i], new_lt):
            discarded += 1
        else:
            new_pairs.append((i, t))

    filtered_old: list[tuple[int, int]] = []
    for i, j in pairs:
        lcm_ij = _lcm_exp(basis_lts[i], basis_lts[j])
        if (
            _divides(new_lt, lcm_ij)
            and lcms[i] != lcm_ij
            and lcms[j] != lcm_ij
        ):
            discarded += 1
        else:
            filtered_old.append((i, j))

    return filtered_old + new_pairs, discarded


def _interreduce(basis: list[SparsePoly], key_fn, mod: int) -> list[SparsePoly]:
    """Return minimal, fully tail-reduced monic Gröbner basis."""
    monics = [make_monic(g, key_fn, mod) for g in basis if g]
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
        others = [
            (minimal_lts[j], minimal[j])
            for j in range(len(minimal))
            if j != i
        ]
        rem, _, _ = poly_reduce(minimal[i], others, key_fn, mod)
        reduced_basis.append(make_monic(rem, key_fn, mod))
    reduced_basis.sort(key=lambda g: key_fn(leading_term(g, key_fn)))
    return reduced_basis


@dataclass(frozen=True)
class GroebnerResult:
    """Execution trace and reduced basis (or timeout state) of Buchberger's algorithm."""

    basis: list[SparsePoly]
    monomial_order: str
    timed_out: bool
    solving_degree: int
    s_polynomials: int
    discarded_pairs: int
    basis_size: int
    peak_terms: int
    elapsed_ns: int


def groebner_basis(
    generators: list[SparsePoly],
    order_name: str,
    mod: int,
    timeout_s: float = 5.0,
) -> GroebnerResult:
    """Compute a reduced Gröbner basis over F_mod using Gebauer-Möller pair selection."""
    key_fn = order_key_fn(order_name)
    start_ns = time.perf_counter_ns()
    deadline = start_ns + int(timeout_s * 1_000_000_000)

    basis: list[SparsePoly] = []
    basis_lts: list[Exponents] = []
    pairs: list[tuple[int, int]] = []
    solving_degree = 0
    peak_terms = 0
    s_polynomials = 0
    discarded_pairs = 0

    for gen in generators:
        if not gen:
            continue
        monic = make_monic(gen, key_fn, mod)
        solving_degree = max(solving_degree, max(sum(e) for e in monic))
        peak_terms = max(peak_terms, len(monic))
        lt_new = leading_term(monic, key_fn)
        pairs, disc = _gm_update(basis_lts, pairs, lt_new)
        discarded_pairs += disc
        basis.append(monic)
        basis_lts.append(lt_new)

    basis_with_lts = list(zip(basis_lts, basis))

    while pairs:
        if time.perf_counter_ns() > deadline:
            return GroebnerResult(
                basis=basis,
                monomial_order=order_name,
                timed_out=True,
                solving_degree=solving_degree,
                s_polynomials=s_polynomials,
                discarded_pairs=discarded_pairs,
                basis_size=len(basis),
                peak_terms=peak_terms,
                elapsed_ns=time.perf_counter_ns() - start_ns,
            )

        best_idx = min(
            range(len(pairs)),
            key=lambda idx: (
                sum(_lcm_exp(basis_lts[pairs[idx][0]], basis_lts[pairs[idx][1]])),
                key_fn(_lcm_exp(basis_lts[pairs[idx][0]], basis_lts[pairs[idx][1]])),
            ),
        )
        i, j = pairs.pop(best_idx)
        lt_i, lt_j = basis_lts[i], basis_lts[j]
        lcm_e = _lcm_exp(lt_i, lt_j)
        solving_degree = max(solving_degree, sum(lcm_e))

        d1 = tuple(a - b for a, b in zip(lcm_e, lt_i))
        d2 = tuple(a - b for a, b in zip(lcm_e, lt_j))
        spoly = poly_sub(
            poly_mul_term(basis[i], d1, 1, mod),
            poly_mul_term(basis[j], d2, 1, mod),
            mod,
        )
        s_polynomials += 1
        peak_terms = max(peak_terms, len(spoly))

        rem, rem_deg, rem_terms = poly_reduce(spoly, basis_with_lts, key_fn, mod)
        solving_degree = max(solving_degree, rem_deg)
        peak_terms = max(peak_terms, rem_terms)
        if rem:
            monic = make_monic(rem, key_fn, mod)
            lt_new = leading_term(monic, key_fn)
            if not any(lt_new):  # Ideal is <1> -> empty variety.
                return GroebnerResult(
                    basis=[monic],
                    monomial_order=order_name,
                    timed_out=False,
                    solving_degree=solving_degree,
                    s_polynomials=s_polynomials,
                    discarded_pairs=discarded_pairs,
                    basis_size=1,
                    peak_terms=peak_terms,
                    elapsed_ns=time.perf_counter_ns() - start_ns,
                )
            pairs, disc = _gm_update(basis_lts, pairs, lt_new)
            discarded_pairs += disc
            basis.append(monic)
            basis_lts.append(lt_new)
            basis_with_lts.append((lt_new, monic))

    reduced = _interreduce(basis, key_fn, mod)
    return GroebnerResult(
        basis=reduced,
        monomial_order=order_name,
        timed_out=False,
        solving_degree=solving_degree,
        s_polynomials=s_polynomials,
        discarded_pairs=discarded_pairs,
        basis_size=len(reduced),
        peak_terms=peak_terms,
        elapsed_ns=time.perf_counter_ns() - start_ns,
    )


# --- Univariate polynomial helpers over F_p for lex-basis root extraction ---

def _uni_trim(coeffs: list[int], mod: int) -> list[int]:
    c = [v % mod for v in coeffs]
    while c and c[-1] == 0:
        c.pop()
    return c


def _uni_mul(a: list[int], b: list[int], mod: int) -> list[int]:
    if not a or not b:
        return []
    out = [0] * (len(a) + len(b) - 1)
    for i, ca in enumerate(a):
        if ca:
            for j, cb in enumerate(b):
                out[i + j] = (out[i + j] + ca * cb) % mod
    return _uni_trim(out, mod)


def _uni_divmod(a: list[int], b: list[int], mod: int) -> tuple[list[int], list[int]]:
    b = _uni_trim(b, mod)
    if not b:
        raise ZeroDivisionError("division by zero polynomial")
    rem = list(_uni_trim(a, mod))
    deg_b = len(b) - 1
    inv_lead = pow(b[-1], -1, mod)
    if len(rem) - 1 < deg_b:
        return [], rem
    quot = [0] * (len(rem) - deg_b)
    for shift in range(len(rem) - deg_b - 1, -1, -1):
        if len(rem) > shift + deg_b and rem[shift + deg_b]:
            factor = (rem[shift + deg_b] * inv_lead) % mod
            quot[shift] = factor
            for j, cb in enumerate(b):
                rem[shift + j] = (rem[shift + j] - factor * cb) % mod
    return _uni_trim(quot, mod), _uni_trim(rem, mod)


def _uni_gcd(a: list[int], b: list[int], mod: int) -> list[int]:
    a, b = _uni_trim(a, mod), _uni_trim(b, mod)
    while b:
        _, r = _uni_divmod(a, b, mod)
        a, b = b, r
    if not a:
        return []
    inv = pow(a[-1], -1, mod)
    return [(v * inv) % mod for v in a]


def _uni_powmod(base: list[int], exp: int, mod_poly: list[int], mod: int) -> list[int]:
    res = [1]
    cur = _uni_divmod(base, mod_poly, mod)[1]
    k = exp
    while k:
        if k & 1:
            res = _uni_divmod(_uni_mul(res, cur, mod), mod_poly, mod)[1]
        k >>= 1
        if k:
            cur = _uni_divmod(_uni_mul(cur, cur, mod), mod_poly, mod)[1]
    return res


def _uni_roots(poly: list[int], mod: int, seed: int = 2026) -> list[int]:
    """Find all distinct F_mod roots of a univariate polynomial via Cantor-Zassenhaus."""
    f = _uni_trim(poly, mod)
    if not f:
        raise ValueError("expected non-zero univariate polynomial")
    if len(f) == 1:
        return []
    roots: list[int] = []
    if f[0] == 0:
        roots.append(0)
        while f and f[0] == 0:
            f = f[1:]
    if len(f) <= 1:
        return sorted(roots)

    # Isolate F_mod roots via gcd(f(x), x^mod - x).
    xp = _uni_powmod([0, 1], mod, f, mod)
    g = _uni_gcd(f, _uni_trim([xp[i] - (1 if i == 1 else 0) if i < len(xp) else (-1 if i == 1 else 0) for i in range(max(len(xp), 2))], mod), mod)
    if len(g) <= 1:
        return sorted(roots)

    rng = random.Random(seed)
    stack = [g]
    while stack:
        cur = stack.pop()
        deg = len(cur) - 1
        if deg == 0:
            continue
        if deg == 1:
            roots.append((-cur[0] * pow(cur[1], -1, mod)) % mod)
            continue
        if deg == 2:
            # Quadratic formula over F_mod (odd prime).
            a2, a1, a0 = cur[2], cur[1], cur[0]
            disc = (a1 * a1 - 4 * a2 * a0) % mod
            from src.solvers.endomorphism import tonelli_shanks
            s = tonelli_shanks(disc, mod)
            inv2a = pow((2 * a2) % mod, -1, mod)
            roots.append(((-a1 + s) * inv2a) % mod)
            if s:
                roots.append(((-a1 - s) * inv2a) % mod)
            continue
        while True:
            shift = rng.randrange(mod)
            h = _uni_powmod([shift, 1], (mod - 1) // 2, cur, mod)
            if not h:
                continue
            h_minus_1 = list(h)
            h_minus_1[0] = (h_minus_1[0] - 1) % mod
            split = _uni_gcd(cur, _uni_trim(h_minus_1, mod), mod)
            if 0 < len(split) - 1 < deg:
                quot, _ = _uni_divmod(cur, split, mod)
                stack.append(split)
                stack.append(quot)
                break
    return sorted(set(roots))


def _specialize_to_univariate(
    poly: SparsePoly, var_idx: int, suffix_vals: tuple[int, ...], mod: int
) -> list[int] | None:
    """Evaluate variables > var_idx at suffix_vals; return None if variables < var_idx appear."""
    coeffs: dict[int, int] = {}
    for exp, coef in poly.items():
        if any(exp[:var_idx]):
            return None
        val = coef
        for v, power in zip(suffix_vals, exp[var_idx + 1:]):
            if power:
                val = (val * pow(v, power, mod)) % mod
        if val:
            d = exp[var_idx]
            coeffs[d] = (coeffs.get(d, 0) + val) % mod
    max_d = max((d for d, c in coeffs.items() if c), default=-1)
    if max_d < 0:
        return []
    out = [coeffs.get(d, 0) % mod for d in range(max_d + 1)]
    return _uni_trim(out, mod)


def solve_lex_variety(basis: list[SparsePoly], mod: int, nvars: int) -> list[tuple[int, ...]]:
    """Extract all F_mod solutions from a reduced lex Gröbner basis (x_0 > ... > x_{nvars-1})."""
    if not basis:
        return []
    zero = (0,) * nvars
    if any(len(g) == 1 and zero in g for g in basis):
        return []

    def backtrack(var_idx: int, suffix: tuple[int, ...]) -> list[tuple[int, ...]]:
        if var_idx < 0:
            return [suffix]
        gcd_poly: list[int] | None = None
        for g in basis:
            uni = _specialize_to_univariate(g, var_idx, suffix, mod)
            if uni is None or not uni:
                continue
            if len(uni) == 1:  # Constant non-zero -> no solution for this suffix.
                return []
            gcd_poly = uni if gcd_poly is None else _uni_gcd(gcd_poly, uni, mod)
            if len(gcd_poly) == 1:
                return []
        if gcd_poly is None:
            raise ValueError("lex basis is not zero-dimensional")
        solutions: list[tuple[int, ...]] = []
        for root in _uni_roots(gcd_poly, mod):
            solutions.extend(backtrack(var_idx - 1, (root,) + suffix))
        return solutions

    return sorted(backtrack(nvars - 1, ()))


# --- Elementary symmetric reduction and FGLM basis conversion ---

def _poly_pow(poly: SparsePoly, exp: int, mod: int, nvars: int) -> SparsePoly:
    res: SparsePoly = {(0,) * nvars: 1}
    base = poly
    k = exp
    while k:
        if k & 1:
            res = poly_mul(res, base, mod)
        k >>= 1
        if k:
            base = poly_mul(base, base, mod)
    return res


def symmetrize_poly_3vars(poly: SparsePoly, mod: int) -> SparsePoly:
    """Express a symmetric polynomial in F_mod[x0, x1, x2] in terms of (e1, e2, e3)."""
    e1: SparsePoly = {(1, 0, 0): 1, (0, 1, 0): 1, (0, 0, 1): 1}
    e2: SparsePoly = {(1, 1, 0): 1, (1, 0, 1): 1, (0, 1, 1): 1}
    e3: SparsePoly = {(1, 1, 1): 1}

    rem = {exp: coef % mod for exp, coef in poly.items() if coef % mod}
    sym: SparsePoly = {}
    pow_cache: dict[tuple[int, int], SparsePoly] = {}

    def elem_pow(which: int, base_poly: SparsePoly, deg: int) -> SparsePoly:
        key = (which, deg)
        if key not in pow_cache:
            pow_cache[key] = _poly_pow(base_poly, deg, mod, 3)
        return pow_cache[key]

    while rem:
        a0, a1, a2 = max(rem.keys())
        if not (a0 >= a1 >= a2):
            raise ValueError(f"polynomial is not symmetric at leading term {(a0, a1, a2)}")
        d1, d2, d3 = a0 - a1, a1 - a2, a2
        coef = rem[(a0, a1, a2)]
        exp = (d1, d2, d3)
        sym[exp] = (sym.get(exp, 0) + coef) % mod

        prod = poly_mul(elem_pow(1, e1, d1), poly_mul(elem_pow(2, e2, d2), elem_pow(3, e3, d3), mod), mod)
        scaled = {e: (c * coef) % mod for e, c in prod.items() if (c * coef) % mod}
        rem = poly_sub(rem, scaled, mod)

    return {exp: coef for exp, coef in sym.items() if coef}


def s4_sym_target_poly(mod: int, a: int, b: int, target_x: int) -> SparsePoly:
    """Symbolic S4(x0, x1, x2, target_x) reduced into elementary symmetric coordinates (e1, e2, e3)."""
    return symmetrize_poly_3vars(s4_target_poly(mod, a, b, target_x), mod)


def sym_factor_base_polys(roots: list[int] | tuple[int, ...], mod: int) -> list[SparsePoly]:
    """Return [r2, r1, r0] from F_B(X) mod (X^3 - e1*X^2 + e2*X - e3) for |B| >= 3 distinct roots."""
    norm_roots = [r % mod for r in roots]
    if len(norm_roots) < 3:
        raise ValueError("sym_factor_base_polys requires at least 3 roots")
    if len(set(norm_roots)) != len(norm_roots):
        raise ValueError("sym_factor_base_polys requires distinct roots mod p")

    coeffs = [1]
    for r in norm_roots:
        nxt = [0] * (len(coeffs) + 1)
        for i, c in enumerate(coeffs):
            nxt[i] = (nxt[i] - r * c) % mod
            nxt[i + 1] = (nxt[i + 1] + c) % mod
        coeffs = nxt

    rem: list[SparsePoly] = [{(0, 0, 0): c} if c else {} for c in coeffs]
    e1: SparsePoly = {(1, 0, 0): 1}
    e2: SparsePoly = {(0, 1, 0): 1}
    e3: SparsePoly = {(0, 0, 1): 1}
    for k in range(len(coeffs) - 1, 2, -1):
        lead = rem[k]
        if lead:
            rem[k - 1] = poly_add(rem[k - 1], poly_mul(lead, e1, mod), mod)
            rem[k - 2] = poly_sub(rem[k - 2], poly_mul(lead, e2, mod), mod)
            rem[k - 3] = poly_add(rem[k - 3], poly_mul(lead, e3, mod), mod)
            rem[k] = {}
    return [rem[2], rem[1], rem[0]]


def fglm_grevlex_to_lex(
    basis: list[SparsePoly],
    mod: int,
    nvars: int,
    counts: OpCounters | None = None,
) -> list[SparsePoly]:
    """Convert a reduced zero-dimensional grevlex Gröbner basis to a reduced lex Gröbner basis."""
    if not basis:
        return []
    zero = (0,) * nvars
    if any(len(g) == 1 and zero in g for g in basis):
        return [{zero: 1}]

    grev_lts = [leading_term(g, grevlex_key) for g in basis]
    pure_powers: list[int | None] = [None] * nvars
    for lt in grev_lts:
        nz = [i for i, v in enumerate(lt) if v > 0]
        if len(nz) == 1:
            idx = nz[0]
            if pure_powers[idx] is None or lt[idx] < pure_powers[idx]:
                pure_powers[idx] = lt[idx]
    if any(p is None for p in pure_powers):
        raise ValueError("grevlex basis is not zero-dimensional")

    # Enumerate standard staircase monomials in F_mod[x_0, ..., x_{nvars-1}] / I.
    stair: list[Exponents] = []
    seen_stair = {zero}
    queue = deque([zero])
    while queue:
        mon = queue.popleft()
        if any(_divides(lt, mon) for lt in grev_lts):
            continue
        stair.append(mon)
        for k in range(nvars):
            nxt = list(mon)
            nxt[k] += 1
            nxt_t = tuple(nxt)
            if nxt_t not in seen_stair:
                seen_stair.add(nxt_t)
                queue.append(nxt_t)

    col_idx = {mon: i for i, mon in enumerate(stair)}
    basis_with_lts = list(zip(grev_lts, basis))

    lex_basis: list[SparsePoly] = []
    lex_lts: list[Exponents] = []
    pivots: list[tuple[int, dict[int, int], SparsePoly]] = []
    nf_cache: dict[Exponents, SparsePoly] = {}
    heap: list[tuple[Exponents, Exponents, Exponents | None, int]] = [(lex_key(zero), zero, None, -1)]
    seen_cand = {zero}

    while heap:
        _, u, parent, var_k = heapq.heappop(heap)
        if any(_divides(lt, u) for lt in lex_lts):
            continue
        if parent is None:
            nf_u: SparsePoly = {zero: 1}
        else:
            step = tuple(1 if i == var_k else 0 for i in range(nvars))
            shifted = poly_mul_term(nf_cache[parent], step, 1, mod)
            nf_u, _, _ = poly_reduce(shifted, basis_with_lts, grevlex_key, mod, counts=counts)

        vec = {col_idx[e]: c for e, c in nf_u.items() if c}
        lpoly: SparsePoly = {u: 1}
        for col, piv_vec, piv_poly in pivots:
            factor = vec.get(col)
            if not factor:
                continue
            if counts is not None:
                counts.field_mul += max(0, len(piv_vec) - 1) + len(piv_poly)
                counts.field_add += max(0, len(piv_vec) - 1) + len(piv_poly)
            for pc, pv in piv_vec.items():
                nv = (vec.get(pc, 0) - factor * pv) % mod
                if nv:
                    vec[pc] = nv
                else:
                    vec.pop(pc, None)
            for e, pc in piv_poly.items():
                nv = (lpoly.get(e, 0) - factor * pc) % mod
                if nv:
                    lpoly[e] = nv
                else:
                    lpoly.pop(e, None)

        if not vec:
            lex_basis.append(lpoly)
            lex_lts.append(u)
        else:
            p_col = min(vec.keys())
            inv = pow(vec[p_col], -1, mod)
            if counts is not None:
                counts.field_inv += 1
                counts.field_mul += max(0, len(vec) - 1) + len(lpoly)
            norm_vec = {pc: (pv * inv) % mod for pc, pv in vec.items() if (pv * inv) % mod}
            norm_poly = {e: (pc * inv) % mod for e, pc in lpoly.items() if (pc * inv) % mod}
            pivots.append((p_col, norm_vec, norm_poly))
            nf_cache[u] = nf_u
            for k in range(nvars):
                nxt = list(u)
                nxt[k] += 1
                nxt_t = tuple(nxt)
                if nxt_t not in seen_cand and not any(_divides(lt, nxt_t) for lt in lex_lts):
                    seen_cand.add(nxt_t)
                    heapq.heappush(heap, (lex_key(nxt_t), nxt_t, u, k))

    return lex_basis


def cubic_roots_fp(e1: int, e2: int, e3: int, mod: int) -> list[int]:
    """Find distinct F_mod roots of X^3 - e1*X^2 + e2*X - e3."""
    return _uni_roots([(-e3) % mod, e2 % mod, (-e1) % mod, 1], mod)
