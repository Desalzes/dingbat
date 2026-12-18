# Classical ECDLP research — algebraic relations

The first experiment audits the relation predicate used in two-point decompositions on tiny synthetic prime-field curves. With a third x-coordinate from a known rational point with nonzero y, every polynomial root in the seven fixtures admitted a rational signed decomposition (1,509 of 1,509 ordered triples).

- [Matrix multiplication exponent and the recorded verdicts (`AR-026`)](docs/experiments/AR-026.md) (bound on AR-020's F4 at `omega` in `{3, 2.371, 9/4, 2}` against `s3_mitm`; `linalg_ops` excluded from index-calculus totals)
- [Modest-constant positive control & SOTA-style `j = 0` walk engineering (`AR-023`)](docs/experiments/AR-023.md) (Hasse-verified `j = 0` prime-order ladder `n = 571..16,789,837`, `dp_aut6` vs. `dp_vanilla`, `sota_dp_aut6` Montgomery batched inversion, and `sota_plus_aut6` `c = 2` lookahead)
- [Exhaustive `S_4` purity, degree-drop, and `S_3` tensor null-model audit (`AR-022`)](docs/experiments/AR-022.md) (`328`-curve $E(\mathbb{F}_{p^2})$ `S_4` purity boundary `t = 1` vs. `t in {2, 4}`, `s4` vs. `s4_sylvester_resultant` discrepancy, and `AR-008`/`AR-019` null-model + `Aut6` `3k`-corank witnesses)
- [Positive control: Smart's anomalous-curve attack vs. Pollard rho (`AR-021`)](docs/experiments/AR-021.md) (anomalous `j = 0` curves `4p = 1 + 3v^2`, `#E = p`, `n = 1,657..2^40`; the first run in which the harness is asked to report a known polynomial-time win)
- [Positive control: MOV small-embedding-degree reduction (`AR-025`)](docs/experiments/AR-025.md) (supersingular `j = 0` curves `p == 11 (mod 12)`, reduced Tate pairing with sextic distortion to `F_{p^2}^*`, Gaussian-integer index calculus `L_{p^2}[1/2]`; pairing slope `0.088 < 0.1`, field-DLP subexponential, rho crossover asymptotic)
- [Macaulay / XL & F4 symmetrized `S_4` solving (`AR-020`)](docs/experiments/AR-020.md) (`macaulay_xl` and `f4_grevlex` sparse-matrix RREF on `<S_4_sym, Vieta_B>` across `m = 3..13`, field equations `p = 5..11`, and paired `sym_f4_3pt` vs. `tensor_3pt` and Pollard rho on `n = 103..2,083`)
- [Coordinate/2-isogeny `S_3` tensor audit & `tensor_3pt_aut6` (`AR-019`)](docs/experiments/AR-019.md) (`two_isogeny`, `montgomery`, `edwards`, and `Aut6`-closed $\mathbb{F}_2$ rank/ANF audits + `tensor_3pt_aut6` vs. `dp_aut6` on `n = 571..24,979`)
- [Zero-minor Las Vegas formulation (`AR-016`)](docs/experiments/AR-016.md) (Riemann-Roch evaluation matrices, random-minor, kernel-completion and kernel-ratio searches vs. Pollard rho and BSGS on `n = 103..24,979`)
- [Cross-track synthesis (`AR-001`–`AR-009` + Lean 4)](docs/experiments/SYNTHESIS.md)
- [Boolean-circuit treewidth audit (`AR-017`)](docs/experiments/AR-017.md) (bit-circuit treewidth for `add_mod_p`, `mul_mod_p`, `s3_zero_slice` from `688398a`)
- [Sidon and hybrid factor-base selection (`AR-015`)](docs/experiments/AR-015.md) (exact $B_2$ coverage-vs-rank duality and `pair_table`/`semaev_quadratic` vs. Pollard rho on `n = 13..7,901`)
- [Sparse modular linear algebra (SGE + Wiedemann) (`AR-014`)](docs/experiments/AR-014.md) (`dense_rref`, `sge_dense`, `pure_wiedemann`, `sge_wiedemann` on `m = 20..640` and `pair_table` vs. Pollard rho on `n = 103..99,707`)
- [Xedni Weierstrass LLL lifting and height-obstruction audit (`AR-013`)](docs/experiments/AR-013.md) (planted control `n = 2,003`, `n = 13..7,901` height/yield collapse, and paired cost vs. Pollard rho)
- [Symmetrized `S_4` Gröbner solving and FGLM benchmark (`AR-012`)](docs/experiments/AR-012.md) (Gauss-reduced `S_4_sym`, `grevlex` + FGLM vs. unsymmetrized `S_4` and `s3_mitm` across `m = 3..11`)
- [Multi-target batch amortization (`AR-011`)](docs/experiments/AR-011.md) (`shared_dp_rho` and `bsgs_tuned` vs. `pair_table`, `semaev_quadratic`, and `indep_pollard_rho` across `K = 1..32` on `n = 103..7,901`)
- [`j = 1728` `aut4` subgroup replication (`AR-010b`)](docs/experiments/AR-010b.md) (`dp_aut4`/`pair_table_aut4` on `#E = 2q, 4q`, `q = 41..7,873`)
- [`j = 1728` `aut4` & Vélu isogeny transfer (`AR-010`)](docs/experiments/AR-010.md) (`dp_aut4`/`pair_table_aut4` on cofactor `2/4` curves `n = 113..25,189`, `S_3` factor-base invariance, and `3`-isogeny curve transfer on `n = 127..8,233`)
- [Boolean linking-tensor rank, ANF saturation, and 3-point contraction (`AR-008`)](docs/experiments/AR-008.md) (`tensor_3pt` vs. raw `S_4` resultant and Pollard rho on `n = 103..7,901`)
- [`S_4` fibers and Gröbner benchmark](docs/experiments/AR-007.md) (`S_4` vs. $E(\mathbb{F}_{p^2})$ oracle, `grevlex`/`lex` solving degree, timeouts, and 3-point collectors)
- [Endomorphism equivalence comparison](docs/experiments/AR-006.md) (`j = 0` order-6 `aut6` vs. `neg`/`vanilla` and general control on `n = 97..24,979`)
- [Paired ECDLP comparison](docs/experiments/AR-004.md) (`semaev_quadratic` and `pair_table` vs. full-group Pollard rho on `n = 103..7,901`)
- [Rank-growth validation](docs/experiments/AR-005b.md) across base selections and target sampling orders (`n = 13, 19, 103, 271, 571`)
- [Modular rank and relative-log census](docs/experiments/AR-005.md) across all 574 nonempty bases
- [Factor-base sweep](docs/experiments/AR-002.md) across all 574 nonempty bases in the two prime-order fixtures
- [Semaev zero census](docs/experiments/AR-001.md)
- [Derivation of the exact root counts](docs/math/rational-triples.md)
- [Research scope](PROJECT.md) and [task register](TASKS.md)

Run from this directory with Python 3.10+ and the standard library.

```sh
python3 -B -m unittest discover -s tests -v
python3 -B -m benchmarks.s3_census --rows /tmp/s3-roots.csv > /tmp/s3-census.jsonl
cmp results/s3-roots.csv /tmp/s3-roots.csv
cmp results/s3-census.jsonl /tmp/s3-census.jsonl
python3 -B -m benchmarks.s3_census --profile
```
