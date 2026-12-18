"""Distinguished-point Pollard rho over vanilla, negation, aut4, and aut6 equivalence classes."""
from math import isqrt
import random

from src.curve.ops import InstrumentedCurve
from src.curve.tiny import Curve, Point
from src.solvers.endomorphism import EndomorphismParams, J1728Params, canonicalize_point
from src.solvers.modular_rank import scalar_mul


def pollard_rho_dp_solve(
    curve: Curve,
    order: int,
    generator: tuple[int, int],
    target: tuple[int, int],
    mode: str,
    seed: int,
    endo: EndomorphismParams | J1728Params | None = None,
    branches: int = 16,
    max_trails: int = 256,
) -> dict:
    """Recover log_generator(target) mod prime order via distinguished-point Pollard rho."""
    if order <= 2 or any(order % d == 0 for d in range(2, isqrt(order) + 1)):
        raise ValueError(f"expected an odd prime order, got {order}")
    if target is None:
        raise ValueError("expected nonidentity target point")
    eq_sizes = {"vanilla": 1, "neg": 2, "aut4": 4, "aut6": 6}
    if mode not in eq_sizes:
        raise ValueError(f"unsupported equivalence mode: {mode}")
    if mode in ("aut4", "aut6") and endo is None:
        raise ValueError(f"{mode} mode requires endomorphism parameters")

    ic = InstrumentedCurve(curve)
    p = curve.p
    rng = random.Random(seed)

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
        step_points.append(ic.add(ic.scalar_mul(aj, generator), ic.scalar_mul(bj, target)))
    setup_counts = ic.counts.delta_since(setup_start)

    search_start = ic.counts.copy()
    dp_mod = max(4, int((order / eq_sizes[mode]) ** 0.25))
    max_trail_len = max(64, 16 * dp_mod)
    dp_table: dict[Point, tuple[int, int]] = {}
    walk_steps = 0
    escapes = 0
    retries = 0

    for _ in range(max_trails):
        a = rng.randrange(order)
        b = rng.randrange(order)
        pt = ic.add(ic.scalar_mul(a, generator), ic.scalar_mul(b, target))
        recent: list[Point] = []

        for _ in range(max_trail_len):
            cp, u = canonicalize_point(pt, p, order, mode, endo, ic.counts)
            a = (u * a) % order
            b = (u * b) % order

            if cp is not None and cp[0] % dp_mod == 0:
                prev_entry = dp_table.get(cp)
                if prev_entry is not None:
                    pa, pb = prev_entry
                    db = (pb - b) % order
                    if db != 0:
                        recovered = ((a - pa) * pow(db, -1, order)) % order
                        search_counts = ic.counts.delta_since(search_start)
                        if scalar_mul(curve, recovered, generator) != target:
                            raise ValueError(f"DP Pollard rho ({mode}) verification failed")
                        return dict(
                            recovered_scalar=recovered,
                            verified=True,
                            mode=mode,
                            dp_mod=dp_mod,
                            dp_stored=len(dp_table),
                            walk_steps=walk_steps,
                            escapes=escapes,
                            retries=retries,
                            setup_counts=setup_counts.to_dict(),
                            search_counts=search_counts.to_dict(),
                            total_counts=ic.counts.to_dict(),
                        )
                    retries += 1
                    break
                dp_table[cp] = (a, b)

            if cp in recent:
                escapes += 1
                pt = ic.add(cp, cp)
                a = (2 * a) % order
                b = (2 * b) % order
            else:
                recent.append(cp)
                if len(recent) > 6:
                    recent.pop(0)
                branch = 0 if cp is None else cp[0] % branches
                pt = ic.add(cp, step_points[branch])
                a = (a + step_a[branch]) % order
                b = (b + step_b[branch]) % order
            walk_steps += 1
        else:
            retries += 1

    raise RuntimeError(f"DP Pollard rho ({mode}) failed after {max_trails} trails on order {order}")
