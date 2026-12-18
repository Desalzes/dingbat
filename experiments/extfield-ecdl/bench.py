import json
import math
import random
import time
from pathlib import Path

from extfield import (
    _lib,
    find_prime_order_curve,
    solve_index_calculus_f4,
    solve_pollard_rho,
)


def main():
    primes = [11, 19, 31, 47, 67]
    rows = []
    for p in primes:
        t0 = time.time()
        E, n, G = find_prime_order_curve(p, seed=7)
        rng = random.Random(100 + p)
        k_true = rng.randrange(1, n)
        Q_pt = E.mul(G, k_true)

        t_rho0 = time.time()
        ok_rho, k_rho, ops_rho = solve_pollard_rho(E, G, Q_pt, n, seed=42)
        t_rho = time.time() - t_rho0
        assert ok_rho and k_rho == k_true

        t_ic0 = time.time()
        ok_ic, k_ic, stats = solve_index_calculus_f4(E, G, Q_pt, n, seed=42)
        t_ic = time.time() - t_ic0
        assert ok_ic and k_ic == k_true

        ops_per_probe = stats["fp_ops"] / max(1, stats["probes"])
        probes_per_rel = stats["probes"] / max(1, stats["rels"])
        row = {
            "p": p,
            "n": n,
            "m": stats["m"],
            "probes": stats["probes"],
            "rels": stats["rels"],
            "probes_per_rel": round(probes_per_rel, 2),
            "ic_fp_ops": stats["fp_ops"],
            "ops_per_probe": round(ops_per_probe, 1),
            "rho_fp_ops": ops_rho,
            "ic_over_rho": round(stats["fp_ops"] / max(1, ops_rho), 2),
            "ic_sec": round(t_ic, 3),
            "rho_sec": round(t_rho, 4),
        }
        rows.append(row)
        print(
            f"p={p:3d} n={n:8d} m={stats['m']:2d} | "
            f"probes/rel={probes_per_rel:5.2f} ops/probe={ops_per_probe:9.0f} | "
            f"ic_ops={stats['fp_ops']:12,d} rho_ops={ops_rho:9,d} (ratio={row['ic_over_rho']:7.1f}x) | "
            f"t_ic={t_ic:.2f}s t_rho={t_rho:.4f}s",
            flush=True,
        )

    out_path = Path("results/extfield_f4_2026-11-18.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(rows, indent=2))
    print(f"Saved {out_path}")


if __name__ == "__main__":
    main()
