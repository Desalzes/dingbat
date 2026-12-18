# MW-003 theorem registry interchange | 2026-11-26

> **Historical record from a different initiative.** This note was written for a project then called MTC, in a separate repository. Issue, pull request, claim and branch numbers, and the "frozen private inventory", refer to that repository and its private history. They cannot be resolved from here, and any licence or release statement in the note is a proposal that did not bind, and does not bind, this repository.

Claim: issue #4 comment 7206872326. Coordinate with issue #2 and draft PR #3; reuse the existing planned Python/SQLite registry and CALC_JSON exporter rather than introducing another persistent DB. Local checkout and the prior downloadable package were not accessible in this session. The remote staging/mtc-public-foundation branch was observed and not modified.

## CI evidence recovered

PR #3 commit 10707aedd24d644a9317f80ea3f0a04a5b882783:
- GRH smoke run 45724886917, job 139592106418, conclusion cancelled.
- Install and module build steps succeeded; log explicitly records build completed successfully (9131 jobs) at 2026-11-26 00:23:34 UTC.
- Export step started around 00:23:35 UTC, cancelled 00:25:00 UTC (about 85 seconds elapsed). Exact cause not reported in inspected log; timing consistent with the configured 30-minute job cap, not proof of timeout or compiler defect.
- Axiom comparison skipped. No accepted CALC_JSON records or theorem verification claimed.
- Artifact 15075173426, 832 bytes, archive SHA256 4f24177ef9989af5fb7f94d654ba46aae790525265d314e6bbb5fd996bb706b5, expires 2026-12-10. Metadata/log inspected, archive not downloaded.
- Separate Lean Action CI on the same PR commit reported success; it is not the GRH exporter acceptance gate.

## Implemented

`tools/research/registry-interchange.mjs` 2b6c36d and tests 8ed2bce: consume the existing CALC_JSON line format and explicit origin/toolchain/exporter manifest. Reject cancelled/nonzero exits, malformed records, missing requested module, duplicate names, unavailable body with references, forged trust fields and missing immutable provenance. Preserve fully qualified exported names, display type, type and body refs, body availability, reported axioms and nonstandard axioms. Same name from different origin revisions is not deduplicated. Exact-name lookup and direct dependency hints only; unresolved external references stay unresolved. Every imported record is EXPORTED_UNREVIEWED and reusable_as_verified=false. 21/21 regression fixtures executed against exact pure functions and definitions in JS isolate. Node test runner not run this session.

This is a transport/shape adapter, not authoritative elaboration or a certificate. Manifest provenance is syntax-checked only; a caller must independently verify source/exporter/log hashes, environment and exit status. Pretty-printed type is display data, not canonical expression or equivalence proof. Presence of a module does not prove complete export; add expected declaration counts/manifest and module completion markers. No source ranges, import graph, structured expression, transitive dependency audit, real Lean export, or formal trust promotion implemented.

## Integration plan

Use the existing issue #2 exporter/registry package as authority once recovered. Add a thin ingestion mapping to the existing SQLite tables after reviewing their actual schema. Keep immutable origin snapshots (repository, commit, edition, Lean version, Mathlib revision, fully qualified declaration name); later include toolchain and lockfile hashes and dependency origin resolution. Retain source/exporter/record artifact identities. Add separate reviewed verification receipts referencing original target, elaborated declaration, kernel replay, strict permitted-axiom audit and independent alignment review. A same-name or same-pretty-type match is not equivalence. A theorem can be a retrieval suggestion without being eligible for verified reuse.

## Next local or explicitly authorized CI action

Do not simply rerun the expensive GRH build. First test the exporter on a tiny known-answer module in the existing pinned Calc toolchain or existing built GRH checkout, with finite heartbeat/time limits, one explicit declaration and independent #print axioms; record actual toolchain and exit. Then isolate module enumeration, use prebuilt/cache only if available and pinned, profile export time and add resumable per-module completion markers. Run the 20-module pilot only after this check. Keep GRH Lean 4.35 and Calc Lean 4.36 separate. No automatic CI retries, paid compute, installs, public changes or merges. Local Lean/Lake and user checkout unavailable. MW-003 remains open.

Local adapter command: node --test tools/research/registry-interchange.test.mjs.
