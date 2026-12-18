import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from extfield import find_prime_order_curve, solve_index_calculus_f4, solve_pollard_rho


def test_p11_and_p19_e2e():
    for p in (11, 19):
        E, n, G = find_prime_order_curve(p, seed=7)
        rng = random.Random(100 + p)
        k_true = rng.randrange(1, n)
        Q_pt = E.mul(G, k_true)

        ok_rho, k_rho, ops_rho = solve_pollard_rho(E, G, Q_pt, n, seed=42)
        assert ok_rho and k_rho == k_true, f"Rho failed at p={p}"

        ok_ic, k_ic, stats = solve_index_calculus_f4(E, G, Q_pt, n, seed=42)
        assert ok_ic and k_ic == k_true, f"IC failed at p={p}: {stats}"
        print(f"p={p} n={n} m={stats['m']}: probes={stats['probes']} ic_ops={stats['fp_ops']} rho_ops={ops_rho}")
