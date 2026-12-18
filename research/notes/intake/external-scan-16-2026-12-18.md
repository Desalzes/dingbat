# External scan round 16, 18 Dec 2026: ePrint 2026/2441 applied to cert-receipt v2 and MW-006

Source limits: the ePrint PDF is behind a Cloudflare challenge ("Just a moment...") for non-browser clients; no attempt was made to get around it, so everything below rests on the public abstract page (Kobeissi, "Nobody Will Read the Lean", `SOURCE_CHECKED` for the abstract text; the paper's body `UNVERIFIED`). Abstract claims used: a Lean Schnorr security theorem passed the checker but held for every adversary and promised nothing (a vacuity failure); owners should write short models that one or two people can read; goal definitions should be a small versioned set agreed in public; on a one-page Verifpal model two of five verdicts flip under other standard definitions.

ChatGPT design pass ([chat]([private ChatGPT link removed])), all `CONJECTURED` designs, none implemented. Five candidate receipt-v2 additions, each with the failure it catches and its cheapest forgery:
1. Non-vacuity witness (`witness_theorem`, `witness_sha256`, run id): catches impossible hypotheses such as `h : False`. Forgery: cite an unrelated true theorem.
2. Versioned definitions (`definitions_version`, `definitions_sha256`, manifest): catches silent changes to `paperFT`, `gammaOf` and the like. Forgery: hash a weakened replacement.
3. Readable statement (text capped at 20 lines, line count, fidelity review id): catches a valid theorem that differs from the intended claim. Forgery: accurate-looking but misleading prose.
4. Hypothesis vacuity probes (per-hypothesis probe results): catches hypotheses that make the conclusion trivial. Forgery: omit a hypothesis or fabricate a failed proof search.
5. Blind fidelity evidence (reviewer id, chat hash, independence flag, verdict): catches a contaminated or absent fidelity review. Forgery: use another chat the author controls.
ChatGPT's own caveat, which Claude endorses: none of these should authorize an MW-006 release alone; human approval of the statement and trusted execution evidence stay necessary, and self-reported fields need an external authority (the round-10 fresh-eyes finding).

Claude check of the enforcement claim: `tools/research/cert-receipt.mjs` implements only `const`, `pattern`, `enum`, `$ref`, `minLength`, `minItems` and `required` (grep counts); it has no `maxLength`, `maxItems` or `additionalProperties`. So a line cap on the readable statement needs explicit JavaScript, as ChatGPT said, and unknown extra fields would pass silently.

Cheapest first prototype, per ChatGPT and not contradicted by anything checked here: the readable statement field (a required string, a reviewer reference and a custom length check), with the definitions hash next and the non-vacuity witness after. Of the five, only the vacuity checks target the failure mode the abstract describes most directly; the planted `h : False` case (fidelity benchmark v1, V4) was caught by a blind reviewer but a receipt field would catch it mechanically. One correction: ChatGPT called the 18 of 18 benchmark figure "operator-supplied"; Claude ran and scored it.

Nothing here was built; implementing any of the five is an operator decision (receipt v2 is one of the open decisions).
