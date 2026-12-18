# Experiment 4: Apéry recurrence and accelerated zeta(3)

## Sources
- https://mathworld.wolfram.com/AperyNumber.html
- https://www.mdpi.com/2227-7390/11/2/262
- https://oerior.uniud.it/wp-content/uploads/2018/12/AskeyWilson1984.pdf

## Reproduce
```sh
python3 research/ramanujan/experiments/apery_recurrence.py
```

Uses Python standard library only.

The binomial sum A(n) = sum_{k=0}^n C(n,k)^2 C(n+k,k)^2 and the polynomial recurrence were independently computed in exact integer arithmetic and agreed for all n=0..60 in a local run. First six terms: 1, 5, 73, 1445, 33001, 819005.

The accelerated series zeta(3) = 6 sum_{n>=1} 1/(n^3 A(n) A(n-1)) was evaluated in exact rational arithmetic for 1, 2, 3, 5, 10 and 20 terms. At 20 terms the value begins 1.20205690315959428539973816151144999076498629234049888.

An independent reference computed from 100000 terms of the naive sum 1/k^3 differs from the accelerated result by about 4.99995e-11, dominated by the naive sum's known tail. The exact rational calculations are verified; a machine-checked infinite-series identity and formal recurrence proof remain open.

Next: create Lean 4 definitions and prove base cases, then derive the recurrence from a creative-telescoping certificate. Avoid representing finite numerical checks as a proof for all n.
