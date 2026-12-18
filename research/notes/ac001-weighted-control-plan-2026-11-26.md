# AC-001B | weighted edge tensor control (frozen design)

Freeze before running. No cryptographic use, only synthetic finite-field tensors.

For a graph with edge matrices W_e over F_p, define T as the product of their entries over all half-edge labels, grouped by vertex. For a cut, the predicted flattening rank is zero if any edge matrix is zero; otherwise it is the product of ranks of crossing edge matrices. Internal edges contribute nonzero vectors. This is a statement about this factorized tensor model only, not arbitrary vertex tensors.

Rank test: path3, triangle3, star4; all cuts; d in {2,3}, p in {2,3,5}, seeds {1,2,3}; modes identity, uniform random, planted nonzero rank-one, zero-first-edge, mixed (first edge rank one, others random). Directly construct full flattening by enumerating half-edge label assignments; compare modular Gaussian elimination to the product formula. All cases must agree.

Contraction test: independent boundary-only instances, b in {1,2,3}, d in {2,3,4}, p in {2,3,5}, same seeds and modes. Contract arbitrary dense vectors x,y against Kronecker product of the crossing matrices. Compare direct dense matvec, dense per-axis matvec and planted-factor per-axis matvec. Count scalar multiply-accumulate terms with no sparsity shortcuts; final dot product charged equally. For planted rank-one factors use factorization only if 2<d; zero edge allows zero result by known construction. Random matrices are not decomposed. Factor construction, input reading and rank discovery excluded; disclose this explicitly. All three scalar values must agree. Report operation ratios against both baselines, not wall-clock or general complexity claims. No threshold for reopening any prior route. No changes to frozen historical verdicts.
