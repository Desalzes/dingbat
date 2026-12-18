# Contributing to Dingbat

Most contributions are one of two kinds:

- **A capsule submission**: you pick one assignment from a capsule under `research/problems/<ID>/`
  and deliver its artifacts. This is the usual first contribution.
- **Everything else**: a bug in a validator, a correction to a document, a new capsule proposal.
  Open an issue first so the shape is agreed before the work.

Read the scope rails in `AGENTS.md` before anything: synthetic known-answer instances only, no third-party
keys, no secrets in git. They bind humans and agents alike.

## Setup

Node 22 for the validators, Python 3 for scripts, and Lean 4 only if your assignment is formal
(`formal/calc-theory/lean-toolchain` pins the project toolchain; some capsules pin a different toolchain and say so).

```bash
git clone https://github.com/Desalzes/dingbat && cd dingbat
bash scripts/check.sh
node tools/research/validate.mjs research/problems/EF-001/problem.json
```

## A capsule submission in six steps

1. Read `research/problems/<ID>/CAPSULE.md`. Pick one assignment. Check `problem.json` and the
   capsule's `reviews/` for work already done; do not repeat it.
2. Branch: `git switch -c cap/<id>-<assignment>-<handle> origin/main`.
3. Work in `research/problems/<ID>/submissions/<handle>-<assignment>/`. Put scripts, results,
   receipts and a `REPORT.md` there. Pin every external source by URL, version or commit, and
   record each claim with its evidence status (`REPLICATED`, `SOURCE_CHECKED`, `CONDITIONAL`,
   `REFUTED`, `UNVERIFIED`). Include at least one negative control: a planted error your check
   must catch, and the run showing it did.
4. Run the machine gates listed in `GOVERNANCE.md`. A Lean artifact needs its `#print axioms`
   output and a `cert-receipt/v1` receipt under the capsule's `receipts/`.
5. Open the pull request. State: the capsule and assignment, what you established and at which
   evidence status, what you did not establish, the dead ends, which parts were AI-assisted and how
   you checked them. Touch only your submission directory and the evidence you add.
6. A maintainer runs the gates and assigns a referee. Answer the referee's report; do not argue
   around it. Classification is the maintainer's, by the rules in `GOVERNANCE.md`.

## Pointing an agent at a capsule

From the repository root:

> Read `AGENTS.md`, `docs/capsule-standard.md` and `research/problems/<ID>/CAPSULE.md`. Take
> assignment <letter>. Work only inside `research/problems/<ID>/submissions/<handle>-<assignment>/`.
> Pin every source, record every claim with its evidence status, include a negative control, and stop
> when the assignment's artifacts exist or the budget is spent. Do not change priorities, verifiers,
> schemas or other capsules.

## Rules for any mathematical claim

1. **Prior art first.** Search the literature and the formalization libraries (Mathlib, the pinned
   upstream repositories) and record: already known, known but not formalized, partly reproduced, or
   new. Rediscovery is not novelty.
2. **Claim-level status.** Each significant claim carries its own status. Evidence for one claim never
   promotes another. A constant copied from a note is `UNVERIFIED` until checked against its source.
3. **Statement alignment.** Say exactly what you proved or computed. A theorem about an arbitrary
   representative is not a theorem about the actual object.
4. **Negative results stay.** A failed approach, a timeout, a refuted lemma is recorded with its
   evidence, in the capsule.
5. **Never label empirical evidence as a proof,** and never label a kernel-checked lemma as novel.

## AI-assisted work

Welcome, under the same gates as everything else. Say which parts were AI-assisted and how you
checked them. A referee must not be an agent seeded with the author's transcript.

## Licensing

By opening a pull request you license your contribution under the repository's licenses: Apache-2.0
for code (`LICENSE`) and CC BY 4.0 for documents (`LICENSE-docs.md`). Do not copy code from
academic-only or proprietary sources. Quotations from papers stay quotations, cited, and are not
relicensed. The licenses took effect on 2026-12-17; nothing earlier in the history was contributed by
anyone other than the operator's own accounts and agents.

Recognition is described in `CHARTER.md`. Acceptance is described in `GOVERNANCE.md`.
