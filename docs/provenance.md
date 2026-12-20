# Provenance of migrated material

## Where this repository came from

Dingbat was seeded on 2026-12-18 from a private research engine (`Calc_Theory`). The engine's Git
history was not migrated: this repository starts from a clean history and an explicit allowlist of
files. Every file was scanned for secrets, machine paths, private links and private project names;
the deterministic rewrites applied are listed below.

## What the old hashes mean

Many notes, capsule files and receipts quote Git commit hashes. Hashes of the private engine's
commits cannot be resolved here. They are kept as historical text only, and nothing in this
repository should be read as verified because a private commit hash appears next to it.

What does carry over:

- **Blob hashes of byte-identical files.** Git blob hashes depend only on file content. Where a file was
  migrated unchanged, a pin by blob hash still identifies the same bytes.
- **Content hashes recorded in receipts** (`log_sha256`, input hashes) hold for any file whose bytes are unchanged.

What does not:

- **Commit pins.** A pin of the form `path @ commit` cannot be resolved in this repository.
- **Files rewritten during migration.** Their blob hashes differ. In capsule `problem.json` files the
  evidence entries were re-pinned to the blob that is actually in this repository, and the original
  engine commit stayed as a historical field. Entries whose evidence file was not migrated, or only
  exists as an older version, remain and report as unavailable or mismatched.
- **Receipts.** The `log_sha256` of six of the eight cert-receipt files (all but G2.1 and G2.3, whose logs were unchanged) was re-pinned to the sanitised logs (the original values are not published). Their `provenance.commit` and `replay_command` fields name the private engine and cannot be resolved; treat the receipts as level 1 evidence, and read "independent" in their summaries as "a separate session of the same project".
- **Upstream pins** (commits of third-party repositories such as `zeta-23-lean`, `ISP-LP`,
  `openai/math`) are real public commits and still resolve.

`node tools/research/verify-evidence.mjs --worktree <problem.json>` checks capsule evidence by
content hash against the files in this tree. It states identity only; it does not replay a proof.

## Rewrites applied during migration

Text files had the following deterministic rewrites. The set is small on purpose.

| Rewrite | Replaced |
| --- | --- |
| machine paths | home-directory and checkout paths became `<engine-checkout>`, `<home>`, `<sibling-checkout>` |
| private links | links to private chat workspaces, documents and private-repository issues became bracketed notes |
| private project names | names of unrelated private projects became `[private sibling project]` |
| GPU scheduler | names of the owner's GPU queue became `[private GPU scheduler]` |

Lean sources, scripts and detector test fixtures were not path-rewritten. One structural Lean edit was
made: eight puzzle-route statements and their proofs were removed from `CalcTheory/Basic.lean`, and
the module `Carving.lean` was not migrated. The Lean project in `formal/calc-theory` builds without them.

## Unavailable and held material

Material not migrated is recorded in the migration's private manifest, not in this repository:
internal agent instructions, session history, GPU scheduling scripts, local databases, generated
binaries, large regenerable outputs, third-party downloads and reference clones.

## Reading a result's status

Use [research-standards.md](research-standards.md). When a note says a gate "passed", read it as a
record in the private engine's ledger (level 1) unless the same page says it was replayed here or
independently replayed.
