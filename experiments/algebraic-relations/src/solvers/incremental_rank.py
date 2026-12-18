"""Incremental modular row-echelon reducer with duplicate and zero-row tracking."""
from dataclasses import dataclass
from math import isqrt


def is_prime(value: int) -> bool:
    """Return True if value is a prime integer."""
    if value < 2:
        return False
    return all(value % divisor != 0 for divisor in range(2, isqrt(value) + 1))


@dataclass(frozen=True)
class RowOutcome:
    """Classification of a single row submitted to IncrementalModularMatrix."""

    is_zero: bool
    is_exact_duplicate: bool
    is_sign_duplicate: bool
    is_dependent: bool
    increased_rank: bool


class IncrementalModularMatrix:
    """Incremental row-echelon reducer over F_mod supporting rank tracking and solves."""

    def __init__(self, ncols: int, modulus: int):
        if ncols <= 0:
            raise ValueError(f"expected positive column count, got {ncols}")
        if not is_prime(modulus):
            raise ValueError(f"expected prime modulus, got {modulus}")
        self.ncols = ncols
        self.modulus = modulus
        self.pivots: dict[int, list[int]] = {}
        self.pivot_rhs: dict[int, int] = {}
        self.ops = 0
        self._seen_rows: set[tuple[int, ...]] = set()
        self._seen_canonical: set[tuple[int, ...]] = set()

    @property
    def rank(self) -> int:
        return len(self.pivots)

    @staticmethod
    def _canonical_sign(row: tuple[int, ...], modulus: int) -> tuple[int, ...]:
        for value in row:
            if value:
                neg = tuple((-v) % modulus for v in row)
                return min(row, neg)
        return row

    def add_row(self, row, rhs: int = 0) -> RowOutcome:
        """Reduce row (with optional rhs) modulo self.modulus and update pivots."""
        if len(row) != self.ncols:
            raise ValueError(f"expected {self.ncols} entries, got {len(row)}")
        mod = self.modulus
        norm = tuple(v % mod for v in row)
        rhs_norm = rhs % mod
        if not any(norm):
            return RowOutcome(
                is_zero=True,
                is_exact_duplicate=False,
                is_sign_duplicate=False,
                is_dependent=False,
                increased_rank=False,
            )

        exact_dup = norm in self._seen_rows
        canon = self._canonical_sign(norm, mod)
        sign_dup = canon in self._seen_canonical
        self._seen_rows.add(norm)
        self._seen_canonical.add(canon)

        reduced = list(norm)
        reduced_rhs = rhs_norm
        for col in sorted(self.pivots):
            factor = reduced[col]
            if factor:
                prow = self.pivots[col]
                for j in range(col, self.ncols):
                    reduced[j] = (reduced[j] - factor * prow[j]) % mod
                self.ops += self.ncols - col
                reduced_rhs = (reduced_rhs - factor * self.pivot_rhs[col]) % mod

        for col, val in enumerate(reduced):
            if val:
                inv = pow(val, -1, mod)
                self.ops += 1 + (self.ncols - col)
                self.pivots[col] = [(reduced[j] * inv) % mod for j in range(self.ncols)]
                self.pivot_rhs[col] = (reduced_rhs * inv) % mod
                return RowOutcome(
                    is_zero=False,
                    is_exact_duplicate=exact_dup,
                    is_sign_duplicate=sign_dup,
                    is_dependent=False,
                    increased_rank=True,
                )

        if reduced_rhs != 0:
            raise ValueError("inconsistent modular linear system")

        return RowOutcome(
            is_zero=False,
            is_exact_duplicate=exact_dup,
            is_sign_duplicate=sign_dup,
            is_dependent=True,
            increased_rank=False,
        )

    def solve(self) -> list[int]:
        """Back-substitute when the matrix has full column rank."""
        if self.rank != self.ncols:
            raise ValueError(f"system is underdetermined: rank {self.rank} < {self.ncols}")
        solution = [0] * self.ncols
        for col in range(self.ncols - 1, -1, -1):
            prow = self.pivots[col]
            rhs = self.pivot_rhs[col]
            tail = sum(prow[j] * solution[j] for j in range(col + 1, self.ncols))
            solution[col] = (rhs - tail) % self.modulus
        return solution
