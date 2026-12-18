"""Exhaustive affine arithmetic for the small, fixed validation fixtures."""
from dataclasses import dataclass
from math import isqrt

Point = tuple[int, int] | None


@dataclass(frozen=True)
class Curve:
    p: int
    a: int
    b: int

    def __post_init__(self):
        p = self.p
        if p <= 3 or any(p % i == 0 for i in range(2, isqrt(p) + 1)):
            raise ValueError("expected a prime field of characteristic > 3")
        if (4 * self.a**3 + 27 * self.b**2) % p == 0:
            raise ValueError("singular curve")

    def rhs(self, x):
        return (x**3 + self.a * x + self.b) % self.p

    def affine_points(self):
        return [(x, y) for x in range(self.p) for y in range(self.p)
                if y * y % self.p == self.rhs(x)]

    def add(self, left: Point, right: Point) -> Point:
        if left is None or right is None:
            return right if left is None else left
        p = self.p
        x, y = left
        u, v = right
        if x == u:
            if (y + v) % p == 0:
                return None
            numerator, denominator = 3 * x**2 + self.a, 2 * y
        else:
            numerator, denominator = v - y, u - x
        slope = numerator * pow(denominator, -1, p) % p
        w = (slope**2 - x - u) % p
        return w, (slope * (x - w) - y) % p

    def twist(self):
        p = self.p
        d = next(k for k in range(2, p) if pow(k, (p - 1) // 2, p) == p - 1)
        return d, Curve(p, self.a * d**2 % p, self.b * d**3 % p)
