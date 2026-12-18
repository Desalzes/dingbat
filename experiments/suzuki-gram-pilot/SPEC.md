# Suzuki 2611.33001 pilot: kernel extraction (stopped at the spec)

Subject: whether the RH characterization in Suzuki, "The local Weil explicit formula and related structures" (arXiv 2611.33001, v of 24 Nov 2026), defines a finite matrix on the zeta zeros that can be tested on 29 ordinates. Result: it does not. Per the pilot rules, no pilot.py was written and no matrix was built.

Evidence labels: SOURCE_CHECKED = read in the paper HTML (https://arxiv.org/html/2611.33001). UNVERIFIED = my inference.

## What the paper's RH characterization is (SOURCE_CHECKED)

Theorem 1.3 (proved in Section 3): RH holds iff for every R > 0 with Q_W^a > 0 for all 0 < a < R there is C_R with J_a(t,t) <= C_R for all 0 < a < R and all real t.

J_a is the reproducing kernel of B_a, the Fourier image of the Hilbert space H(A_a) obtained by completing C_c^infty(-a,a) in the local Weil quadratic form Q_W^a (Section 1, Section 2.1). Eq. (2.2): J_a(w,z) equals the Fourier transform of u_{conj w, a} = A_a^{-1} e_{conj w}, evaluated at z, where A_a is the self-adjoint operator of Q_W^a on L^2(-a,a). The proof of Theorem 1.3 shows J_a(t,t) <= 2R / lambda_R, with lambda_R the lowest eigenvalue of A_R.

So the characterized quantity is the lowest eigenvalue of an operator on L^2(-a,a), equivalently a sup over a continuum of a and t. The operator is built from the explicit-formula side of W(u) in eq. (1.2) (primes, Gamma factor terms), not from the zero ordinates. The infinite family (all a < R, all real t) and the limit/sup cannot be tested on 29 zeros.

## The only zero-built finite-looking kernel in the paper (SOURCE_CHECKED, plus UNVERIFIED reading)

- Section 4.4 (kernel quoted from Krein and Langer): a screw function g satisfies that G_g(s,t) = g(t-s) - g(t) - g(-s) + g(0) is positive semidefinite on |s|,|t| < a.
- Proposition 5.3, eq. (5.4): g(t) = integral of (cos(t lambda) - 1)/lambda^2 against mu_{a,theta}, the local spectral measure of eq. (2.4). These measures live on eigenvalues of differentiation-operator extensions, NOT on the zeta zeros.
- Section 7.1: under RH the global spectral measure of g is mu_xi = sum over zeros of m_gamma delta_gamma (cited to [5, Thm 1.1]).
- Section 2.2 (just after Prop 2.2): under RH, Q_W(u,f) = sum over zeros m_gamma uhat(gamma) conj(fhat(gamma)).

An UNVERIFIED reading: under RH, G_g(s,t) = sum over zeros of m_gamma (e^{it gamma}-1)(e^{-is gamma}-1)/gamma^2. Truncated to N zeros (plus their negatives) this is a sum of N rank-one PSD matrices in any set of points s_j, because the ordinates are real. It is PSD for ANY real ordinates, true zeros or not. A PSD test of it is vacuous, and its eigenvalues grow with N for trivial reasons. It also needs a choice of evaluation points s_j or test functions u_j, which the paper does not specify.

## What is ambiguous or missing (why I stopped)

1. No finite matrix on the zeros appears in the characterization. Theorem 1.3 concerns J_a(t,t), which needs A_a^{-1} built from the primes-side form W, an operator inverse on L^2(-a,a), not a matrix of zero ordinates.
2. The only zero-indexed object (the screw kernel above) is not what the characterization uses, and the paper gives no points s_j or test functions u_j for a matrix. Any choice would be mine, which the task forbids ("do NOT invent a kernel").
3. Even with a chosen kernel, positive semidefiniteness on real ordinates is automatic, so it could not detect a false RH. A real test of Theorem 1.3 would build A_a from eq. (1.2) with a prime sum over n up to e^{2a}, discretize L^2(-a,a), and watch the lowest eigenvalue lambda_a as a grows. That is a different, larger experiment (primes side, not zeros), not run here. It is the finite statement the theorem actually implies, but I have not specified a discretization, so it is a proposal only.

## Not done

No ordinates read, no mpmath cross-check, no eigenvalue runs, no run.log. The 29-ordinate data is irrelevant to this kernel on the evidence above. Not read: the references [5], [7], [8] (Suzuki's earlier papers) where mu_xi and the Q_W lowest-eigenvalue computations are defined; they might hold a concrete discretization.

## Side note (SOURCE_CHECKED, claim not verified)

A footnote in Section 1 of the paper says L. Alpoge announced a proof of RH in Lean on 20 Nov 2026. The paper states it does not affect its results. I have not checked that claim.
