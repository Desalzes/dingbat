# External scan, round 10, 18 Dec 2026 early (review of the D.1 dependency map, formalize-paper assessment)

## 1. Fresh-eyes review of the Theorem D.1 dependency map

[Chat]([private ChatGPT link removed]): read only section 2 of `external-scan-8` and the files it cites. Verdict ACCEPT WITH QUALIFICATION. `SOURCE_CHECKED` by ChatGPT for the files it opened:

- Correct: 689x, 5,390x and at least 4,899x (`bochum-btn/PROJECT.md:130-132`, the last a lower bound because trials were censored), slope 2.15 (`PROJECT.md:134`, JSON value 2.1522517160121986, seed 20261118), activation floor b >= 2^131058 (`subexponential-ecdl-review-2026-11-18.md:82`, model-dependent), crossover log2 b >= 3.8686e25 (`dias-lima-constants-audit-2026-12-17.md:115-125`; ChatGPT stresses it is a proof-admissibility threshold, not an observed runtime crossover, and it dominates the earlier floors).
- The "one unverified engine, several conditional applications" sentence is justified as logical dependence. The review file itself says Theorem D.1 "has not been peer-reviewed" (`subexponential-ecdl-review-2026-11-18.md:17`).
- Qualification the map lacked: the hub also holds positive evidence for the reduction (not for D.1): tiny-instance tests of network gadgets, point addition and decomposition with degree hypothesis satisfied (`subexponential-ecdl-review-2026-11-18.md:102-111`), and oracle agreement with verified target-scalar recovery (`bochum-btn/PROJECT.md:139-144`). These support the encoding and the unconditional reduction steps, not the subexponential contraction.
- The dependency structure of ePrint 3187, 3020 and 3303 beyond what those files say is still secondary-source.

**Access gap found.** ChatGPT got a 404 for `algebraic-relations/docs/experiments/AR-008.md`. Reason (Claude checked): `algebraic-relations/` is its own git repo (origin is the local hub path) and `/algebraic-relations/` is in the hub's `.gitignore`, so the GitHub master the ChatGPT connector reads has none of the AR files. Claude read the local AR-008 and confirmed the 2.03x figure: `tensor_3pt` 16,814.0 versus `pollard_rho` 8,264.8 operations, ratio 2.034. Any ChatGPT statement about AR-0xx experiments rests on hub notes that mention them, never on the AR files; prompts that need them must paste the text.

## 2. formalize-paper assessment (ChatGPT from the pasted HAL abstract; Claude checked the repo)

[Chat]([private ChatGPT link removed]). Repo check by Claude: `ZRTMRH/formalize-paper` exists, Apache-2.0, last push 2026-11-25, 3 stars, not archived; the HAL abstract also names a 2019 MacBook Air (8 GB) run with an independent kernel check on every project. `SOURCE_CHECKED` for existence, license and the abstract text; the paper's claims (57 of 61 planted errors, no false alarms) are the authors' own figures on their own ten-paper benchmark and `UNVERIFIED`.

ChatGPT's verdict: CONDITIONAL, evaluate the review pattern, adopt nothing. Overlap with the MW workflow: strong with MW-003 (statement fidelity), MW-001B (independent review and human sign-off) and MW-005 (planted-error benchmark); partial with MW-001A, 002, 004, 006; missing from the abstract: capsules, proof DAG, secret audit, CI, release controls. Checks before adopting anything: the software license (the HAL record's CC BY 4.0 covers the paper, not the code; Claude found Apache-2.0 on the repo), whether 57 of 61 is only the authors' benchmark, whether reviewers are different models in independent contexts, and that planted errors measure detection under constructed conditions only. Evidence labelling: an agreeing AI review stays `UNVERIFIED`, and `REPLICATED` only for one named finding with scope stated.

Proposed cheap experiment (not run): give two isolated reviewers the exported Lean statement of the EF-COMPAT-001 IntervalBridge and the frozen EF-001 specification without the existing finding, and see whether each reports the a = 4/5 versus a = 1/2 parameter mismatch the roadmap records; a third reviewer adjudicates from sources. Pass: both find it and reject equivalence. About 30 minutes, no Lean rebuild; one known-answer case, so it says nothing about general accuracy or subtle weakening. The statement that the frozen EF-001 uses a = 1/2 and the bridge a = 4/5 is ChatGPT's reading of the roadmap and session log and was not rechecked by Claude here.

## Open follow-ups

1. Operator choice whether to run the two-reviewer fidelity experiment (needs reviewers that have not seen the finding; Claude would have to supply the exported statement).
2. Consider giving ChatGPT's project the AR notes by pasting or by moving them into a tracked folder (a hub decision; nothing done).
