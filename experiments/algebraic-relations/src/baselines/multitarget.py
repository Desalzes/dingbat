"""Multi-target generic ECDLP baselines: shared-DP Pollard rho and K-tuned BSGS."""
from math import isqrt
import random

from src.curve.ops import InstrumentedCurve
from src.curve.tiny import Curve, Point
from src.solvers.modular_rank import scalar_mul


def _require_odd_prime_order(order: int) -> None:
    if order <= 2 or any(order % d == 0 for d in range(2, isqrt(order) + 1)):
        raise ValueError(f"expected an odd prime order, got {order}")


class SharedDPRhoSolver:
    """Kuhn-Struik multi-target Pollard rho using a precomputed G-walk DP table."""

    def __init__(self, curve: Curve, order: int, generator: tuple[int, int]):
        _require_odd_prime_order(order)
        if generator is None:
            raise ValueError("expected nonidentity generator")
        self.curve = curve
        self.order = order
        self.generator = generator
        self.branches = 0
        self.dp_mod = 0
        self.target_steps = 0
        self.step_a: list[int] = []
        self.step_points: list[Point] = []
        self.dp_table: dict[Point, int] | None = None

    def precompute(
        self,
        batch_size: int,
        seed: int,
        branches: int = 16,
        max_trails: int = 512,
    ) -> dict:
        """Build adding-walk steps and populate distinguished points from known G multiples."""
        if batch_size < 1:
            raise ValueError(f"expected batch_size >= 1, got {batch_size}")
        if branches < 1:
            raise ValueError(f"expected branches >= 1, got {branches}")

        ic = InstrumentedCurve(self.curve)
        rng = random.Random(seed)

        setup_start = ic.counts.copy()
        step_a: list[int] = []
        step_points: list[Point] = []
        for _ in range(branches):
            aj = rng.randrange(1, self.order)
            step_a.append(aj)
            step_points.append(ic.scalar_mul(aj, self.generator))
        setup_counts = ic.counts.delta_since(setup_start)

        walk_start = ic.counts.copy()
        target_steps = min(self.order - 1, max(16, isqrt(batch_size * self.order)))
        dp_mod = max(1, isqrt(max(1, self.order // batch_size)) // 8)
        target_dps = min(self.order - 1, max(4, target_steps // dp_mod))
        no_dp_cap = max(32, 8 * dp_mod)

        dp_table: dict[Point, int] = {}
        walk_steps = 0
        escapes = 0
        retries = 0

        for _ in range(max_trails):
            if len(dp_table) >= target_dps:
                break
            a = rng.randrange(1, self.order)
            pt = ic.scalar_mul(a, self.generator)
            recent: list[Point] = []
            steps_since_dp = 0

            while len(dp_table) < target_dps and steps_since_dp < no_dp_cap:
                if pt is not None and pt[0] % dp_mod == 0:
                    if pt in dp_table:
                        break
                    dp_table[pt] = a
                    steps_since_dp = 0
                    if len(dp_table) >= target_dps:
                        break

                if pt in recent:
                    escapes += 1
                    pt = ic.add(pt, pt)
                    a = (2 * a) % self.order
                else:
                    recent.append(pt)
                    if len(recent) > 6:
                        recent.pop(0)
                    branch = 0 if pt is None else pt[0] % branches
                    pt = ic.add(pt, step_points[branch])
                    a = (a + step_a[branch]) % self.order
                walk_steps += 1
                steps_since_dp += 1
            if steps_since_dp >= no_dp_cap:
                retries += 1

        if not dp_table:
            raise RuntimeError(f"SharedDPRho precomputation produced 0 DPs on order {self.order}")

        walk_counts = ic.counts.delta_since(walk_start)
        self.branches = branches
        self.dp_mod = dp_mod
        self.target_steps = target_steps
        self.step_a = step_a
        self.step_points = step_points
        self.dp_table = dp_table

        return dict(
            mode="shared_dp_rho",
            batch_size=batch_size,
            dp_mod=dp_mod,
            dp_stored=len(dp_table),
            target_steps=target_steps,
            walk_steps=walk_steps,
            escapes=escapes,
            retries=retries,
            setup_counts=setup_counts.to_dict(),
            walk_counts=walk_counts.to_dict(),
            total_counts=ic.counts.to_dict(),
        )

    def solve_target(
        self,
        target: tuple[int, int],
        seed: int,
        max_trails: int = 512,
    ) -> dict:
        """Recover log_generator(target) by walking into the precomputed DP table."""
        if self.dp_table is None:
            raise RuntimeError("precompute() must be called before solve_target()")
        if target is None:
            raise ValueError("expected nonidentity target point")

        ic = InstrumentedCurve(self.curve)
        rng = random.Random(seed)
        max_trail_len = max(64, 2 * isqrt(self.order), 8 * self.dp_mod)
        walk_steps = 0
        escapes = 0
        retries = 0

        for _ in range(max_trails):
            a = rng.randrange(self.order)
            b = 1
            pt = target if a == 0 else ic.add(ic.scalar_mul(a, self.generator), target)
            recent: list[Point] = []

            for _ in range(max_trail_len):
                if pt is not None and pt[0] % self.dp_mod == 0:
                    dp_a = self.dp_table.get(pt)
                    if dp_a is not None:
                        recovered = ((dp_a - a) * pow(b, -1, self.order)) % self.order
                        if scalar_mul(self.curve, recovered, self.generator) != target:
                            raise ValueError("SharedDPRho target verification failed")
                        return dict(
                            recovered_scalar=recovered,
                            verified=True,
                            walk_steps=walk_steps,
                            escapes=escapes,
                            retries=retries,
                            counts=ic.counts.to_dict(),
                        )

                if pt in recent:
                    escapes += 1
                    pt = ic.add(pt, pt)
                    a = (2 * a) % self.order
                    b = (2 * b) % self.order
                else:
                    recent.append(pt)
                    if len(recent) > 6:
                        recent.pop(0)
                    branch = 0 if pt is None else pt[0] % self.branches
                    pt = ic.add(pt, self.step_points[branch])
                    a = (a + self.step_a[branch]) % self.order
                walk_steps += 1
            retries += 1

        raise RuntimeError(f"SharedDPRho failed after {max_trails} trails on order {self.order}")


class BSGSTunedSolver:
    """Deterministic Shanks baby-step giant-step tuned to batch size K: M = isqrt(K * n)."""

    def __init__(self, curve: Curve, order: int, generator: tuple[int, int]):
        _require_odd_prime_order(order)
        if generator is None:
            raise ValueError("expected nonidentity generator")
        self.curve = curve
        self.order = order
        self.generator = generator
        self.baby_size = 0
        self.baby_table: dict[Point, int] | None = None
        self.giant_step: Point = None

    def precompute(self, batch_size: int) -> dict:
        """Populate M = min(order, max(1, isqrt(batch_size * order))) baby steps."""
        if batch_size < 1:
            raise ValueError(f"expected batch_size >= 1, got {batch_size}")

        ic = InstrumentedCurve(self.curve)
        baby_size = min(self.order, max(1, isqrt(batch_size * self.order)))
        baby_table: dict[Point, int] = {None: 0}
        cur: Point = None
        for j in range(1, baby_size):
            cur = ic.add(cur, self.generator)
            baby_table[cur] = j

        giant_step = ic.scalar_mul((self.order - baby_size) % self.order, self.generator)
        self.baby_size = baby_size
        self.baby_table = baby_table
        self.giant_step = giant_step

        return dict(
            mode="bsgs_tuned",
            batch_size=batch_size,
            baby_size=baby_size,
            giant_limit=(self.order + baby_size - 1) // baby_size,
            total_counts=ic.counts.to_dict(),
        )

    def solve_target(self, target: tuple[int, int]) -> dict:
        """Recover log_generator(target) by stepping giant_step = -M*G."""
        if self.baby_table is None:
            raise RuntimeError("precompute() must be called before solve_target()")
        if target is None:
            raise ValueError("expected nonidentity target point")

        ic = InstrumentedCurve(self.curve)
        cur: Point = target
        giant_limit = (self.order + self.baby_size - 1) // self.baby_size

        for i in range(giant_limit + 1):
            j = self.baby_table.get(cur)
            if j is not None:
                recovered = (i * self.baby_size + j) % self.order
                if scalar_mul(self.curve, recovered, self.generator) != target:
                    raise ValueError("BSGSTuned target verification failed")
                return dict(
                    recovered_scalar=recovered,
                    verified=True,
                    giant_steps=i,
                    retries=0,
                    counts=ic.counts.to_dict(),
                )
            cur = ic.add(cur, self.giant_step)

        raise RuntimeError(f"BSGSTuned exhausted {giant_limit} giant steps on order {self.order}")
