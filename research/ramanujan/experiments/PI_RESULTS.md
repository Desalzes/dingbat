# Experiment 2: Ramanujan Machine identity for 4/pi

Source: https://www.mdpi.com/2227-7390/13/15/2332 (equation 31).

Identity: 1 + K(n(3-2n)/(3n+1), n=1..infinity) = 4/pi.

Exact rational convergents are calculated via Euler-Wallis recurrence and independently via backward nesting.

Run from this directory:

```sh
python3 -m pip install mpmath
python3 reproduce_pi.py
python3 -m unittest -q test_pi.py
```

Independent execution in the working container: forward/backward exact fractions agreed for n=0..30. With 90 decimal digits of mpmath precision, errors against 4/pi:

| n | Absolute error |
|---:|---:|
| 1 | 2.3239545e-2 |
| 2 | 4.0087755e-3 |
| 5 | 7.314095e-5 |
| 10 | 3.7525013e-7 |
| 20 | 4.7607216e-11 |
| 50 | 2.3524123e-21 |
| 100 | 2.0399232e-37 |
| 200 | 1.4981299e-68 |

This is a numerical reproduction of a published identity, not an independent convergence proof or Lean formalization.
