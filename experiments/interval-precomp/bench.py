import argparse
import json
import math
import random
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from precomp import PrecompTable, Q


def bootstrap_ci(vals, n_resamples=2000, seed=42):
    rng = random.Random(seed)
    n = len(vals)
    means = []
    for _ in range(n_resamples):
        s = sum(vals[rng.randrange(n)] for _ in range(n))
        means.append(s / n)
    means.sort()
    return [means[int(0.025 * n_resamples)], means[int(0.975 * n_resamples)]]


def bootstrap_ratio_ci(num_vals, den_vals, n_resamples=2000, seed=42):
    rng = random.Random(seed)
    n = len(num_vals)
    ratios = []
    for _ in range(n_resamples):
        s_num = 0.0
        s_den = 0.0
        for _ in range(n):
            idx = rng.randrange(n)
            s_num += num_vals[idx]
            s_den += den_vals[idx]
        ratios.append(s_num / s_den)
    ratios.sort()
    return [ratios[int(0.025 * n_resamples)], ratios[int(0.975 * n_resamples)]]


def eval_cell(args):
    N, T, dp_bits, mean_jump, use_neg, trials, seed_offset, tbl_seed = args
    gen = 7
    max_ops = int(100 * math.sqrt(N / T)) + 10000
    tbl = PrecompTable(gen=gen, N=N, target_T=T, dp_bits=dp_bits,
                       mean_jump=mean_jump, jmp_cnt=64, use_neg=use_neg, seed=tbl_seed)
    rng = random.Random(1000003 + seed_offset)
    ops_list = []
    failures = 0
    for i in range(trials):
        k = rng.randrange(N)
        target = (k * gen) % Q
        ok, rec_k, ops = tbl.solve(target, max_ops=max_ops, seed=seed_offset * 10000 + i + 1)
        if not ok or rec_k != k:
            failures += 1
        ops_list.append(ops)
    return {
        "dp_bits": dp_bits,
        "mean_jump": mean_jump,
        "use_neg": use_neg,
        "table_count": tbl.count,
        "precomp_ops": tbl.precomp_ops,
        "failures": failures,
        "ops_list": ops_list,
    }


def tune_arm(N, T, use_neg, tune_trials=200):
    base_dp = max(2, int(round(0.5 * math.log2(N / T))))
    dp_cands = sorted(set(max(1, base_dp + d) for d in (-2, -1, 0, 1, 2)))
    # Mean jump candidates: keep dp_len * mean_jump <= N / 2
    best_score = float("inf")
    best_cfg = None
    tasks = []
    for dp in dp_cands:
        dp_len = 1 << dp
        mj_center = max(4, N // (8 * dp_len))
        for mj in sorted(set([max(2, mj_center // 4), max(2, mj_center), max(2, min(N // (2 * dp_len), mj_center * 2))])):
            if mj < 2:
                mj = 2
            tasks.append((N, T, dp, mj, use_neg, tune_trials, 10000, 777 if not use_neg else 888))

    with ProcessPoolExecutor(max_workers=6) as ex:
        for res in ex.map(eval_cell, tasks):
            if res["failures"] > 0:
                continue
            mean_ops = sum(res["ops_list"]) / len(res["ops_list"])
            if mean_ops < best_score:
                best_score = mean_ops
                best_cfg = (res["dp_bits"], res["mean_jump"])
    return best_cfg


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--bits", nargs="+", type=int, default=[32, 36])
    parser.add_argument("--T", nargs="+", type=int, default=[256, 1024, 4096])
    parser.add_argument("--trials", type=int, default=1000)
    parser.add_argument("--out", type=str, default="results/precomp_eval_2026-11-18.json")
    args = parser.parse_args()

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    rows = []

    for b in args.bits:
        N = 1 << b
        for T in args.T:
            t0 = time.time()
            dp_p, mj_p = tune_arm(N, T, use_neg=False)
            dp_n, mj_n = tune_arm(N, T, use_neg=True)

            res_p = eval_cell((N, T, dp_p, mj_p, False, args.trials, 0, 12345))
            res_n = eval_cell((N, T, dp_n, mj_n, True, args.trials, 0, 12345))

            scale = math.sqrt(N / T)
            ops_p = res_p["ops_list"]
            ops_n = res_n["ops_list"]

            mean_p = sum(ops_p) / len(ops_p)
            mean_n = sum(ops_n) / len(ops_n)
            kappa_p = mean_p / scale
            kappa_n = mean_n / scale
            kappa_p_ci = [v / scale for v in bootstrap_ci(ops_p)]
            kappa_n_ci = [v / scale for v in bootstrap_ci(ops_n)]
            ratio = mean_n / mean_p
            ratio_ci = bootstrap_ratio_ci(ops_n, ops_p)

            row = {
                "bits": b,
                "N": N,
                "T": T,
                "trials": args.trials,
                "plain": {
                    "dp_bits": dp_p,
                    "mean_jump": mj_p,
                    "precomp_ops": res_p["precomp_ops"],
                    "failures": res_p["failures"],
                    "mean_ops": mean_p,
                    "kappa": kappa_p,
                    "kappa_ci95": kappa_p_ci,
                    "ST2_over_N": T * (mean_p ** 2) / N,
                },
                "neg": {
                    "dp_bits": dp_n,
                    "mean_jump": mj_n,
                    "precomp_ops": res_n["precomp_ops"],
                    "failures": res_n["failures"],
                    "mean_ops": mean_n,
                    "kappa": kappa_n,
                    "kappa_ci95": kappa_n_ci,
                    "ST2_over_N": T * (mean_n ** 2) / N,
                },
                "ratio_neg_over_plain": ratio,
                "ratio_ci95": ratio_ci,
                "seconds": round(time.time() - t0, 2),
            }
            rows.append(row)
            print(
                f"N=2^{b} T={T}: plain kappa={kappa_p:.4f} {kappa_p_ci} (dp={dp_p},mj={mj_p},pre={res_p['precomp_ops']:,},fail={res_p['failures']}) | "
                f"neg kappa={kappa_n:.4f} {kappa_n_ci} (dp={dp_n},mj={mj_n},pre={res_n['precomp_ops']:,},fail={res_n['failures']}) | "
                f"ratio={ratio:.4f} [{ratio_ci[0]:.4f}, {ratio_ci[1]:.4f}] ({row['seconds']}s)",
                flush=True,
            )

    out_path.write_text(json.dumps(rows, indent=2))
    print(f"Saved {out_path}")


if __name__ == "__main__":
    main()
