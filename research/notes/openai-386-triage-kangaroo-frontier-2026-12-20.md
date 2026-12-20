# OpenAI BSD & ETH Triage + Bounded-Interval secp256k1 ECDLP Research Notes

> Import note (2026-12-20): this file is a faithful conversion of the
> operator's link-shared Google Doc
> (https://docs.google.com/document/d/1BN_k1OpIPS-cPTaiNYwNLN9HQgpiQ38l0JlOl4YfosQ),
> fetched via its plain-text export. Content below is the document's own text;
> only heading levels, list markers and Markdown tables were added. This is the
> source document whose Part 1 claims are verified claim-by-claim in
> `openai-386-eth-triage-verification-2026-12-19.md` (PR #7).

Date: December 19–20, 2026
Repositories: Desalzes/Calc_Theory (Issue #15), Desalzes/dingbat (PR #7)
Target Hardware: goblin-cave (NVIDIA RTX 5060 Ti 16 GB Blackwell SM120, 448 GB/s GDDR7, 29 GiB RAM)

## Part 1: OpenAI BSD Rank Conjecture (family 386) & ETH Refutation Triage

### 1.1 Scope of OpenAI's Repository Release

On December 19, 2026, OpenAI pushed PR #10 (family 386) to openai/math on GitHub, centered on an 896-page preprint available at alphaXiv:2612.birch-and-swinnerton-dyer-rank-conjecture.

- Lead Manuscript (896 pages): Claims an unconditional proof of Theorem 1.1 (the rank equality in the Birch and Swinnerton-Dyer Conjecture): rank E(ℚ) = ord_{s=1} L(E, s) for every elliptic curve E/ℚ, along with a terminating algorithm (cor:algorithm) to compute rank E(ℚ) and free-part generators, and an unconditional closure of Tunnell's congruent number criterion (pp. 889–891).
- Three Companion Preprints: Claims finiteness of Tate–Shafarevich groups Ш(A/K) of abelian varieties over number fields, the Riemann hypothesis for elliptic curves over ℚ and their symmetric powers, and the Tate conjecture for divisors in positive characteristic (implying full BSD over global function fields).
- Formalization & Repository Structure: Accompanied by ~23,600 Lean 4 files (~3.76M lines of code). Everything publicly released lives across overview.pdf (high-level guide), CONTENTS.md, history.md, preprints/, and lean/ (lean/formalization.yaml).
- Verification Status: lean/formalization.yaml lists review: status: unchecked. The repository uses OpenAI's own Comparator harness (not lean4checker), and independent arithmetic-geometry and Lean specification audits are still pending.
- What Remains Open Over ℚ: The rank proof leaves the leading Taylor coefficient undetermined in general, so the refined/strong BSD leading-term formula over ℚ remains open outside Selmer coranks 0 and 1.

### 1.2 Mathematical & AI Research Implications (Conditional on Verification)

- Beyond Rank ≤ 1: Classical Gross–Zagier (1986) and Kolyvagin (1989) results stalled at analytic rank 0 and 1 because single Heegner points vanish for rank ≥ 2. Pages 1–505 prove r_alg ≤ r_an via simultaneous adelic comparison and arithmetic tensor geometry (embedding mod-p Frobenius-diagonal intersection constraints across primes into a shared line-bundle section space H⁰(E^m, L^⊗D)). Pages 506–896 prove r_an ≤ r_alg by isolating r independent directions via Néron–Tate Gram matrices (Stage A) and pinning rational coordinates via multi-prime local Frobenius congruence tests (Stage B).
- Termination of Mordell–Weil Descent: Pairing rank BSD with finiteness of Ш turns rank and generator computation from a semi-algorithm into a provably terminating procedure.
- Specification Auditing Bottleneck: With 3.76M lines of Lean, kernel soundness does not automatically rule out definition drift in top-level statements (e.g., bad-reduction Euler factors at p | Δ, analytic continuation at s = 1). Historical precedent in history.md (Oct 7, 2026) includes withdrawing three manuscripts over a sign error and repairing 14 others.

### 1.3 Cryptographic Triage: secp256k1, Point-Lifting, & ETH Complexity

Verdict: Conditional on upstream correctness, neither OpenAI's BSD point-recovery algorithm nor its October 2026 ETH refutation breaches the O(√W) bounded-interval Kangaroo baseline or provides a sub-exponential L_p[1/2, c] attack on prime-field secp256k1 (p = 2^256 − 2^32 − 977).

#### Barrier Summary Matrix

| Candidate Vector | Target Formulation | Controlling Bottleneck | Estimated Complexity vs. Kangaroo (O(√W) = 2^(b/2)) |
|---|---|---|---|
| Direct BSD Theorem 1.1 | y² = x³ + 7 lifted directly to ℚ | E(𝔽_p) is finite torsion; over ℚ, y² = x³ + 7 has rank 0 (PARI/GP 2.17.3: conductor N = 21168, trivial torsion, L(E,1) ≈ 3.0414) | No non-trivial global generators exist to project mod p |
| BSD Stage A/B Lifting (pp. 506–896) | External Xedni-style auxiliary curve E'/ℚ fitted to mod-p combinations | Conductor N_E' = p^α (α ≥ 1) forces Ω(√N_E') analytic window (independently backed by quadrature tail c = 2π/√N) and heights ĥ = p^Θ(1); cor:algorithm gives termination without runtime bounds | Ω̃(p^(α/2)) ≥ 2^128 (singly-exponential in log p; slower than Kangaroo for all W ≤ n) |
| ETH Decoupling on 3-CNF (thm:main, lem:swaps-matrix) | Bit-blasted Boolean 3-CNF circuit of b-bit secp256k1 scalar mult | True bound is (n+m)^O_k(1) · 2^O_k(n log log n / √(log n)); 256-bit mod-p mult inflates b key bits to n_vars ~ 10^6–10^7 Tseitin variables | ~2^970,000 at n ~ 10^6 (massively slower than 2^256 brute force) |
| ETH Decoupling on Native 𝔽_p / Semaev S_m | Native 𝔽_p Montgomery ladder or Semaev S_{m+1}(X_1,...,X_m, X_{m+1}) = 0 | Cutting one 𝔽_p wire costs alphabet q = p ≈ 2^256; eliminating wires inflates degree to 2^(m-1) and carries inflate Boolean degree | Ω(p) per cut register, or exponential arity blow-up in (n+m)^O_k(1) with galactic crossover n ≫ 256 |

#### Technical Details: BSD Stage A/B vs. Conductor Floor

- In generalized Xedni lifting (an external scenario not present in the BSD paper itself), fitting an auxiliary curve E'/ℚ through lifted mod-p target combinations forces minimal discriminant |Δ| ≥ p^Θ(1) and conductor N_E' = p^α (typically α ∈ [4, 12] for multi-point lifts, α ≥ 1 minimally).
- Populating the cross-prime Frobenius overlap tensor to certify ord_{s=1} L(E', s) = r requires Euler factors up to the analytic truncation scale X ~ Θ(√N_E' · (log N_E')^C), independently reinforced by the paper's quadrature tail parameter c = 2π/√N.
- Stage B CRT-Frobenius pinning replaces doubly-exponential naive height search exp(Θ(ĥ)) with singly-exponential poly(ĥ, √N_E') CRT reconstruction across auxiliary primes satisfying Σ log ℓ_j > h(x(P)) + log 2. Because generic generator canonical heights on high-conductor curves scale as ĥ(P) = N_E'^Θ(1) = p^Θ(1), the work stays singly-exponential in log p rather than L_p[1/2, c].

#### Technical Details: ETH Room/Group Swap Decoupling vs. Semaev Polynomials

- OpenAI's #k-SAT algorithm partitions n variables into r groups of size ≤ 2n/r, decomposes cross-group reads via swap involutions Π_s (lem:swaps-matrix) into symmetric (+1) and antisymmetric (-1) sectors, and matches (-1)^j across the Gaussian disagreement bulk using a degree-(R-1) polynomial f_I(W_0) with tail exp(-R²/8Q) routed into shared integer linear summaries.
- Efficient decoupling requires BOTH small alphabet size (q = O(1)) AND constant arity/degree (k = O(1)). Prime-field secp256k1 blocks having both simultaneously: bit-blasting preserves q=2, k=3 but blows up n_vars to 10^6–10^7; native 𝔽_p ladders preserve k=3 but force q = p ≈ 2^256; symbolic elimination / Semaev S_{m+1} keeps 256 bits but explodes degree as 2^(m-1) plus mod-p carry depth.

### 1.4 Primary-Source Audit Corrections (Desalzes/dingbat PR #7) & Issue #15 Closing Note

Verified and filed in research/notes/openai-386-eth-triage-verification-2026-12-19.md (branch notes/openai-386-triage-2026-12-19, Desalzes/dingbat PR #7):

- ETH Complexity Correction: thm:main states 2^O_k(n log log n / √(log n)) — divisor is √(log n), not log n. At 10^6 Tseitin variables this yields ~2^970,000 (even worse for an attacker).
- Formalization Checker Correction: lean4checker does not exist in the release; verification uses the Comparator harness, and lean/formalization.yaml reads review: status: unchecked.
- No Quantitative Exponents in cor:algorithm: The recovery corollary proves termination "without estimating the running time," so no (γ_1, γ_2) runtime exponents exist to extract. The √N floor is independently supported by the paper's quadrature tail bound c = 2π/√N.
- Local PARI/GP 2.17.3 Verification: y² = x³ + 7 over ℚ has conductor 21168, trivial torsion, rank 0, L(E, 1) ≈ 3.0414.

Disposition for Calc_Theory Issue #15: Closed / ruled out as an L_p[1/2, c] or sub-√W vector.

## Part 2: Breaking the √(3π/8) ≈ 1.0854√W Stationary Negation-Kangaroo Barrier

### 2.1 Why Incremental Kangaroo Tweaks Hit a Ceiling

In Desalzes/Calc_Theory, n1_a (m=2 negation equivalence, 40-bin U-shaped wild density, wild_self=true) already achieves idealized 1.0936√W (within 0.75% of the √(3π/8) ≈ 1.085403√W stationary Markovian negation-Kangaroo floor; 1.148–1.160√W with H1 DP eviction).

- Direction 1 (deterministic tame traps + n1_a wild walks) eliminates tame-tame waste but loses wild-wild negation collisions for M=1, netting 1.1225√W.
- Direction 2A (time-varying tame/wild phase switching) can only claw back minor H1 eviction overhead.
- Achieving a major leap requires breaking one of the four underlying axioms: (1) 1 group op = 1 unit cost, (2) Markovian sampling-with-replacement, (3) m=2 automorphism ceiling, or (4) single-target M=1 low-memory framing.

### 2.2 Axiom 1: Shared-Inversion Dual-Point Steps (P ± J) & Compressed Cuckoo-BSGS

#### Exact secp256k1 Field-Op Cost (Batch-Inverted Affine, B ≥ 64, 1S ≈ 0.8M)

- Standard 1-point step (P + J): Δx = x_P − x_J batch-inverted (3M) + λ_+ = (y_P − y_J)Δx⁻¹ (1M) + x_+ = λ_+² − x_P − x_J (1S) + y_+ = λ_+(x_P − x_+) − y_P (1M) = 5M + 1S ≈ 5.8M per point.
- Shared-inversion 2nd point (P − J): Reuses Δx⁻¹ (0M) + λ_- = (y_P + y_J)Δx⁻¹ (1M) + x_- = λ_-² − x_P − x_J (1S) + y_- omitted unless hit (0M) = 1M + 1S ≈ 1.8M marginal cost.
- Combined Dual-Point Cost: 6M + 2S ≈ 7.6M for 2 points = 3.8M per point (1.526× throughput).

#### The Trail-Merging Trap in Pure DP-Kangaroo

- In DP-Kangaroo, collision detection relies on deterministic trail merging until the next distinguished point (rate θ = 2^-d).
- If a walk advances to P + J and passively probes x(P − J) for DPs, a hit on a previously visited non-DP point does NOT merge trails—you only detect it with probability θ. Thus passive leaf-probing pays +31% field cost (5.8M → 7.6M) for only O(θ) extra collision rate (a net loss).
- Spawning a second walk at P − J loses shared Δx⁻¹ on the very next step. Deterministic 1-step lookahead preserves merging but still advances only 1 point per 7.6M step and remains bound by √(3π/8).
- Conclusion: Shared-inversion dual-point steps are a dead end in pure DP-Kangaroo, but deliver the full 1.526× wall-clock win wherever every probe is an independent direct table lookup (BSGS giant steps).

#### VRAM Cuckoo Filter Budget on goblin-cave (14 GiB Usable VRAM, b = 4 slots/bucket, α ≈ 0.95)

A value-less Cuckoo Filter drops the baby-step index i completely, storing only an f-bit fingerprint of x(iG). Negation folding x(iG) = x(−iG) gives a contiguous slab of width 2L. Two-bucket lookup uses h_1(x) and h_2(x) = h_1(x) ⊕ hash(fp), with false-positive rate ε ≤ 2b / (2^f − 1).

| Fingerprint f | Bytes / Slot | Max Baby Steps L (14 GiB, α = 0.95) | Negation Slab 2L | FP Rate ε ≤ 8/(2^f − 1) | Expected FPs at W = 2^68 (G_avg ≈ 2^34.3) |
|---|---|---|---|---|---|
| 32-bit (uint32_t) | 4 B | 3.57 × 10^9 ≈ 2^31.73 | 2^32.73 | 1.86 × 10^-9 (2^-29) | ~39 FPs (clean 16-byte bucket alignment) |
| 40-bit (packed) | 5 B | 2.86 × 10^9 ≈ 2^31.41 | 2^32.41 | 7.28 × 10^-12 (2^-37) | ~0.19 FPs (zero secondary filtering needed) |

#### Compute vs. GDDR7 Bandwidth Balance (RTX 5060 Ti 16 GB)

- Peak GDDR7 bandwidth: 448 GB/s (~380–420 GB/s sustained).
- Each Cuckoo lookup touches at most 2 random buckets = 64 bytes per point → ~6.25 G lookups/s memory ceiling.
- Dual-point EC compute at 3.8M/point on 4,608 SM120 cores projects to ~2.5–3.8 G points/s → compute-bound, preserving the full 1.52× arithmetic speedup.

#### Wall-Clock Crossover vs. n1_a + H1 Kangaroo

Total expected dual-point ops: T_avg = L + W/(4L). Equivalent standard 5.8M Kangaroo steps: K_eff = (3.8 / 5.8) · T_avg = 0.6552 · T_avg.

| Interval W | Optimal / Capped L (32-bit fp) | Raw Dual-Point Ops | Equivalent 5.8M Steps (K_eff) | vs. Idealized n1_a (1.0936√W) |
|---|---|---|---|---|
| 2^64 | L = 2^31.0 (uncapped) | 1.000√W | 0.655√W | 1.67× faster |
| 2^65.5 | L = 2^31.73 (VRAM full) | 1.000√W | 0.655√W | 1.67× faster |
| 2^68 | L = 2^31.73 (capped) | 1.410√W | 0.924√W | 1.18× faster |
| 2^69 | L = 2^31.73 (capped) | 1.668√W | 1.093√W | Break-even (beats H1 up to ~2^69.4) |
| 2^70 | L = 2^31.73 (capped) | 2.22√W | 1.45√W | Kangaroo wins |

### 2.3 Axiom 3: Why GLV / ℤ[ω] m = 6 Folding (0.6267√W) Fails on Strict 1D Intervals

- The secp256k1 endomorphism φ(x, y) = (βx, y) acts as scalar multiplication by λ mod n (λ² + λ + 1 ≡ 0 mod n).
- While negation (m = 2) maps a centered 1D interval [−W/2, W/2] onto itself, multiplying by λ or λ² rotates that 1D real-axis segment by 120° and 240° in the Eisenstein plane ℤ[ω].
- A modular wrap-around collision λk ≡ k' mod n with k, k' ∈ [−W/2, W/2] corresponds to a non-zero vector in the GLV lattice Λ (det = n ≈ 2^256, shortest vector norm ≈ 2^128).
  - For W < 2^128: zero non-trivial overlaps exist.
  - At W = 2^130: expected lattice points in [−W/2, W/2]² is W²/n ≈ 16 out of 2^130 (overlap fraction 2^-126).
- Step-by-step canonicalization (min(x, βx, β²x)) ejects walks off the 1D interval onto the full 2D torus ℝ²/Λ; running 3 wilds (Q, λQ, λ²Q) triples the tame space required and cancels the √3 gain.
- Where m = 6 does unlock: 2D GLV-short boxes (k = k_1 + k_2 λ with |k_1|, |k_2| ≤ B, mapped onto themselves by λ) and full-group ECDLP (W = n). For strict 1D intervals, m = 2 is a hard algebraic ceiling.

## Part 3: Actionable Session Prompts

### 3.1 Local SM120 CUDA Microbenchmark Prompt (goblin-cave)

Task: SM120 Microbenchmark — Compressed Cuckoo-BSGS + Shared-Inversion Dual-Point Steps (secp256k1)

- Git Hygiene: Work in Desalzes/Calc_Theory on a new isolated branch (exp/cuckoo-dualpoint-bsgs) or clean worktree; place code under experiments/cuckoo_bsgs/. Do not modify main or existing n1_a / H1 files.
- Field & Curve: 256-bit uint64_t[4] / PTX modular arithmetic mod p = 2^256 − 2^32 − 977; Montgomery batch inversion with configurable batch size B = 64 (sweep B ∈ {64, 128, 256}).
- Dual-Point Kernel (P ± J): Compute Δx_i = x_{P_i} − x_J, batch-invert to Δx_i⁻¹ (3M amortized), compute x_+ and x_- (1M + 1S each), skip y_+, y_- unless advancing base point by 2J per iteration.
- Value-Less VRAM Cuckoo Filter (1 GiB Scale): struct alignas(16) Bucket { uint32_t fp[4]; }; (16 bytes/bucket, b = 4, 32-bit non-zero fingerprints), 2^26 buckets = 1 GiB VRAM (L ≈ 2^27.9 baby steps, 2L ≈ 2^28.9 slab), 2-bucket lookup reporting hits to a small device hit buffer.
- Benchmark Modes (-O3 -arch=sm_120):
  - Mode A (Compute-Only Baseline): Dual-point loop with dummy XOR accumulator (raw G points/s at 3.8M/point).
  - Mode B (Compute + Live 1 GiB Cuckoo Probes): Live 2-bucket lookups on both x_+ and x_- (measure GDDR7 overhead vs. Mode A).
  - Mode C (End-to-End Verification): 10 random keys in W = 2^36 (and optionally 2^40), populate negation-folded Cuckoo filter, run dual-point giant steps, assert 10/10 exact recoveries and count FPs.
- Deliverable: experiments/cuckoo_bsgs/BENCHMARK.md with Mode A vs. Mode B G points/s, equivalent 5.8M Kangaroo throughput, projected wall-clock times at W = 2^64, 2^65.5, 2^68 (14 GiB VRAM), observed vs. theoretical FPs, and nvcc --ptxas-options=-v register/occupancy metrics.

### 3.2 Fresh-Session First-Principles Brainstorm Prompt

Objective: Step back from incremental Kangaroo tuning and theorize genuinely new approaches to exposed-public-key, bounded-interval secp256k1 ECDLP (Q = kP, k ∈ [0, W)) faster in wall-clock cost than the stationary negation-Kangaroo frontier. No hand-waving and no galactic algorithms; every proposal must name the axiom it breaks and include a falsification test (closed-form or 24–36-bit toy simulation on RTX 5060 Ti 16 GB).

#### Current Frontier & Ruled-Out Dead Ends (Do Not Re-Propose):

- Achieved baselines: n1_a (idealized 1.0936√W vs. √(3π/8) ≈ 1.0854√W); H1 DP eviction (1.148–1.160√W).
- Ruled out: Tame/wild ratio tweaks & static phase switching; Direction 1 deterministic tame traps for M=1 (1.1225√W); GLV / ℤ[ω] m=6 folding on strict 1D intervals; passive shared-inversion P ± J inside pure DP-Kangaroo; pure Cuckoo-BSGS above W ≥ 2^70 (VRAM wall); galactic detours (BTN papers, OpenAI BSD family 386, OpenAI ETH #k-SAT).

#### Four Orthogonal Lenses to Generate 3–5 Distinct Candidates:

1. Breaking the Markovian / Sampling-With-Replacement Tax (Low-Memory, W ≥ 2^70): Low-memory (o(√W)) non-Markovian / anti-clumping traversals that preserve merging, or alternative low-memory collision-detection primitives.
2. Breaking the 1 Group Op = 1 Unit Cost Model: Non-standard secp256k1 arithmetic or coordinate representations lowering field multiplications per effective distinct point in a merging walk.
3. Exploiting Non-Generic secp256k1 Structure (y² = x³ + 7 over 𝔽_p): Concrete algebraic, p-adic, or polynomial properties of a = 0, b = 7 yielding a constant-factor or sub-square-root bias on bounded intervals.
4. Reframing the Problem: Exact boundaries of what remains possible (M-target amortization, reusable-table TMTOs, asymmetric VRAM + host-RAM + NVMe hierarchies).

#### Required Output Format per Candidate:

Core Mechanism (2–4 sentences), Axiom Broken, Estimated Theoretical Ceiling + Killer Objection, and Fastest Falsification Test (<10-minute toy simulation or 1-page math check).
