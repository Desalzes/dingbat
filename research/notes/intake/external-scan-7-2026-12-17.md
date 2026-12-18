# External scan, round 7, 17 Dec 2026 (ePrint abstract comparison)

ChatGPT cannot open ePrint, so Claude pasted the abstracts of 2026/3007, 2026/3303 and 2026/3130 (public text, fetched by curl) into a chat ([chat]([private ChatGPT link removed])) and asked it to compare each with the hub's P5 notes. Everything is `ABSTRACT_ONLY`; full-paper claims are `UNVERIFIED`. Claude checked that the hub files ChatGPT named exist: `research_notes/chatgpt-intake/ecdlp-survey-2026-12.md`, `research_notes/subexponential-ecdl-review-2026-11-18.md`, `research_notes/ecdlp-counting-engine-coverage-2026-12-17.md`, and the top-level folders `bochum-btn/` and `algebraic-relations/` (AR-020 and AR-026 appear in the roadmap and `research_notes/new-method-brainstorm-2026-11-18.md`).

| Report | Claim in the abstract | Hub connection (ChatGPT) | Verdict impact |
| --- | --- | --- | --- |
| 2026/3007 | the solving degree of a linear-algebra plus Buchberger Groebner algorithm is bounded by the degree of regularity of the leading forms; better bounds on the number of pairs processed | ECDLP survey CT-LIT-018/019, `algebraic-relations` AR-020 and AR-026 | a theoretical refinement; does not reverse the hub's measured AR-020 F4 failure |
| 2026/3303 | deterministic polynomial-space coset weight enumeration at exponents 0.356535 (half rate) and 0.362642 (all rates), plus conditional subexponential bounds from Boolean tensor networks | `subexponential-ecdl-review-2026-11-18.md`, `ecdlp-counting-engine-coverage-2026-12-17.md`, `bochum-btn/` | a second application of OpenAI's Theorem D.1, not independent confirmation of it; no change to the ECDLP or tensor-network verdicts |
| 2026/3130 | sharp threshold j*(A) = 1/(2 pi v_A) separating efficient discrete-Gaussian sampling from RP=NP hardness | none directly; background | none |

Dependency note (Claude): 3187, 3303 and the 3020 line of work all lean on the same OpenAI Boolean tensor contraction bound (Theorem D.1), so they are not independent evidence for it; the hub's dependency map should treat Theorem D.1 as the single point of failure for all three.

Synthetic checks ChatGPT suggested, none run: random small Groebner systems over F_7 comparing processed degree with degree of regularity (3007); random binary codes of length 8 to 16 with exhaustive coset weight distributions compared against a tensor representation (3303). Both are P5 optional work for the operator to request.

Also this round: a fresh-eyes review of the receipt v2 design (see `receipt-v2-design-2026-12-17.md`) and the P4 audit addendum (appended to `research_notes/p4-isp-lp-static-audit-2026-12.md`).
