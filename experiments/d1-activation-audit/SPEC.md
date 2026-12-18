# Theorem D.1 as stated in the release (spec for the activation audit)

Source: `openai-math/preprints/The-Exponential-Time-Hypothesis-is-False-October-25-2026/` (git-ignored nested clone, read-only).
LaTeX under `build/`; PDF `paper.pdf` (Theorem D.1 is in the PDF text near the start of Appendix D; the
Bochum paper cites it as p. 53, the activation parameters sit in D.4.2, about p. 58). Evidence label: SOURCE_CHECKED.

## Statement (build/quantitative-reduction.tex lines 26 to 45; label `thm:tensor-contraction`)

A Boolean tensor network is a bipartite multigraph, one bit per edge, a tensor per vertex; its contraction is the sum over all edge bit assignments of the product of the vertex tensor entries; size is the edge count. Fix positive constants C, A, b. Take an integer s >= 2 and a network with at most C*s edges, maximum degree at most ceil(s^(9/10)), a polynomial number of vertices in s, entries in (Z/2^P0)[V]/(V^l) with 1 <= P0, l <= Cs, and every entry computable in time (s+L)^b * 2^(A s^(9/10)) and polynomial space. Then the contraction is computed deterministically in (s+L)^O(1) * 2^(O(s/sqrt(log s))) bit operations and polynomial space. The constant in the O is not given anywhere in the release. l = 1 is allowed.

The theorem statement itself carries no numeric threshold and no "for large s" clause.

## Where the saving can activate (build/quantitative-contraction.tex lines 74 to 112, section D.4.2)

- Line 76 to 79: all estimates hold "for sufficiently large s, with the threshold depending only on the fixed constants. A fixed finite range of smaller sizes is handled by direct summation." No numeric value is given. The one short quote allowed here is that sentence fragment.
- Line 80 to 85 (parameters, with lambda = ceil(log2 s), set at line 11): H = ceil(s / floor(sqrt(lambda))), r = 64, epsilon = 1/(128*1024) = 2^-17, Delta = ceil(s^(9/10)).
- Line 86 to 87: a call with M <= H edges is a leaf, summed directly (cost about 2^H).
- Line 88 to 91 (eq. tensor-parameters): at depth d, u_d = floor(epsilon*lambda / 2^d), a_d = 2*(u_0+...+u_d), L = 2^a, D_arr = r^(2a) = 2^(12a).
- Line 99 to 104 (eq. tensor-parameter-bounds), asserted as consequences "for all sufficiently large s": u = Theta(lambda/2^d), lambda^(4/5) <= u <= M, a <= 4*epsilon*lambda, L and D_arr <= s^(1/1000).
- Line 106 to 108 (eq. tensor-packing-conditions), at each active call: M >= 2*D_arr^2*Delta, M >= L*D_arr, 2L <= Delta. The text says "the parameter inequalities can be tested directly" (line 78).
- Consequence read from the formulas: u_0 = floor(lambda / 2^17), so the root has u_0 >= 1 (hence a >= 2, a real recursion) only when lambda >= 2^17, i.e. s > 2^(2^17 - 1). With u_0 = 0 we get a = 0, L = 1, D_arr = 1, and no mode compression, which is the direct-summation regime. This 2^17 reading is the repo's earlier derivation (research_notes/math-audit-2026-11-18.md, activation threshold s >= 2^131072); the release states the formulas, not the number.

Proof of the theorem: quantitative-contraction.tex line 560 onward (leaves summed directly near line 590; total calls bounded by exp(O_C(s/sqrt(lambda)))).

## Faithfulness limit

The recursion (Cauchy deformation, Galois-ring coefficient lifting, Hermite tapering, mode expansion, interpolation) is specified across about 600 lines with hidden constants (O_C, Theta_C) and only for s above an unstated threshold. It is not implemented in this audit; none of its operation counts are claimed.
