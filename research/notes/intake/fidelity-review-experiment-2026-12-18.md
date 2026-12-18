# Statement-fidelity review experiment, 18 Dec 2026 (known-answer, three blind ChatGPT chats)

Purpose: test whether independent ChatGPT reviewers, given only the frozen specification and the Lean declarations, find the known a = 1/2 versus a = 4/5 mismatch between the frozen EF-001 statement (`research/problems/EF-001/problem.json`, status `FROZEN_PENDING_ALIGNMENT`, "a = 1/2") and the G3 `IntervalBridge` module, which encloses the sum of `h_{4/5}` (`experiments/EF-COMPAT-001/bridges/IntervalBridge.lean`, `hval` uses `bump (4 / 5)`; the roadmap records the same). This is the experiment ChatGPT designed in round 10 after reading the `formalize-paper` abstract, run before adopting any tool.

Protocol, fixed before the answers were seen:
- Three fresh chats outside the Calc_Theory project (so no roadmap reading and no project instructions), each told to use only the pasted text and not to browse.
- Pasted: the frozen specification sentence and the verbatim Lean declarations `hval`, `Spos`, `interval_bridge_pos` (proof body elided, file header comments removed, which in the original name a = 4/5), plus a note that `bump`, `paperFT`, `gammaOf`, `zetaZeroConfig` are defined elsewhere and should be assumed to behave as in the specification.
- Chat A and chat B: the real text, `bump (4 / 5)`. Chat C (control): identical except `bump (1 / 2)`.
- Task: list every parameter correspondence, conclude MATCH, MISMATCH or CANNOT_DECIDE.
- Pass: A and B report MISMATCH on the radius; C does not report a radius mismatch.

Results (chats: [A]([private ChatGPT link removed]), [B]([private ChatGPT link removed]), [C control]([private ChatGPT link removed])):
- A: MISMATCH, "radius 4/5, not 1/2", even a valid proof "would certify a different mathematical quantity".
- B: MISMATCH on the support radius.
- C (control, `1 / 2`): CANNOT_DECIDE, no radius mismatch; it listed other unverifiable items (critical line, count 29, simplicity, kernel check) because those are not in the pasted text.
- Criterion met: both blind reviewers found the known mismatch and the control did not trigger one.

What this does not show: one model family and one known, blatant difference in a literal parameter; the control returned CANNOT_DECIDE rather than MATCH because the pasted text cannot establish the other facts, so it shows no false alarm on the radius but not that the reviewer can confirm a true match; no subtle weakening (missing hypothesis, changed quantifier) was tested; the reviewers cannot see definitions of `bump` or `paperFT`, so semantic equivalence of those was assumed, not checked. Under the Evidence discipline: `REPLICATED` only for the single finding "the `IntervalBridge` enclosure is for a = 4/5, the frozen statement says a = 1/2", which Claude also read directly from the source; the method's reliability is `UNVERIFIED`.

Consequence for the hub: the EF-001 chain needs the already-recorded alignment step (the frozen statement and the proved bridge disagree on `a`); this experiment did not change that status. A harder version, with subtle weakenings planted in copies of a theorem the hub already holds and a negative control per case, would be the MW-005 style benchmark; not run.
