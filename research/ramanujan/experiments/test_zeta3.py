import unittest
from fractions import Fraction
from reproduce_zeta3 import forward,backward

class TestZeta3(unittest.TestCase):
    def test_initial(self):
        self.assertEqual(forward(0),Fraction(1))
        self.assertEqual(forward(1),Fraction(8,9))
    def test_exact_crosscheck(self):
        for n in range(41):
            self.assertEqual(forward(n),backward(n))
    def test_invalid(self):
        for fn in (forward,backward):
            with self.assertRaises(ValueError):fn(-1)

if __name__=="__main__":unittest.main()
