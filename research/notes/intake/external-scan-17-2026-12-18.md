# Round 17, 18 Dec 2026: ChatGPT-drafted validator patch (maxLength, maxItems, additionalProperties)

What: round 16 found that `tools/research/cert-receipt.mjs` has no `maxLength`, `maxItems` or `additionalProperties`, so a readable-statement length cap or an extra-field check on receipt v2 would need explicit code. A project ChatGPT chat ([chat]([private ChatGPT link removed])) read the validator and tests from GitHub master and drafted a replacement for `schemaErrors` plus five tests. It stated that it ran nothing.

Claude's check, run in a scratch copy of the three tracked files (never in the repo):
- The draft's function matches the real one structurally; Claude re-applied its three changes as edits (keyword list, `maxLength`, `maxItems`, `additionalProperties: false` rejecting undeclared keys) and wrote the five tests.
- One deliberate change: ChatGPT's `maxLength` counted UTF-16 units while the existing `minLength` counts code points (`[...v].length`), which would make the two disagree on emoji; the patch counts code points for both, as JSON Schema does, and one test pins that.
- Result: 13 of 13 tests pass (8 existing, 5 new). All 8 real receipts under `research/problems/EF-001/receipts/` still print OK with the patched validator, and the v1 schema declares none of the new keywords, so no receipt changes status.
- `git apply --check` confirms the diff applies cleanly to the current tree.

Artifact: `cert-receipt-limits-patch-2026-12-18.diff` in this folder. NOT applied to `tools/research/`: adopting it, and using it for a readable-statement cap in receipt v2, is the operator's call (receipt v2 is an open decision). Evidence label: `SOURCE_CHECKED` for the test run; this is a code change that grades results, so under the project rules it needs a second reader before it lands.

## Second-reader review (round 18, same day)

A fresh ChatGPT chat outside the project reviewed the validator part of the diff cold ([chat]([private ChatGPT link removed])). Four findings; Claude's disposition after reproducing each in the scratch copy:
- "maxLength counts code points, not UTF-16 units" (rated HIGH): rejected. The prompt itself said code points; the reviewer contradicted its brief. Code points match the existing `minLength` and JSON Schema.
- Schema-valued `additionalProperties` (for example `{type: 'integer'}`) is accepted by the keyword whitelist but not enforced, so an extra key would pass: CONFIRMED by running it (no errors returned). Fixed: any non-boolean `additionalProperties` now reports `unsupported additionalProperties value`.
- Keywords beside a `$ref` are ignored because the `$ref` branch returns early: CONFIRMED by running it, and it is pre-existing (a `minLength` next to a `$ref` was ignored before this patch too); the patch only widened the exposure. Fixed: any key other than `$ref`, `$defs`, `$schema` and `title` beside a `$ref` now reports `keyword K beside $ref is not enforced`. The v1 schema has no `$ref` with siblings (scanned), so no receipt changes status.
- "Error path omits the offending property": not a defect, the message names the property.
Prototype keys: `Object.hasOwn` is used, no bypass found by the reviewer or by reading.

Result after the fixes, scratch copy only: 15 of 15 tests (8 old, 7 new), all 9 receipts in the repo that use this validator (8 under `research/problems/EF-001/receipts/`, plus `riemann-study/.../ef003_step3a_receipt.json`) still print OK. The diff in this folder is regenerated and `git apply --check` passes. Still NOT applied to `tools/research/`: the second-reader condition is now met (one blind reader found two real gaps, both fixed and tested), and the remaining decision is the operator's. Residual risk: the reviewer and the drafter are the same model family, and the stricter `$ref` rule would make any future schema that puts a keyword beside a `$ref` fail loudly until the interpreter learns it.
