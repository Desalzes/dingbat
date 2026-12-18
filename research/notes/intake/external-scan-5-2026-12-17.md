# External scan, round 5, 17 Dec 2026 (IACR ePrint sweep done by Claude)

ChatGPT could not open IACR ePrint (rounds 2 and 3). Claude can: `curl -A "Mozilla/5.0"` works, and `https://eprint.iacr.org/search?q=<terms>&submittedafter=2026-11-01` returns report lists (the Atom feed holds only about 100 mixed entries and is no use for this). Claude ran ten queries and fetched the report pages of the 24 most relevant hits. Everything below is `SOURCE_CHECKED` for existence, title and abstract text only; no mathematical claim was checked.

Queries and hit counts (submitted after 2026-11-01): discrete logarithm 19, elliptic curve discrete 8, index calculus 2, Semaev 1, summation polynomial 1, Groebner 0, Pollard kangaroo 0, tensor rank 2, Lean formal verification 10, lattice Gaussian sum 1. "Groebner" with that spelling returned 0 while report 2026/3007 has "Gröbner" in its title: the search is spelling-sensitive, so a zero is weak evidence.

## Already in the hub (no action)

`2026/3020` (Liu, Zhang, Ren deterministic subexponential DLP, depends on OpenAI's tensor contraction), `2026/3187` (subexponential ECDLP from Boolean tensor networks, 2^O(b/(log b)^(1/4)), history entry 2026-12-09), `2026/3145` (critique: the 3020 algorithm is slower than exhaustive search for 2^20 <= p < 2^(2^(2^524279)) as specified, history entry 2026-12-04). All three appear in `SESSION_LOG.md`, `docs/roadmap.md` or `ecdlp-survey-2026-12.md`.

## New to the hub (grep found no mention)

| Report | Title (as fetched) | Why it might matter | Status |
| --- | --- | --- | --- |
| 2026/3007 | On the solving degree and complexity of Gröbner Basis computation over finite fields | P5 algebraic route, solving-degree bounds for relation systems | `UNVERIFIED` math |
| 2026/3230 | Blockchain Security before Full Post-Quantum Migration under Weakened ECDLP Assumptions | motivated by "reports of possible improvements in classical discrete-log attacks"; downstream of 3020 and 3187, not a new attack | `UNVERIFIED` |
| 2026/3303 | Density and Hidden Structure in Exact Code Weight Enumeration | builds on "Lu, Zhang, Wang, and Ren" (same group name pattern as the 3020 authors); deterministic polynomial-space weight enumeration | `UNVERIFIED`; relation to 3020 not checked |
| 2026/3098 | Separating the Discrete Logarithm and Computational Diffie-Hellman Assumptions | structural result on DLP versus CDH | background |
| 2026/3258 | On the Public-Actionability of Algebraic Coincidences in ECDSA Signatures | working paper on guessing the hidden term of an ECDSA signing equation; relevance to Calc_Theory unclear, and "private key recovery" content must never be pointed at real keys | background; read-only, no key work |
| 2026/3130 | A Finite-Width Threshold for Sampling Shifted Lattice Gaussians | sampling bound; possible link to the lattice-Gaussian-sum routes in P5 | `UNVERIFIED` |
| 2026/2831 | Twisted Towers: Fully Costed Special Tower NFS Attacks on BLS12-381 and BN254 | costed STNFS estimates for pairing curves | background |

Other hits fetched and judged background (lattice signatures, Schnorr and ECDSA protocols, TFHE, CKKS, VRFs, multi-exponentiation): 2756, 2868, 2892, 2894, 2911, 3028, 3125, 3211, 3236, 3287, 3311, 3318, 3193. Report 3153 ("Intuitive Guide, Formal Complexity Audit ... Galactic Quantum" proof, 540 pages) concerns kernel-verified proof auditing and may bear on MW-006 style audits: `UNVERIFIED`, worth one read.

## Open follow-ups

1. Read 3007 and 3303 properly (Claude can fetch the PDFs; ChatGPT cannot reach ePrint). Compare 3007 with the hub's solving-degree notes.
2. Re-run the sweep with other spellings (Groebner, Gröbner, Weil descent, GLV, isogeny walk) and with `submittedafter` moved to 2026-10-01.
3. Zenodo, OSF and HAL are still uncovered; test curl access the same way.
