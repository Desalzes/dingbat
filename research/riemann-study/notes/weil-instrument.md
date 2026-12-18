# weil-instrument: rebuilding the two-thirds result's numerical instrument

Progress: COMPLETE. Steps 1, 2 and 3 of the brief all done (planted worlds, real zeros, prime side). Scripts in `riemann-study/checks/weil_instrument/`, each asserts its own checks; total run time about 5 minutes under `nice -n 15`, numpy only, nothing downloaded.

Citation keys: P = `sources/text/claude-paper.txt`, A = `sources/text/claude-appendix-how-it-got-there.txt` (line numbers from that text file).

## Summary for the operator

The August result rests on a matrix built from the zeros of the zeta function. This session rebuilt that matrix from the paper's definitions and ran it three ways. First, on invented ("planted") zero patterns, including zeros pushed off the critical line and zeros doubled: the paper's lower bound on the number of on-line zeros never exceeded the true count, in 178 patterns, and became negative or empty for the patterns that break the Riemann hypothesis. Second, on the real zeros of zeta up to height 8500, found by my own program (the first ten match published values to 3e-10): the matrix's trace, its squared size and the resulting certificates reproduce the appendix's table to every printed digit (one entry, the older certificate, differs by 0.001). Third, the same matrix computed from prime numbers alone matches the zero-side matrix to 1e-11 (the appendix reports 1e-6). So the linear algebra, the zero-side laws and the explicit-formula bookkeeping are confirmed. This does not test the paper's analytic section 5, which proves the prime-side laws for all large heights. Nor does it show the certificate reaches 2/3: it is 0.612 at height 1000, 0.618 at height 4000, rising slowly.

## 1. What each script checks

| Script | Run time | What it asserts |
| --- | --- | --- |
| `zeta_zeros.py 8500` | 50 s | Zeros of zeta by sign changes of Z(t) = Re(e^{i theta} zeta(1/2+it)), with zeta from Euler-Maclaurin (not Riemann-Siegel, see section 5). First ten zeros within 1e-6 of the known values (actual 3.3e-10); N(1000) = 649; count within 1.6 of theta/pi + 1 at every checkpoint (actual 1.21); Z agrees with the Riemann-Siegel main sum to 0.3 (the remainder is that size); Z at the roots below 1e-7 (actual 4e-11). Saves `zeros.npy`: 8402 zeros up to 8500, smallest gap 0.0377 (grid step 0.01). |
| `test_window_basics.py` | 1 s | The closed-form Fourier transform of the taper against quadrature (6e-15, real and complex arguments); the taper constant a = 0.879332 at eta 0.2 and the other two appendix values (A:3611); the Poisson identity sum_k phihat(z - alpha_k)^2 = L^2 a to 9e-14 (P Lemma 2.1) at real and complex z; v^T v = L^2 a for off-line points. |
| `check1_planted.py` | 11 s | 178 planted worlds (98 on real zeros or lattices at T = 1000 and 300, 80 random): the theorems about the matrix hold in all of them (section 2). |
| `check2_real_zeros.py` | 224 s | G from the real zeros at T = 400, 1000, 2000, 4000, three (lambda, eta) settings each; asserts trace within 6 percent of N, ratio within 16 percent of 1/lambda + lambda/3, all certificates below the truth, no positive direction in Q; reproduces the appendix table at T = 1000 and 2000 to its printed digits (section 3). |
| `check3_prime_side.py` | 29 s | Prime-side matrix from (2.11) (digamma term, pole term, prime-power sum) against the zero-side matrix summed over all 8402 zeros and their mirror images, four windows; control with the prime sum removed fails (section 4). |
| `weil_matrix.py`, `zeta_zeros.py` | | Library: taper, window, world builder, certificates. |

Outputs saved beside the scripts: `check1_output.txt`, `check2_output.txt`, `check3_output.txt`, `zeros_8500.log`.

## 2. Planted-zero worlds (check1)

Setup: window [1000, 2000), taper eta = 0.1, lambda = 1, d = 806, zeros in I' = [T - sqrt T, 2T + sqrt T), N' = 922 true zeros there (appendix 921, one zero at an edge; N(I) = 868 as in the appendix). Worlds: the true zeros; all doubled; all tripled; every fourth ordinate turned into a pair at depth delta with the next one deleted (so the count is kept); the adversary lattice (sites 2pi/L apart, per six sites four on-line zeros, one tight pair, one empty); deep dephased pair couples; every ordinate a pair (N doubles), also double pairs; stacked pairs at two depths; an on-line zero and a pair at the same height. Plus 80 random worlds (Poisson ordinates, random multiplicities, depths from 1e-4 to 0.5, clustered ordinates) at T = 300 and 80 lattice worlds (random empty, simple, double, pair per site) built to give positive certificates.

Asserted in every world (theorems about the matrix, P Prop 4.1, Lemma 3.2, section 6): P is positive semidefinite; the positive index of Q is at most the number of off-line pairs; 2 tr P + 4 tr Q - 4p - ||G||^2 <= number of distinct on-line points; the same with the regrouped P1 <= s1 (simple on-line zeros); the headline form 4 tr G - 2N' - ||G||^2 <= s1; the distinct-zeros form (4 tr G - ||G||^2 - N')/2 <= s1 + s2 + p; the older Cauchy-Schwarz count 2(tr G)^2/||G||^2 - N' <= distinct on-line. Result: 0 violations in 178 worlds. A deliberately broken bound (trace term tripled) is violated by the true-zero world, so the assertions can fail.

Selected rows next to the appendix (A:4340-4380; units of N(I) = 868; mine / appendix):

| World | tr G | ||G||^2/tr G | certificate NEW / N | n_on / N | n+(Q), pairs |
| --- | --- | --- | --- | --- | --- |
| true zeros | 867.42 / 867.42 | 1.387 / 1.387 | +0.612 / +0.612 | 1.062 | 0, 0 |
| all doubled | 1.999 N / 1734.84 | 2.774 / 2.774 | -1.548 / -1.548 | 0.5 of N' | 0, 0 |
| every 4th pair, delta 0.001 | 0.999 N | 1.813 / 1.820 | +0.120 / +0.116 | 0.530 (460 / 921 appx) | 226, 231 (appx b 231) |
| every 4th pair, 0.05 | | 1.821 | +0.112 / +0.107 | | |
| every 4th pair, 0.2 | | 1.964 | -0.031 / -0.034 | | |
| every 4th pair, 0.4 | | 2.715 / 2.719 | -0.782 / -0.782 | | |
| adversary lattice, 0.001 | 0.929 N (806 appx) | 1.385 / 1.385 | +0.530 / +0.534 | 0.659 (571 / 855 appx) | 142, 143 (appx 142) |
| adversary lattice, 0.1 | | 1.404 / 1.404 | +0.512 / +0.517 | | |
| dephased couples, 0.3 | | 2.461 / 2.463 | -0.524 / -0.527 | | |
| dephased couples, 0.6 | | 4.460 / 4.471 | -2.522 / -2.534 | | |

What agreed: every table row within 0.01 of N, and the ones exactly defined (true, doubled) to all digits. What differs a little, and why: the rows that depend on an unspecified phase or edge convention (which ordinate starts the every-fourth pattern, where the lattice starts, which four zeros of eight are kept) differ in the third digit, as expected; the appendix does not give those conventions, so I chose mine (index modulo 4 starting at the first zero in I'; lattice starting at the left edge of I'; first four of each eight kept, the other four replaced by two pairs at the mean height plus or minus pi/(2l)). Lattice worlds with positive certificate: 25 of 80; smallest slack between truth and certificate 7.4 zeros there, largest certificate / truth 0.83. The worlds are far from saturating the lemma (the lemma's own tightness is a separate check, `checks/rank_trace_lemma32.py`), so this tests that the block structure and the bookkeeping are right, not that the constants are sharp. For the worlds that break RH (every ordinate a pair, doubled, tripled, stacked pairs) the certificate is negative, so empty. For "every 4th pair" at small depth the certificate stays positive (+0.12 N) and below the truth (0.53 N): small off-line perturbations cost little, as the paper says (blind to o(N) off-line zeros).

## 3. Real zeros (check2)

Zeros: own Euler-Maclaurin zero finder, validated in section 1. Numbers (N(I) is zeros in (T, 2T]; certificate NEW = 2 tr G - ||G||^2, valid since no zero is off the line in this world):

| T | lambda | eta | d | N(I) | tr G | ||G||^2 | ratio | law 1/lam + lam/3 | NEW/N | OLD/N | distinct form /N |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1000 | 1.0 | 0.1 | 806 | 868 | 867.42 | 1203.26 | 1.387 | 1.333 | 0.612 | 0.379 | 0.774 |
| 1000 | 0.9 | 0.1 | 726 | 868 | 868.13 | 1288.83 | 1.485 | 1.411 | 0.515 | 0.285 | 0.727 |
| 1000 | 1.0 | 0.05 | 806 | 868 | 867.42 | 1184.95 | 1.366 | 1.333 | 0.634 | 0.401 | 0.785 |
| 2000 | 1.0 | 0.1 | 1834 | 1957 | 1956.41 | 2705.14 | 1.383 | 1.333 | 0.617 | 0.402 | 0.786 |
| 2000 | 1.0 | 0.05 | 1834 | 1957 | 1956.44 | 2664.75 | 1.362 | 1.333 | 0.638 | 0.424 | 0.796 |
| 4000 | 1.0 | 0.1 | 4110 | 4356 | 4356.48 | 6019.73 | 1.382 | 1.333 | 0.618 | 0.416 | 0.793 |
| 4000 | 1.0 | 0.05 | 4110 | 4356 | 4356.51 | 5931.86 | 1.362 | 1.333 | 0.638 | 0.437 | 0.804 |

Appendix (A:4340-4380, 3611-3614), T = 1000: tr A 867.42 / 868.13 / 867.42, ||A||^2 1203.26 / 1288.83 / 1184.95, ratio 1.387 / 1.485 / 1.366, NEW +0.612 / +0.515 / +0.634 N, OLD +0.380 / +0.286 / +0.402 N, d 806 / 726 / 806; at T = 2000 the OLD certificate +0.402 / +0.424 N at eta 0.1 / 0.05. Mine matches every one of these to the printed digit (OLD at T = 1000 differs by 0.001 at three rows, 0.379 vs 0.380 and so on; I print N' = 922 where the appendix has 921, one edge zero). The asymptotic law 1/lambda + lambda/3 (P section 5, 4/3 at lambda 1) is approached from above: 1.387, 1.383, 1.382 at T = 1000, 2000, 4000 at eta 0.1 (the extra is the taper's, 1.366 to 1.362 at eta 0.05). The certificate rises 0.612, 0.617, 0.618 at eta 0.1, and 0.634, 0.638, 0.638 at eta 0.05, towards but not reaching 2/3; the limit 2 - 4/3 = 2/3 needs eta going to 0 and T going to infinity (the paper's liminf). The distinct-zeros form reaches 0.80 N at T = 4000, eta 0.05, against the 5/6 = 0.833 limit (the paper needs lambda = 1 and eta to 0 as well).

## 4. Prime side against zero side (check3)

For four windows the prime-side matrix (digamma term + pole term + prime-power sum over n <= X = e^L, integral by the trapezoid rule over tau in [T - 250, 2T + 250], step 0.04) equals the zero-side matrix (all 8402 zeros and mirrors) to a maximal entrywise relative difference of 7e-12, 2e-11, 1e-12 and 1.5e-10, largest eigenvalue difference 6e-10 or smaller, and the traces agree to six decimals (867.420561 both at T = 1000). The appendix reports 1e-6 to 1e-9 (A:2623). That I get 1e-12 is plausible: same identity, double precision, both sides computed directly. Control: with the prime sum switched off, the mismatch is 0.49 of the largest entry, so the test would notice a missing term. Share of the trace: the digamma term gives 867.29 of 867.42 at T = 1000, the prime sum 0.13, the pole term under 0.01: the trace (the "N" in the argument) is essentially the Gamma-factor integral, as the paper says (Prop 4.2). The prime side is where ||G||^2 gets its extra 1/3: not separated here (the check compares whole matrices).

## 5. What this does and does not confirm

Confirms: (a) the paper's definitions (taper, grid, normalisation a L^2, vectors phihat(gamma - alpha_k), Poisson identity) are mutually consistent and reproduce the appendix's numbers exactly; (b) the block structure (on-line zeros give positive rank-one pieces, off-line pairs give signature (1,1), P.. Prop 4.1) and the rank-trace chain, including the regrouped simple-zeros form and the distinct form, hold on 178 worlds with no violation; (c) the zero-side laws trace ~ N and ||G||^2/trace ~ 1/lambda + lambda/3 on the real zeros up to height 8500 and the certificates drift toward 2/3 as described; (d) the explicit-formula identity (2.2) holds to 1e-11 in the matrix, with my digamma, pole and prime terms, so the prime-side trace and squared size for windows to T = 1000 are what the zero side says.

Does not confirm: the paper's section 5, i.e. that the prime-side squared size ||G||^2 = (R(psi) + o(1)) N holds as T grows without bound, with the off-diagonal prime sum controlled (Montgomery-Vaughan); numerics at T <= 4000 on the zero side cannot see an o(1) term's size or sign in the limit. The convergence at T = 4000 is slow (0.618 vs 0.667 at eta 0.1). Nor does it test the Lean proof, the tail bound E at large T beyond the explicit-formula agreement here, or the Dirichlet-character case. The planted worlds were built on a fixed lattice-like geometry; an adversarial search (an optimiser trying to violate the lemma) was not run here; `checks/rank_trace_lemma32.py` covers the lemma alone with 200,000 random instances.

## 6. Doubts and differences to flag

- The brief said Riemann-Siegel; I used Euler-Maclaurin for zeta (exact to ~1e-12 at these heights, no remainder tables), and the Riemann-Siegel main sum only as a cross-check. Zeros are found by sign changes on a grid of step 0.01 and bisection; a pair of zeros closer than 0.01 would be missed, but the smallest gap in the list is 0.0377 and the explicit-formula agreement of section 4 would fail if a zero below 8500 were missing (it uses all of them).
- The agreement at T = 1000 with the appendix (a table produced by the campaign from its own list of 100,000 zeros) is also a check of my zeros against theirs, to the extent that two traces and two squared sizes can see.
- The N' = 922 versus 921 edge zero, the phase choices for the planted worlds, and the stated "adversary lattice" reading (per six sites: four simple, one pair, one empty, spacing 2pi/L; my interpretation, which reproduces their pair count 142 and certificate +0.534) are mine.
- Not done: heights above 4000 in check2 (the zero list reaches 8500, so T up to 4000 is the largest window with its full I'); larger planted adversarial searches; a check at lambda above 1 (the appendix says the prime-side proof does not cover it).
