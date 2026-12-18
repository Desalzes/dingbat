# RSA oracle cryptanalysis and NFS follow-up intake (2026-12-17)

## Status and scope

**Status: sourced research intake; no attack implementation or cryptographic-scale reproduction performed.**

This track studies the gap between factoring-based RSA security estimates and the cost of extracting roots or forging signatures under specific oracle models. Keep distinct:
- factoring the public modulus;
- computing RSA roots / forging signatures without recovering the private key;
- the exact oracle interface and caller control over encoded input;
- asymptotic estimates versus measured computations.

All future experiments in Calc_Theory must use synthetic moduli and known-answer fixtures. Do not use production signing services, third-party HSMs, deployed keys, or real authentication tokens. This is a mathematical and implementation-audit track, not an operational attack plan.

## Primary sources and findings

### 1. Shea, Haller, Suhl, Heninger, Thomé — ePrint 2026/2131

**Paper:** [Forging 1024-bit RSA signatures in nearly SNFS time](https://eprint.iacr.org/2026/2131) (20 September 2026). [Open Cryptology paper record](https://opencryptology.org/2026/2131).

The authors implement the Joux–Naccache–Thomé (JNT, 2007) root-extraction construction and demonstrate a 1024-bit RSA signature forgery in a raw, unpadded RSA signing/decryption-oracle model. Reported total: 1,380 CPU core-years over five calendar months and approximately 2^32 oracle queries; most work is precomputation. Once precomputation is complete, the authors report approximately 180 core-years to forge a chosen signature offline. They used an HSM as the oracle and did not factor the modulus or recover its private key.

The paper extrapolates to larger parameters and argues that factoring-based estimates can overstate concrete security in this oracle model. Those 2048-/4096-bit figures are estimates, not completed attacks. Blind-RSA interfaces can expose an oracle of the relevant type, but this does not imply that every blind-signature deployment is exploitable: the precise scheme, message restrictions, padding, rate limits and access model matter.

**Important correction to informal summaries:** preserve the paper's figures as 1,380 CPU core-years and about 2^32 oracle queries. Do not propagate malformed digit strings such as “265265 operations” or “243243 tokens.” Also distinguish the paper's offline forgery cost from the full precomputation-plus-oracle campaign.

### 2. Buzățoiu, Maimuț, Naccache — ePrint 2026/2256

**Paper:** [Affine-Padding Rabin-Oracle Factoring in L_n(1/3, cube-root(32/9))](https://eprint.iacr.org/2026/2256) (29 September 2026; later version dated 12 November). [Open Cryptology paper record and full text](https://opencryptology.org/2026/2256).

This is a related but distinct result at **e = 2 (Rabin)**, not a demonstrated extension to ordinary RSA's odd public exponent. It studies a redundancy-constrained affine-padded Rabin oracle that returns one canonical square root. A raw square-root oracle trivially factors the modulus, so the affine restriction is central. The paper's one-sided NFS construction obtains a nontrivial congruence of squares and a factorization in the stated SNFS complexity class, with an open-source implementation and a toy end-to-end example.

The paper explicitly explains why its construction collapses for hash-based padding: the attacker cannot steer the input into the required affine/smoothness structure. Therefore:
- this is evidence that a particular affine-padded Rabin oracle is insufficient protection;
- it is **not** evidence that PKCS#1 v1.5 or PSS is broken by this Rabin construction;
- it does **not** establish an odd-exponent RSA affine-oracle attack.

### 3. Dvijotham et al. — restricted-oracle RSA root extraction (Google DeepMind)

**Paper:** [Modular Roots from a Restricted Oracle](https://storage.googleapis.com/deepmind-media/papers/Faster_Affine_Root_and_a_1024bit%20Computation.pdf). Public coverage: [SecurityWeek, 9 November 2026](https://www.securityweek.com/GOOGLE-DEEPMINDS-AI-AGENTS-MAKE-1024-BIT-RSA-KEYS-CHEAPER-TO-ATTACK/).

Separate the results carefully:

- **Reproduction/implementation:** the team reports reproducing the 1024-bit computation in 391 CPU core-years, approximately 3.5 times less than the earlier run. This is an implementation/execution improvement to the existing unrestricted-oracle computation, not a 3.5x asymptotic algorithm improvement.
- **Caller-controlled PKCS#1 v1.5 input length:** the paper proves a reduction to the unrestricted model once the caller-controlled variable portion exceeds roughly half the modulus block (65 of 128 bytes at 1024 bits). At exactly 64 bytes, the reported 79.6% success rate is empirical over random 1024-bit moduli, not the same unconditional theorem. A 32-byte digest leaves a narrower affine modular-root problem.
- **Short-digest affine-root algorithm:** Theorem 3.1 gives heuristic L-notation exponents of 1.5803 versus 1.8171 for the prior JNT affine method, under five stated heuristics. The often-quoted “~1,600x” is the leading-term ratio obtained by setting the hidden o(1) terms aside; the paper explicitly says this result was not run at 1024-bit size.
- **Internal hashing:** interfaces that hash inside the device, so the caller cannot choose the encoded digest input, are outside the paper's two oracle models.

Do not collapse the proven-above-half case, the measured-at-half case, and the heuristic 32-byte affine-root estimate into one claim. Do not describe the short-digest estimate as a completed attack.

### 4. Dvijotham et al. — batch factoring / “Fan Factories”

This is a separate companion research direction, not a signature-forgery result. The reported construction amortizes substantial shared precomputation across many same-size RSA moduli. Secondary analysis of the paper reports a leading-order estimate of roughly 1/58 of a GNFS run per additional 1024-bit key, or about 30x less per key than the prior multiple-number-field-sieve comparison, after an upfront precomputation comparable to factoring one key. The fan-factory construction has not been implemented; the hidden lower-order terms and practical crossover remain unresolved.

**Source status:** locate and pin the primary paper/version and its Lean artifacts before treating the numerical comparison or formal-verification scope as independently audited. Current secondary source: [technical discussion and arithmetic audit](https://postquantum.com/security-pqc/deepmind-rsa-1024-attacks/).

## GPU implementation audit: twobombs/NSNFSSSFSFN

Repository: [twobombs/NSNFSSSFSFN](https://github.com/twobombs/NSNFSSSFSFN).

The GitHub PR records show PRs #4–#8 merged in September 2026:
- [#4 OpenCL batch signing oracle](https://github.com/twobombs/NSNFSSSFSFN/pull/4): accelerates the **software-simulated local oracle**, not a victim HSM or real signing service.
- [#5 OpenCL ECM cofactorization kernels](https://github.com/twobombs/NSNFSSSFSFN/pull/5): standalone stage 1+2 ECM implementation and validation against CADO testbench; not integrated into CADO-NFS `las`.
- [#6 throughput benchmark and Amdahl profiling](https://github.com/twobombs/NSNFSSSFSFN/pull/6): supplies a profiling method and CPU-side measurements on a small CADO test polynomial. Production GPU speedup is not demonstrated; the claimed ceiling depends on the actual production cofactorization share and target-GPU throughput.
- [#7 32-bit-limb Montgomery and ECM stage 1](https://github.com/twobombs/NSNFSSSFSFN/pull/7) and [#8 stage 2](https://github.com/twobombs/NSNFSSSFSFN/pull/8): validated against Python references; the 32-bit path is motivated by GPUs with weak 64-bit integer throughput. On CPU/PoCL it is slower than the 64-bit path.

**Verdict:** substantial, technically validated GPU-oriented groundwork; not yet evidence of an end-to-end GPU-accelerated RSA forgery. Next audit should inspect the current default-branch tree, reproduce validation in a disposable environment, determine whether later commits integrate kernels into CADO, and benchmark only on available hardware. Never infer target-GPU speedup from CPU/PoCL correctness tests.

## Calc_Theory workstreams

Register this as an additive RSA track alongside the existing P0–P5 program; do not silently reorder or block the current priorities.

| Workstream | Question | First deliverable | Current status |
| --- | --- | --- | --- |
| RSA-01: source and claim audit | What exactly do the oracle models permit? | Claim/evidence matrix for 2131, 2256 and restricted-oracle paper | Intake recorded; independent full-paper audit open |
| RSA-02: complexity reproduction | Can the L-notation exponents and leading-term ratios be independently reproduced? | Small script with explicit assumptions, units and sensitivity to omitted o(1) terms | Not started |
| RSA-03: GPU implementation audit | What is accelerated, validated, integrated and measured? | Pinned source/commit inventory, integration map, correctness and benchmark plan | PR metadata reviewed; code/runtime audit open |
| RSA-04: Rabin vs RSA boundary | Which parts of the 2256 argument rely specifically on e=2? | Theorem dependency map and explicit non-transfer argument for odd e | Not started |
| RSA-05: restricted-oracle padding models | Separate unrestricted, affine, caller-hash and internally-hashed models | Formal model table and theorem/heuristic/evidence classification | Paper-level findings summarized; independent audit open |
| RSA-06: fan-factory factoring | What is the amortized benefit and what assumptions/resources dominate? | Primary-source pin, theorem/Lean scope audit, cost model and crossover analysis | Secondary-source intake only |
| RSA-07: formal verification | Which algebraic identities and feasibility witnesses can be independently checked? | Candidate Lean statement map and proof-provenance audit | Not started |
| RSA-08: hardware feasibility (Wingnut crossover) | Can modular arithmetic / ECM subroutines benefit from commodity GPU or FPGA designs? | Workload decomposition and benchmark proposal, with no unsupported speedup claims | Proposed; keep implementation ownership separate |

## Required evidence discipline

Every result must be labeled **PROVED**, **MEASURED**, **REPRODUCED**, **REPORTED**, **HEURISTIC**, or **PROPOSED**. Record the exact paper version, source commit, oracle definition, modulus size, hardware, resource units, preprocessing amortization, query count, memory, and omitted asymptotic terms. A toy implementation or synthetic fixture does not establish cryptographic-scale feasibility. A Lean proof of algebraic identities does not automatically verify the paper's heuristic complexity analysis or its interpretation as a cryptographic attack.

## Suggested sequence

1. Pin the primary source versions and construct a claim/evidence matrix.
2. Independently reproduce the 1.5803 vs 1.8171 exponent arithmetic and explain why the ~1,600 ratio is not a measured speedup.
3. Audit the fan-factory primary paper and distinguish algebraic Lean-checked components from heuristic analytic estimates.
4. Inspect the GPU fork's current tree and determine whether CADO integration exists; do not spend time tuning kernels before identifying the actual bottleneck.
5. Produce a formal comparison of raw, affine, caller-hash and internally-hashed oracle models, explicitly separating Rabin from odd-exponent RSA.
6. Only then select one bounded synthetic experiment or Lean formalization target.

## Sources

- Shea et al., ePrint 2026/2131: https://eprint.iacr.org/2026/2131
- Buzățoiu, Maimuț, Naccache, ePrint 2026/2256: https://eprint.iacr.org/2026/2256
- Dvijotham et al., *Modular Roots from a Restricted Oracle*: https://storage.googleapis.com/deepmind-media/papers/Faster_Affine_Root_and_a_1024bit%20Computation.pdf
- SecurityWeek coverage of DeepMind work: https://www.securityweek.com/GOOGLE-DEEPMINDS-AI-AGENTS-MAKE-1024-BIT-RSA-KEYS-CHEAPER-TO-ATTACK/
- GPU fork: https://github.com/twobombs/NSNFSSSFSFN
