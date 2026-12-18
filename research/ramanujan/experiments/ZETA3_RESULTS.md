# Experiment 3: reciprocal Apéry constant

Source: Ramanujan Machine original paper, Table 4: https://www.ramanujanmachine.com/wp-content/uploads/2019/07/PaperForWebsite.pdf

Formula: 1/zeta(3) = 1 - 1^6/(1^3+2^3 - 2^6/(2^3+3^3 - 3^6/(3^3+4^3 - ...))).

Coefficients: a0=1, a_n=n^3+(n+1)^3, b_n=-n^6 (n>=1).

## Reproduce

From this directory:

```sh
python3 -m unittest -q test_zeta3.py
python3 reproduce_zeta3.py
```

No external Python packages needed.

## Local results

- 3 unit tests passed.
- Exact forward recurrence and independent backward nesting agree for n=0..40.
- 200-term convergent: 0.831915895171269565119499181885158...
- Independent reference is 1 / sum(k^-3, k=1..100000), evaluated with 85-digit Decimal arithmetic. Truncation of the zeta series is bounded by 1/(2*100000^2) = 5e-11, so this reference is not an 85-digit-accurate value of zeta(3).
- Difference between 200-term convergent and the finite-sum reference: about 8.52256e-6.
- The convergent's actual error against 1/zeta(3) differs slightly from the finite-sum comparison, within the independently bounded reference error.

## Limits

Numerical reproduction only. No independent proof of convergence or Lean theorem. Slow polynomial convergence suggests testing convergence acceleration next.
