# External scan, round 8, 17 Dec 2026 (HAL and OSF sweep, Theorem D.1 dependency map, receipt v2 consolidated draft)

## 1. HAL and OSF sweep (Claude, via curl APIs; Zenodo returns 403)

`api.archives-ouvertes.fr/search` and `api.osf.io/v2/preprints` answer plain curl with a browser user-agent (use `curl -g` for bracketed parameters); `zenodo.org/api/records` returned 403. Window: items submitted after 2026-11-01. `SOURCE_CHECKED` for title, authors and abstract text of the two items below only.

- HAL queries: elliptic curve discrete logarithm 1 hit (an unrelated ML-KEM hybrid scheme), index calculus 2, Groebner basis 0, tensor rank 10 (all applied or unrelated), Lean formalization 12, summation polynomials 1 (unrelated), Pollard rho kangaroo 0. OSF title queries for discrete logarithm, elliptic curve, Groebner and Lean 4 returned 0; "tensor" 1 (unrelated, psychology).
- **hal-05882478**, Oyono and Theriault, "Index calculus algorithm for non-planar curves" (submitted 2026-11-26): index calculus over non-planar models of non-hyperelliptic curves of genus g via canonical-model hyperplane intersections, upper bound O(q^(2-2/(g-1)+eps)) for discrete logarithms, "essentially the same as Diem's" asymptotics with a constant speed-up. Relevance: classical algebraic-curve index calculus context for P5; it concerns higher-genus curves, not elliptic curves, so it gives no elliptic-curve speedup. Math `UNVERIFIED`.
- **hal-05864536**, Zhou and Tang, "formalize-paper: an open-source tool for formalizing research papers in Lean on an ordinary computer" (2026-11-14, CC BY 4.0): runs inside Claude Code or Codex CLI, formalizes a paper in Lean 4 with Mathlib, independent AI reviewers compare every Lean statement with the paper, a sign-off sheet lets a mathematician confirm statements without reading Lean, and it reports 57 of 61 planted errors found with no false alarms on a ten-paper benchmark (release 0.3.1, authors' figures, `UNVERIFIED`). Relevance: it targets the statement-fidelity gap the MW workflow and receipt v2 also address; worth reading before MW-006.

## 2. Theorem D.1 dependency map (ChatGPT, read from hub files; Claude spot-checked)

[Chat]([private ChatGPT link removed]). Claims resting on OpenAI's Boolean tensor contraction bound (Theorem D.1 of the openai/math release, not in Lean): ePrint 2026/3187 (Bochum authors, ECDLP in 2^O(b/(log b)^(1/4))), 2026/3020 (Liu, Zhang, Ren), 2026/3303 (conditional parts). 2026/3145 (Saroha) critiques the finite-size usefulness of 3020 without disproving D.1. These are not independent confirmations of D.1: one unverified engine supports several conditional applications.

What the hub has measured (Claude confirmed against `bochum-btn/PROJECT.md` and `bochum-btn/results/contraction_vs_rho_2026-11-18.json`, seed 20261118): exact contraction versus an enumeration oracle cost 689x at 3 bits, 5,390x at 4 bits, at least 4,899x at 5 bits, a fitted slope of 2.15 bits of log-cost per bit against a preregistered target below 0.5. This refutes the tested exact-contraction implementation, not D.1's different interpolation-based algorithm. Related hub evidence: `algebraic-relations/docs/experiments/AR-008.md` (contraction cost about 2.03 times Pollard rho on a different tensor representation), `research_notes/subexponential-ecdl-review-2026-11-18.md` (activation floor b >= 2^131058 in its model), `research_notes/dias-lima-constants-audit-2026-12-17.md` (certified-bound crossover log2 b >= about 3.87e25; Claude did not re-verify this figure here). NOT_FOUND by ChatGPT: any independent reproduction of 3020 or of D.1.

Suggested single experiment (not run): a fixed-seed synthetic audit of D.1's recursion admissibility and operation counts on small Boolean tensor networks against exhaustive contraction, 10-minute cap; universal fallback would support the finite-size vacuity finding but could not disprove D.1 or speak to cryptographic sizes. `bochum-btn/PROJECT.md` already records fallback on 64-bit-representable graphs, so this would be a narrow independent re-check.

## 3. Consolidated cert-receipt v2 draft (ChatGPT; not adopted)

[Chat]([private ChatGPT link removed]). Applies the fresh-eyes review. Design only, `UNVERIFIED`; its complete JSON Schema fragment (for `target.statement_binding`, one `checker_runs` array merging checker identity, flags, inputs, status, exit code, log hash and runner attestation, an execution-trust ledger, protected outputs, review and evidence manifest) and three example receipts live in that chat and are not copied here; copy them into `schemas/` only after a decision to proceed. Points worth keeping:

- v1 declares JSON Schema Draft 2020-12 (Claude confirmed `"$schema": "https://json-schema.org/draft/2020-12/schema"`), so the v2 fragment uses that, not Draft-07.
- Authority rule: the authoritative challenge statement hash must come from a challenge manifest frozen by the maintainer at an immutable commit before candidate submission, never from the candidate's receipt; the validator compares the frozen hash, the solution export hash and v1's `target.statement_sha256`.
- Rules split into ENFORCEABLE_OFFLINE (version dispatch, hash agreement, two distinct PASS runs for DUAL_KERNEL_VERIFIED, PASS means exit code 0, `kernel_only` conflicts with `native_decide`, reviewer differs from author, protected before/after hashes agree) and NEEDS_TRUSTED_RUNNER (challenge authority, execution evidence matching the declared checker runs, complete dependency-closure scan, review and manifest attestation). Proposed error strings, for example `DUAL_KERNEL_VERIFIED requires two distinct PASS checker runs`.
- Trust-mode compatibility: keep v1's four `trust_mode` values; `kernel_only` requires an empty trust-expanding ledger, a complete scan and standard-axiom closure; `native_decide` cannot claim a kernel-verified level; `static_only` and `empirical_only` cannot claim kernel verification.
- Example B (a secondary checker INCONCLUSIVE while the level claims DUAL_KERNEL_VERIFIED) and Example C (challenge and solution hashes differ) are the two required failures; Example A is the passing receipt. The examples use placeholder digests and a placeholder toolchain version (`v4.36.0`); the hub's replays used `v4.35.0-rc2`.
- Limit stated by ChatGPT: a successful offline structural check is not trusted verification; a trusted runner must produce the evidence.

## Open follow-ups (none started)

1. Read `formalize-paper` (hal-05864536) and decide if its statement-review pattern belongs in MW-006.
2. Real implementation of v2 needs an operator decision; if wanted, Claude can turn the chat's fragment and examples into files and run them through a v2 validator with tests.
3. The D.1 activation-audit experiment, if the operator wants a new P5 test.
4. Zenodo needs another route (403 to curl).
