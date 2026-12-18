# MW-001B coordination checkpoint | 2026-11-26

> **Historical record from a different initiative.** This note was written for a project then called MTC, in a separate repository. Issue, pull request, claim and branch numbers, and the "frozen private inventory", refer to that repository and its private history. They cannot be resolved from here, and any licence or release statement in the note is a proposal that did not bind, and does not bind, this repository.

Claim: issue #4 comment 7202212896. MW-001A remains open, blocked on actual local checkout replay and independent schema comparison. This is the independent coordination subtask, not acceptance of MW-001A or MW-001B.

## Implemented

- `tools/research/coordination.mjs`: deterministic append-only event replay, revision checks, expiring claims, renewals, attempt ownership, checkpoints, resume from exact checkpoint, candidate/failure/timeout/blocked outcomes, pinned referee review, handoffs.
- `tools/research/coordination-store.mjs`: manager-operated single-host file store; exclusive lock, revision check inside lock, fsync temporary file and atomic rename, directory fsync. Existing lock fails closed. An error after rename can mean success: reread before retry. A crash may leave a lock; manager must stop writers and manually reconcile lock, ledger and temp files before removal. No distributed or network filesystem guarantees.
- `research/problems/AC-001/coordination-example.json`: reconstructed demonstration using real pinned target and prior audit, not a live authority ledger. Logical ticks 1..5 are illustrative. Candidate is recorded and claim released; review is empty. No formal promotion.
- Tests: 19/19 pure reducer fixtures executed in JS isolate. Demonstration replay passed; two referenced GitHub blob IDs were fetched at pinned commits. Three filesystem/process tests authored, not executed. Node test runner and local repo not inspected.

## Manual operating contract

Manager supplies canonical actor IDs, strictly nondecreasing integer timestamps (UTC epoch seconds for live records), unique lease tokens and expected revision. Tokens are identifiers, not secrets or authentication. Keep a single canonical local ledger on a local filesystem; agents submit proposed events to the manager. Use readLedger and commitEvent, not direct editing. Do not concurrently write from GitHub and local store. Before committing a sanitized snapshot, replay it, check artifact pins via Git, reconcile against remote state, and commit only intended paths. Never overwrite a divergent ledger. A review must be by a distinct actual person or fresh independent session, blind to author's verdict until its own report is frozen; string inequality does not establish independence. Review references must be checked against Git blobs; the reducer checks syntax and target/result blob matches only. A support verdict is not formal verification. No automatic promotion, scheduling, model calls, dependency installs or visibility change.

## Acceptance and remaining work

Run from reconciled local checkout:
```sh
node --test tools/research/coordination.test.mjs tools/research/coordination-store.test.mjs
```
Confirm real process race, interrupted lease recovery and crash/stale-lock procedure; run a genuinely independent AC-001 review against original pinned statement and candidate, record its signed-off provenance and manager acceptance. Consider actor authorization and immutable checkpoint/content verification before distributed use. The existing store is single-host only. MW-001A and MW-001B remain open. Next: local replay and independent reviewer; if local blocker persists, prepare MW-002 mock workflow configuration without installing tools or paid calls.

Remote commits: reducer 35fc1e4; fixtures a0eca12; store 5c45069; store fixtures 18e3c20; demonstration 6ce0eb4. No existing mathematical verdicts changed.
