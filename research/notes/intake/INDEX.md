# ChatGPT intake, December 2026

Harvest of ChatGPT browser research arms and topic-specific handoffs, retained as source-linked notes. Each note distinguishes harvested claims from source-checked findings.

| Topic | File |
|---|---|
| RH frontier since Nov 2026 | `rh-survey-2026-12.md` (held back from this release: long AI-generated survey, quotation review pending) |
| ECDLP / tensor frontier 2025-2026 | `ecdlp-survey-2026-12.md` (held back from this release: long AI-generated survey, quotation review pending) |
| Explicit-formula certificate repo inventory | `reposcert-inventory-2026-12.md` (held back from this release: long AI-generated survey, quotation review pending) |
| Alpöge / Claude ABC claims and proof-audit handoff | [`abc-alpoge-claude-2026-12-15.md`](abc-alpoge-claude-2026-12-15.md) |
| External scan, 17 Dec (four streams, API-checked, with ChatGPT's errors listed) | [`external-scan-2026-12-17.md`](external-scan-2026-12-17.md) |
| External scan round 2, 17 Dec (Pajo ISP-LP audit, QED_LEAF vs receipts, Zhang reaction, non-arXiv sources) | [`external-scan-2-2026-12-17.md`](external-scan-2-2026-12-17.md) |
| External scan round 3, 17 Dec (Lean checker survey; toolchain already ships leanchecker and con-* kernels; ECCC sweep with report contents unverified, ePrint blocked) | [`external-scan-3-2026-12-17.md`](external-scan-3-2026-12-17.md) |
| External scan round 4, 17 Dec (ECCC TR26-295/298, sqrt(12) source audit, hub consistency review) | [`external-scan-4-2026-12-17.md`](external-scan-4-2026-12-17.md) |
| External scan round 5, 17 Dec (IACR ePrint sweep run by Claude via curl; seven items new to the hub) | [`external-scan-5-2026-12-17.md`](external-scan-5-2026-12-17.md) |
| cert-receipt v2 amendment proposal for MW-006 (design only, unreviewed) | [`receipt-v2-design-2026-12-17.md`](receipt-v2-design-2026-12-17.md) |
| External scan round 7, 17 Dec (ePrint 3007, 3303, 3130 abstract comparison; receipt v2 design reviewed; P4 audit addendum) | [`external-scan-7-2026-12-17.md`](external-scan-7-2026-12-17.md) |
| External scan round 8, 17 Dec (HAL and OSF sweep, Theorem D.1 dependency map, consolidated receipt v2 draft) | [`external-scan-8-2026-12-17.md`](external-scan-8-2026-12-17.md) |
| External scan round 9, 18 Dec early (independent check of the P4 addendum with one correction, adversarial review of receipt v2) | [`external-scan-9-2026-12-17.md`](external-scan-9-2026-12-17.md) |
| External scan round 10, 18 Dec early (D.1 dependency map reviewed, algebraic-relations not on GitHub, formalize-paper assessment) | [`external-scan-10-2026-12-18.md`](external-scan-10-2026-12-18.md) |
| Statement-fidelity review experiment, 18 Dec (three blind chats, known a=1/2 vs 4/5 mismatch found by both, control clean) | [`fidelity-review-experiment-2026-12-18.md`](fidelity-review-experiment-2026-12-18.md) |
| Planted-weakening fidelity benchmark v1 (six variants and key; blind reviews scored 6 of 6, see caveats) | [`fidelity-benchmark-v1-2026-12-18.md`](fidelity-benchmark-v1-2026-12-18.md) |
| Planted-weakening fidelity benchmark v2 (subtle, value-changing plantings; blind reviews scored 6 of 6, 12 of 12 with v1) | [`fidelity-benchmark-v2-2026-12-18.md`](fidelity-benchmark-v2-2026-12-18.md) |
| External scan round 14, 18 Dec (ePrint sweep with missing spellings; 2560 multi-user walks, 2441 Lean-fidelity argument; triage corrected against hub multi-target work) | [`external-scan-14-2026-12-18.md`](external-scan-14-2026-12-18.md) |
| Fidelity benchmark v3, definition level (`bump` variants incl. an Ioo trap; blind reviews 6 of 6, 18 of 18 over v1 to v3) | [`fidelity-benchmark-v3-definition-level-2026-12-18.md`](fidelity-benchmark-v3-definition-level-2026-12-18.md) |
| External scan round 16, 18 Dec (ePrint 2441 abstract applied to receipt v2: five candidate fields, validator keyword gap checked) | [`external-scan-16-2026-12-18.md`](external-scan-16-2026-12-18.md) |
| Round 17, 18 Dec (ChatGPT-drafted validator patch: maxLength, maxItems, additionalProperties; 13 of 13 tests, not applied) | [`external-scan-17-2026-12-18.md`](external-scan-17-2026-12-18.md), [`cert-receipt-limits-patch-2026-12-18.diff`](cert-receipt-limits-patch-2026-12-18.diff) |
| External scan round 19, 18 Dec (arXiv sweep since 1 Nov: Suzuki local Weil formula near P3; Ye 2612.17764 a candidate new Theorem D.1 dependent) | [`external-scan-19-2026-12-18.md`](external-scan-19-2026-12-18.md) |
| Round 20, 18 Dec (Theorem D.1 activation audit: saving off below s > 2^131071; run by operator go-ahead) | [`external-scan-20-2026-12-18.md`](external-scan-20-2026-12-18.md), `experiments/d1-activation-audit/` |
| Round 21, 18 Dec (receipt v2 implemented, second reader found two fixable gaps plus two known limits) | [`external-scan-21-2026-12-18.md`](external-scan-21-2026-12-18.md), `schemas/cert-receipt-v2.schema.json` |
| Round 22, 18 Dec (Suzuki Gram pilot not runnable as suggested; paper's test is a prime-side continuum) | [`external-scan-22-2026-12-18.md`](external-scan-22-2026-12-18.md), `experiments/suzuki-gram-pilot/SPEC.md` |

## Provenance and rules

- Every item originates as a ChatGPT claim harvested from the browser or a topic-specific handoff. Before a source claim is promoted to verified, its arXiv ID / GitHub URL / primary source is fetched and the check date is recorded. Claims with no resolvable source stay clearly marked unresolved.
- Numeric and mathematical claims from ChatGPT are not automatically trusted. See the dated claim-verification sections in the RH and ECDLP surveys. The repo-inventory file's upstream README claims for `zeta23`, `zeta-lab` and `leancert` were reproduced by EF-COMPAT-001 Gate G1 (8/8, six `KERNEL_VERIFIED` receipts, independent replay 2026-12-14); its `zeta`/Mercuri and downstream-reuse claims remain CLAIMED.
- The Alpöge/ABC intake records a key distinction: the 41-file archive published 7 December contains theorem statements with `sorry`, while the later MIT audit reports separate proof projects and checker/kernel results. Neither source review nor a proof of a formal proposition alone settles whether every formal definition matches the intended classical conjecture. See the note for precise scope and open work.
- Harvest branches and joins are managed explicitly. Do not commit raw private transcripts, credentials, or generated scratch. This directory stores curated research notes, not a full transcript dump.
