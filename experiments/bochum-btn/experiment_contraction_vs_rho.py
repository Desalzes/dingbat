"""First falsification experiment for PROJECT.md: exact contraction of the Bochum decomposition
network vs the factor-base enumeration oracle vs Pollard rho, on synthetic prime-order curves.

Run from this directory:
    python3 experiment_contraction_vs_rho.py --out results/contraction_vs_rho_2026-11-18.json

Everything is synthetic: curves are found by brute-force point counting, scalars are random with
known answers, every recovered scalar is checked by multiplication.
"""

from __future__ import annotations

import argparse
import json
import math
import multiprocessing as mp
import os
import random
import statistics
import sys
import time
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from btn import NodeLimitExceeded, find_witness, int_to_bits  # noqa: E402
from ec_btn import EllipticCurve, build_decomposition_btn, encode_point_int  # noqa: E402

Point = tuple[int, int] | None


# ----------------------------------------------------------------------------- utilities


def is_prime(n: int) -> bool:
    if n < 2:
        return False
    for d in range(2, int(n**0.5) + 1):
        if n % d == 0:
            return False
    return True


def curve_points(p: int, a: int, b: int) -> list[tuple[int, int]]:
    sq: dict[int, list[int]] = {}
    for y in range(p):
        sq.setdefault((y * y) % p, []).append(y)
    pts = []
    for x in range(p):
        for y in sq.get((x * x * x + a * x + b) % p, []):
            pts.append((x, y))
    return pts


def find_curve(bits: int, seed: int, candidates: int = 400) -> tuple[EllipticCurve, tuple[int, int]]:
    """Prime-order, non-anomalous curve over the largest b-bit prime, with order closest to p.

    Among `candidates` random (a, b) pairs, keeps the prime, non-anomalous order nearest to p so the
    group size tracks the bit width. Returns (curve, generator).
    """
    rng = random.Random(seed)
    p = max(q for q in range(1 << (bits - 1), 1 << bits) if is_prime(q))
    best = None
    for _ in range(candidates):
        a = rng.randrange(p)
        b = rng.randrange(p)
        if (4 * a**3 + 27 * b**2) % p == 0:
            continue
        pts = curve_points(p, a, b)
        r = len(pts) + 1
        if r == p or r < 7 or not is_prime(r):
            continue
        if best is None or abs(r - p) < abs(best[2] - p):
            best = (a, b, r, pts[0])
    assert best is not None, f"no prime-order curve found at {bits} bits"
    a, b, r, P = best
    curve = EllipticCurve(p=p, a=a, b=b, r=r)
    assert curve.mul(r, P) is None
    return curve, P


def bootstrap_mean(xs: list[float], rng: random.Random, n_boot: int = 10_000) -> dict:
    if not xs:
        return {"mean": None, "lo": None, "hi": None, "n": 0}
    n = len(xs)
    means = []
    for _ in range(n_boot):
        s = 0.0
        for _ in range(n):
            s += xs[rng.randrange(n)]
        means.append(s / n)
    means.sort()
    return {
        "mean": statistics.fmean(xs),
        "lo": means[int(0.025 * n_boot)],
        "hi": means[int(0.975 * n_boot)],
        "n": n,
    }


def fit_slope(bs: list[int], ys: list[float]) -> float | None:
    """Least-squares slope of log2(y) against b."""
    pts = [(b, math.log2(y)) for b, y in zip(bs, ys) if y and y > 0]
    if len(pts) < 2:
        return None
    mb = statistics.fmean(b for b, _ in pts)
    my = statistics.fmean(y for _, y in pts)
    num = sum((b - mb) * (y - my) for b, y in pts)
    den = sum((b - mb) ** 2 for b, _ in pts)
    return num / den if den else None


# ----------------------------------------------------------------------------- Pollard rho


class CountingCurve:
    """Wraps EllipticCurve.add to count group operations."""

    def __init__(self, curve: EllipticCurve):
        self.c = curve
        self.ops = 0

    def add(self, p1: Point, p2: Point) -> Point:
        if p1 is not None and p2 is not None:
            self.ops += 1
        return self.c.add(p1, p2)

    def mul(self, k: int, pt: Point) -> Point:
        k %= self.c.r
        res: Point = None
        cur = pt
        while k > 0:
            if k & 1:
                res = self.add(res, cur)
            cur = self.add(cur, cur)
            k >>= 1
        return res


def pollard_rho(curve: EllipticCurve, P: tuple[int, int], Q: Point, rng: random.Random,
                branches: int = 16) -> dict:
    """r-adding walk with Floyd cycle finding. Returns scalar and separated op counts."""
    r = curve.r
    cc = CountingCurve(curve)
    table: list = []
    setup_ops = 0
    setup_s = 0.0

    def build_table():
        nonlocal setup_ops, setup_s, table
        t0 = time.perf_counter()
        cc.ops = 0
        table = []
        for _ in range(branches):
            a = rng.randrange(r)
            b = rng.randrange(r)
            table.append((a, b, cc.add(cc.mul(a, P), cc.mul(b, Q))))
        setup_ops += cc.ops
        setup_s += time.perf_counter() - t0

    build_table()

    def step(state):
        pt, a, b = state
        j = 0 if pt is None else (pt[0] + pt[1]) % branches
        ta, tb, tp = table[j]
        return (cc.add(pt, tp), (a + ta) % r, (b + tb) % r)

    query_ops_total = 0
    t1 = time.perf_counter()
    restarts = 0
    while True:
        if restarts:
            # A table whose cycle sums have a zero Q-coefficient never yields a usable collision
            # (common on tiny groups), so every restart draws a fresh table; its cost is charged to setup.
            build_table()
        cc.ops = 0
        a0 = rng.randrange(r)
        b0 = rng.randrange(r)
        start = (cc.add(cc.mul(a0, P), cc.mul(b0, Q)), a0, b0)
        tort = step(start)
        hare = step(step(start))
        steps = 0
        while tort[0] != hare[0]:
            tort = step(tort)
            hare = step(step(hare))
            steps += 1
            if steps > 50 * r:
                break
        query_ops_total += cc.ops
        if tort[0] == hare[0]:
            da = (tort[1] - hare[1]) % r
            db = (hare[2] - tort[2]) % r
            if db != 0:
                xi = (da * pow(db, -1, r)) % r
                if curve.mul(xi, P) == Q:
                    return {
                        "xi": xi,
                        "setup_ops": setup_ops,
                        "query_ops": query_ops_total,
                        "setup_s": setup_s,
                        "query_s": time.perf_counter() - t1,
                        "restarts": restarts,
                        "verified": True,
                    }
        restarts += 1
        if restarts > 50:
            return {"xi": None, "setup_ops": setup_ops, "query_ops": query_ops_total,
                    "setup_s": setup_s, "query_s": time.perf_counter() - t1,
                    "restarts": restarts, "verified": False}


# ----------------------------------------------------------------------------- BTN attempts

_WORK: dict = {}


def _fix_point(pt_edges, pt: tuple[int, int], b: int) -> dict[int, int]:
    iota_e, x_e, y_e = pt_edges
    fixed = {iota_e: 0}
    for e, bit in zip(x_e, int_to_bits(pt[0], b)):
        fixed[e] = bit
    for e, bit in zip(y_e, int_to_bits(pt[1], b)):
        fixed[e] = bit
    return fixed


def _init_worker(curve_args, m, s_prime, tau, seed, max_nodes):
    curve = EllipticCurve(*curve_args)
    btn, R_pt, A_pts = build_decomposition_btn(curve, m, s_prime, tau, seed)
    _WORK.update(
        curve=curve, btn=btn, R_pt=R_pt, A_pts=A_pts, max_nodes=max_nodes,
        order=[e for _, ax, ay in A_pts for e in (*ax, *ay)],
    )


def _attempt(task):
    """One decomposition attempt for target point R; returns measured costs and decoded points."""
    idx, R = task
    curve = _WORK["curve"]
    btn = _WORK["btn"]
    stats: dict[str, int] = {}
    t0 = time.perf_counter()
    status = "none"
    decoded = None
    try:
        w = find_witness(btn, _fix_point(_WORK["R_pt"], R, curve.b_bits),
                         branch_order=_WORK["order"], stats=stats, max_nodes=_WORK["max_nodes"])
        if w is not None:
            status = "found"
            decoded = []
            for _, ax, ay in _WORK["A_pts"]:
                xv = sum(w[e] << k for k, e in enumerate(ax))
                yv = sum(w[e] << k for k, e in enumerate(ay))
                decoded.append((xv, yv))
    except NodeLimitExceeded:
        status = "capped"
    return {
        "idx": idx, "R": R, "status": status, "decoded": decoded,
        "seconds": time.perf_counter() - t0,
        "nodes": stats.get("nodes", 0),
        "vertex_visits": stats.get("vertex_visits", 0),
        "pred_evals": stats.get("pred_evals", 0),
    }


def solve_dependencies_mod_r(rows: list[list[int]], r: int) -> list[list[int]]:
    """Basis of nonzero c with sum_j c_j rows[j] == 0 mod r (one vector per free column)."""
    num_rows = len(rows)
    num_cols = len(rows[0])
    mat = [[rows[j][c] % r for j in range(num_rows)] for c in range(num_cols)]
    pivots: list[tuple[int, int]] = []
    cur = 0
    for col in range(num_rows):
        if cur >= num_cols:
            break
        piv = next((rr for rr in range(cur, num_cols) if mat[rr][col] % r), None)
        if piv is None:
            continue
        mat[cur], mat[piv] = mat[piv], mat[cur]
        inv = pow(mat[cur][col], -1, r)
        mat[cur] = [(v * inv) % r for v in mat[cur]]
        for rr in range(num_cols):
            if rr != cur and mat[rr][col]:
                f = mat[rr][col]
                mat[rr] = [(mat[rr][k] - f * mat[cur][k]) % r for k in range(num_rows)]
        pivots.append((cur, col))
        cur += 1
    pivot_cols = {col for _, col in pivots}
    basis = []
    for fc in (col for col in range(num_rows) if col not in pivot_cols):
        vec = [0] * num_rows
        vec[fc] = 1
        for rr, pcol in pivots:
            vec[pcol] = (-mat[rr][fc]) % r
        basis.append(vec)
    return basis


def recover_scalar(rows: list[list[int]], rel_uv: list[tuple[int, int]], r: int) -> tuple[int, int] | None:
    """Try every nullspace vector of the first k rows, k = N+1..len(rows); return (xi, k) or None."""
    if not rows:
        return None
    N = len(rows[0])
    for k in range(N + 1, len(rows) + 1):
        for coeffs in solve_dependencies_mod_r(rows[:k], r):
            U = sum(c * u for c, (u, _) in zip(coeffs, rel_uv)) % r
            V = sum(c * v for c, (_, v) in zip(coeffs, rel_uv)) % r
            if V:
                return (-U * pow(V, -1, r)) % r, k
    return None


# ----------------------------------------------------------------------------- per-curve run


def run_curve(bits: int, args, rng_master: random.Random, workers: int) -> dict:
    curve, P = find_curve(bits, seed=1000 + bits)
    r = curve.r
    p = curve.p
    b = curve.b_bits
    out: dict = {"bits": bits, "p": p, "a": curve.a, "b_coeff": curve.b, "r": r, "P": P}
    print(f"\n== b={bits} p={p} a={curve.a} b={curve.b} r={r} P={P}", flush=True)

    # --- Pollard rho, 100 targets
    rho_rng = random.Random(rng_master.randrange(1 << 30))
    rho_rows = []
    for t in range(args.rho_trials):
        xi = rho_rng.randrange(1, r)
        Q = curve.mul(xi, P)
        res = pollard_rho(curve, P, Q, rho_rng)
        res["xi_true"] = xi
        res["correct"] = res["xi"] == xi
        rho_rows.append(res)
    boot = random.Random(rng_master.randrange(1 << 30))
    q_ops = [x["query_ops"] for x in rho_rows]
    out["rho"] = {
        "trials": len(rho_rows),
        "verified": sum(1 for x in rho_rows if x["correct"]),
        "failures": sum(1 for x in rho_rows if not x["correct"]),
        "setup_ops_mean": statistics.fmean(x["setup_ops"] for x in rho_rows),
        "query_ops": bootstrap_mean(q_ops, boot),
        "query_ops_over_sqrt_r": bootstrap_mean([x / math.sqrt(r) for x in q_ops], boot),
        "query_s": bootstrap_mean([x["query_s"] for x in rho_rows], boot),
        "setup_s_mean": statistics.fmean(x["setup_s"] for x in rho_rows),
        "restarts_total": sum(x["restarts"] for x in rho_rows),
        "rows": rho_rows,
    }
    print(f"rho: {out['rho']['verified']}/{len(rho_rows)} verified, query ops "
          f"{out['rho']['query_ops']['mean']:.1f} [{out['rho']['query_ops']['lo']:.1f}, "
          f"{out['rho']['query_ops']['hi']:.1f}], ops/sqrt(r) "
          f"{out['rho']['query_ops_over_sqrt_r']['mean']:.3f}", flush=True)

    # --- Brute-force DL for reference (mean r/2 ops), no timing needed
    out["brute_force_ops_mean"] = (r - 1) / 2

    # --- Factor bases (m = 2, hashed)
    m = 2
    s_prime = next(q for q in range(2 * p + 1, 10 * p) if is_prime(q))
    tau = max(1, math.ceil(s_prime / math.sqrt(r)))
    fb_rng = random.Random(rng_master.randrange(1 << 30))
    seed = [(fb_rng.randrange(1, s_prime), fb_rng.randrange(s_prime)) for _ in range(m)]
    all_pts = [curve.mul(k, P) for k in range(1, r)]
    fbs = [[pt for pt in all_pts if (al * encode_point_int(*pt) + be) % s_prime < tau]
           for al, be in seed]
    N = sum(len(f) for f in fbs)
    btn, _, _ = build_decomposition_btn(curve, m, s_prime, tau, seed)
    out["btn"] = {
        "m": m, "s_prime": s_prime, "tau": tau, "seed": seed,
        "factor_base_sizes": [len(f) for f in fbs], "N": N,
        "network": btn.stats(),
    }
    # Fraction of group elements that decompose (exact, by enumeration)
    sums = {curve.add(x, y) for x in fbs[0] for y in fbs[1]}
    sums.discard(None)
    out["btn"]["decomposable_fraction_exact"] = len(sums) / (r - 1)
    print(f"factor bases |F|={[len(f) for f in fbs]} N={N} s'={s_prime} tau={tau} "
          f"network={btn.stats()} decomposable={len(sums)}/{r-1}", flush=True)

    attempts = args.attempts_b5 if bits >= 5 else args.attempts
    max_nodes = args.max_nodes if bits >= 5 else None
    if bits > args.btn_max_bits:
        out["btn"]["attempts"] = []
        out["btn"]["skipped"] = "beyond btn_max_bits"
        return out

    # One target Q for the index-calculus pipeline; attempts are R = uP + vQ.
    ic_rng = random.Random(rng_master.randrange(1 << 30))
    xi_true = ic_rng.randrange(1, r)
    Q = curve.mul(xi_true, P)
    tasks = []
    uv = []
    for i in range(attempts):
        u = ic_rng.randrange(r)
        v = ic_rng.randrange(r)
        R = curve.add(curve.mul(u, P), curve.mul(v, Q))
        if R is None:
            R = P
            u, v = 1, 0
        tasks.append((i, R))
        uv.append((u, v))

    t0 = time.perf_counter()
    with mp.get_context("fork").Pool(
        workers, initializer=_init_worker,
        initargs=((p, curve.a, curve.b, r), m, s_prime, tau, seed, max_nodes),
    ) as pool:
        results = pool.map(_attempt, tasks, chunksize=1)
    wall = time.perf_counter() - t0
    results.sort(key=lambda x: x["idx"])

    # Verify every attempt against the enumeration oracle, and every decomposition by addition.
    fb_sets = [set(f) for f in fbs]
    enum_ops = len(fbs[0])  # oracle: for each A in F_1, compute R - A and test membership in F_2
    agree = 0
    verified_decomps = 0
    rows = []
    rel_uv = []
    for res, (u, v) in zip(results, uv):
        R = res["R"]
        res["u"], res["v"] = u, v
        exists = R in sums
        res["oracle_exists"] = exists
        res["oracle_ops"] = enum_ops
        if res["status"] == "found":
            A0, A1 = res["decoded"]
            ok = (A0 in fb_sets[0]) and (A1 in fb_sets[1]) and curve.add(A0, A1) == R
            res["decomposition_verified"] = ok
            if ok:
                verified_decomps += 1
                row = [0] * N
                row[fbs[0].index(A0)] += 1
                row[len(fbs[0]) + fbs[1].index(A1)] += 1
                rows.append(row)
                rel_uv.append((u, v))
            agree += int(exists)
        elif res["status"] == "none":
            agree += int(not exists)
        res["agrees_with_oracle"] = (
            (res["status"] == "found" and exists) or (res["status"] == "none" and not exists)
            or res["status"] == "capped"
        )

    # Linear algebra on the collected relations: recover xi and verify by multiplication.
    ic = {"relations": len(rows), "needed": N + 1, "xi_true": xi_true, "xi_recovered": None,
          "verified": False}
    if len(rows) >= N + 1:
        rec = recover_scalar(rows, rel_uv, r)
        if rec is not None:
            xi_rec, k = rec
            ic["xi_recovered"] = xi_rec
            ic["verified"] = curve.mul(xi_rec, P) == Q
            ic["relations_used"] = k
    out["btn"]["index_calculus_pipeline"] = ic

    boot = random.Random(rng_master.randrange(1 << 30))
    n_found = sum(1 for x in results if x["status"] == "found")
    n_capped = sum(1 for x in results if x["status"] == "capped")
    uncapped = [x for x in results if x["status"] != "capped"]
    out["btn"].update({
        "attempts": results,
        "attempt_count": len(results),
        "found": n_found,
        "none": sum(1 for x in results if x["status"] == "none"),
        "capped": n_capped,
        "max_nodes": max_nodes,
        "agree_with_oracle": agree,
        "decompositions_verified": verified_decomps,
        "p_succ": bootstrap_mean([1.0 if x["status"] == "found" else 0.0 for x in results], boot),
        "pred_evals": bootstrap_mean([x["pred_evals"] for x in results], boot),
        "nodes": bootstrap_mean([x["nodes"] for x in results], boot),
        "vertex_visits": bootstrap_mean([x["vertex_visits"] for x in results], boot),
        "seconds": bootstrap_mean([x["seconds"] for x in results], boot),
        "seconds_uncapped": bootstrap_mean([x["seconds"] for x in uncapped], boot),
        "pred_evals_uncapped": bootstrap_mean([x["pred_evals"] for x in uncapped], boot),
        "oracle_ops_per_attempt": enum_ops,
        "pool_wall_s": wall,
        "workers": workers,
    })
    bt = out["btn"]
    print(f"btn: {n_found} found / {bt['none']} none / {n_capped} capped of {len(results)}; "
          f"agree with oracle {agree}/{len(results) - n_capped}; "
          f"pred_evals {bt['pred_evals']['mean']:.0f} [{bt['pred_evals']['lo']:.0f}, "
          f"{bt['pred_evals']['hi']:.0f}]; s/attempt {bt['seconds']['mean']:.2f}; "
          f"pool wall {wall:.0f}s; IC pipeline {ic}", flush=True)
    return out


def derive_comparison(curves: list[dict]) -> dict:
    """Per-target index-calculus cost vs rho, in native units, bit-op bounds, and seconds."""
    table = []
    for c in curves:
        bt = c["btn"]
        if not bt.get("attempts"):
            continue
        b = c["bits"]
        r = c["r"]
        p_succ = bt["p_succ"]["mean"]
        N = bt["N"]
        attempts_per_target = (N + 1) / p_succ if p_succ else None
        pe = bt["pred_evals"]["mean"]
        sec = bt["seconds"]["mean"]
        rho = c["rho"]
        rho_ops = rho["setup_ops_mean"] + rho["query_ops"]["mean"]
        rho_bitops_upper = 20 * b * b * rho_ops
        rho_sec = rho["setup_s_mean"] + rho["query_s"]["mean"]
        row = {
            "bits": b, "r": r, "N": N, "p_succ": p_succ,
            "attempts_per_target": attempts_per_target,
            "btn_pred_evals_per_attempt": pe,
            "btn_seconds_per_attempt": sec,
            "oracle_group_ops_per_attempt": bt["oracle_ops_per_attempt"],
            "btn_over_oracle_bitops_lower": (pe / (20 * b * b * bt["oracle_ops_per_attempt"])
                                            if bt["oracle_ops_per_attempt"] else None),
            "ic_btn_bitops_lower_per_target": (attempts_per_target * pe if attempts_per_target else None),
            "ic_btn_seconds_per_target": (attempts_per_target * sec if attempts_per_target else None),
            "ic_oracle_bitops_upper_per_target": (attempts_per_target * 20 * b * b * bt["oracle_ops_per_attempt"]
                                                 if attempts_per_target else None),
            "rho_group_ops_per_target": rho_ops,
            "rho_bitops_upper_per_target": rho_bitops_upper,
            "rho_seconds_per_target": rho_sec,
            "capped_attempts": bt["capped"],
        }
        row["ic_btn_over_rho_bitops"] = (row["ic_btn_bitops_lower_per_target"] / rho_bitops_upper
                                         if row["ic_btn_bitops_lower_per_target"] else None)
        row["ic_btn_over_rho_seconds"] = (row["ic_btn_seconds_per_target"] / rho_sec
                                          if row["ic_btn_seconds_per_target"] and rho_sec else None)
        table.append(row)
    bs = [t["bits"] for t in table]
    return {
        "per_curve": table,
        "slope_log2_pred_evals_per_bit": fit_slope(bs, [t["btn_pred_evals_per_attempt"] for t in table]),
        "slope_log2_seconds_per_bit": fit_slope(bs, [t["btn_seconds_per_attempt"] for t in table]),
        "slope_log2_nodes_per_bit": fit_slope(bs, [c["btn"]["nodes"]["mean"] for c in curves
                                                   if c["btn"].get("attempts")]),
        "note": "capped attempts are charged at the cap, so slopes including capped rows are lower bounds",
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bits", default="3,4,5,6,7")
    ap.add_argument("--btn-max-bits", type=int, default=5)
    ap.add_argument("--attempts", type=int, default=100)
    ap.add_argument("--attempts-b5", type=int, default=50)
    ap.add_argument("--max-nodes", type=int, default=12_000)
    ap.add_argument("--rho-trials", type=int, default=100)
    ap.add_argument("--workers", type=int, default=max(1, min(10, os.cpu_count() or 1)))
    ap.add_argument("--seed", type=int, default=20261118)
    ap.add_argument("--out", default=f"results/contraction_vs_rho_{date.today().isoformat()}.json")
    args = ap.parse_args()

    rng_master = random.Random(args.seed)
    t0 = time.perf_counter()
    curves = []
    for bits in (int(x) for x in args.bits.split(",")):
        curves.append(run_curve(bits, args, rng_master, args.workers))
    comparison = derive_comparison(curves)
    print("\n== comparison", json.dumps({k: v for k, v in comparison.items() if k != "per_curve"}, indent=1))
    for row in comparison["per_curve"]:
        print(json.dumps(row))
    out = {
        "experiment": "bochum-btn exact contraction vs enumeration oracle vs Pollard rho",
        "date": date.today().isoformat(),
        "args": vars(args),
        "cpu_count": os.cpu_count(),
        "python": sys.version,
        "total_wall_s": time.perf_counter() - t0,
        "curves": curves,
        "comparison": comparison,
    }
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w") as f:
        json.dump(out, f, indent=1, default=lambda o: list(o) if isinstance(o, (set, tuple)) else str(o))
    print(f"\nwrote {args.out} in {out['total_wall_s']:.0f}s")


if __name__ == "__main__":
    main()
