# External scan, round 9, 18 Dec 2026 early (independent check of the P4 addendum, adversarial review of receipt v2)

## 1. Independent verification of the P4 addendum (a fresh ChatGPT chat that read only the addendum and the pinned source)

[Chat]([private ChatGPT link removed]). It opened `DaidipyaMathur/ISP-LP` at `8412216e` and checked every anchor in the addendum appended to `research_notes/p4-isp-lp-static-audit-2026-12.md`: all Lean anchors CORRECT (`Lemma2.lean:42`, `:59`, `:76`, `Lemma2Reach.lean:22`, `Lemma1.lean:298`, `Construction.lean:123-126` with the `min` on lines 124 to 126, `Tower.lean:131-133`, `Limit.lean:529-532` and `517-597`, `Challenge.lean:8` plus the eight stubs at 16, 19, 22, 25, 29, 33, 36, 41; `Lim1.lean` does not exist). `SOURCE_CHECKED` for the opened files.

One error found and confirmed by Claude: the third `tau` bound is stated in manuscript v2 (arXiv 2612.12033v2) in **Section 5, equation (2)** (`tau_{n+1} = min(tau_n/2, 2^-(n+3) mu_min,n / (24 L_n), 2^(-q_n^2) / (2 q_n))`), not Section 7 as an earlier ChatGPT answer said. Claude read the arXiv HTML to confirm. Consequence: against v2 the paper's recursion and the Lean construction agree exactly, so Pajo's "two bounds versus three" observation applies only to the earlier text he audited, which we have not seen. Corrected in the P4 addendum and in `external-scan-2-2026-12-17.md` (commit `6a077d6`).

## 2. Adversarial review of the consolidated receipt v2 draft

[Chat]([private ChatGPT link removed]). Verdict AMEND; `DESIGN NOT VERIFIED`. It attacked the summarized rules in `external-scan-8` section 3 (not an implemented validator) and found eight forgery routes:

1. challenge-authority substitution (all hashes agree but the challenge was weakened);
2. two checker names that run the same binary;
3. two genuine PASS runs on an easier shared input;
4. a false "scan complete" flag (source-only scanning misses compiled imports and elaborators);
5. a fabricated empty trust ledger under `kernel_only`;
6. a forged `runner_attestation` and log hash (a name and a hash are assertions);
7. two reviewer strings controlled by one attacker;
8. protected-output laundering (both hashes describe the weakened file, or the checker imports an unprotected replacement).

Cheapest controls (priority order): a maintainer-frozen, commit-pinned challenge manifest independently resolved by CI (routes 1, 3, 8); an isolated trusted CI that derives checker inputs, executable identities, dependency closure and signed results (2, 3, 4, 5, 6, 8); protected approval policy with authenticated reviewers and immutable evidence (1, 6, 7). Its key point: adding a `runner_attestation` field only moves self-reporting into a new field unless the CI signs job identity, source digest, command, toolchain, exit status and output digests and the validator verifies a trusted issuer. Also noted: `cert-receipt.mjs` interprets only a restricted subset of JSON Schema keywords (the validator holds an explicit keyword set), so a v2 schema in Draft 2020-12 does not enforce anything new until the interpreter is extended or replaced.

Reading for the hub: the structural fields in the v2 draft are cheap; the value is in who produces the evidence. Until a trusted runner exists, a v2 receipt is no stronger than v1 against a dishonest author and should say so.
