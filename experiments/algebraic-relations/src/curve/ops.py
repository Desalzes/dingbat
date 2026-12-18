"""Instrumented prime-field elliptic curve arithmetic with exact operation counts."""
from dataclasses import dataclass, field

from src.curve.tiny import Curve, Point


@dataclass
class OpCounters:
    """Straight-line field and elliptic-curve group operation counters."""

    field_add: int = 0
    field_mul: int = 0
    field_const_mul: int = 0
    field_sq: int = 0
    field_inv: int = 0
    group_add: int = 0
    group_dbl: int = 0
    linalg_ops: int = 0

    @property
    def total_field_ops(self) -> int:
        return (
            self.field_add
            + self.field_mul
            + self.field_const_mul
            + self.field_sq
            + self.field_inv
        )

    @property
    def total_group_ops(self) -> int:
        return self.group_add + self.group_dbl

    def copy(self) -> "OpCounters":
        return OpCounters(**self.__dict__)

    def delta_since(self, baseline: "OpCounters") -> "OpCounters":
        return OpCounters(
            **{name: getattr(self, name) - getattr(baseline, name) for name in self.__dict__}
        )

    def to_dict(self) -> dict[str, int]:
        data = dict(self.__dict__)
        data["total_field_ops"] = self.total_field_ops
        data["total_group_ops"] = self.total_group_ops
        return data


@dataclass
class InstrumentedCurve:
    """Affine Weierstrass curve wrapper recording field and group operations."""

    curve: Curve
    counts: OpCounters = field(default_factory=OpCounters)

    def add(self, left: Point, right: Point) -> Point:
        if left is None or right is None:
            return right if left is None else left
        p = self.curve.p
        x, y = left
        u, v = right
        if x == u:
            if (y + v) % p == 0:
                self.counts.field_add += 1
                self.counts.group_add += 1
                return None
            # Doubling: 2 sq, 2 mul, 2 const_mul, 5 add, 1 inv (per AR-002 accounting).
            self.counts.group_dbl += 1
            self.counts.field_sq += 2
            self.counts.field_const_mul += 2
            self.counts.field_add += 5
            self.counts.field_mul += 2
            self.counts.field_inv += 1
            numerator = 3 * x * x + self.curve.a
            denominator = 2 * y
        else:
            # Distinct addition: 1 sq, 2 mul, 6 add, 1 inv (per AR-002 accounting).
            self.counts.group_add += 1
            self.counts.field_sq += 1
            self.counts.field_add += 6
            self.counts.field_mul += 2
            self.counts.field_inv += 1
            numerator = v - y
            denominator = u - x
        slope = (numerator * pow(denominator, -1, p)) % p
        w = (slope * slope - x - u) % p
        return w, (slope * (x - w) - y) % p

    def scalar_mul(self, scalar: int, point: Point) -> Point:
        if scalar < 0:
            raise ValueError(f"expected nonnegative scalar, got {scalar}")
        result: Point = None
        addend = point
        k = scalar
        while k:
            if k & 1:
                result = self.add(result, addend)
            k >>= 1
            if k:
                addend = self.add(addend, addend)
        return result
