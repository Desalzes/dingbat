# First reproduction: Gao continued fraction

Source: https://zenodo.org/records/20130366

Coefficients: a0=4; a_n=3n²+7n+4, b_n=-2n²(n+1)² for n>=1. Claimed limit: 1/(1-ln 2).

Run from this directory:

```sh
python3 reproduce.py
python3 -m unittest -q test_reproduce.py
```

Verified in an isolated Python runtime: 2 tests passed; at n=200 absolute error against a 70-digit Decimal evaluation of 1/(1-ln 2) was approximately 7.98080E-65. Exact forward rational recurrence agrees with independent backward rational evaluation for n=1..15. The target is independently computed using Decimal.ln; no formal proof of the infinite limit has been produced. Lean proof remains future work.

No third-party dependency required. These results reproduce a published claim numerically, not a novel theorem.
