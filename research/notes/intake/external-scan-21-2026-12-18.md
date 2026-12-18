# Round 21, 18 Dec 2026: receipt v2 implemented and reviewed (operator go-ahead "implement")

What: certificate receipt v2 (schema `schemas/cert-receipt-v2.schema.json`, validator branch `assessReceiptV2` in `tools/research/cert-receipt.mjs`, 17 plus 3 plus 2 new tests, examples in `research/receipt-v2-examples/`) written by a subagent from the round 8 and round 16 designs. Claude re-ran the tests (v1 untouched: 9 receipts still OK) and read the code.

Claude's own review found one forgery gap the agent did not list: dual-kernel support counted checker labels, so one trusted binary under two names passed as two kernels. Fixed (kernels now counted by attested binary hash) with a test.

Second reader (fresh ChatGPT chat in the project, reading commit 4a7197c through the GitHub connector, blind to Claude's finding, [private ChatGPT link removed]): no false rejects, no schema keyword silently skipped. Four acceptance findings, all `UNVERIFIED` (traced statically, not run):
1. The runner attestation is self-supplied; the trusted list only checks ids and binary hashes. Known limit: no signatures. Not fixed; needs an external execution record.
2. Checker inputs were not tied to anything. Fixed: every input of a passing run must appear in the evidence manifest the review signed over.
3. An empty execution-trust ledger with `scan_complete: true` is self-declared. Known limit, not fixed (needs a source scanner).
4. Two kernels could check different inputs. Fixed: all passing runs must have identical input sets.
Reviewer's UTF-16 remark is the same code-point point rejected in round 17; "cosmetic".

Status: `UNVERIFIED` draft. Still forgeable by anyone who controls the trusted-runner list, the challenge manifest, or the receipt hashes, because nothing is signed or externally anchored. v2 is a consistency checker with authority inputs, not proof. Adopting it for MW-006 needs a human decision on how the trusted-runner list and frozen manifest are anchored (for example a signed tag or a maintainer-owned repo).
