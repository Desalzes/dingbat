"""D.1 activation audit (fixed seed). Analytic predicate + exhaustive-contraction op counts.
Reads no release files; constants are copied from quantitative-contraction.tex lines 74-112
(see SPEC.md). Does NOT implement D.1's recursion (not faithfully implementable from the text
in this audit); the only algorithm run is direct summation over all 2^E edge assignments."""
import itertools, math, random, time
import numpy as np

SEED = 20261218
R, EPS_NUM, EPS_DEN = 64, 1, 128 * 1024   # r=64, eps = 1/(128*1024)

def params(lam, d_prev_sum_u, d):
    """u_d, a_d per eq tensor-parameters. Returns (u, a)."""
    u = (EPS_NUM * lam) // (EPS_DEN * 2 ** d)
    return u, 2 * (d_prev_sum_u + u)

def root_conditions(lam, C=1.0):
    """Evaluate the release's depth-0 parameter conditions for s with ceil(log2 s)=lam.
    Everything in log2 units; s ~ 2^x with x in (lam-1, lam]; use x=lam (worst case for 'large')."""
    x = lam
    u, a = params(lam, 0, 0)
    log2_M = x + math.log2(C)            # root has up to C*s edges
    log2_L, log2_D = a, 12 * a           # L=2^a, D_arr=r^(2a)=2^(12a)
    log2_Delta = 0.9 * x                 # ceil ignored
    return {
        "u0": u, "a0": a,
        "u0>=1 (nontrivial: a>=1)": u >= 1,
        "M>H (call is active; H=ceil(s/floor(sqrt lam)), exact)": math.isqrt(lam) > 1,
        "M>=2*Darr^2*Delta": log2_M >= 1 + 2 * log2_D + log2_Delta,
        "M>=L*Darr": log2_M >= log2_L + log2_D,
        "2L<=Delta": 1 + log2_L <= log2_Delta,
        "L,Darr<=s^(1/1000)": max(log2_L, log2_D) <= x / 1000,
        "a<=4*eps*lam": a <= 4 * EPS_NUM * lam / EPS_DEN,
        "lam^(4/5)<=u0 (literal eq. parameter-bounds)": u * 0 + u ** 5 >= lam ** 4,
    }

def first_true(pred, lo=1):
    """Smallest integer lam >= lo with pred(lam), pred monotone beyond its first True."""
    hi = lo
    while not pred(hi): hi *= 2
    while lo < hi:
        mid = (lo + hi) // 2
        if pred(mid): hi = mid
        else: lo = mid + 1
    return lo

def thresholds():
    names = [k for k in root_conditions(2**20) if k not in ("u0", "a0")]
    out = {}
    for n in names:
        out[n] = first_true(lambda L, n=n: root_conditions(L)[n], 2)
    # activation by the "tested directly" reading = all conditions except the literal
    # lam^(4/5)<=u0 asymptotic consequence
    act = [n for n in names if not n.startswith("lam^(4/5)")]
    lam_act = first_true(lambda L: all(root_conditions(L)[n] for n in act), 2)
    lam_lit = first_true(lambda L: all(root_conditions(L)[n] for n in names), 2)
    return out, lam_act, lam_lit

def random_network(rng, E, nv_row, nv_col, modulus=1000003):
    """Bipartite multigraph with E edges; each edge joins a random row and column vertex.
    Vertex tensors: random entries in Z/modulus (nonzero-biased) over the 2^deg port bits."""
    edges = [(rng.randrange(nv_row), rng.randrange(nv_col)) for _ in range(E)]
    inc = [[] for _ in range(nv_row + nv_col)]
    for e, (r, c) in enumerate(edges):
        inc[r].append(e); inc[nv_row + c].append(e)
    tens = [np.array([rng.randrange(modulus) for _ in range(2 ** len(i))], dtype=np.int64) for i in inc]
    return inc, tens, modulus

def contract_exhaustive(E, inc, tens, modulus):
    """Direct summation over all 2^E assignments, vectorized. Returns (Z mod modulus, ops)."""
    idx = np.arange(2 ** E, dtype=np.int64)
    prod = np.ones(2 ** E, dtype=np.int64)
    lookups = 0
    for ports, T in zip(inc, tens):
        k = np.zeros(2 ** E, dtype=np.int64)
        for j, e in enumerate(ports):
            k |= ((idx >> e) & 1) << j
        prod = (prod * T[k]) % modulus
        lookups += 2 ** E
    return int(prod.sum() % modulus), lookups + 2 ** E * len(inc)  # lookups + multiplies

def contract_slow(E, inc, tens, modulus):
    Z = 0
    for x in itertools.product((0, 1), repeat=E):
        p = 1
        for ports, T in zip(inc, tens):
            p = p * int(T[sum(x[e] << j for j, e in enumerate(ports))]) % modulus
        Z = (Z + p) % modulus
    return Z

def main():
    t0 = time.time()
    rng = random.Random(SEED)
    print(f"seed={SEED}")
    th, lam_act, lam_lit = thresholds()
    print("\n== Activation predicate at the root (C=1), first lam=ceil(log2 s) where each condition holds ==")
    for n, v in th.items():
        print(f"  {n:50s} lam >= {v}  (= 2^{math.log2(v):.3f})")
    print(f"\nACTIVATION (all packing/active/size conditions): first lam = {lam_act} = 2^17 exactly: {lam_act == 2**17}")
    print(f"  => needs ceil(log2 s) >= 2^17, i.e. s > 2^{lam_act-1} (s itself has about {int((lam_act-1)*0.30103)} decimal digits)")
    print(f"LITERAL reading incl. lam^(4/5) <= u0: first lam = {lam_lit} = 2^{math.log2(lam_lit):.3f}; log2(log2 s) ~ {math.log2(lam_lit):.2f}")
    print("\n== Predicate at testable sizes: s = E edges (C=1), lam = ceil(log2 E) ==")
    for E in (6, 8, 12, 16, 20, 64, 1024, 10**6, 10**9, 2**64):
        lam = math.ceil(math.log2(E)); c = root_conditions(lam)
        print(f"  s={E:>22d}: lam={lam:3d}, u0={c['u0']}, recursion active = {c['u0>=1 (nontrivial: a>=1)']} -> direct summation")
    print(f"  s = 2^131071 + 1  : lam=131072, u0=1, recursion active = True (first activating size)")
    print("\n== Exhaustive contraction at testable sizes (the fallback the release prescribes below threshold) ==")
    print("  E  |V|  Z(fast)  Z(slow,E<=12)  ops(lookups+mults)  2^E*|V|*2   sec")
    for E in (6, 8, 10, 12, 14, 16, 18, 20):
        nv = max(2, E // 2)
        inc, tens, mod = random_network(rng, E, nv, nv)
        t = time.time()
        Z, ops = contract_exhaustive(E, inc, tens, mod)
        dt = time.time() - t
        zs = contract_slow(E, inc, tens, mod) if E <= 12 else None
        if zs is not None: assert zs == Z, (E, zs, Z)
        print(f"  {E:2d} {2*nv:3d}  {Z:6d}  {str(zs):>10s}  {ops:12d}  {2**E*2*nv*2:11d}  {dt:6.2f}")
    print(f"\ntotal wall {time.time()-t0:.1f}s")

if __name__ == "__main__":
    main()
