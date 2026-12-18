# cert-receipt v2 design proposal for the MW-006 release audit (ChatGPT, 17 Dec 2026)

Status: design proposal only, `UNVERIFIED` as a design (nobody has reviewed it under Evidence discipline rule 3, and nothing is implemented). Source: [ChatGPT chat]([private ChatGPT link removed]), asked to use only the roadmap, research protocol, `schemas/cert-receipt-v1.schema.json`, `tools/research/cert-receipt.mjs` and the QED_LEAF comparison in `external-scan-2-2026-12-17.md`. Claude checked its baseline claim against the validator: `cert-receipt.mjs` reads the schema file and the receipt, enforces standard-axiom closure and the kernel-count rule (`DUAL_KERNEL_VERIFIED requires at least two distinct kernels`), and recomputes no hashes and runs no checker, as ChatGPT said.

Eight proposed additions, ordered by ChatGPT by value over effort, with the failure each catches. "Offline" = the validator could enforce it without running Lean.

| # | Field | Failure it catches | Offline | Human decision |
| --- | --- | --- | --- | --- |
| 1 | `target.statement_binding` (challenge and solution hashes plus a `SAME_EXPORT` comparison) | proof of a weakened theorem passes with valid axioms and a self-reported statement hash never compared to the challenge | yes, given both canonical snapshots | approve the export format and challenge authority |
| 2 | `verification.checker_runs` (per-checker PASS, FAIL, INCONCLUSIVE, DISAGREEMENT, NOT_RUN) | two kernel names listed but only one succeeded | yes for consistency | whether an inconclusive secondary checker allows a conditional release |
| 3 | `verification.execution_trust` (ledger of `implemented_by`, `extern`, `unsafe`, `partial`, `native_decide`, IO-running macros) | receipt says standard axioms and kernel-only while hiding execution features | partial | which features are permitted |
| 4 | `verification.checker_identity` (binary hash and flags) | different binary used, or `--paranoid` implied but not run | format only | acceptable checker profile |
| 5 | `verification.checker_inputs` (artifact and dependency hashes) | a valid exit code belongs to an older `.olean` | yes if artifacts present | none |
| 6 | `review.independence` (author, reviewer, whether author reasoning was shared) | self-review, or a reviewer who repeats the author | partial | mandatory under rule 3 |
| 7 | `review.evidence_binding` (manifest digest) | ACCEPT retained after artifacts change | yes | signing policy |
| 8 | `verification.protected_outputs` (before and after hashes of frozen files) | candidate modifies the challenge file | yes with snapshots | which paths are protected |

ChatGPT's boundary: make items 1 to 6 mandatory for the minimal release audit, 7 and 8 when the release has independent review or protected artifacts; keep v1 receipts unchanged and introduce `schema_version: 2` with separate validation; leave sandboxing, module-initializer inspection and signatures as separate release controls.

Claude's notes: items 1, 2 and 4 are the cheapest and the only ones the local toolchain can feed today (`lake check --paranoid`, `leanchecker`, `con-leche`, `con-ron`; see round 3). Item 3 needs a source scan that does not exist yet. Whether MW-006 should adopt any of this is a human decision and nothing here has been adopted.

## Companion results from the same round (17 Dec, late)

- CT-LIT-020 (arXiv 2601.06765): ChatGPT could not open arXiv. Claude fetched both versions: v1 (11 Jan 2026) "Massively Parallel Reductions in Multivariate Polynomial Systems: Bridging the Symbolic Preprocessing Gap on GPGPU Architectures" by Chandrasekhar Gokavarapu; v2 (revised 19 Nov 2026) "Succinct Strict Pair Certificates for Reduced Groebner Bases". The hub's "wrong paper" label is therefore version-dependent, and `docs/roadmap.md` lines 19 and 29 now say so. `SOURCE_CHECKED` by Claude (arXiv abs pages).
- Planted-tensor experiment design for TR26-295 (ChatGPT, design only, not run): order 3, shape 3x3x3 over F_7, planted rank 1, seed 20261217, exhaustive baseline over 57*57*342 = 1,111,158 normalized rank-one candidates, a corrupted-entry negative control, JSON output `p5-syn-tensor-001.json`. Claude's assessment: the baseline arithmetic is right, but a rank-1 tensor is recoverable by trivial means and says nothing about the TR26-295 algorithm, whose cost is k^O(k^2); a useful version needs planted rank 2 to 4 and a baseline that is not a brute force over all rank-one tensors. Not worth running as written.

## Fresh-eyes review of this design (ChatGPT, separate chat, 17 Dec late)

A second ChatGPT chat reviewed this note, `cert-receipt-v1.schema.json` and `cert-receipt.mjs` without reading the originating chat ([chat]([private ChatGPT link removed])). Verdict: AMEND all eight items.

- Core objection: most additions only validate declarations, so a dishonest author can fabricate matching hashes. Each check needs an authoritative reference outside the receipt (a frozen challenge snapshot, a trusted runner's captured logs and binary hash, a release-controlled signed manifest). The validator can check structure and consistency; a trusted runner and release governance must supply the rest.
- v1 already has `target.statement_sha256` and a `trust_mode` enum including `native_decide` (Claude confirmed both in the schema); item 1 must extend the first and item 3 must define its interaction with the second rather than add rival definitions.
- Overlaps: items 2, 4 and 5 should become one per-checker run record carrying identity, flags and inputs; items 1 and 8 share snapshot infrastructure; 5 and 7 overlap.
- v1 pins `schema_version` to the constant 1, so v2 needs a separate schema and validator dispatch (confirmed in the schema).
- Smallest useful subset: items 1 and 2, provided item 1 compares against an independently frozen challenge and item 2 requires two successful checker runs with externally verified execution evidence.
- Reviewer limitation: it did not open the research protocol, the external scan or the checker repositories, so rule-3 compliance of the review itself is unverified.

Status of the design after review: amended in principle, still not adopted.
