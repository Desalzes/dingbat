"""Benchmark edge counts, max degree, and constant factor s/(m*b) for Bochum's BTN."""

from __future__ import annotations

from btn import BTN
from ec_btn import EllipticCurve, build_decomposition_btn


def run_benchmark() -> None:
    print(f"{'b':>4} {'m':>3} {'edges':>10} {'s/(m*b)':>10} {'vertices':>10} {'max_deg':>8} {'b^(3/4)':>9}")
    print("-" * 62)
    for b in [4, 8, 16, 32, 64, 128, 256]:
        p = (1 << b) - 1  # dummy b-bit modulus for structural sizing
        r = p
        curve = EllipticCurve(p=p, a=1, b=2, r=r)
        s_prime = (1 << (b + 1)) + 1
        tau = 1 << max(1, b // 2)
        for m in ([2, 3] if b == 256 else [2]):
            seed = [(3 + i, 5 + i) for i in range(m)]
            btn, _, _ = build_decomposition_btn(curve, m=m, s_prime=s_prime, tau=tau, seed=seed)
            st = btn.stats()
            ratio = st["edges"] / (m * b)
            print(
                f"{b:4d} {m:3d} {st['edges']:10d} {ratio:10.1f} {st['vertices']:10d} "
                f"{st['max_degree']:8d} {b**0.75:9.1f}"
            )


if __name__ == "__main__":
    run_benchmark()
