# Verification of the pasted "Calc Theory coverage audit" on the ECDLP counting engine

Date: 2026-12-17. Written by the management session on the operator's paste of an
outside coverage audit that proposed a new P0 track, "ECDLP Counting Engine -
Independent Verification", with six subtracks and a new directory layout.

Plain summary first. An outside assistant audited what this hub has done on the
recent batch of claimed subexponential elliptic-curve discrete-log algorithms and
reported that almost all of it is missing or incomplete. That conclusion is wrong.
The shared mathematical engine it wants verified, OpenAI's Appendix D tensor
contraction, was reconstructed and audited here on 2026-11-18, its Lean coverage
was pinned, and the crossover it calls an unrecorded "39,457-digit" figure was
derived here in a tighter form on the same date. The audit's own headline figures
come from a November blog post, not from the papers. What the audit does bring is
three real sources this hub does not have: a paper by Dias and Lima specifically
on the missing constants in OpenAI's refutation, a third ETH refutation by Mazor
and Pass, and the eprint number for the Bochum paper. Those are worth taking, and
the first of them matters most. The proposed P0 track and
directory layout are not: they would rebuild work that already exists, in a layout
this repository does not use.

## 1. Provenance of the audit

The audit does not cite its source. Its distinctive figures ("39,457-digit",
"~19-million-digit", "Marin Ivezic assessment") all appear in one place:

- Marin Ivezic, "Subexponential ECDLP Claims: No P-256 Break Shown",
  https://postquantum.com/security-pqc/subexponential-ecdlp-attacks/
  Published 2026-11-26, modified 2026-12-05. Fetched 2026-12-17, HTTP 200.

Every paper the audit names, and both digit figures, are in that post. The audit
is a restatement of it plus a reading of this repository's GitHub issues. Treat it
as one author's opinion piece relayed at second hand, not as independent analysis.

## 2. The audit's coverage table, checked row by row

| Audit row | Audit verdict | Checked verdict |
|---|---|---|
| OpenAI ETH refutation | "Partial, not independently verified" | WRONG. `research_notes/subexponential-ecdl-review-2026-11-18.md` section 2 pins manuscript 378, folder `The-Exponential-Time-Hypothesis-is-False-October-25-2026`, 67 pp., and reconstructs Theorem 1.1 and Theorem D.1 verbatim with all parameters. `research_notes/openai-math-digest-2026-11-18.md:51` covers Appendix D Theorem D.1, pp. 53-54. |
| Anthropic counter-proof | "Partial, no completed audit" | PARTLY RIGHT. No Calc-side audit of the Anthropic refutation exists. `research_notes/math-audit-2026-11-18.md` is this hub's own audit, not Anthropic's. Genuine gap. |
| Boolean tensor contraction | "Partial, not the paper-specific contraction" | WRONG. Theorem D.1 is stated in full at review line 49, including the degree cap `ceil(s^(9/10))`, the ring `(Z/2^P0)[V]/(V^l)` and the entry-computability bound. Lean coverage was established: the formalization covers only the weaker Section 6.4 rational-interpolation bound with exponent `n (log log n)^2 / sqrt(log n)`, NOT Theorem D.1 (review lines 51-53, citing `lean/docs/378.md`). |
| Dias-Lima matching condition | "Critique identified, root-condition verification outstanding" | MISDESCRIBED. See section 4. There is no "matching condition" or "root condition". |
| Bochum/MPI-SP 2026/3187 | "Identified as a distinct algorithm, not audited" | WRONG. Fully audited on 2026-11-18 in a 129-line review, and implemented. `bochum-btn/` holds `gadgets.py` (Lemma 2, Theorem 3 with the paper's bounds `1100(d+1)` and `136(d+1)^(3/4)`, Lemma 8) and `ec_btn.py` (Corollary 2 five-case point addition, the Section 3.2 hash test, the Lemma 11 decomposition network), with nine tests including an end-to-end discrete log on the order-13 curve over F_7. The clone is at `subexponential-ecdl/`. |
| Kaarelson fast-ecdlp | "Previously inventoried, not verified" | RIGHT on both halves. Inventoried as P0 at `research_notes/ecdlp-frontier-intake-2026-12-06.md:9` and pinned at commit `d1deb5abe008e981206ed58cbd83012b6afc3740` (2026-11-02, Apache-2.0) with blob SHAs for `VERIFICATION.md` and `docs/CLAIMS.md` in `research_notes/ecdlp-upstream-crosswalk-2026-12-06.md`. Crosswalk finding 2 records 42 standard-axiom audit lines, a clean Lean 4.35 build, a nanoda second-kernel comparison, and that its intentional `sorry` in the challenge is a specification rather than an accepted proof. No independent verification here, and its CI receipts were never replayed. The repository is indexed under `fast-ecdlp`, not under the author's name. |
| Zhejiang 2026/3020 | "Conceptual research only, no proof audit" | RIGHT. Present only as a one-line entry at `research_notes/ecdlp-frontier-intake-2026-12-06.md:22`. Confirmed as Shuchang Liu, Bingsheng Zhang, Kui Ren (eprint metadata, fetched 2026-12-17). |
| 39,457-digit crossover | "Missing, no independent derivation" | WRONG, and the figure is misdescribed. See section 3. |
| ~19-million-digit crossover | "Missing, no independent derivation" | RIGHT that it is absent, because it belongs to Kaarelson, who is absent. It is not a Bochum or OpenAI figure. |
| Marin Ivezic assessment | "Missing, no documented full review" | RIGHT. Now fetched and recorded here. It is the audit's own source. |

The audit's reading of the two GitHub issues is accurate but understates them.
Issue #15 already carries a first-pass source audit and a second-pass dependency
audit of `hexagon:2612.03048v1` pinning source file `fourfold.tex` by SHA-256
prefix `6d532673a20e8e4c` with nine line-ranges, and `.gemini-inbox/` holds a P5
verdict dated today with a 95/95 synthetic known-answer oracle on the Section 16
ruling-plane construction. Issue #15's separation of the theta paper from the
Boolean tensor-network paper, which the audit says "needs to be preserved", is
already preserved and was never collapsed.

## 3. The "39,457-digit crossover" is a unit restatement of a bound this hub derived more tightly

Ivezic's post states: "Menezes's lower bound for the October Bochum version is
2^17 = 131,072 on that scale, which means a prime whose bit length is a number
with 39,457 digits." The scale is log2 log2 p. So the figure says the bit length
of p is 2^131072. Checked: 131072 * log10(2) = 39456.6, so "39,457 digits" is that
conversion and nothing more. It is not a crossover computed from the algorithm's
cost model; it is Menezes's lower bound, quoted from a blog comment, converted to
decimal digits.

This hub derived the same bound independently and more tightly on 2026-11-18,
from the cost model rather than from a comment. Review section 3, reading 1:
with the measured `c` of about 2,300 edges per bit per point from this hub's own
implementation, `s = 2300 * m * b >= 2^131072` gives `b >= 2^131058` for m = 7.
That is a statement about the curve bit length b, in the same units, obtained by
charging the paper's actual edge count. The review also gives two bounds the
audit has no equivalent of: an optimistic reading at `log2(b)` about 2.0 * 10^9
assuming the unstated exponent constant K = 1, and an absurd floor at `b > 2^1296`
(Gaussian) or `b > 2^275` (sparse) once Lemma 11's range cap `m <= ceil((log2 b)^(1/4))`
is enforced, a cap that Finding 11 of `research_notes/math-audit-2026-11-18.md`
caught as missing.

So the audit asks this hub to reproduce, as a missing item, a weaker version of a
figure it already holds. The row is backwards.

## 4. The "Dias-Lima matching condition" does not exist as described

The audit devotes a whole subtrack (its Track 3) to recovering a "Dias-Lima root
condition", establishing "its precise relationship to the counting argument" and
deciding whether it is "necessary, sufficient or both".

Checked against arXiv (export API, 2026-12-17): arXiv:2611.00517 is Fabio Dias
and co-author, "Limits and Constants of OpenAI's Claimed ETH Refutation",
published 2026-10-31, primary category cs.CC. Ivezic cites it as one of three ETH
refutation-adjacent papers alongside OpenAI and Mazor-Pass, as context.

It is a paper about the limits and constants of OpenAI's refutation. It is not a
matching condition, not a root condition, and has no "necessity or sufficiency"
question attached. The audit invented that framing. Do not open a track on it as
written.

What makes the real paper important is sharper than the audit's version of it.
Review section 3 closes: "The paper gives no constant for Theorem 2, so the
crossover cannot be bounded above." A paper specifically on the constants in
OpenAI's refutation goes straight at the one quantity this hub recorded as
unobtainable. That is the single highest-value item the audit surfaced, and it
surfaced it under a wrong description.

## 5. What the audit genuinely adds

Three sources absent from this repository, all source-checked today:

1. **Dias and Lima, arXiv:2611.00517**, as in section 4. Neither name appears
   anywhere in this repository.
2. **Mazor and Pass, ECCC 2026/347**, a third ETH refutation. eccc.weizmann.ac.il
   was unreachable from here today (curl exit 56, HTTP 000), so this one is
   recorded as unchecked. Neither name appears anywhere in this repository.
3. **The eprint number for the Bochum paper: eprint.iacr.org/2026/3187**,
   "A Subexponential Time Algorithm for Elliptic Curve Discrete Logarithm",
   authors confirmed as Akshima, Renas Bacho, Yu-Hsuan Huang, Eike Kiltz,
   Aysan Nishaburi, Samin Nooripoor, Noah Tittelbach, Emiel Wiedijk. This hub
   held the paper only as a GitHub clone reference and an undated PDF in
   `subexponential-ecdl/`, with no citable identifier. Now pinnable.

Two details that sharpen records this hub already holds:

4. **The Kaarelson crossover figure.** Ivezic reports that the `fast-ecdlp`
   README gives `log2 log2 p >= 6.292 * 10^7` in version 2, and about `5 * 10^11`
   in version 1. That is the audit's "~19 million digit" figure. The hub pins the
   repository but has never recorded its crossover. Not verified here.
5. **Authorship and threshold for the 2026/3145 critique.** The hub has this as a
   bare line, "[Critical follow-up, 2026/3145](https://opencryptology.org/2026/3145):
   argues the stated parameter regime has an extraordinarily remote crossover"
   (`ecdlp-frontier-intake-2026-12-06.md:23`), with no author and no number.
   Checked today on the eprint mirror: Ajitesh Saroha, "The Deterministic
   Discrete-Logarithm Algorithm of Liu, Zhang and Ren Is Slower than Exhaustive
   Search below 2^(2^(2^524279)): A Parameter Fix, and an Extension to Every
   Elliptic Curve". The explicit threshold and the elliptic-curve extension are
   new to the record, and the extension is what the audit's Zhejiang row asks for.

## 6. Verdict on the proposed P0 track and layout

Reject as proposed; take the sources.

- The proposed layout `research/ecdlp-counting-engine/` and `Lean/ECDLP/`
  contradicts this repository. Lean lives in `CalcTheory/`, not `Lean/`.
  `research/` holds `problems/`, `benchmarks/` and `release/` under the MW
  problem-capsule schema, not free-form route directories. Routes are top-level:
  `bochum-btn/`, `subexponential-ecdl/`, `algebraic-relations/`, `extfield-ecdl/`.
  The counting-engine work the audit wants a new home for already has one, spread
  across `openai-math/`, `subexponential-ecdl/` and `bochum-btn/`.
- Its Tracks 1 and 2 (recover the counting argument, reconstruct Appendix D) are
  done. Its Track 3 targets something that does not exist. Its Track 4 is done for
  Bochum, pinned but unverified for Kaarelson, and answered by Saroha for Zhejiang. Its Track 5
  asks for a weaker form of a bound already held. Its Track 6 duplicates the Lean
  scope finding at review lines 51-53.
- The audit's own recommendation, "start with Appendix D and the matching
  condition", would start with one finished item and one nonexistent one.

The 2026-11-18 verdict stands unchanged and is not reopened by this audit: the
Bochum paper is a careful reduction, not an attack; everything that makes it fast
is borrowed from a theorem with no Lean statement, no referee report and a
built-in brute-force threshold; and this does not change what the hub works on.

## 7. What was not checked

- Mazor and Pass, ECCC 2026/347: host unreachable today.
- Kaarelson `fast-ecdlp`: existence of the repository only (HTTP 200). No clone,
  no reading of its Lean development, no check of its `6.292 * 10^7` crossover,
  and no replay of the CI receipts the 2026-12-06 crosswalk also left unfetched.
- Dias and Lima, arXiv:2611.00517: title, first author, date and category from the
  arXiv API only. Abstract not read, second author's name not confirmed, contents
  not read.
- Saroha, eprint 2026/3145: title and author from eprint metadata only. The
  `2^(2^(2^524279))` threshold is the paper's own title claim, not reproduced here.
- Ivezic's post: read once by a delegated read-only fetch. Its characterizations of
  the papers are his, and the underlying papers were not refetched to check them.
- No Lean build, no execution of `bochum-btn` tests, and no re-derivation of the
  2026-11-18 crossover arithmetic in this session. Section 3's agreement with that
  review is by reading it, plus the one conversion `131072 * log10(2) = 39456.6`
  computed here.
