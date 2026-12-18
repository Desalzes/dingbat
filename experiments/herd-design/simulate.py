"""Stage B driver: paired idealized point-collision simulation of designs against SOTAv2.

Usage: python3 simulate.py --designs designs/n1_a.json designs/n1_c.json --bits 32 --trials 20000 \
           --out results/stageB_sim_<date>.json [--procs 3]
Every design runs on trial seeds 0..trials-1 (secret and random stream derived from the seed), so
the comparison is paired. R = SOTAv2 mean steps / design mean steps, paired bootstrap 95%.
The C core (simulate.c) is compiled on demand.
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from model import Design, constant, sotav2_design  # noqa: E402

BIN = HERE / "simulate"
REC = np.dtype([("steps", "<u8"), ("hi", "<i4"), ("hj", "<i4"), ("same", "<i4"), ("pad", "<i4")])


def build():
    src = HERE / "simulate.c"
    if not BIN.exists() or BIN.stat().st_mtime < src.stat().st_mtime:
        subprocess.run(["gcc", "-O3", "-o", str(BIN), str(src), "-lm"], check=True)


def write_spec(design: Design, path: Path):
    with open(path, "w") as f:
        f.write(f"{design.m} {len(design.herds)}\n")
        for h in design.herds:
            f.write(f"{h.a} {-1 if h.r is None else h.r} {h.w:.12g} {len(h.p)}\n")
            for b in range(len(h.p)):
                f.write(f"{h.edges[b]:.12g} {h.edges[b + 1]:.12g} {h.p[b]:.12g}\n")


def run(design: Design, bits: int, trials: int, seed0: int, tag: str, workdir: Path):
    spec = workdir / f"{tag}.spec"
    outp = workdir / f"{tag}_{bits}.bin"
    write_spec(design, spec)
    return subprocess.Popen([str(BIN), str(spec), str(bits), str(trials), str(seed0), str(outp)]), outp


def boot_mean(x, B=2000, seed=1):
    rng = np.random.default_rng(seed)
    n = len(x)
    ms = np.sort([x[rng.integers(0, n, n)].mean() for _ in range(B)])
    return float(ms[int(0.025 * B)]), float(ms[int(0.975 * B)])


def boot_ratio(base, var, B=2000, seed=2):
    rng = np.random.default_rng(seed)
    n = len(base)
    rs = np.sort([base[i].sum() / var[i].sum() for i in (rng.integers(0, n, n) for _ in range(B))])
    return float(rs[int(0.025 * B)]), float(rs[int(0.975 * B)])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--designs", nargs="+", required=True)
    ap.add_argument("--bits", type=int, nargs="+", default=[32])
    ap.add_argument("--trials", type=int, default=20000)
    ap.add_argument("--seed0", type=int, default=0)
    ap.add_argument("--procs", type=int, default=3)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    build()
    work = HERE / "results" / "sim_work"
    work.mkdir(parents=True, exist_ok=True)
    designs = [("sotav2", sotav2_design())] + [(Path(p).stem, Design.load(p)) for p in args.designs]
    t0 = time.time()
    jobs = [(tag, d, bits) for bits in args.bits for tag, d in designs]
    outs = {}
    running = []
    for tag, d, bits in jobs:
        while len(running) >= args.procs:
            for pr in list(running):
                if pr.poll() is not None:
                    running.remove(pr)
            time.sleep(0.2)
        pr, outp = run(d, bits, args.trials, args.seed0, tag, work)
        running.append(pr)
        outs[(tag, bits)] = outp
    for pr in running:
        pr.wait()
    rows = []
    for bits in args.bits:
        N = 1 << bits
        sq = math.sqrt(N)
        base = np.fromfile(outs[("sotav2", bits)], dtype=REC)["steps"].astype(float)
        for tag, d in designs:
            rec = np.fromfile(outs[(tag, bits)], dtype=REC)
            x = rec["steps"].astype(float)
            assert len(x) == args.trials
            lo, hi = boot_mean(x / sq)
            row = {"design": tag, "bits": bits, "trials": args.trials, "model_constant": constant(d),
                   "c": float(x.mean() / sq), "c_ci95": [lo, hi], "median_c": float(np.median(x) / sq),
                   "solved_by": {}}
            pairs = {}
            for hi_, hj_, same in zip(rec["hi"], rec["hj"], rec["same"]):
                key = f"{min(hi_, hj_)}-{max(hi_, hj_)}-{'same' if same else 'opp'}"
                pairs[key] = pairs.get(key, 0) + 1
            row["solved_by"] = {k: v / args.trials for k, v in sorted(pairs.items())}
            if tag != "sotav2":
                rlo, rhi = boot_ratio(base, x)
                row["R"] = float(base.mean() / x.mean())
                row["R_ci95"] = [rlo, rhi]
                dlo, dhi = boot_mean((base - x) / sq)
                row["paired_diff_c"] = float((base - x).mean() / sq)
                row["paired_diff_ci95"] = [dlo, dhi]
            rows.append(row)
            print(json.dumps(row))
    json.dump({"date": time.strftime("%Y-%m-%d"), "rows": rows, "seconds": time.time() - t0},
              open(args.out, "w"), indent=1)
    print("seconds", round(time.time() - t0))


if __name__ == "__main__":
    main()
