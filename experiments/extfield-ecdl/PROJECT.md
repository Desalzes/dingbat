# extfield-ecdl: Extension-Field ECDLP over F_{p^3} (N12)

Route session of the `Calc_Theory` hub, started 2026-11-18 from direction N12 of
`research_notes/new-method-brainstorm-2026-11-18.md`.

## Goal
Implement Gaudry (2009) Weil-descent index calculus on prime-order elliptic curves
$E(\mathbb{F}_{p^3})$ using Semaev's $S_4$ summation polynomial in elementary symmetric
coordinates $(e_1, e_2, e_3)$, a C++ Macaulay/F4-style polynomial solver over $\mathbb{F}_p$,
and sparse linear algebra over $\mathbb{F}_n$, and compare against Pollard rho on identical
curves (single-target and multi-target amortized).

## Log (2026-11-18): End-to-End Working & Scaling Verified

Code: `_extfield.cpp` (F_{p^3} arithmetic, Semaev $S_4$ in $(e_1,e_2,e_3)$, grevlex Macaulay
$D=10$ RREF, $M_{e_3}$ Krylov minpoly + Cantor-Zassenhaus root-finding, Pollard rho baseline),
`extfield.py`, `tests/test_extfield.py` (100% key recovery verified by scalar multiplication at
$p = 11, 19$), `bench.py`.

Results (`results/extfield_f4_2026-11-18.json`, single-target, every key verified):

| $p$ | $n = \#E(\mathbb{F}_{p^3})$ | $m$ | probes/rel | ops/probe | IC $\mathbb{F}_p$-ops | Rho $\mathbb{F}_p$-ops | IC / Rho | IC time |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 11 | 1,381 | 5 | 14.31 | 1,844,734 | 343,120,443 | 102,042 | 3,362.5x | 3.05s |
| 19 | 6,829 | 7 | 21.20 | 1,988,369 | 632,301,264 | 156,780 | 4,033.1x | 4.11s |
| 31 | 30,091 | 13 | 10.43 | 2,068,971 | 453,104,681 | 305,469 | 1,483.3x | 3.46s |
| 47 | 103,643 | 29 | 3.62 | 2,110,655 | 282,827,820 | 326,466 | 866.3x | 1.97s |
| 67 | 300,749 | 41 | 3.84 | 2,127,373 | 399,946,079 | 1,004,193 | **398.3x** | 2.91s |

Takeaway:
- `ops/probe` stays nearly constant (~`1.84M–2.13M` $\mathbb{F}_p$-ops) as $n$ grows `218x`,
  and `IC / Rho` drops **10x** (`4,033x` -> `398.3x`) across $p = 19 \to 67$.
- For $k = 3$ ($\mathbb{F}_{p^3}$), full-base sparse linear algebra scales as $O(p^2) = O(n^{2/3})$
  (so single-target $k=3$ ties rho at $O(p^{1.5})$ only with a reduced factor base $p^{3/4}$, while
  multi-target on a fixed curve drops to $O(1)$ relations = ~`8M` $\mathbb{F}_p$-ops per extra
  target). Extending this solver to $k = 4$ ($\mathbb{F}_{p^4}$ with $S_5$) is the direct path to
  a sub-square-root single-target break ($O(n^{0.40})$ vs. rho's $O(n^{0.50})$).
