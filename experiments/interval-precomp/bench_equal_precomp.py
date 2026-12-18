#!/usr/bin/env python3
"""Equal-precomputation comparison of plain and negation DP tables.

Pre-registered in PROJECT.md ("Pre-registration (2026-11-24): equal precomputation").
Arms per (N, T) cell:
  P0  plain table, T entries               N0  negation table, T entries
  B   plain, budget = paired N0 precomp, all entries kept, config from plain's tuned curve
  C   plain, budget = paired N0 precomp, keep the T heaviest DPs (Bernstein-Lange selection)
  D   negation, budget = paired P0 precomp, at most T entries
Tuning uses tuning seeds only; the held-out run uses fresh table and secret seeds.

Run detached, e.g.
  setsid nohup nice -n 15 python3 bench_equal_precomp.py > results/equal_precomp_2026-11-24.log 2>&1 &
"""

import argparse
import json
import math
import multiprocessing as mp
import random
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from precomp import PrecompTable, Q, check_group  # noqa: E402

GEN = 7
JMP_CNT = 64
E_GRID = (-4, -3, -2, -1, 0, 1)        # mean jump = N / (8 * 2^dp) * 2^e
DP_SPAN = 2                            # dp grid = base +- DP_SPAN
MAX_EXTEND = 6
TUNE_TABLE_SEEDS = tuple(5_000_000 + j for j in range(5))
TUNE_QUERIES_PER_TABLE = 200
TUNE_SECRET_SEED = 2026112401
HELD_TABLE_SEEDS = tuple(7_000_000 + j for j in range(10))
HELD_QUERIES_PER_TABLE = 100
HELD_SECRET_SEED = 2026112499
BOOT = 4000
BOOT_SEED = 20261124
B_CURVE_FACTORS = (1.0, math.sqrt(2), 2.0, 2 * math.sqrt(2), 4.0)


# ----------------------------------------------------------------------------- pure helpers

def mean_jump(N, dp, e):
    return max(2, int(N / (8 * (1 << dp)) * (2.0 ** e)))


def base_dp(N, T):
    return max(1, int(round(0.5 * math.log2(N / T))))


def verdict(ratio, hi):
    """Pre-registered bars: Supported <= 0.80 with upper bound < 0.90; Refuted >= 0.90."""
    if ratio <= 0.80 and hi < 0.90:
        return "Supported"
    if ratio >= 0.90:
        return "Refuted"
    return "Inconclusive"


def two_stage_indices(n_tables, n_per, boot, seed):
    rng = np.random.default_rng(seed)
    J = rng.integers(0, n_tables, size=(boot, n_tables))
    I = rng.integers(0, n_per, size=(boot, n_tables, n_per))
    return J, I


def two_stage_ratio(X, Y, J, I):
    """Ratio of means sum(X)/sum(Y) for paired (tables x instances) arrays, two-stage bootstrap.

    J (boot x tables) resamples table indices, I (boot x tables x per) instances within each.
    The same draws are applied to X and Y. Returns (point, lo95, hi95).
    """
    X = np.asarray(X, dtype=float)
    Y = np.asarray(Y, dtype=float)
    point = X.sum() / Y.sum()
    xs = X[J[:, :, None], I].sum(axis=(1, 2))
    ys = Y[J[:, :, None], I].sum(axis=(1, 2))
    r = np.sort(xs / ys)
    return float(point), float(np.quantile(r, 0.025)), float(np.quantile(r, 0.975))


def two_stage_mean(X, J, I):
    X = np.asarray(X, dtype=float)
    m = X[J[:, :, None], I].mean(axis=(1, 2))
    return float(X.mean()), float(np.quantile(m, 0.025)), float(np.quantile(m, 0.975))


def breakeven(p_neg, p_plain, c_neg, c_plain):
    """Queries k above which the negation table has lower total cost P + k C.

    0 if it wins at every k (no more precomputation and cheaper queries); inf if never.
    """
    dp_ = p_neg - p_plain
    dc = c_plain - c_neg
    if dc <= 0:
        return 0.0 if dp_ < 0 else math.inf
    return max(0.0, dp_ / dc)


def breakeven_ci(Pn, Pp, Cn, Cp, J, I):
    """Two-stage bootstrap of k*: precomputation resampled by table, queries by table+instance."""
    Pn = np.asarray(Pn, dtype=float)
    Pp = np.asarray(Pp, dtype=float)
    Cn = np.asarray(Cn, dtype=float)
    Cp = np.asarray(Cp, dtype=float)
    point = breakeven(Pn.mean(), Pp.mean(), Cn.mean(), Cp.mean())
    pn = Pn[J].mean(axis=1)
    pp = Pp[J].mean(axis=1)
    cn = Cn[J[:, :, None], I].mean(axis=(1, 2))
    cp = Cp[J[:, :, None], I].mean(axis=(1, 2))
    ks = np.array([breakeven(a, b, c, d) for a, b, c, d in zip(pn, pp, cn, cp)])
    ks.sort()
    lo = ks[int(0.025 * (len(ks) - 1))]
    hi = ks[int(math.ceil(0.975 * (len(ks) - 1)))]
    return float(point), float(lo), float(hi)


def choose_matched(curve, budget):
    """Pick the plain-curve configuration whose tuned precomputation matches `budget`.

    curve: list of dicts with keys T, precomp (mean tuned precomputation), cfg, sorted by T.
    Finds the first consecutive pair bracketing the budget, interpolates log T against
    log P, and returns (T_match, chosen point). Returns (None, None) if not bracketed.
    """
    lb = math.log(budget)
    for a, b in zip(curve, curve[1:]):
        la, lb_ = math.log(a["precomp"]), math.log(b["precomp"])
        if min(la, lb_) <= lb <= max(la, lb_):
            if la == lb_:
                t_match = a["T"]
            else:
                f = (lb - la) / (lb_ - la)
                t_match = math.exp(math.log(a["T"]) + f * (math.log(b["T"]) - math.log(a["T"])))
            pick = a if abs(la - lb) <= abs(lb_ - lb) else b
            return t_match, pick
    return None, None


# ----------------------------------------------------------------------------- workers

def run_table(task):
    """Build one table and run its queries. Every recovery is verified by multiplication."""
    N, spec, seed, queries, max_ops, early_abort = task
    t = PrecompTable(GEN, N, spec["cap_T"], spec["dp"], spec["mj"], JMP_CNT, spec["use_neg"],
                     seed=seed, budget_ops=spec.get("budget", 0), keep_T=spec.get("keep_T", 0))
    ops = []
    fails = 0
    verified = 0
    for k, ws in queries:
        target = (k * GEN) % Q
        ok, rec, o = t.solve(target, max_ops, seed=ws)
        if ok and rec == k and (rec * GEN) % Q == target:
            verified += 1
        else:
            fails += 1
            if early_abort:
                return {"aborted": True, "precomp": t.precomp_ops, "count": t.count}
        ops.append(o)
    return {"aborted": False, "precomp": t.precomp_ops, "count": t.count, "stats": t.stats,
            "ops": ops, "fails": fails, "verified": verified}


def queries_for(bits, kind, n_tables, n_per):
    base = TUNE_SECRET_SEED if kind == "tune" else HELD_SECRET_SEED
    walk0 = 10_000_000 if kind == "tune" else 20_000_000
    out = []
    for j in range(n_tables):
        rng = random.Random(base + 1000 * bits + j)
        out.append([(rng.randrange(1 << bits), walk0 + 1000 * j + i) for i in range(n_per)])
    return out


# ----------------------------------------------------------------------------- tuning

def tune(pool, N, bits, spec_base, T_center, max_ops, label, log):
    """Minimum mean query ops over 5 tuning tables x 200 secrets; widened, edge-extended grid."""
    tq = queries_for(bits, "tune", len(TUNE_TABLE_SEEDS), TUNE_QUERIES_PER_TABLE)
    b0 = base_dp(N, T_center)
    dps = list(range(max(1, b0 - DP_SPAN), b0 + DP_SPAN + 1))
    es = list(E_GRID)
    cache = {}
    for _ in range(MAX_EXTEND + 1):
        todo = [(dp, e) for dp in dps for e in es if (dp, e) not in cache]
        tasks = []
        for dp, e in todo:
            spec = dict(spec_base, dp=dp, mj=mean_jump(N, dp, e))
            for j, s in enumerate(TUNE_TABLE_SEEDS):
                tasks.append(((dp, e), (N, spec, s, tq[j], max_ops, True)))
        res = pool.map(run_table, [t for _, t in tasks], chunksize=1)
        grouped = {}
        for (key, _), r in zip(tasks, res):
            grouped.setdefault(key, []).append(r)
        for key, rs in grouped.items():
            feasible = not any(r["aborted"] for r in rs)
            rec = {"dp": key[0], "e": key[1], "mj": mean_jump(N, key[0], key[1]),
                   "feasible": feasible,
                   "precomp": float(np.mean([r["precomp"] for r in rs])),
                   "count": float(np.mean([r["count"] for r in rs]))}
            if feasible:
                rec["mean_ops"] = float(np.mean([o for r in rs for o in r["ops"]]))
            cache[key] = rec
        feas = [v for v in cache.values() if v["feasible"]]
        if not feas:
            raise RuntimeError(f"{label}: no feasible configuration")
        best = min(feas, key=lambda v: v["mean_ops"])
        extended = False
        if best["dp"] == min(dps) and best["dp"] > 1:
            dps.insert(0, best["dp"] - 1)
            extended = True
        if best["dp"] == max(dps):
            dps.append(best["dp"] + 1)
            extended = True
        if best["e"] == min(es) and mean_jump(N, best["dp"], best["e"] - 1) >= 2:
            es.insert(0, best["e"] - 1)
            extended = True
        if best["e"] == max(es):
            es.append(best["e"] + 1)
            extended = True
        if not extended:
            break
    log(f"  tune {label}: dp={best['dp']} mj={best['mj']} (e={best['e']}) mean_ops={best['mean_ops']:.1f} "
        f"precomp={best['precomp']:.0f} count={best['count']:.1f} [grid dp {min(dps)}..{max(dps)}, "
        f"e {min(es)}..{max(es)}, {len(cache)} configs]")
    return best, sorted(cache.values(), key=lambda v: (v["dp"], v["e"]))


# ----------------------------------------------------------------------------- cell

def summarize_arm(rs, scale):
    ops = np.array([r["ops"] for r in rs], dtype=float)
    agg = {}
    for r in rs:
        for k, v in r["stats"].items():
            agg[k] = agg.get(k, 0) + v
    return {
        "precomp_per_table": [r["precomp"] for r in rs],
        "count_per_table": [r["count"] for r in rs],
        "precomp_mean": float(np.mean([r["precomp"] for r in rs])),
        "count_mean": float(np.mean([r["count"] for r in rs])),
        "failures": int(sum(r["fails"] for r in rs)),
        "verified": int(sum(r["verified"] for r in rs)),
        "mean_ops": float(ops.mean()),
        "kappa_vs_anchor_T": float(ops.mean() / scale),
        "build_stats_total": agg,
        "ops": ops.astype(int).tolist(),
    }


def run_cell(pool, bits, T, log):
    N = 1 << bits
    check_group(GEN, N)
    t0 = time.time()
    max_ops = int(100 * math.sqrt(N / T)) + 10000
    log(f"cell N=2^{bits} T={T}")

    # 1-2. anchors
    p0_best, p0_grid = tune(pool, N, bits, {"use_neg": False, "cap_T": T}, T, max_ops, "P0", log)
    n0_best, n0_grid = tune(pool, N, bits, {"use_neg": True, "cap_T": T}, T, max_ops, "N0", log)
    bud_neg = n0_best["precomp"]
    bud_plain = p0_best["precomp"]

    # 3. plain tuned curve for B
    curve = [{"T": T, "precomp": p0_best["precomp"], "mean_ops": p0_best["mean_ops"],
              "cfg": {"dp": p0_best["dp"], "mj": p0_best["mj"], "e": p0_best["e"]}}]
    curve_grids = {}

    def add_curve_point(Tp):
        mo = int(100 * math.sqrt(N / Tp)) + 10000
        best, grid = tune(pool, N, bits, {"use_neg": False, "cap_T": Tp}, Tp, mo, f"curve T'={Tp}", log)
        curve_grids[str(Tp)] = grid
        curve.append({"T": Tp, "precomp": best["precomp"], "mean_ops": best["mean_ops"],
                      "cfg": {"dp": best["dp"], "mj": best["mj"], "e": best["e"]}})
        curve.sort(key=lambda c: c["T"])

    for f in B_CURVE_FACTORS[1:]:
        add_curve_point(int(round(T * f)))
    f_up = B_CURVE_FACTORS[-1]
    f_dn = 1.0
    while True:
        t_match, pick = choose_matched(curve, bud_neg)
        if pick is not None:
            break
        if bud_neg > max(c["precomp"] for c in curve):
            f_up *= math.sqrt(2)
            add_curve_point(int(round(T * f_up)))
        else:
            f_dn /= math.sqrt(2)
            add_curve_point(max(8, int(round(T * f_dn))))
        if len(curve) > 14:
            raise RuntimeError("could not bracket the budget on the plain curve")
    log(f"  B matched: budget {bud_neg:.0f} -> T' ~ {t_match:.0f}, config of T'={pick['T']} "
        f"dp={pick['cfg']['dp']} mj={pick['cfg']['mj']}")

    # 4-5. C and D
    c_best, c_grid = tune(pool, N, bits, {"use_neg": False, "cap_T": 64 * T, "keep_T": T,
                                          "budget": int(round(bud_neg))}, T, max_ops, "C", log)
    d_best, d_grid = tune(pool, N, bits, {"use_neg": True, "cap_T": T,
                                          "budget": int(round(bud_plain))}, T, max_ops, "D", log)

    # 6. held-out
    hq = queries_for(bits, "held", len(HELD_TABLE_SEEDS), HELD_QUERIES_PER_TABLE)
    p0_spec = {"use_neg": False, "cap_T": T, "dp": p0_best["dp"], "mj": p0_best["mj"]}
    n0_spec = {"use_neg": True, "cap_T": T, "dp": n0_best["dp"], "mj": n0_best["mj"]}
    tasks = [(N, p0_spec, s, hq[j], max_ops, False) for j, s in enumerate(HELD_TABLE_SEEDS)]
    tasks += [(N, n0_spec, s, hq[j], max_ops, False) for j, s in enumerate(HELD_TABLE_SEEDS)]
    res = pool.map(run_table, tasks, chunksize=1)
    nt = len(HELD_TABLE_SEEDS)
    p0_rs, n0_rs = res[:nt], res[nt:]
    tasks = []
    for j, s in enumerate(HELD_TABLE_SEEDS):
        bn = n0_rs[j]["precomp"]
        bp = p0_rs[j]["precomp"]
        tasks.append((N, {"use_neg": False, "cap_T": 64 * T, "dp": pick["cfg"]["dp"],
                          "mj": pick["cfg"]["mj"], "budget": bn}, s, hq[j], max_ops, False))
        tasks.append((N, {"use_neg": False, "cap_T": 64 * T, "keep_T": T, "dp": c_best["dp"],
                          "mj": c_best["mj"], "budget": bn}, s, hq[j], max_ops, False))
        tasks.append((N, {"use_neg": True, "cap_T": T, "dp": d_best["dp"], "mj": d_best["mj"],
                          "budget": bp}, s, hq[j], max_ops, False))
    res = pool.map(run_table, tasks, chunksize=1)
    b_rs, c_rs, d_rs = res[0::3], res[1::3], res[2::3]

    scale = math.sqrt(N / T)
    arms = {name: summarize_arm(rs, scale) for name, rs in
            (("P0", p0_rs), ("N0", n0_rs), ("B", b_rs), ("C", c_rs), ("D", d_rs))}
    J, I = two_stage_indices(nt, HELD_QUERIES_PER_TABLE, BOOT, BOOT_SEED + bits * 100000 + T)
    for a in arms.values():
        m, lo, hi = two_stage_mean(a["ops"], J, I)
        a["mean_ops_ci95"] = [lo, hi]
        a["kappa_ci95"] = [lo / scale, hi / scale]
    ratios = {}
    for name, num, den in (("R_A_mem", "N0", "P0"), ("R_B_primary", "N0", "B"),
                           ("R_C_bl", "N0", "C"), ("R_D_negbudget", "D", "P0")):
        pt, lo, hi = two_stage_ratio(arms[num]["ops"], arms[den]["ops"], J, I)
        ratios[name] = {"num": num, "den": den, "ratio": pt, "ci95": [lo, hi],
                        "verdict": verdict(pt, hi)}
    precomp_ratio = {
        "N0_over_P0": arms["N0"]["precomp_mean"] / arms["P0"]["precomp_mean"],
        "B_over_N0": arms["B"]["precomp_mean"] / arms["N0"]["precomp_mean"],
        "C_over_N0": arms["C"]["precomp_mean"] / arms["N0"]["precomp_mean"],
        "D_over_P0": arms["D"]["precomp_mean"] / arms["P0"]["precomp_mean"],
    }
    kstar = breakeven_ci(arms["N0"]["precomp_per_table"], arms["P0"]["precomp_per_table"],
                         arms["N0"]["ops"], arms["P0"]["ops"], J, I)
    row = {
        "bits": bits, "N": N, "T": T, "max_ops": max_ops,
        "tables": nt, "queries_per_table": HELD_QUERIES_PER_TABLE,
        "configs": {
            "P0": {k: p0_best[k] for k in ("dp", "mj", "e")},
            "N0": {k: n0_best[k] for k in ("dp", "mj", "e")},
            "B": dict(pick["cfg"], from_curve_T=pick["T"], T_match=t_match),
            "C": {k: c_best[k] for k in ("dp", "mj", "e")},
            "D": {k: d_best[k] for k in ("dp", "mj", "e")},
        },
        "tuning_budgets": {"neg": bud_neg, "plain": bud_plain},
        "plain_curve": curve,
        "arms": arms,
        "ratios": ratios,
        "precomp_ratio": precomp_ratio,
        "breakeven_k_equal_memory": {"point": kstar[0], "ci95": [kstar[1], kstar[2]]},
        "seconds": round(time.time() - t0, 1),
    }
    tuning = {"bits": bits, "T": T, "P0": p0_grid, "N0": n0_grid, "C": c_grid, "D": d_grid,
              "curve": curve_grids}
    rr = ratios
    log(f"  held-out: P0 {arms['P0']['mean_ops']:.0f} N0 {arms['N0']['mean_ops']:.0f} "
        f"B {arms['B']['mean_ops']:.0f} (T'={arms['B']['count_mean']:.0f}) C {arms['C']['mean_ops']:.0f} "
        f"D {arms['D']['mean_ops']:.0f} | fails "
        f"{[arms[a]['failures'] for a in ('P0', 'N0', 'B', 'C', 'D')]}")
    for k, v in rr.items():
        log(f"  {k}: {v['ratio']:.4f} [{v['ci95'][0]:.4f}, {v['ci95'][1]:.4f}] {v['verdict']}")
    log(f"  precomp ratios {json.dumps({k: round(v, 4) for k, v in precomp_ratio.items()})}; "
        f"k* = {kstar[0]:.1f} [{kstar[1]:.1f}, {kstar[2]:.1f}] ({row['seconds']}s)")
    return row, tuning


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bits", nargs="+", type=int, default=[32, 36])
    ap.add_argument("--T", nargs="+", type=int, default=[256, 1024, 4096])
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", default=str(HERE / "results" / "equal_precomp_eval_2026-11-24.json"))
    ap.add_argument("--tuning-out", default=str(HERE / "results" / "equal_precomp_tuning_2026-11-24.json"))
    args = ap.parse_args()

    out = Path(args.out)
    tout = Path(args.tuning_out)
    for p in (out, tout):
        if p.exists():
            raise SystemExit(f"refusing to overwrite {p}")
    out.parent.mkdir(parents=True, exist_ok=True)

    def log(msg):
        print(time.strftime("%H:%M:%S"), msg, flush=True)

    rows, tunings = [], []
    ctx = mp.get_context("fork")
    with ctx.Pool(args.workers) as pool:
        for bits in args.bits:
            for T in args.T:
                row, tun = run_cell(pool, bits, T, log)
                rows.append(row)
                tunings.append(tun)
                out.with_suffix(".partial.json").write_text(json.dumps(rows))
    rb = [r["ratios"]["R_B_primary"]["ratio"] for r in rows]
    summary = {
        "geomean_R_B": float(math.exp(np.mean(np.log(rb)))),
        "cells_supported_B": sum(r["ratios"]["R_B_primary"]["verdict"] == "Supported" for r in rows),
        "cells_refuted_B": sum(r["ratios"]["R_B_primary"]["verdict"] == "Refuted" for r in rows),
    }
    if summary["cells_supported_B"] == len(rows):
        summary["primary_verdict"] = "survives at equal precomputation"
    elif summary["geomean_R_B"] >= 0.90:
        summary["primary_verdict"] = "refuted at equal precomputation"
    else:
        summary["primary_verdict"] = "partly supported"
    log(f"summary {json.dumps(summary)}")
    out.write_text(json.dumps({"summary": summary, "cells": rows}, indent=1))
    tout.write_text(json.dumps(tunings, indent=1))
    partial = out.with_suffix(".partial.json")
    if partial.exists():
        partial.unlink()
    log(f"saved {out} and {tout}")


if __name__ == "__main__":
    main()
