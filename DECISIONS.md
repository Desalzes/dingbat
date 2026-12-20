# Decisions

Decisions that would take more than an hour to reverse. Newest first. Each entry gives the date, the
decision, why it was made and how to revisit it. Earlier decisions were taken in the private research
engine before this repository existed; the ones that shape Dingbat are restated here.

## 2026-12-19 | Two engine receipts copied in by exception

Decision: on the operator's word, the two EF-001 receipts for the G2.1 and G2.3 joint fixtures
(`ef-compat-001-g21.json` and `ef-compat-001-g23.json`) were copied unchanged from the private engine,
an exception to "nothing more is copied over from it in batches" below. Their logs were already here
and their `log_sha256` values match, so no re-pin was needed.

Why: they are the only evidence for the G2 fixtures, and the capsule's open replay assignment (A) needs
something to replay against. They are level 1 evidence (engine replays by the same project); their
commit and replay-command fields name the private engine and cannot be resolved here.

How to revisit: a new decision here. Further engine material still arrives only as an ordinary pull
request with its own review.

## 2026-12-19 | Dingbat is the home for open work

Decision: on the operator's word, new open research starts in this repository and arrives by pull
request. The private engine keeps only material held back from release (see "Not migrated" in
[docs/roadmap.md](docs/roadmap.md)); nothing more is copied over from it in batches. Status, next steps
and a dated status log live publicly in `docs/roadmap.md`, and decisions live in this file. There is
no session log in the repository.

Why: a public mirror refreshed from a private engine goes stale between batches, and each batch needs
its own cleanup and review pass. Keeping the working state here means contributors see the same picture
the maintainer does.

How to revisit: a new decision here. Material in the engine that is later cleared for release comes in
as an ordinary pull request with its own review.

## 2026-12-19 | The repository stays public

Decision: `Desalzes/dingbat` has been public since 2026-12-18 and stays public, on the operator's word.

Why: the release audit (licensing, secrets, provenance, clean examples) and its two reviews were done
before the release; see [CHARTER.md](CHARTER.md) section 5.

How to revisit: visibility is the operator's call ([GOVERNANCE.md](GOVERNANCE.md)). Anything pushed
here is public at once and may be cached or indexed even if it is later removed, so material that is
not cleared for release never enters this repository.

## 2026-12-17 | Licenses: Apache-2.0 for code, CC BY 4.0 for documents

Decision: code is under the Apache License 2.0 ([LICENSE](LICENSE)); Markdown, notes, reports and
capsule text are under CC BY 4.0 ([LICENSE-docs.md](LICENSE-docs.md)). Quotations from papers stay
quotations and are not relicensed. Taken in the private engine, on the operator's word.

Why: no outside contribution can be accepted without a license, Apache-2.0 matches Lean and Mathlib,
and the split keeps documents citable.

How to revisit: licensing is effectively irreversible for contributions received under it. A change
needs a new decision here before any outside pull request is merged under the new terms.
