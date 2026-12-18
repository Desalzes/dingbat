# Research standards and status definitions

These definitions apply to every capsule, receipt, note and README in this repository. A status
describes what was established, by whom, and in what environment. It never describes what is
probably true.

## Evidence status (per claim)

| Status | Meaning |
| --- | --- |
| `EXPLORATORY` | Run or derived once, not cross-checked. A lead, not a result. |
| `SOURCE_CHECKED` | Compared line by line against the primary source (paper, release, code). Says nothing about whether the source is correct. |
| `REPLICATED` | Re-run by someone other than the author from pinned inputs, with the same outcome. |
| `CONDITIONAL` | Holds if a stated assumption holds. The assumption is named in the record. |
| `REFUTED` | A counterexample, failed replay or source mismatch contradicts it. The record stays. |
| `UNVERIFIED` | Stated by a source or a note and not checked here. |

## Formal status

| Status | Meaning |
| --- | --- |
| none | No Lean kernel check of the exact statement. |
| `KERNEL_VERIFIED` | A Lean kernel accepted the exact theorem, using only `propext`, `Classical.choice`, `Quot.sound`, with no `sorry` and no `native_decide`, per a `cert-receipt` that names the toolchain and inputs. |
| `DUAL_KERNEL_VERIFIED` | Two independent kernels accepted the same input. |

A receipt is evidence for the statement, toolchain and environment it names, and only if its evidence
files are present and hash-identical. See [provenance.md](provenance.md).

## Verification levels used in this repository

1. **Recorded**: the private engine's ledger says it was run. Nobody outside has replayed it.
2. **Replayed here**: the migration run reproduced it from this tree; the command and date are in
   [reproducing.md](reproducing.md).
3. **Independently replayed**: a person or agent with no shared context reproduced it and wrote a
   report under the capsule's `reviews/`.
4. **Accepted**: a maintainer classified it after a referee report ([GOVERNANCE.md](../GOVERNANCE.md)).

Most migrated material is level 1. Say so whenever you cite it.

## Other labels

- `AI-GENERATED` / `AI-ASSISTED`: see [attribution-and-ai-disclosure.md](attribution-and-ai-disclosure.md).
- `UNAVAILABLE EVIDENCE`: a pin that points to a private commit or a file that was not migrated.
- Negative results are kept. A dead end that corrects a live assumption is credited as a correction.
