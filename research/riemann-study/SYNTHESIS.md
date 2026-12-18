# Riemann hypothesis study: synthesis

> **Status: reported, not verified here.** Statements about what others proved or certified are second-hand, taken from the cited public sources, and nothing in this repository checks them. Read each as "reported by the source".

Draft 3, 2026-11-25 08:40 UTC, by the manager from the five readers' notes in `notes/`
(`rh-campaign`, `rh-math`, `qrh-openai`, `alpoge-account`, `grh-guides`). Two numerical checks
are saved in `checks/` and were rerun by the manager.

## Three AI results on zeta's zeros

The Riemann hypothesis (RH) says every nontrivial zero of the zeta function lies on one line,
real part 1/2. Three AI-made results on it appeared in 2026:

| Result | Who, when | Claim | Checked how | Public record of how it was found |
| --- | --- | --- | --- | --- |
| Two thirds on the line | Claude for Jarred Sumner (Anthropic), Aug 2026; communicated by Levent Alpöge and Ralph Furman | At least 2/3 of the zeros are simple and on the line, at least 5/6 distinct (old records 5/12 and 0.6603) | Lean (`sources/zeta-23-lean/zeta23/`); read by Conrey and Goldston | Yes: 116-page transcript of one sub-agent plus a 95-page account of the whole 38-hour campaign |
| Quasi-RH, 7/8 and 11/12 | OpenAI, Sep and Oct 2026 | No zeros of zeta or any Dirichlet L-function with real part above 7/8 | 7/8 in Lean; 11/12 human-edited, not Lean; experts largely agree it is correct (Quanta, 19 Oct) | None. No prompts, no traces for this family; only "departed from the fixed procedure" |
| RH and GRH | Alpöge with Claude, posted 20 Nov 2026 | The Riemann hypothesis, and GRH for Dirichlet L-functions | About 17 million lines of Lean; the Lean FRO and Mathlib Initiative certified the classical statement and proof on 21 Nov | A 4-page note with a 20-step timeline (6 Oct to 16 Nov); no prompts or transcripts; a 250,000+ page prose write-up was generated but not published |

The operator's "250 pages" is one of two things. Either it is Alpöge's footnote about that
250,000+ page write-up, which he called a joke on 23 Nov, or it is Michael Rubinstein's 265-page
guide to the proof, written from the Lean by three AI systems "at the behest of" Rubinstein
(22 Nov; Robin Zhang wrote a 76-page one the same way). The
same people appear across the Anthropic work: Sumner ran the August session, and Alpöge and
Furman verified and communicated the August paper (arXiv:2608.13637 lists them as authors with
"Proof discovered autonomously by Claude", per `notes/rh-math.md` section 3).

## How the August two-thirds result was found (the one full record)

From `notes/rh-campaign.md`, checked against the appendix for the counts:

- The human typed about nine short lines over 38 hours: resume, attack anyway, "do all rungs",
  "more ideas", "push it to 2/3", "keep going", and one question (does it prove RH?). He wrote no
  mathematics and picked neither key idea.
- A coordinating Claude did the research management. It read a ledger of 106 surviving ideas
  from an earlier run of about a thousand short agents, sorted them into four kinds of
  non-progress, and used it only as a do-not-repeat list. It then launched sixty sub-agents
  (58 ran), each with a written brief and no view of the others. About half were refuted.
- Sub-agent E2 (3.5 hours) was asked to bound off-line zeros with a negative index. It found
  that index is always zero, then turned the same object around and counted the positive side,
  which gave "at least one half". A second run pushed it to two thirds with a short matrix
  inequality, against the steer in its brief.
- The coordinator doubted the claim ("my prior is that it's wrong"), sent blind hostile
  referees one step each, had it re-derived from scratch, and found through a literature agent
  that half of the first theorem was already in Bombieri (2000). It told the human flatly that
  the result neither proves nor disproves RH.

## How Alpöge's proof was found

From his note (`sources/text/alpoge-remark.txt`, read by me) and `notes/alpoge-account.md`:

- **Division of labour.** Alpöge chose the toy setting and the analogy: Stepanov's method, which
  proves RH for curves over finite fields, where the hard part over the integers is finding a
  stand-in for multiplicity. Claude did the technical work in areas he says he has not mastered
  (automorphic forms on higher rank groups), proposed chains of theta lifts as that stand-in
  with chain length about the square root of X, wrote the Lean, and afterwards reconstructed the
  timeline from its own logs. He says "tens" of such toy-to-full jumps happened. The WSJ (via
  Wikipedia) calls it "centaur science": steered, not autonomous.
- **Timeline.** 6 Oct to 16 Nov, 41 days. The early weeks built the pieces (a Stepanov-style
  determinant, the Iwasawa tower, the Bost slope inequality, the switch on 20 Oct to a smoothed
  prime sum with a definite sign). Then eight steps landed on 15 Nov, among them the iterated
  theta lifts, their norms and divisibility, and the weakened Vandiver statement, and GRH followed
  on 16 Nov. The dates are Claude's reconstruction, which he says compresses a lot.
- **A chain of results.** Alpöge says he saw a "Siegel argument" inside OpenAI's quasi-RH paper
  as "Stepanov without multiplicity", and the August two-thirds paper is his and Furman's. So
  the route ran OpenAI 7/8, then Anthropic 2/3, then this.
- **What is not public.** No prompts, no transcripts, no model version, no agent or compute
  counts. Anthropic had made no official statement as of 24 Nov (Quanta).
- **Checking (I confirmed these figures against Sutherland's page, updated 24 Nov 05:25 UTC).**
  All 175,187 Lean modules compile with zero errors. The five headline theorems (RH with
  Mathlib's definition, the same in the author's words, and three forms of GRH for Dirichlet
  L-functions) use only the three standard axioms. The independent kernel nanoda accepted it in
  28 minutes on 80 threads; Lean's own kernel took 48 hours on one thread and 82.6 GiB of
  memory; a comparator run passed in 64 hours, with a stated caveat about its build step.
  Rubinstein's AI-run checks agree. The Lean FRO statement covers the classical RH only, not
  GRH.
- **Reception.** No one in print doubts correctness; the complaints are that nobody understands
  it (Radziwiłł, Litt), that the note is unclear (Granville), and the timing next to Anthropic's
  stock debut.

## The mathematics, one paragraph each

- **Two thirds** (`notes/rh-math.md`). Weil's explicit formula gives a symmetric matrix built
  from primes. On a finite piece of it, each zero on the line adds a positive rank-one part and
  each off-line pair adds one positive and one negative direction (Sylvester's law of inertia).
  A short inequality bounds the number of positive parts by the matrix's trace and squared size,
  and both are computed from primes with Montgomery's 1973 second-moment method, made
  unconditional by Aryan and by Baluyot, Goldston, Suriajaya and Turnage-Butterbaugh. The
  constants equal Montgomery's conditional ones; it does not beat the best conditional record
  (0.6792), and the paper says the method cannot reach RH.
- **Quasi-RH** (`notes/qrh-openai.md`). Moebius sums twisted by sixth-power residue symbols
  over the Eisenstein integers (the ring of Q(sqrt(-3))), rewritten with a cubic theta function
  (Kubota, Patterson) and Poisson summation, then bounded with large sieves. Square-root
  cancellation on average gives 11/12 directly; the 7/8 proof wins its last step by a margin of
  49/440640 (checked against the text).
- **RH** (Alpöge, from the AI-made guides, not a checked human account). First, it is enough
  to bound a smoothed prime sum on one side, and only on long intervals that occur infinitely
  often: an off-line zero would force a large swing the other way (Landau, Turán). Second,
  that bound is proved the way Chebyshev bounded primes and Stepanov counted points: build an
  object, show it is very divisible and not too big, and compare (Bost's slope inequality,
  Arakelov geometry). The object is a chain of m theta lifts, each adding divisibility like an
  extra order of vanishing. One error grows like m and another like x/m, so the best chain has
  m about the square root of x, which is where the exponent 1/2 comes from. The rest (Iwasawa
  tower, weakened Vandiver, Behrend's sets, a relative trace formula) controls denominators and
  spreads the argument over all characters and primes.
- **What the guides do and do not explain** (`notes/grh-guides.md`). Both guides were written by
  AI from the Lean (Rubinstein's by three AI systems, Zhang's drafted by GPT 6 Pro and rewritten
  by him), and neither is a complete human proof. Rubinstein's 265 pages fully explain how RH
  follows from one main inequality, called (M), plus two estimates. They reduce (M) to 13
  hypotheses that the guide itself does not prove: 9 it traces to named Lean statements, 1 is
  quoted, 5 it simply assumes. The Lean has no such gaps (no axioms beyond the standard three);
  the gaps are in human understanding. The 195 "published results" the Lean uses are not
  assumptions either: each is restated and proved inside the library, sometimes in a weaker or
  narrower form than in print, and for several steps of one key chain the guide found no
  published counterpart at all. One step of Alpöge's own timeline (step 3, a sixfold cover of
  GL5) is largely absent from the final proof.
- **The toy case.** Rubinstein's simplest worked case is the lemniscate (the curve behind
  Gauss's lemniscate function): the derivatives of that function at 0 are divisible by inert
  primes to a predictable power. It is his illustration, not part of the Lean, and the
  `grh-guides` reader's check of it (`checks/lemniscate_divisibility.py`) passes: 12,024 cases
  up to n = 2001, no violation, equality in 11,747, and both negative controls fail as they
  should. I reran it and got the same numbers. It shows the guide's numbers are real, not that
  the proof of RH is.

## Useful for this repo

1. **Working methods to adopt now in this repo's manager and helper sessions.** Every brief
   names a control case where the claim must fail (for discrete logs: a planted wrong group
   order, a curve with a known weak embedding degree), and a written forecast so a surprise is
   recorded. Returns are verdict-first, with "the route is empty" a legal answer. Keep a failure
   ledger and use it as a do-not-repeat list. Send blind referees one step each before believing
   a positive result. The manager reads the decisive file itself at the one or two moments that
   matter. Helpers write everything to disk so a crashed run can be resumed.
2. **Checks we could run, cheapest first.** (a) A planted-zero stress test of the two-thirds
   inequality chain, numpy only, minutes. The core lemma alone is in
   `checks/rank_trace_lemma32.py`: 200,000 random cases, smallest margin 0.0036, no violation
   (rerun by me). (b) The compressed Weil matrix on real zeta zeros,
   which needs a table of zeros downloaded. (c) A Lean build of `zeta23` on its own toolchain:
   several GB, hours, needs network. (d) Alpöge's Lean: the community copy is about 1.07 GB.
   Reading its five statement files and Sutherland's audit log is cheap. A kernel check is
   not: the export is 61.6 GB, and Lean's own kernel needed 48 hours and 82.6 GiB of memory.
   (e) The lemniscate toy case in Rubinstein's guide can be checked numerically in minutes
   (reader `grh-guides` is on it).
4. **From Alpöge's route specifically.** Develop the method on a toy case where it visibly
   works, then have a human choose the right full-size analogue; use Lean plus independent
   kernels as the referee, so the check does not depend on who or what produced the argument;
   ask the model afterwards for a dated timeline from its own logs; publish the checkable
   artifact first and say plainly what nobody yet understands.
5. **From the guides.** A per-claim status table with four labels (proved, proved from named
   statements, quoted, assumed); a small runnable instance with exact numbers for every
   identity; and the warning that a Lean dependency closure shows what a theorem could use, not
   what it does use. All three fit this repo's Lean audit and experiment registry directly.
3. **What does not transfer.** The scale (sixty agents over 38 hours for one result), the hit
   rate (two key runs in sixty), and verification by Claude instances alone, which the August
   record relies on for its argument outside the Lean check.

## Corrections and open questions

- My first report to the operator said neither source proves RH. That was true of the August and
  OpenAI results and is wrong as of Alpöge's 20 Nov post.
- The August documents differ on who is named as author (Claude, or Alpöge and Furman) and
  exist in three versions (17-page PDF of 11 Aug, 21-page arXiv v2 of 19 Aug, the version the
  Lean docs cite). Not reconciled.
- GRH in Alpöge's Lean: Sutherland and Rubinstein read and checked the GRH statements; the
  Lean FRO statement does not mention them.
- How Alpöge and Claude actually worked day to day (model, agents, prompts) is not public. The
  August transcripts are the closest public evidence of how Anthropic runs such work, and the
  same people are involved, but that is an inference, not a source.
- The `alpoge-account` reader got most web pages through a fetch helper's summaries, not raw
  text; I checked its Sutherland figures and its reading of the note myself, and nothing else.
