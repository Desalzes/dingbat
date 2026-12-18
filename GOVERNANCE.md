# Dingbat governance

How a result gets accepted, who decides, and what they may not do. Companion to `CHARTER.md`
(mission and recognition), `CONTRIBUTING.md` (practical steps) and `docs/capsule-standard.md`
(what a capsule and a submission contain). The evidence discipline in `docs/research-protocol.md`
is binding throughout.

## Roles

| Role | Does | May not |
| --- | --- | --- |
| Contributor | Picks a capsule assignment, produces the artifacts, opens the pull request | Classify their own result; edit a verifier, a schema or another capsule in the same PR |
| Referee | Reads statement, sources and evidence without the author's reasoning; writes a report whose job is to find why the result is wrong | Be the author, or an agent run seeded by the author's transcript |
| Maintainer | Runs the machine gates, assigns a referee, classifies the result, merges, records credit | Override a failed machine gate; classify without a referee report; accept their own submission without a second maintainer |
| Operator | Owns the repository; sets priorities, visibility, funding | Change a classification by instruction (a classification changes only by new evidence) |

Today the operator is the sole maintainer. Agent roles are configurable: any role may be filled by a
human or by an agent on any model, but author, referee and maintainer for one submission are three
separate people or three separate agent runs with no shared context.

## Acceptance path

1. **Machine gates** (all must pass, none is a judgement):
   - `node tools/research/validate.mjs research/problems/<ID>/problem.json` structurally valid
   - `node tools/research/verify-evidence.mjs research/problems/<ID>/problem.json` every evidence pin resolves to the committed blob (capsules migrated from the private engine are exempt until their remaining pins are re-pinned; `docs/reproducing.md` lists the ones that fail)
   - every `cert-receipt/v1` receipt validates with `node tools/research/cert-receipt.mjs`
   - for Lean artifacts: `#print axioms` shows only `propext`, `Classical.choice`, `Quot.sound`; no `sorry`, no `native_decide`, no custom axiom
   - the capsule's negative controls fail as expected when the fault is injected
   - the PR touches only its submission directory and the evidence it adds
2. **Referee report**, written to `research/problems/<ID>/reviews/<date>-<handle>.md`: statement
   alignment (does the artifact prove or compute what the capsule asks, not something nearby),
   assumptions, prior art, the strongest reason it might be wrong, and a recommendation.
3. **Classification** by the maintainer, recorded in `problem.json` and the capsule's result section.

## Classifications

Each is independent. A result may hold several, and none implies another.

| Axis | Values | Meaning |
| --- | --- | --- |
| Evidence | `EXPLORATORY`, `REPLICATED`, `SOURCE_CHECKED`, `CONDITIONAL`, `REFUTED`, `UNVERIFIED` | What the computation or reading established (from the research protocol) |
| Formal | none, `KERNEL_VERIFIED`, `DUAL_KERNEL_VERIFIED` | Whether a Lean kernel checked the exact statement (from `cert-receipt/v1`) |
| Review | none, `INDEPENDENTLY_REVIEWED` | A referee report exists and was addressed. The report may come from a separate AI run; say so in the capsule |
| Novelty | `UNASSESSED`, `KNOWN`, `KNOWN_NOT_FORMALIZED`, `PARTLY_REPRODUCED`, `NEW` | Prior-art verdict, separate from correctness |
| Problem status | `problem-v1` statuses (`CONJECTURED` .. `FORMAL_VERIFIED`, `REFUTED`, `UNRESOLVED`) | The capsule's overall state |

A reproduced computation is not a proof. A kernel-checked theorem is not novel. A novel result is not
accepted until reviewed. Promotion of the problem status needs the referee report, and
`FORMAL_VERIFIED` additionally needs the kernel receipt and the statement-alignment check.

## Disputes and reversals

A classification changes only by new evidence: a counterexample, a failed replay, a mismatch found
against the source, a referee report. The change is recorded in the capsule's result section with
the evidence, and the earlier classification stays visible. Nobody deletes a negative result.

## What this governance does not cover

- Repository visibility and the creation of `Desalzes/dingbat`: the operator's explicit word. The
  repository was made public on 2026-12-18 after the release audit.
- Priorities of the research programs: `docs/roadmap.md`, set by the operator.
- Money: `CHARTER.md` section 4. Funding never touches this document's gates.
