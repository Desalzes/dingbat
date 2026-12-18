"""Stage A search over herd designs in the hazard model (numpy only).

Two layers:
  floors     rank herd-type families (multipliers a <= 4, residues mod m <= 8, up to four herds,
             weights on a 0.05 grid) by their density-free family floor (PROJECT.md, "Model").
  densities  for one family, optimize piecewise-constant start densities and herd weights by
             multi-restart hill climbing followed by a finite-difference gradient polish.
  stageA     both: floors, then N1 (SOTAv2's family) and the best distinct N2 families.

Usage:
  python3 optimize.py floors --out results/stageA_floors_<date>.json
  python3 optimize.py densities --family "4;0:0;1:0;2:2" --restarts 4 --iters 6000 --out designs/x.json
  python3 optimize.py stageA --out results/stageA_model_<date>.json --n2 6 --procs 4
A family string is "m;a:r;a:r;..." with r = "-" for an unrestricted herd.
"""
from __future__ import annotations

import argparse
import json
import math
import multiprocessing as mp
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from model import Design, Herd, constant, family_floor, floor_table, jensen_floor, sotav2_design  # noqa: E402

HERE = Path(__file__).resolve().parent
A_MARGIN = 0.25       # wild offsets live on [-A, a + A]
B_TAME = 0.25         # tame offsets live on [0, B]
NB_PER_UNIT = 40 / 1.5
NB_TAME = 8


def parse_family(s: str):
    parts = s.split(";")
    m = int(parts[0])
    types = []
    for p in parts[1:]:
        a, r = p.split(":")
        types.append((int(a), None if r == "-" else int(r)))
    return m, types


def family_str(m, types):
    return ";".join([str(m)] + [f"{a}:{'-' if r is None else r}" for a, r in types])


class Template:
    """Fixed bin edges per herd; free parameters are bin log-weights and herd logits."""

    def __init__(self, m: int, types, nb_per_unit=NB_PER_UNIT, nb_tame=NB_TAME):
        self.m = m
        self.types = list(types)
        self.edges = []
        for a, _ in self.types:
            if a == 0:
                self.edges.append(np.linspace(0.0, B_TAME, nb_tame + 1))
            else:
                length = a + 2 * A_MARGIN
                nb = int(round(nb_per_unit * length))
                self.edges.append(np.linspace(-A_MARGIN, a + A_MARGIN, nb + 1))
        self.sizes = [len(e) - 1 for e in self.edges]
        self.n_params = sum(self.sizes) + len(self.types)

    def design(self, x: np.ndarray, name="design") -> Design:
        herds = []
        pos = 0
        logits = x[-len(self.types):]
        w = np.exp(logits - logits.max())
        w /= w.sum()
        for i, (a, r) in enumerate(self.types):
            lw = x[pos:pos + self.sizes[i]]
            pos += self.sizes[i]
            p = np.exp(lw - lw.max())
            herds.append(Herd(a, r, float(w[i]), self.edges[i], p / p.sum()))
        return Design(name, self.m, herds)

    def init(self, rng: np.random.Generator, kind: str) -> np.ndarray:
        x = []
        for i, (a, r) in enumerate(self.types):
            e = self.edges[i]
            mid = 0.5 * (e[1:] + e[:-1])
            if a == 0:
                x.append(rng.normal(0, 0.2, len(mid)) if kind != "narrow" else
                         np.where(mid < 0.05, 0.0, -6.0) + rng.normal(0, 0.1, len(mid)))
            else:
                inside = (mid >= -0.03) & (mid <= a + 0.03)
                base = np.where(inside, 0.0, -8.0)
                if kind == "random":
                    base = base + rng.normal(0, 1.0, len(mid))
                else:
                    base = base + rng.normal(0, 0.2, len(mid))
                x.append(base)
        h = len(self.types)
        if h == 1:
            x.append(np.zeros(1))
        else:
            x.append(np.log(np.full(h, 1.0 / h)) + rng.normal(0, 0.2, h))
        return np.concatenate(x)


def cost(tpl: Template, x: np.ndarray, step: float) -> float:
    return constant(tpl.design(x), step)


def hill_climb(tpl: Template, x0: np.ndarray, iters: int, rng: np.random.Generator, step: float,
               sigma0: float = 0.5, log=None):
    x = x0.copy()
    fx = cost(tpl, x, step)
    sigma = sigma0
    n = len(x)
    stall = 0
    for it in range(iters):
        y = x.copy()
        if rng.random() < 0.15:
            y += rng.normal(0, sigma * 0.3, n)
        else:
            idx = rng.integers(0, n, 3)
            y[idx] += rng.normal(0, sigma, 3)
        fy = cost(tpl, y, step)
        if fy < fx:
            x, fx = y, fy
            stall = 0
        else:
            stall += 1
        if (it + 1) % 1000 == 0:
            sigma *= 0.6
            if log:
                log(f"  it {it + 1} c {fx:.5f} sigma {sigma:.3f}")
    return x, fx


def polish(tpl: Template, x0: np.ndarray, step: float, max_steps: int = 150, log=None):
    """Finite-difference gradient descent with backtracking line search."""
    x = x0.copy()
    fx = cost(tpl, x, step)
    n = len(x)
    h = 1e-3
    lr = 1.0
    for s in range(max_steps):
        g = np.zeros(n)
        for i in range(n):
            y = x.copy()
            y[i] += h
            g[i] = (cost(tpl, y, step) - fx) / h
        gn = np.linalg.norm(g)
        if gn < 1e-7:
            break
        d = -g / gn
        improved = False
        for _ in range(12):
            y = x + lr * d
            fy = cost(tpl, y, step)
            if fy < fx - 1e-9:
                x, fx = y, fy
                improved = True
                lr *= 1.5
                break
            lr *= 0.5
        if log and (s + 1) % 10 == 0:
            log(f"  polish {s + 1} c {fx:.6f} lr {lr:.4f}")
        if not improved or lr < 1e-6:
            break
    return x, fx


def optimize_family(m, types, restarts=4, iters=6000, seed=0, step=1 / 800, final_step=1 / 1600,
                    polish_steps=150, name=None, log=print, nb_per_unit=NB_PER_UNIT, nb_tame=NB_TAME):
    tpl = Template(m, types, nb_per_unit, nb_tame)
    rng = np.random.default_rng(seed)
    best = (math.inf, None)
    kinds = ["uniform", "narrow", "random", "uniform"]
    t0 = time.time()
    for r in range(restarts):
        x0 = tpl.init(rng, kinds[r % len(kinds)])
        x, fx = hill_climb(tpl, x0, iters, rng, step, log=None)
        if log:
            log(f"{family_str(m, types)} restart {r} hill {fx:.5f} ({time.time() - t0:.0f}s)")
        if fx < best[0]:
            best = (fx, x)
    x, fx = polish(tpl, best[1], step, polish_steps, log=None)
    d = tpl.design(x, name or family_str(m, types))
    c_fine = constant(d, final_step)
    c_finer = constant(d, final_step / 2)
    fl = family_floor(m, types, [h.w for h in d.herds])
    jf = jensen_floor(d, final_step)
    d.notes = {"family": family_str(m, types), "constant": c_fine, "constant_step_3200": c_finer,
               "family_floor_at_weights": fl, "jensen_floor": jf, "restarts": restarts, "iters": iters,
               "seed": seed, "search_step": step, "nb_per_unit": nb_per_unit, "nb_tame": nb_tame,
               "seconds": time.time() - t0}
    if log:
        log(f"{family_str(m, types)} polished {fx:.5f} fine {c_fine:.5f} (step/2 {c_finer:.5f}) "
            f"floor@w {fl:.4f} jensen {jf:.4f} weights {[round(h.w, 3) for h in d.herds]} "
            f"({time.time() - t0:.0f}s)")
    return d


def _worker(args):
    m, types, kw = args
    return optimize_family(m, types, log=None, **kw).to_json()


def distinct_families(rows, n: int, exclude_sotav2: bool = True):
    """Top n floor rows with distinct multiplier/residue structure (up to a shift of k and a
    sign flip of all residues)."""
    out, seen = [], set()
    for row in rows:
        m, types = row["m"], [tuple(t) for t in row["types"]]
        g = math.gcd(m, *[a for a, _ in types], *[r for _, r in types if r is not None])
        if g > 1 and all(r is not None for _, r in types):
            continue   # scaled copy of a smaller-m design (same hazard)
        if exclude_sotav2 and sorted(a for a, _ in types) in ([0, 1],) and m == 2:
            if any(r is None for _, r in types):
                continue
        key = None
        for s in range(m):
            for sign in (1, -1):
                k = tuple(sorted((a, -1 if r is None else (sign * (r - a * s)) % m) for a, r in types))
                key = (m, k) if key is None else min(key, (m, k))
        if key in seen:
            continue
        seen.add(key)
        out.append(row)
        if len(out) >= n:
            break
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["floors", "densities", "stageA"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--family")
    ap.add_argument("--restarts", type=int, default=4)
    ap.add_argument("--iters", type=int, default=6000)
    ap.add_argument("--polish", type=int, default=150)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--n2", type=int, default=6, help="number of distinct N2 families to optimize")
    ap.add_argument("--procs", type=int, default=4)
    ap.add_argument("--max-m", type=int, default=8)
    ap.add_argument("--cross-same", default="bound", choices=["bound", "uniform"])
    ap.add_argument("--floors", help="existing floors json to reuse (stageA)")
    ap.add_argument("--bins-per-unit", type=float, default=NB_PER_UNIT)
    ap.add_argument("--tame-bins", type=int, default=NB_TAME)
    args = ap.parse_args()
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "designs").mkdir(exist_ok=True)

    if args.cmd == "floors":
        t0 = time.time()
        rows = floor_table(m_values=tuple(range(1, args.max_m + 1)), max_herds=4, cross_same=args.cross_same)
        json.dump({"rows": rows, "cross_same": args.cross_same, "seconds": time.time() - t0},
                  open(args.out, "w"), indent=1)
        for r in rows[:20]:
            print(r)
        print("seconds", round(time.time() - t0))
        return

    if args.cmd == "densities":
        m, types = parse_family(args.family)
        d = optimize_family(m, types, args.restarts, args.iters, args.seed, polish_steps=args.polish,
                            nb_per_unit=args.bins_per_unit, nb_tame=args.tame_bins)
        d.save(args.out)
        return

    # stageA
    t0 = time.time()
    if args.floors:
        rows = json.load(open(args.floors))["rows"]
    else:
        rows = floor_table(m_values=tuple(range(1, args.max_m + 1)), max_herds=4)
        json.dump({"rows": rows}, open(HERE / "results" / "stageA_floors_tmp.json", "w"))
    print("floors done", round(time.time() - t0), "s; top rows:")
    for r in rows[:10]:
        print(" ", round(r["floor"], 4), family_str(r["m"], [tuple(t) for t in r["types"]]), np.round(r["weights"], 2))
    n2 = distinct_families(rows, args.n2)
    common = dict(restarts=args.restarts, iters=args.iters, seed=args.seed, polish_steps=args.polish,
                  nb_per_unit=args.bins_per_unit, nb_tame=args.tame_bins)
    jobs = [(2, [(0, None), (1, 0)], dict(common, name="n1"))]
    for i, row in enumerate(n2):
        jobs.append((row["m"], [tuple(t) for t in row["types"]],
                     dict(common, seed=args.seed + 1 + i, name=f"n2_{i}")))
    ctx = mp.get_context("fork")
    with ctx.Pool(min(args.procs, len(jobs))) as pool:
        designs = pool.map(_worker, jobs)
    out = {"date": time.strftime("%Y-%m-%d"), "sotav2_constant": constant(sotav2_design()),
           "floors_top": rows[:30], "designs": designs, "seconds": time.time() - t0}
    for dj in designs:
        Design.from_json(dj).save(HERE / "designs" / f"{dj['name']}.json")
        print(dj["name"], dj["notes"]["family"], "c", round(dj["notes"]["constant"], 5),
              "floor@w", round(dj["notes"]["family_floor_at_weights"], 4),
              "weights", [round(h["w"], 3) for h in dj["herds"]])
    json.dump(out, open(args.out, "w"), indent=1)
    print("seconds", round(time.time() - t0))


if __name__ == "__main__":
    main()
