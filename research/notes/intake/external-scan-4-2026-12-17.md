# External scan, round 4, 17 Dec 2026 (ECCC tensor papers, sqrt(12) source audit, hub consistency review)

Three read-only ChatGPT chats: [ECCC tensor reports]([private ChatGPT link removed]), [sqrt(12) source audit]([private ChatGPT link removed]), [hub consistency review]([private ChatGPT link removed]). Statuses follow `docs/research-protocol.md`; Claude checks are marked.

## 1. ECCC TR26-295 and TR26-298 (P5): no change to any verdict

- TR26-295, Saraf and Shringi, "Fast Algorithms for Low Rank Tensor Decomposition", submitted 3 Nov 2026: deterministic exact rank and minimal decomposition from measurement access over R or C in k^O(k^2) poly(n,d,tau) (previous best k^O(k^16)); randomized version over finite fields. ChatGPT read the abstract, Theorem 1.1 and Corollaries 1.2 and 1.3: `SOURCE_CHECKED` by ChatGPT, not by Claude. Possible hub use: recover planted low-rank tensors in a synthetic known-answer test. Fixed-parameter in k, so no use for arbitrary rank.
- TR26-298, Li, "Semidirect sums of tensors and the matrix multiplication exponent": an untwisting lemma (Theorem 2.1) that restates the OpenAI omega <= 9/4 route, not a new exponent. Already tracked in P5.
- Neither paper changes a recorded ECDLP or algebraic-relation verdict. Revision numbers were not visible to ChatGPT.

## 2. kzoacn sqrt(12) source audit (ChatGPT, partly checked by Claude)

Claim map, `SOURCE_CHECKED` by ChatGPT for the files it opened; Claude confirmed the Lean declarations exist at tag `ec-dlog-sqrt12-v1` (`lean/ec-dlog-sqrt12/`): `LocalTape.lean` (`local_run`, `local_halt`, `replay`, `left_return`), `RateSqrtTwelve.lean` (`optimum`, `access`, `Charges.total_le`, `Schedule.total_le`, `exact_clock`), `AgainstV1.lean` (`halts_at_v1`).

| Manuscript part | Lean coverage |
| --- | --- |
| Sections 3 to 9 and Appendix A (elliptic-net identities, separation and search, Tate degeneration, weights, lifts, CRT and Gaussian phases, affine-interval precision, Gaussian-sum recursion) | handwritten only; no matching concrete-algorithm theorem found |
| Section 10 (single-tape locality, node costs, final exponent) | conditional: the declarations hold under supplied scheduling and cost hypotheses; they do not build the actual search machine |
| Theorem 1.1 (separate earlier algorithm, constant c unspecified) | covered by the earlier release's Lean proof |

Findings: (a) the displayed exponent max{10a, 6a + 1/(2a)} at a = 1/sqrt(2) gives sqrt(12); that is an optimization of the stated bound, not a check that the algorithm meets it. (b) The end-to-end link from the concrete algorithm in sections 3 to 9 to the section 10 schedule is handwritten. (c) The cost model changes across sections: field and group operations in section 4, bit operations and precision bounds in sections 7 to 9, record operations then single-tape transitions in section 10; the final bound needs every earlier claim to be a bit-cost bound. (d) No word-RAM theorem was found. (e) Quoted "polynomial" and "negligible" claims (selection, not exhaustive) are listed in the chat, for example "All requested precisions are polynomial in n" (section 8) and "The polynomial exponent is independent of s" (Appendix A). Issues #3, #5, #8 on kzoacn/math were summarized; #3 reports an unresolved mixed-multiplicity discrepancy in an independent verifier of sections 3 to 5 only. No local Lean build or kernel replay was done by anyone. Nothing here supports or refutes the sqrt(12) claim; it is the hub's P5 audit input.

## 3. Fresh-eyes review of the hub (ChatGPT, rule 3), Claude's disposition

ChatGPT quoted both sides for eight findings and found no contradictions among AGENTS.md, PROJECT_CONFIG.md and CLAUDE.md. Claude's disposition:

| # | Finding | Disposition |
| --- | --- | --- |
| 1, 2, 8 | stale G3-open and round-3-unread lines in `followup-2026-12-17.md` | valid; supersession marks added (this commit) |
| 3 | round 3 said the toolchain gives "exactly the" dual-kernel level though nothing was run | valid; wording softened to "route only" (this commit) |
| 4 | roadmap "CT-LIT-020 wrong-paper mismatch" ignores the v1 versus v2 title swap | not yet changed; needs a look at the roadmap row |
| 5 | QED_LEAF "70,418 modules" figure has no primary-source quote in the note | fair; the note already labels every math claim `UNVERIFIED` |
| 6 | "pushed 12-18" dates in a 17 Dec note | not an error: GitHub timestamps are UTC and the scans ran late evening local time |
| 7 | INDEX row does not say the ECCC contents are unverified | minor; INDEX row reworded below |

Overall verdict from the review: mostly consistent, no gate or math failure established.

## Open follow-ups (none started)

1. Look at the roadmap's CT-LIT-020 row (finding 4).
2. Run the multi-kernel replay of the G3 modules (needs operator go and about 7 GiB free).
3. Reproduce a TR26-295 style planted-tensor test as a P5 synthetic experiment only if the operator wants P5 work.
4. Zhang sqrt(12): hub audit of sections 3 to 9 is still handwritten-only; no plan to reproduce.
