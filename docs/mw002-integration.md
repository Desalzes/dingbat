# MW-002 offline integration checkpoint | 2026-11-26

> **Historical record from a different initiative.** This note was written for a project then called MTC, in a separate repository. Issue, pull request, claim and branch numbers, and the "frozen private inventory", refer to that repository and its private history. They cannot be resolved from here, and any licence or release statement in the note is a proposal that did not bind, and does not bind, this repository.

Issue #4 claim 7204924225. MW-001A/B remain open; local checkout, independent schema parity and cold review are still blocked. This is an independent MW-002 scaffold, not live execution.

## Immutable upstream intake

All four documentation blobs fetched by GitHub at their exact commit and matched the manifest:
- ProofCouncil: eth-sri/proof-council @ 1fcd5e51df23a3e458048da8c3b51da3a739ca50, docs/subscription_mode.md a15b0b8e1d4a0bddb31514a13741f36c7c28bd62.
- Lean LSP MCP: oOo0oOo/lean-lsp-mcp @ 7932203d79db213852db215835bd79c943bb99b0 (0.33.0), README.md 87f51ecaf90ab3e16a5c30a4210859e96a2c9d1e, docs/tools.md f68402a8a2a4852eb051b387b064f5e5a0a002db.
- LeanExplore: lean-explore/lean-explore @ 17b9d6c87a2bf0dc4ea27de05da8a1c9965391b7, docs/local-backend.md f8c938728c23d8b710a2f7b4c7c2daeb4ac2fb0e.

No upstream code installation or runtime audit. Documentation pins do not certify executable or transitive dependency integrity.

## Mock-only implementation

Frozen manifest workflows/mw002-offline-pilot.json b89931e; reducer tools/research/mw002-mock.mjs 5de027b; tests 3585641. 16/16 fixtures executed using exact pure functions and test definitions in JS isolate. The four known-answer controls returned expected outcomes: Nat.add_zero mock acceptance; false successor equation rejection; weakened target rejection before mock kernel; underspecified graph claim unresolved before any role. All formal_verified flags false, zero actual model calls. Canned oracle outcomes are intentionally not mathematical verification or evidence of model performance. Manifest forbids API, live roles, network, extra options and nonzero API budget. The mock contains no I/O or live dispatcher. This does not enforce OS network isolation for future adapters.

## Local acceptance sequence (not executed)

1. Reconcile the actual user checkout without overwriting changes. Check installed Node, Lean, Lake, existing Mathlib, ripgrep, and any previously approved upstream checkouts; verify exact commits, lockfiles, package versions and executable integrity. Do not install or upgrade anything automatically.
2. Replay node --test tools/research/mw002-mock.test.mjs. Prepare a scratch project using existing Calc toolchain, not modifications to hub imports or Lake files. Positive example: example (n : Nat) : n + 0 = n := by exact Nat.add_zero n. Negative example in a separate file: example (n : Nat) : n + 1 = n := by rfl. Expect failure, not a weakened target. Independently inspect elaborated types and axioms; strict Calc audit remains authoritative. No Lean run here.
3. For Lean LSP MCP, prefer stdio and pinned installed executable, project path limited to isolated scratch project; allowlist goal/diagnostics/local-search operations only. Verify actual tool list from pinned docs and server before enabling. If local Loogle is enabled, set LEAN_LOOGLE_LOCAL_ONLY=true and explicitly block other remote search tools; environment toggles are not a sandbox. Use no-network isolation for local-only tasks. Local LeanExplore needs a preexisting verified data/index cache; do not use hosted CLI/MCP or download data automatically.
4. ProofCouncil defaults to API. Its documented opt-in for author_critic is --input execution_backend=subscription; subscription mode requires authenticated supported Codex and Claude Code CLI logins and compatible models, supports one author and disables paid API fallback according to docs. Use a fresh run directory; do not resume API checkpoints. Before any live run, operator confirms account extra-usage/credits disabled if desired, available entitlements, isolation, pinned executable source, and explicit budget. Do not inspect or copy credential contents. No automatic launch. Keep nominal API-equivalent allowances distinct from actual charges; subscription limits are not a zero-cost guarantee.
5. Capture sanitized role packets, actual tool receipts, candidate and original target identity, usage and failure codes; bind into coordination events. Search results are suggestions; only elaborated and audited Lean declarations enter the theorem registry (coordinate issue #2). Independent human/fresh-session referee and strict kernel/dependency checks precede any formal promotion.

## MW-001B replay improvement

In isolated execution container, Node v22.16.0 available, Lean/Lake and actual user checkout absent. Reconstructed three exact source files and confirmed git hash-object equals remote blob ID for each:
- coordination.mjs ca5b1cde34433cf0d4dc5734a4ce12de92690b66
- coordination-store.mjs 2e79f0e7f0e812305eaa173eb64d3dad51d2c4e3
- coordination-store.test.mjs e9c3bf804c450987acfd6dfd34588c36ef683ac9

After correcting an initial transcription mismatch, exact matched sources ran node --test coordination-store.test.mjs: 3/3, then 20 repeat suites all passed (63/63 total on matched source). Each suite checks durable replay/stale revision, existing lock fails closed and two real processes competing for the same revision with exactly one winner. This is real local filesystem/process testing in the isolated container, not user host, power-failure test, authenticated identity, distributed lock or cold review. MW-001B remains open.

Next: run actual local Lean smoke and subscription preflight only after authorized setup; if blocked, MW-003 theorem-registry contract and MW-005 preregistration may advance independently. No dependency changes, paid calls, visibility changes or formal promotion.
