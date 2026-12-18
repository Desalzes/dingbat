# AC-001B | weighted tensor control results (2026-11-26)

Design frozen before execution in a8f6203b4408b4ba7961ca92eb9e3bae01c65b34. Executable ac001_weighted_control.mjs (fc0a4fed1f49cf83c16a870ff1c4f795a06889e1) executed in a JavaScript isolate. Reproduce with node research_notes/ac001_weighted_control.mjs. No local checkout or Node invocation verified.

## Exact identity

For T indexed by all half-edge labels, T = product_e W_e(i_e,j_e). Under a vertex cut, permute row and column modes so crossing factors form a Kronecker product of W_e or its transpose. Each internal factor is a row or column vector of its entries. Rank of a Kronecker product over a field is the product of ranks (reduce each matrix by invertible row and column operations to an identity block). Thus rank(T_flat) = 0 if any W_e = 0, and otherwise product_{e crossing} rank(W_e). This includes empty cuts, empty products equal one, arbitrary finite fields, and nonzero internal singular matrices. This is an elementary identity, not a novelty claim. General vertex tensors are not covered.

## Results

2,880/2,880 direct flattening checks agreed. 1,630 had rank below d^boundary (includes planted zeros and singular random matrices; not a population estimate).
405/405 boundary contractions matched, including full matvec equality in addition to scalar equality.

Aggregate counted scalar product terms (27 cases per dimension/mode; final dot included; a multiply-only step counted as one term):

| d | mode | dense | per-axis | planted |
|---|---|---:|---:|---:|
| 2 | identity/random/rank1/mixed (each) | 882 | 738 | 738 |
| 2 | zero | 882 | 738 | 126 |
| 3 | identity/random (each) | 7722 | 3105 | 3105 |
| 3 | rank1 | 7722 | 3105 | 2187 |
| 3 | mixed | 7722 | 3105 | 2754 |
| 3 | zero | 7722 | 3105 | 351 |
| 4 | identity/random (each) | 40068 | 8964 | 8964 |
| 4 | rank1 | 40068 | 8964 | 4860 |
| 4 | mixed | 40068 | 8964 | 7452 |
| 4 | zero | 40068 | 8964 | 756 |

Rank-one gives 29.6% and 45.8% savings over per-axis baseline for d=3,4; d=2 ties under this counting model. Mixed gives 11.3% and 16.9%. Identity/random provide no incremental savings in the planted-factor implementation, and zero shortcut is a negative control only. For n=d^b, baseline per-axis cost b*d*n plus n for final dot; if k axes use planted rank-one factors, cost ((b-k)*d+2*k)*n+n. Dense cost n^2+n counts only matvec and dot, excluding Kronecker formation. Neither baseline nor planted variant charges input reading, rank discovery, factor construction, data movement or modular reduction separately. No runtime or new complexity-class claim; these savings use supplied factors.

## Interpretation and next gate

Graph width alone overestimates flattening rank on this model. Algebraic rank provides a sharper representation bound, but discovering low rank may erase savings and the factorized edge model is intentionally simple. Next: pre-register blind modular rank factorization, charge discovery and amortize over independently drawn right-hand sides, then test general vertex tensors. Add an independently audited Lean statement before marking formal verification complete. No prior route verdict changed. No application to cryptographic targets.
