# MW-006 public collaboration audit | 2026-11-26

> **Historical record from a different initiative.** This note was written for a project then called MTC, in a separate repository. Issue, pull request, claim and branch numbers, and the "frozen private inventory", refer to that repository and its private history. They cannot be resolved from here, and any licence or release statement in the note is a proposal that did not bind, and does not bind, this repository.

Claim: issue #4 comment 7208299790. Existing MTC draft PR #5 is the collaboration foundation, not a competing project. At start, staging/mtc-public-foundation was 2 commits ahead and 32 behind master; staging head 64c4cd74b01740b193f3a6984da3f0da1b24282c. No merge or changes to staging, no new organization/repository or visibility change.

## Reviewed scope

Reviewed staged contribution policy, governance, research standards, AI instructions, issue/PR templates, static catalog and website, example, workflow, integration plan and release gates. Eight catalog entries, five held and three candidate; candidate is not verified or publicly assigned. The root private README and history contain internal references; do not publish this repository in place. Use the existing clean-export approach with a fresh history after approval. Root and scaffold LICENSE were not part of the staged inventory; Apache-2.0 code and CC BY 4.0 prose are proposals only. Rights, compatible dependencies, notices, DCO or other contributor terms, code of conduct and reporting contact require maintainer decisions.

## Verification

- Frozen private inventory research/release/mtc-scaffold-candidate.json (9c73de0, immutable source commit added 84946af): 16 scaffold files fetched and all 16 blob pins matched at exact staging commit. No artifact approved.
- Replayed staged equality-edge implementation in JS isolate: 960/960 dense rank comparisons, 3/3 simple rank controls, 4/4 rejected invalid inputs. Not a Node test-runner replay or independent mathematical proof review.
- Fetched actions/checkout action.yml at pinned 11bd71901bbe5b1630ceea73d27597364c9af683 (blob 6842eb843b7258993656f41f9c358f5c5331fbe7). Existence verified, not full dependency/security audit. Workflow is nested/inert; read-only contents, persist-credentials false, no privileged PR trigger, five-minute timeout. Node version logged but not fixed. CI not launched.
- Preliminary export guard tools/research/export-preflight.mjs fb2135b, tests cc95995: 17/17 JS isolate fixtures. Six pattern categories for credential markers/private repository/workspace/machine paths; exact inventory comparison, duplicate/path escape checks and nonregular entry refusal. 16 selected text payloads scanned; zero pattern hits. This is NOT a full secret scan: input file kind and blob SHA supplied by caller, no independent byte hashing, filesystem or full tree/history scan, no encoding/binary/symlink detection beyond metadata, no rights determination. Findings contain paths and codes only. Always returns release_authorized=false; all rights/privacy statuses remain unreviewed. A clean scan does not approve publication.

## Required corrections and handoff

PR #5 README says no research artifacts included while the scaffold includes an illustrative control and catalog; revise wording before release. The toy example is synthetic, not a formal proof or novel claim. Independent local Node catalog-link and control tests, browser/accessibility smoke, pinned runtime/CI audit, canonical schema acceptance and all original research provenance gates remain pending. Audit current master delta since staging branch point before selectively migrating any newly reviewed MW material; do not blanket merge or duplicate registry/schema. Add a genuine public frozen problem capsule and independent reproduction only after review. No license grant, public contribution intake, protected-branch setup or publication without operator approval.

All G1–G7 release gates remain OPEN. Next priority: local acceptance backlog MW-001A through MW-005; MW-006 independent rights/privacy/reproduction review. Do not return to routine research unless core gates pass or operator redirects. No paid calls, installations, CI reruns or mathematical verdict changes.
