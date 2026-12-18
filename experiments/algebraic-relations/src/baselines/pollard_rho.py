"""Full-group Pollard rho baseline using a Teske r-adding walk and Brent's cycle detection."""
from math import isqrt
import random

from src.curve.ops import InstrumentedCurve, OpCounters
from src.curve.tiny import Curve, Point
from src.solvers.modular_rank import scalar_mul


def pollard_rho_solve(
    curve: Curve,
    order: int,
    generator: tuple[int, int],
    target: tuple[int, int],
    seed: int,
    branches: int = 16,
    max_attempts: int = 16,
) -> dict:
    """Recover log_generator(target) mod prime order via full-group Pollard rho."""
    if order <= 2 or any(order % d == 0 for d in range(2, isqrt(order) + 1)):
        raise ValueError(f"expected an odd prime order, got {order}")
    if target is None:
        raise ValueError("expected nonidentity target point")

    ic = InstrumentedCurve(curve)
    rng = random.Random(seed)

    # Setup: precompute r adding-walk step points R_j = a_j*G + b_j*Q.
    setup_start = ic.counts.copy()
    step_a: list[int] = []
    step_b: list[int] = []
    step_points: list[Point] = []
    for _ in range(branches):
        aj = rng.randrange(order)
        bj = rng.randrange(order)
        if aj == 0 and bj == 0:
            aj = 1
        step_a.append(aj)
        step_b.append(bj)
        pt = ic.add(ic.scalar_mul(aj, generator), ic.scalar_mul(bj, target))
        step_points.append(pt)
    setup_counts = ic.counts.delta_since(setup_start)

    def walk_step(point: Point, a: int, b: int) -> tuple[Point, int, int]:
        branch = 0 if point is None else point[0] % branches
        return (
            ic.add(point, step_points[branch]),
            (a + step_a[branch]) % order,
            (b + step_b[branch]) % order,
        )

    search_start = ic.counts.copy()
    step_cap = max(512, 32 * isqrt(order))
    walk_steps = 0
    retries = 0

    for attempt in range(max_attempts):
        a0 = rng.randrange(order)
        b0 = rng.randrange(order)
        x0 = ic.add(ic.scalar_mul(a0, generator), ic.scalar_mul(b0, target))
        tortoise = (x0, a0, b0)
        hare = walk_step(*tortoise)
        walk_steps += 1
        power = 1
        lam = 1

        while tortoise[0] != hare[0] and walk_steps < (attempt + 1) * step_cap:
            if lam == power:
                tortoise = hare
                power *= 2
                lam = 0
            hare = walk_step(*hare)
            walk_steps += 1
            lam += 1

        if tortoise[0] == hare[0]:
            db = (tortoise[2] - hare[2]) % order
            if db != 0:
                recovered = ((hare[1] - tortoise[1]) * pow(db, -1, order)) % order
                search_counts = ic.counts.delta_since(search_start)
                if scalar_mul(curve, recovered, generator) != target:
                    raise ValueError("Pollard rho verification failed")
                return dict(
                    recovered_scalar=recovered,
                    verified=True,
                    retries=retries,
                    walk_steps=walk_steps,
                    setup_counts=setup_counts.to_dict(),
                    search_counts=search_counts.to_dict(),
                    total_counts=ic.counts.to_dict(),
                )
        retries += 1

    raise RuntimeError(f"Pollard rho failed after {max_attempts} attempts on order {order}")
