import unittest
from fractions import Fraction
from reproduce_pi import forward, backward

class TestPiConvergents(unittest.TestCase):
    def test_first_terms(self):
        self.assertEqual(forward(0), Fraction(1))
        self.assertEqual(forward(1), Fraction(5,4))
        self.assertEqual(forward(2), Fraction(1) + Fraction(1, Fraction(4) + Fraction(-2,7)))

    def test_backward_cross_check(self):
        for n in range(31):
            self.assertEqual(forward(n), backward(n))

    def test_negative(self):
        with self.assertRaises(ValueError):
            forward(-1)
        with self.assertRaises(ValueError):
            backward(-1)

if __name__ == "__main__":
    unittest.main()
