# AC-001C | blind factor discovery results (2026-11-26)

Design frozen in 3a4fc2621d4b2aa6c7351a525d33c950eb5ae927. Executable 8ccbbc92299c259c5eaab7261e60c23d64a252ff and full results JSON 5d1405aa0731f9dd2f2898dda79e996ed04ce34a. Executed the same JavaScript function body in an isolate; reproduce using node research_notes/ac001_blind_factor.mjs.

## Mathematics

For residual R and pivot R_ij != 0, subtract the outer product of column j and row i divided by R_ij. The residual has zero row i and column j. Permuting the pivot to the upper left gives the remaining Schur complement; invertible elimination proves the rank drops exactly one. Iterating gives a rank factorization A=UV from entries alone in exactly rank(A) steps. This is standard elimination, not a novelty claim.

With dimension d, rank r, the implemented discovery charges r*(2*d^2+d) additions/multiplications and r inversions. For n=d^b, dense application on each axis charges 2*d*n; factored application charges 4*r*n, using that axis only if 2*r<d. Per-query saving D=2*n*sum_axes max(d-2*r,0) for nonzero inputs. Discovery C includes all axes. Strict break-even is floor(C/D)+1 for D>0. Both methods share a zero shortcut. Full-rank, half-rank and noncompressed cases cannot recover positive discovery costs. No sparse/identity optimization is applied.

## Executed checks

360 independent matrix cases and 1,890 tensor factor matrices reconstructed exactly, and each rank matched independent row elimination. 3,780 full vector comparisons passed (945 tensor configurations times four pseudorandom right-hand sides). 270/945 configurations had positive savings; 675 did not (including shared zero shortcuts). In this finite synthetic design the positive cases were exactly d=4,8 with rank1, quarter and mixed modes. Both inversion weights 1 and 10 gave the same finite set.

Break-even (min/lower-median/max, inverse weight 1; weight 10 in parentheses when different):

| d | axes | rank1 | quarter | mixed |
|---|---|---|---|---|
| 4 | 1 | 3 | 3 | 3 |
| 4 | 2 | 1 | 1 | 2/3/3 (3/3/4) |
| 4 | 3 | 1 | 1 | 1/2/2 |
| 8 | 1 | 2 | 5 | 2 |
| 8 | 2 | 1 | 1 | 2 |
| 8 | 3 | 1 | 1 | 1 |

For d=8,b=3,rank1: aggregate dense cost 368640; compressed cost 92160; discovery 6165 (inverse weight 1) or 6570 (weight 10), across 15 cases. First query saving approximately 73.3% including discovery at weight 1; subsequent queries 75%. This is an arithmetic count, not elapsed time. For full rank, discovery overhead is pure loss.

## Next gate

AC-001D: instead of immediately expanding each compressed axis, shrink all eligible axes first, operate on the reduced intermediate tensor, and expand afterward. Compare exact arithmetic and peak allocated intermediate entries against AC-001C, including discovery. Add independent dense oracle on small sizes and rank heterogeneity. Shrink-first is an expected optimization, not yet measured. Then test general vertex tensors where axis separability is not guaranteed.

## Limits

Synthetic planted matrices, small prime fields, and known axis-factorized input model. RNG is deterministic, not a representative sample. Counting an inversion with fixed weight abstracts away implementation; scan comparisons, memory traffic, allocation, validation and modular implementation costs excluded. No wall-clock tests, no Lean replay, no general vertex tensors, no cryptographic application. No prior verdict changed.
