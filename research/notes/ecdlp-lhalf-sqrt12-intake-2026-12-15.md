# ECDLP L[1/2] sqrt(12) preprint intake and next-session brief

**Intake date:** 2026-12-15  
**Status:** source metadata and repository artifacts inspected; mathematical claims NOT independently verified.  
**Priority:** P5 frontier research, subordinate to the active P0-P4 program unless the operator reprioritizes.

## Source and provenance

- Upstream repository: https://github.com/kzoacn/math
- Target directory: [preprints/Elliptic-Curve-Discrete-Logarithms-in-L-half-Time-December-16-2026](https://github.com/kzoacn/math/tree/main/preprints/Elliptic-Curve-Discrete-Logarithms-in-L-half-Time-December-16-2026)
- Release: [ec-dlog-sqrt12-v1](https://github.com/kzoacn/math/releases/tag/ec-dlog-sqrt12-v1)
- Release target commit: `90fe9f2b74a83b6138af0063688356711ea81b78`
- Title / author: *Elliptic Curve Discrete Logarithms in L[1/2] Time*, Kaiyi Zhang, Tsinghua University.
- The README dates the preprint 16 December 2026; GitHub reports the v1 release published 15 December 2026. Preserve this date distinction rather than silently normalizing it.
- The README states that the work is primarily AI-generated (substantial Codex contributions) and that, as of this version, no part has both been checked and understood by a human. Treat all author claims as claims pending independent review.

## What is claimed

The problem is to find the least nonnegative (x) such that ([x]P=Q) on an elliptic curve over an explicitly presented finite field (mathbb F_q), or determine no solution exists. The input allegedly need not supply the order of (P) or its factorization; a second output mode also returns that order. The README says the scope includes prime and extension fields, including characteristics 2 and 3.

The manuscript distinguishes two theorems:

1. **Theorem 1.1:** a deterministic single-tape worst-case (L_q[1/2,c]) bound for some unspecified constant (c>0), attributed to a separate earlier algorithm and a full Lean 4 proof.
2. **Theorem 1.2:** a deterministic single-tape worst-case (L_q[1/2,sqrt{12}]) bound for a different algorithm. The explicit constant is supported by the paper's mathematical argument, not an end-to-end Lean proof of the complete algorithm.

The README/proof guide describe the second method as using elliptic-net weights, sphere isolation over balanced digit vectors, theta expansions / a common Tate parameter, lattice Gaussian sums, interpolation, lifting, and a single-tape accounting argument. The proof guide's headline cost expression is
[
T le D_*(Y^{10}+Y^6 n^{d/2}), quad D_*=2^{O(sqrt n)},
]
with (n=3+lceillog_2 qceil), and optimization at (alpha=sqrt{12}). This expression and the derivation are reported from the proof guide, not independently checked here.

The author explicitly says the full (sqrt{12}) algorithm has no end-to-end formal verification. The Lean supplements check narrower implications under stated hypotheses (including local-tape/address and rate/cost lemmas); the mathematical paper must establish that the actual algorithm satisfies those hypotheses.

## Artifacts observed in upstream GitHub

The target directory currently exposes:
- `paper.pdf`
- `build/` TeX sources (including `main.tex`)
- `proof-guide.md`, `GUIDE.zh.md`, `README.md`, `CITATION.cff`
- `hexagon-source.zip`, `hexagon-source.sha256`
- `proof-checks.zip`
- `SHA256SUMS.txt`
- `cost-guide.html`

The v1 release lists assets:
- `ec-dlog-sqrt12.pdf` (421,050 bytes; SHA-256 `fc682a2fe65856ab5a1b4a9f66a64c9dc8ff0909346977a341f211a921a86b80`)
- `hexagon-source.zip` (60,285 bytes; SHA-256 `b9769c5d6dc6e097dda6e47d97e60aa7d3fdab075c5247f6ae8d2e86ea802f3b`)
- `proof-checks.zip` (56,563 bytes; SHA-256 `fe08f7e26b823fdc1c7eb9612beceb4d8e34a65f23625358e178730dadc9f24d`)
- `SHA256SUMS.txt` and `cost-guide.html`

The repository README says seven groups of checks compare selected algebraic/numerical calculations with independent evaluations, but explicitly says these are not a working implementation of the complete algorithm. The release includes a separate earlier Lean release, `ec-dlog-lean-v1`, for Theorem 1.1; do not conflate that proof with Theorem 1.2.

## Security interpretation (provisional)

If Theorem 1.2 is correct with the stated model and applies to the relevant curve families, it would be a major asymptotic result for classical ECDLP. It would **not**, by itself, establish a practical attack on secp256k1 or Bitcoin keys. The next investigation must quantify the asymptotic expression at concrete security sizes, include hidden constants and all preprocessing/storage/precision costs, establish whether the algorithm is uniform and executable, and compare against Pollard rho and other known methods. Do not infer an imminent Bitcoin compromise from the headline (L[1/2]) notation.

No practical key-recovery procedure is requested. Use synthetic known-answer instances only; do not use real wallets, addresses, transactions, or third-party keys.

## Preservation status

This intake records links and metadata in the private `Desalzes/Calc_Theory` hub. It is **not** a mirror or backup of the upstream repository, PDF, ZIPs, release assets, or git history. The upstream repo remains owned by `kzoacn`. A fork or full mirror is still a separate preservation action. GitHub's normal fork operation is at https://github.com/kzoacn/math/fork; forks do not necessarily preserve release assets, so download and checksum the release assets separately.

---

## New-session prompt: begin the technical audit

You are continuing the Calc_Theory P5 ECDLP frontier investigation. Read `AGENTS.md`, `PROJECT_CONFIG.md`, `docs/roadmap.md`, the newest `SESSION_LOG.md` entries, and this note first. Recover live git/worktree state before modifying anything. Follow the hub rule: research sessions work in a dedicated route/worktree; the management session alone commits to the hub. Do not overwrite another session's work.

**Objective:** independently audit Kaiyi Zhang's *Elliptic Curve Discrete Logarithms in L[1/2] Time* (dated 16 Dec 2026), especially Theorem 1.2's claimed deterministic single-tape (L_q[1/2,sqrt{12}]) bound, and assess what it would imply (and not imply) for Bitcoin/secp256k1 security.

### Phase 1 — Freeze and retrieve sources
1. Fetch upstream commit `90fe9f2b74a83b6138af0063688356711ea81b78` and release tag `ec-dlog-sqrt12-v1`; record exact commit, tag object, file hashes, release asset IDs, sizes, and SHA-256 digests.
2. Retrieve the full paper PDF, TeX source ZIP, proof-checks ZIP, cost guide, proof guide, Chinese guide, all referenced Lean files, experiment scripts, and CI/reproduction scripts. Preserve original files read-only under a dedicated research source directory; do not import them into the hub's Lean project.
3. Inspect the earlier `ec-dlog-lean-v1` release separately. Establish exactly which statements, algorithm, machine model, and proof obligations it covers.
4. Compare the repository tree, release assets, `SHA256SUMS.txt`, and any embedded hashes. Report missing files, mismatches, mutable refs, and discrepancies. Do not assume the repo's own checksum list authenticates the release asset set.

### Phase 2 — Paper-by-paper / theorem-by-theorem mathematics
5. Build a dependency map for Theorems 1.1 and 1.2, with every lemma, proposition, equation, and appendix result needed for the claimed complexity.
6. Audit correctness independently: elliptic-net identities and exceptional zeros; regularization and telescoping; primary-component separation (especially characteristic 2/3); balanced digit representations and sphere isolation; first-return/order recovery; Tate/theta expansions; truncation and zero-slice pairing; shell/slope partition; redundant representations and degree bounds; characteristic-divisible denominators and lifting; interpolation; damped congruences and quadratic phases; Gaussian-sum error bounds; recursive decomposition; termination and no-solution behavior.
7. Audit the complexity proof independently. Re-derive the single-tape cost, including preprocessing, data movement, head travel, coefficient-array accesses, arithmetic bit lengths, precision, auxiliary primes, interpolation points, Fourier frequencies, recursive depth, storage, and cleanup. Verify the transition from the displayed (Y,n,d,D_*) expression to (L_q[1/2,sqrt{12}]). Check all rounding terms and lower-order factors.
8. Identify any step that assumes a bound or computational primitive not proved in the paper, any circular dependence, hidden nonuniform advice, or model mismatch. Separate correctness, existence of an algorithm, uniformity, time, space, and formal verification as distinct claims.

### Phase 3 — Formal proof and executable evidence
9. Build every provided Lean target in the pinned toolchain in an isolated worktree/container. Record exact commands, versions, exit codes, logs, axioms, admitted assumptions, and imported trust base. Never infer end-to-end proof from a successful sublemma build.
10. Map each Lean theorem to the exact mathematical claim it supports and the hypotheses it assumes. In particular, test whether the supplements prove only generic tape/rate implications or actually connect the paper's concrete algorithm to those hypotheses.
11. Reproduce all seven advertised check groups from source. Inspect test independence, sample sizes, edge cases, deterministic seeds, and whether the checks test identities, correctness, or only numerical consistency. Add adversarial/synthetic known-answer tests where appropriate.
12. Determine whether a complete executable implementation exists. If not, state precisely which pieces are missing and whether the proof's complexity model describes an implementable algorithm.

### Phase 4 — Concrete security implications
13. Translate the asymptotic bound into bit-security estimates for relevant (q) values, but do not invent constants. Show sensitivity to hidden constants, crossover thresholds, polynomial factors, memory, parallelism, and preprocessing amortization.
14. Compare fairly with Pollard rho ((O(sqrt{n})) group operations), generic lower bounds, known index-calculus approaches, and quantum Shor (clearly separated from classical results).
15. Explain what would be required to threaten secp256k1 in practice: a fully specified implementation, realistic operation counts, memory requirements, precision, wall-clock benchmarks, and successful synthetic scaling tests. No real-key experiments.

### Required output
- A source manifest with immutable pins and SHA-256 verification.
- A theorem/lemma dependency graph and claim ledger with statuses: VERIFIED, PARTIALLY VERIFIED, CLAIMED, CONTRADICTED, or NOT TESTED.
- A proof audit distinguishing Theorem 1.1 from Theorem 1.2.
- An independent complexity derivation with all machine-model charges explicit.
- A reproduction report for Lean and all finite/numerical checks.
- A concrete but caveated Bitcoin/secp256k1 implications report.
- A prioritized list of mathematical gaps and the smallest decisive experiments/checks.
- A dated session log and roadmap update. Do not change existing route verdicts or promote claims without independent evidence.

**Important guardrails:** this is an independent research audit, not an endorsement. Treat upstream README/proof-guide text as author claims. Preserve negative results. Synthetic instances only. No wallet/key targeting, no real private keys, no secrets in git. Do not claim theorem correctness, practical attack feasibility, or Bitcoin compromise unless the evidence actually establishes it. Start with source retrieval and the dependency map; do not jump directly to speculative security conclusions.
