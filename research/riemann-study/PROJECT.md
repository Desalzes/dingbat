# Riemann hypothesis source study

> **Status: reported, not verified here.** Statements about what others proved or certified are second-hand, taken from the cited public sources, and nothing in this repository checks them. Read each as "reported by the source".

Started 2026-11-25 at the operator's word: all work in Calc_Theory, for now, is research into
the published AI attempts on the Riemann hypothesis. Readers extract the useful parts and how
each result was reached. This route reads and summarizes; it builds nothing yet.

Correction, 2026-11-25 08:05 UTC: the first two sources below prove weaker statements, but a
third source claims the Riemann hypothesis itself (every nontrivial zero of zeta on the line
Re s = 1/2). On 20 Nov 2026 Levent Alpöge (Anthropic) posted a 4-page note saying he and Claude
proved it, and the generalized Riemann hypothesis for Dirichlet L-functions, with about 17
million lines of Lean; the Lean FRO and Mathlib Initiative certified the classical case on
21 Nov. Its footnote's "250,000+ pages" prose write-up is most likely the operator's "250
pages". The qrh-openai reader found it.

## Sources

| Source | What it claims | Where |
| --- | --- | --- |
| Anthropic, 10 Aug 2026 (Claude in Claude Code, prompted by Jarred Sumner) | At least 2/3 of zeta's nontrivial zeros are simple and on the critical line, at least 5/6 are distinct; 0.6725 and 0.8362 with the Montgomery-Taylor window. Previous records 5/12 (PRZZ 2020) and 0.6603 (Wu 2015). Lean-verified. | `sources/anthropic-pdfs/`: `transcripts.pdf` (116 pp, the full record of sub-agent E2, the one-half run), `claude-appendix-how-it-got-there.pdf` (95 pp, the coordinator's campaign plus the one-half and two-thirds runs), `claude-paper.pdf` (17 pp), `anthropic-expert-note.pdf` (5 pp). Lean: `sources/zeta-23-lean/zeta23/`. |
| OpenAI, 30 Sep and 5 Oct 2026 (openai/math family 003) | Zeta and every Dirichlet L-function have no zeros with Re s > 7/8 (the quasi-Riemann hypothesis); a companion proof gives 11/12; uniform exclusion of Landau-Siegel zeros. The 7/8 bound is Lean-verified. The zeta work departed from OpenAI's fixed procedure and the 11/12 write-up was human-edited; no prompts or transcripts are published. | `../openai-math/preprints/The-Quasi-Riemann-Hypothesis-September-30-2026/` (199 pp), `...-October-5-2026/` (49 pp), `../openai-math/lean/docs/003.md`, `../openai-math/lean/ComparatorChallenges/`. |

| Alpöge with Claude, 20 Nov 2026 | The Riemann hypothesis and the generalized Riemann hypothesis for Dirichlet L-functions. 4-page note, no human-readable proof, no prompts or transcripts public. Lean: about 17 million lines in 14 archives (`https://alpo.ge/lean.tar.gz.part01` to `part14`), being cleaned up at `github.com/leanprover-community/riemann-hypothesis` (about 1.07 GB). | `sources/alpoge/remark.pdf`, text `sources/text/alpoge-remark.txt`. Lean not downloaded (needs the operator's word). |

Plain-text copies of every PDF are in `sources/text/` (`pdftotext -layout`; formulas come out
garbled, so check the PDF page for any formula you quote).

Web pages: https://www.anthropic.com/research/riemann-zeta (downloads above, fetched
2026-11-25), https://www.quantamagazine.org/ai-proved-the-quasi-riemann-hypothesis-what-happens-now-20261019/

`sources/` is git-ignored (downloaded third-party material; the Lean repo keeps its own git).

## Readers

| Reader | Reads | Notes file |
| --- | --- | --- |
| `rh-campaign` | Appendix overview (the coordinator's campaign) and the E2 transcript: how the result was reached, what the human supplied, the workflow | `notes/rh-campaign.md` |
| `rh-math` | Claude's paper, the expert note, appendix parts I and II, the Lean `zeta23` statements and audit: the mathematics | `notes/rh-math.md` |
| `qrh-openai` | The two OpenAI papers and their Lean scope | `notes/qrh-openai.md` |
| `alpoge-account` | Everything public on Alpöge's 20 Nov proof except the Lean | `notes/alpoge-account.md` |
| `grh-guides` | Rubinstein's 265-page and Zhang's 76-page AI-assisted guides to that proof, read closely | `notes/grh-guides.md` |

Briefs are in `briefs/`. The manager writes `SYNTHESIS.md` from the notes.

## Checked by the manager

- 3/2 - (1/sqrt 2) cot(1/sqrt 2) = 0.67250..., the 67.25 percent constant in the expert note.
- `checks/lemniscate_divisibility.py 2001` (from reader grh-guides): 12,024 cases, 0 violations, equality 11,747; controls fail as designed. `checks/rank_trace_lemma32.py` (from reader rh-math): 200,000 cases, min gap 0.0036. Both rerun by the manager 2026-11-25.
- Sutherland's page figures quoted in `SYNTHESIS.md` (read 2026-11-25).
- Page counts: transcripts 116, appendix 95, paper 17, note 5 (Anthropic, 233 in all); OpenAI 199 and 49.
