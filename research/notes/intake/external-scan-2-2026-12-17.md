# External scan, round 2, 17 Dec 2026 (deep reads and non-arXiv sources, checked by Claude)

Follows [external-scan-2026-12-17.md](external-scan-2026-12-17.md). Four more read-only ChatGPT chats in the Calc_Theory project: [Pajo audit]([private ChatGPT link removed]), [QED_LEAF versus cert-receipt/v1]([private ChatGPT link removed]), [non-arXiv sweep]([private ChatGPT link removed]), [Zhang community reaction and new DLP repos]([private ChatGPT link removed]).

Checking: Claude fetched the Hexagon records, GitHub metadata, issue lists and the pinned ISP-LP source lines named below. Claude did not read the papers' mathematics or re-run anything. Statuses follow `docs/research-protocol.md`.

## Corrections to round 1

- The Pajo audit paper is `hexagon:2612.02338` on hexagonmath.org (Hexagon Mathematics), not arXiv. Both v1 and v2 resolve (HTTP 200). v2 is dated 15 Dec 2026, CC BY-SA 4.0; the only reported v1 to v2 change is the AI-use disclosure. Author Paul Pajo. `SOURCE_CHECKED` (records exist).
- The binary-field deterministic polynomial-time DLP claim in round 1 is now withdrawn: Hexagon `2612.02048v1` reads "Withdrawn by the submitter". ChatGPT adds "for security reasons"; Claude saw only "Withdrawn by the submitter". Withdrawal is not a refutation. The `kzoacn/math` repo still carries the `binary-dlog-v1.3` release. Treat the claim as `UNVERIFIED` and withdrawn.

## P4: what the Pajo audit adds to the 13 Dec static audit

Pajo targets the same Mathur-Gupta commit `8412216e` as the hub's audit. Findings below are from ChatGPT's reading of the v1 PDF (`UNVERIFIED` beyond the anchors Claude checked, marked "anchor OK").

| Finding | Hub static audit |
| --- | --- |
| C1: public `lemma2` concludes only `2 <= d` while `qual_reach` needs `2 * q <= d`; the stronger bound is supplied by `exists_multipliers`. Anchors `Minimal/Lemma2.lean:42`, `Minimal/Lemma2Reach.lean:22`, `Minimal/Lemma1.lean:298` | anchor OK for all three declarations; not identified by the hub |
| C2: `Challenge.lean` holds intentional `sorry`, proved import closure does not. Paper says nine; hub note says eight. Claude checked the file at the pinned commit: 9 lines contain the word, but line 8 is a docstring comment, so the real count is 8 (lines 16, 19, 22, 25, 29, 33, 36, 41) | covered: the hub's static audit already records nine hits, one in a comment, eight stubs (ChatGPT round 3 confirmed against the hub note); Pajo's "nine placeholders" counts the comment |
| C3: formal theorem requires `IsQuasinilpotent T`, manuscript Theorem 1.1 does not | partly covered |
| C4: manuscript recursion takes a minimum of two bounds, the formalization of three (`Construction.lean:123-126`, `Tower.lean:133`). Claude read the source: `Level.exists_next` sets `τ'` to a min of three terms (`τ/2`, `(1/2)^(n+3)·μmin/(24 L)`, `(1/2)^(q²)/(2q)`), its quoted paper text names two, and `Tower.lean:131-133` carries the third as `τ_quasinilp`. CONFIRMED at source. Round 3 caveat: Mathur-Gupta arXiv v2 (13 Dec) states the third bound explicitly: Section 5 equation (2) defines `τ_{n+1}` as the minimum of three terms including `2^{-q_n^2}/(2 q_n)` (Claude read the arXiv HTML; the earlier "Section 7" was ChatGPT's mistake, corrected 18 Dec), so against v2 the paper and the Lean construction agree and this is not a missing step; Pajo audited an earlier manuscript and when his v1 was written is unverified | not identified by the hub |
| Full manuscript-to-Lean concordance (13 rows, six negative controls), DEVIATIONS.md claims absent from the paper, nine-probe falsification ledger | not done |

Addendum (Claude, source read): `Limit.lean` (3 mentions) and `Tower.lean` (2) handle quasinilpotency; `Lim1.lean` has none because it does not exist.

Caution: the paper cites `Minimal/Lim1.lean:520`; the pinned commit has `Minimal/Limit.lean` and no `Lim1.lean`, so that anchor is wrong or from another commit. Pajo reports no disproof of either theorem (20 probes, no successful attack) and could not reproduce Anthropic's two external-checker claims. Level 4 (mathematical correctness) stays `UNVERIFIED` everywhere.

## P1, P2: QED_LEAF against `cert-receipt/v1`

Artifact: `vaibhav-baj/QED_LEAF`, Apache-2.0, commit `18af10a` (2026-12-02) exists, 0 stars, last push 2026-12-11; paper `arXiv:2612.17783v1` is CC BY-NC-ND 4.0. `SOURCE_CHECKED` (repo and commit exist).

ChatGPT compared 24 QED_LEAF release checks with the receipt schema and validator and found none fully enforced and about ten partly enforced. Claude did not redo the row-by-row comparison but grepped `cert-receipt.mjs` and the schema: no sandbox, initializer, trust-ledger (`implemented_by`, `extern`, `unsafe`, `partial`), inconclusive or disagreement outcome, signing, checker-flag or reviewer-binding terms exist; the schema does have `sha256`, `statement_sha256`, `log_sha` and `provenance` fields. The five gaps below are consistent with that; the full table is `UNVERIFIED`. The gaps it lists, in order of relevance to a replay gate:

1. No protected statement or specification snapshot, and no integrity re-check of protected outputs after the candidate builds.
2. No sandboxed candidate execution and no scan for module initializers.
3. No execution trust ledger (`implemented_by`, `extern`, `unsafe`, `partial` in dependencies).
4. Kernel checker evidence is names plus an exit code: no checker binary hash, flags, inputs, resource use, or "inconclusive" and "disagreement" outcomes.
5. No signed provenance and no binding of a reviewer decision to the evidence identity.

The RH replay in the paper skipped two expensive checks (`lean4lean` and the whole-closure `leanchecker --paranoid` run); its verdict is conditional on that profile. The paper's 20 proved properties are about decisions over supplied evidence, not about collecting it.

## P0, P3: sources outside arXiv

Nothing new on zeta-zero tables or heights, Weil positivity constants or zero-free regions (coverage is partial: ePrint, ECCC, Zulip, LMFDB and blogs gave nothing dated; Zenodo, OSF and HAL were not searched thoroughly). Found, none changing a roadmap item:

- MathOverflow threads on residual trust in the Lean RH verification and on understanding the huge AI-generated proofs (Nov to Dec). Pages not opened by Claude, `UNVERIFIED`.
- `lefttosolve2/open-math-agents` issue 273786 (2026-12-12, statement comparisons against OpenAI's ERH release): exists. Caution: that repo has about 78,600 open issues, so treat it as a noisy source.
- Hacker News discussion of the ERH releases: opinion, not evidence.
- `Shiviatrix/zeta-parallel-engine` (Lean count certificate for zeros up to T = 50): repo created 2026-04-03, last push 2026-09-23, 0 stars, MIT. Outside the Nov window and unaudited; do not treat as new.

## P5: Zhang claims, independent reaction

All entries are reported issue or thread content, not audits Claude read.

- `kzoacn/math` issues: #2 independent macOS ARM64 from-source rebuild with Lean checks (jacobalansussman, 16 Dec); #3 independent verifier written from the paper, 18 bugs found "all mine", one open discrepancy (enkynakamura, 16 Dec); #4 ECSolve Lean cost-model proof (oscardssmith); #5 and #6 proposed improvement of the constant from sqrt(12) to sqrt(6) for ordinary j = 0 CM curves (panuhorsmalahti); #7 single-tape Lean formalization; #8 and #9 further extensions. Reproduction of the formal artifacts is reported; the handwritten sqrt(12) complexity argument is not independently audited.
- Expert reaction (A. Menezes, C. Guillemet, A. Leverrier) is second-hand in ChatGPT's source; originals not opened: `UNVERIFIED`. No refutation found.
- The lattice-Gaussian-sum finite-field paper has the least independent scrutiny of the three.

New GitHub repositories from the DLP and Semaev search (Claude fetched metadata; contents not read; all `UNVERIFIED` as research): `grittygrease/ecdlp.live` (created 2026-12-05, 29 stars), `cypherstack/ecdlp-golf` (12-16, 8, MIT), `ilkerccom/btcpuzzle-v2` (12-02, 3, GPL-3.0, puzzle-oriented, out of the hub's scope rails), `k-luecke/secp256k1-kangaroo-lab` (11-15), `Fantom-C/web-pollard-kangaroo` (11-10), `Ziakun/t4-semaev-lean` (12-12), `Ziakun/v2-semaev-lean` (12-16), `Anvexis/Semaev-S3-Rank-Theory` (11-30), `daedalus/adleman-dlog` (12-15). `crypto-research-NSA/ecc-semaev-research` returns 404.

## Open follow-ups (none started)

1. Add C1 (interface gap, confirmed at source) and C4 (three-bound recursion, confirmed in Lean, explicit in manuscript v2) to the P4 audit as source-checked observations. The `sorry` count needs no change.
2. Decide whether QED_LEAF's missing-check list becomes MW-006 release-audit requirements; verify the table against `tools/research/cert-receipt.mjs` first.
3. Zhang sqrt(12): independent reproduction exists for the formal artifacts only; the complexity proof still needs the hub's own audit method.
