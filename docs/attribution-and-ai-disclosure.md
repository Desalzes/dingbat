# Attribution and AI assistance

## Authorship

The repository's owner is Gabriel Bland (GitHub `Desalzes`). Much of the work in this repository was
produced with AI assistance. The research notes, code, Lean files and reviews were drafted or
executed by AI models working under the owner's direction, and the owner reviewed and directed the
programs. Several models and tools were used; the migrated notes name them where the record does.

- Claude (Anthropic) models are named in the private engine's commit trailers (Opus, Sonnet and Fable
  family models). Those trailers are not carried into this clean history.
- ChatGPT (OpenAI) produced the intake surveys and external scans under `research/notes/intake/`.
  Their claim-by-claim checks were done by Claude against primary sources, and the notes say which
  items were verified, which are `UNVERIFIABLE`, and which mismatched.
- Treat every file in this repository as AI-assisted unless it says otherwise. Other tools may have been used in the private engine without being named in the migrated files.
- Gemini and other agents contributed material that is staged, not migrated, until its provenance is
  confirmed.

When a document does not say who wrote it, assume it is AI-generated and unreviewed by a mathematician
unless a referee report under `research/problems/<ID>/reviews/` says otherwise.

## Third-party material

Upstream papers, repositories and data are cited by pinned source. Nothing third-party is relicensed.
See [THIRD_PARTY.md](../THIRD_PARTY.md).

## Disclosure required of contributors

State in the pull request which parts were AI-assisted and how you checked them. A referee must not
be an agent seeded with the author's transcript.

## Recognition

Credit kinds are in [CHARTER.md](../CHARTER.md): reproduction, formalization, falsification,
correction, review, authorship consideration. Credits are attribution records, not shares.
