"""Stage C / D driver: tune herd designs on seeds >= 10000 and evaluate them held-out, paired
against SOTAv2, in the C walk (walk/_herd_walk.c).

  python3 bench_walk.py tune --designs designs/n1_a.json --bits 36 --trials 1000 \
      --kc 128 256 512 1024 --dp 1 2 3 --jc 512 1024 2048 --out results/tune_<...>.json
  python3 bench_walk.py eval --designs designs/n1_a.json --bits 36 --trials 4000 \
      --base-cell 256,2,1024 --tune results/tune_36.json --out results/stageC_36.json

Trial s uses hidden scalar random.Random(s).randrange(N), mix key 7919 s + 1 and C seed s (as
kangaroo-n's bench scripts); tuning uses s >= 10000, evaluation s = 0..trials-1. N = 2^bits + 1.
Score = mean ops / sqrt(N) with failures counted at the ops they spent. R = SOTAv2 ops / design
ops, paired bootstrap 95% (2,000 resamples). Every recovered key is verified by multiplication.
--dp-cap caps the distinguished-point table (Stage D).
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import multiprocessing as mp
import random
import statistics
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "walk"))
from herd_backend import load_design, solve_herd  # noqa: E402

Q = (1 << 61) - 1
_DESIGNS = {}


def _design(name):
    if name not in _DESIGNS:
        _DESIGNS[name] = load_design(name)
    return _DESIGNS[name]


def trial(a):
    name, N, seed, kc, dp, jc, dp_cap = a
    x = random.Random(seed).randrange(N)
    mk = seed * 7919 + 1
    r = solve_herd(N, x, mk, seed, _design(name), kang_cnt=kc, dp_bits=dp, jmp_cnt=jc, dp_cap=dp_cap)
    ok = r.x == x
    assert r.x is None or ok, "WRONG KEY"
    if ok:
        assert (r.x % Q) == (x % Q), "WRONG KEY VERIFY"   # h = x G in Z_Q: x G == r.x G
    return (int(ok), r.ops, r.setup_ops, r.restarts, r.cycles, r.merges, r.dps_stored, r.dp_rejected,
            r.solved_i, r.solved_j, r.solved_same)


def boot_mean(x, B=2000, seed=1):
    rng = np.random.default_rng(seed)
    x = np.asarray(x, float)
    n = len(x)
    ms = np.sort([x[rng.integers(0, n, n)].mean() for _ in range(B)])
    return float(ms[int(0.025 * B)]), float(ms[int(0.975 * B)])


def boot_ratio(base, var, B=2000, seed=2):
    rng = np.random.default_rng(seed)
    base = np.asarray(base, float)
    var = np.asarray(var, float)
    n = len(base)
    rs = np.sort([base[i].sum() / var[i].sum() for i in (rng.integers(0, n, n) for _ in range(B))])
    return float(rs[int(0.025 * B)]), float(rs[int(0.975 * B)])


def run_cell(pool, name, N, seeds, kc, dp, jc, dp_cap, chunk=8):
    return pool.map(trial, [(name, N, s, kc, dp, jc, dp_cap) for s in seeds], chunksize=chunk)


def summarize(rs, N, kc):
    sq = math.sqrt(N)
    ops = [r[1] for r in rs]
    c = [o / sq for o in ops]
    lo, hi = boot_mean(c)
    pairs = {}
    for r in rs:
        if r[0]:
            key = f"{min(r[8], r[9])}-{max(r[8], r[9])}-{'same' if r[10] else 'opp'}"
            pairs[key] = pairs.get(key, 0) + 1
    return dict(success=sum(r[0] for r in rs) / len(rs), c=round(statistics.mean(c), 4),
                c_ci95=[round(lo, 4), round(hi, 4)], median_c=round(statistics.median(c), 4),
                setup_c=round(statistics.mean(r[2] / sq for r in rs), 4),
                restarts=round(statistics.mean(r[3] for r in rs), 1),
                cycles=round(statistics.mean(r[4] for r in rs), 1),
                merges=round(statistics.mean(r[5] for r in rs), 1),
                dps_stored=round(statistics.mean(r[6] for r in rs), 1),
                dp_rejected=round(statistics.mean(r[7] for r in rs), 1),
                solved_by={k: round(v / len(rs), 4) for k, v in sorted(pairs.items())}), ops


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["tune", "eval"])
    ap.add_argument("--designs", nargs="+", required=True)
    ap.add_argument("--bits", type=int, required=True)
    ap.add_argument("--trials", type=int, default=1000)
    ap.add_argument("--kc", type=int, nargs="+", default=[256, 512, 1024])
    ap.add_argument("--dp", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--jc", type=int, nargs="+", default=[1024, 2048, 8192])
    ap.add_argument("--dp-cap", type=int, default=0)
    ap.add_argument("--base-cell", help="kc,dp,jc of the SOTAv2 baseline (eval)")
    ap.add_argument("--tune", nargs="*", default=[], help="tune json files to pick each design's cell (eval)")
    ap.add_argument("--procs", type=int, default=6)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    N = (1 << a.bits) + 1
    t0 = time.time()
    rows = []
    with mp.get_context("fork").Pool(a.procs) as pool:
        if a.cmd == "tune":
            seeds = range(10000, 10000 + a.trials)
            for name in a.designs:
                for kc, dp, jc in itertools.product(a.kc, a.dp, a.jc):
                    t1 = time.time()
                    rs = run_cell(pool, name, N, seeds, kc, dp, jc, a.dp_cap)
                    summ, _ = summarize(rs, N, kc)
                    row = dict(design=name, bits=a.bits, trials=a.trials, kang_cnt=kc, dp_bits=dp, jmp_cnt=jc,
                               dp_cap=a.dp_cap, score=summ["c"], **summ, seconds=round(time.time() - t1, 1))
                    rows.append(row)
                    print(json.dumps({k: row[k] for k in ("design", "kang_cnt", "dp_bits", "jmp_cnt", "score",
                                                           "success", "dps_stored", "seconds")}), flush=True)
        else:
            seeds = range(a.trials)
            bk, bd, bj = (int(v) for v in a.base_cell.split(","))
            tuned = []
            for f in a.tune:
                tuned += json.load(open(f))
            cells = [("sotav2", "base", bk, bd, bj)]
            for name in a.designs:
                mine = [r for r in tuned if r["design"] == name and r["bits"] == a.bits and r.get("dp_cap", 0) == a.dp_cap]
                if mine:
                    b = min(mine, key=lambda r: r["score"])
                    cells.append((name, Path(name).stem, b["kang_cnt"], b["dp_bits"], b["jmp_cnt"]))
                cells.append((name, Path(name).stem + "@base", bk, bd, bj))
            base_ops = None
            sq = math.sqrt(N)
            for name, label, kc, dp, jc in cells:
                t1 = time.time()
                rs = run_cell(pool, name, N, seeds, kc, dp, jc, a.dp_cap)
                summ, ops = summarize(rs, N, kc)
                row = dict(design=name, cell=label, bits=a.bits, trials=a.trials, kang_cnt=kc, dp_bits=dp,
                           jmp_cnt=jc, dp_cap=a.dp_cap, **summ, seconds=round(time.time() - t1, 1))
                if label == "base":
                    base_ops = ops
                else:
                    rlo, rhi = boot_ratio(base_ops, ops)
                    row["R"] = round(sum(base_ops) / sum(ops), 4)
                    row["R_ci95"] = [round(rlo, 4), round(rhi, 4)]
                    diff = [(x - y) / sq for x, y in zip(base_ops, ops)]
                    dlo, dhi = boot_mean(diff, seed=12)
                    row["paired_diff_c"] = round(statistics.mean(diff), 4)
                    row["paired_diff_ci95"] = [round(dlo, 4), round(dhi, 4)]
                rows.append(row)
                print(json.dumps(row), flush=True)
    Path(a.out).write_text(json.dumps(rows, indent=1))
    print("seconds", round(time.time() - t0))


if __name__ == "__main__":
    main()
