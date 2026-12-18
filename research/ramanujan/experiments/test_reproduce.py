"""Independent exact backward evaluation for cross-checking the recurrence."""
import unittest
from fractions import Fraction
from reproduce import convergent

class TestConvergents(unittest.TestCase):
    def test_initial_terms(self):
        self.assertEqual(convergent(0), Fraction(4))
        self.assertEqual(convergent(1), Fraction(4) + Fraction(-8, 14))

    def test_exact_backward_agreement(self):
        for n in range(1, 16):
            tail = Fraction(3*n*n+7*n+4)
            for k in range(n-1, 0, -1):
                tail = 3*k*k+7*k+4 + Fraction(-2*(k+1)**2*(k+2)**2, tail)
            self.assertEqual(convergent(n), 4 + Fraction(-8, tail))

if __name__ == "__main__":
    unittest.main()
