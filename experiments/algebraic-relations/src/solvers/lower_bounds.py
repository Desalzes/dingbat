"""Classical ECDLP lower-bound models, GGM simulation, and scaling validators."""
from math import comb, isqrt, log, pi, sqrt
import random


def ggm_birthday_steps(order: int, equiv_size: int = 1) -> float:
    """Idealized Generic Group Model expected birthday steps sqrt(pi*n / (2*equiv))."""
    if order <= 1 or equiv_size < 1:
        raise ValueError("expected order > 1 and equiv_size >= 1")
    return sqrt(pi * order / (2.0 * equiv_size))


def simulate_ggm_birthday(
    order: int, equiv_size: int = 1, trials: int = 200, seed: int = 20261117
) -> dict:
    """Simulate idealized random-oracle collisions over order / equiv_size classes."""
    if order <= 1 or equiv_size < 1 or trials < 1:
        raise ValueError("invalid GGM simulation parameters")
    classes = max(1, (order - 1) // equiv_size)
    rng = random.Random(seed + order * 17 + equiv_size)
    draws: list[int] = []
    for _ in range(trials):
        seen: set[int] = set()
        step = 0
        while True:
            step += 1
            val = rng.randrange(classes)
            if val in seen:
                draws.append(step)
                break
            seen.add(val)
    mean_steps = sum(draws) / len(draws)
    theory = ggm_birthday_steps(order, equiv_size)
    return dict(
        order=order,
        equiv_size=equiv_size,
        classes=classes,
        trials=trials,
        theory_steps=round(theory, 3),
        sim_mean_steps=round(mean_steps, 3),
        sim_over_theory=round(mean_steps / theory, 4),
    )


def fit_log_log_slope(xs: list[float], ys: list[float]) -> dict:
    """Fit y ~ c * x^alpha by OLS in log space and return alpha and R^2."""
    if len(xs) != len(ys) or len(xs) < 2:
        raise ValueError("need at least two paired points")
    lx = [log(x) for x in xs]
    ly = [log(y) for y in ys]
    mx = sum(lx) / len(lx)
    my = sum(ly) / len(ly)
    sxx = sum((a - mx) ** 2 for a in lx)
    if sxx == 0:
        raise ValueError("degenerate x values in log-log fit")
    sxy = sum((a - mx) * (b - my) for a, b in zip(lx, ly))
    slope = sxy / sxx
    intercept = my - slope * mx
    ss_tot = sum((b - my) ** 2 for b in ly)
    ss_res = sum((b - (slope * a + intercept)) ** 2 for a, b in zip(lx, ly))
    r2 = 1.0 - (ss_res / ss_tot if ss_tot > 0 else 0.0)
    return dict(slope=round(slope, 4), r2=round(r2, 4))


def multi_target_breakeven(
    precompute_ops: float, query_ops: float, baseline_total_ops: float
) -> float | None:
    """Minimum number of targets K* where precompute + K*query < K*baseline."""
    saving = baseline_total_ops - query_ops
    if saving <= 0:
        return None
    return precompute_ops / saving


def k_point_max_sums(base_size: int, k: int) -> int:
    """Upper bound on distinct unordered signed k-point sums over base_size x-points."""
    if base_size < 0 or k < 1:
        raise ValueError("expected base_size >= 0 and k >= 1")
    return comb(2 * base_size + k - 1, k)


def min_base_for_k_coverage(order: int, k: int) -> int:
    """Minimum factor-base size m whose unordered signed k-sums reach order - 1."""
    if order <= 2 or any(order % d == 0 for d in range(2, isqrt(order) + 1)):
        raise ValueError(f"expected odd prime order, got {order}")
    target = order - 1
    m = 1
    while k_point_max_sums(m, k) < target:
        m += 1
    return m
