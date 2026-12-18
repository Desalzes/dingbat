# Community Norms and Best-Practice Workflows for AI in Mathematics (state as of 17 November 2026)

Scope note: this covers the state of play as of the research date (2026-11-17). Where a position changed during 2025-2026 the change is dated. Search tooling hit a rate limit partway through, so several items (notably the AI for Math Fund, the AMS journal policy page, the LMS page, and the Erdos problems site's own rules) are gaps, not findings. Secondary sources are flagged as such. Several "Inferences" below are mine, not the sources'.

## Policies (arXiv, publishers, societies, problem sites)

### Takeaway
arXiv moved from informal tolerance to explicit enforcement in 2025-2026: a documented peer-review requirement for CS review and position papers (announced 31 Oct 2025), then a reported arXiv-wide one-year ban for unchecked LLM content (reported 20 May 2026). The policy targets unverified AI output, not AI use as such. No mathematics-specific arXiv rule was found. The AMS has issued general AI reports and a publication-ethics statement but no journal-level AI authorship rule was verified.

### Cited Findings
- arXiv CS section requires documented peer review (e.g., journal reference and DOI) for review or position papers; workshop reviews do not qualify; announced 31 October 2025, CS only for now. Moderator Thomas Dietterich attributed the move to a rise in LLM-assisted survey papers. Source: [Decrypt](https://decrypt.co/347196/arxiv-blocks-ai-generated-survey-papers-flood-trashy-submissions?amp=1); [404 Media](https://404media.co/arxiv-changes-rules-after-getting-spammed-with-ai-generated-research-papers)
- A January 2026 arXiv preprint argues restricting review papers alone misses the larger problem, since non-review papers flagged as LLM-generated are far more numerous. Source: [arXiv 2601.17036](https://arxiv.org/pdf/2601.17036) (cited via search summary; not fetched)
- arXiv's one-year ban for unchecked AI content was reported 20 May 2026. Violations: "incontrovertible evidence" of problematic LLM content (hallucinated references, leftover chatbot text, errors, plagiarism, misleading content). First-offense penalty: one-year ban; afterwards, later submissions must first be accepted at a reputable peer-reviewed venue; appeals are possible. Announced by Dietterich on X. Source: [Times Higher Education](https://www.timeshighereducation.com/node/743014) (fetched). Secondary sources date the announcement to "mid-May 2026" (e.g., [AlternativeTo](https://alternativeto.net/news/2026/5/arxiv-will-now-ban-authors-for-a-year-if-they-submit-low-quality-ai-generated-papers/)), so the exact date is uncertain between mid- and late May 2026.
- The ban is arXiv-wide, per one search summary (secondary). The same summary says the policy does not bar LLM use for drafting, editing or analysis. Source: [MediaCopilot](https://mediacopilot.ai/arxiv-ban-ai-generated-papers/) (not fetched).
- arXiv submission volume: over 30,000 in March 2026, up from about 15,000 in 2020 and 5,000 in 2015. Zhao et al. found nearly 150,000 hallucinated references in 2025 papers (Ginsparg among coauthors). Source: THE article above.
- Critics: Reese Richardson (Northwestern) doubts enforcement at scale; Stephen Casper worried about early-career and governance researchers who write review papers. Support: Anna Abalkina (FU Berlin), who sees the rule as aimed at paper mills. Sources: THE article above; [Decrypt](https://decrypt.co/347196/arxiv-blocks-ai-generated-survey-papers-flood-trashy-submissions?amp=1).
- The Erdos problems wiki (GitHub, maintained by Terence Tao's community effort) is a tracking page, not a rules page. Labeling: a section scheme (1a standalone AI, 1b AI alongside literature found later, 1c AI building on known literature, 1d AI with human collaboration; 2a literature search, 2b formalization, 2c rewriting, 2d computation) and color status (full, partial, incorrect, unverified). It "encourage[s] formalizations of AI proofs" in Lean. The wiki says it is no longer updated, with data through 30 June 2026. Source: [teorth/erdosproblems wiki](https://github.com/teorth/erdosproblems/wiki/AI-contributions-to-Erd%C5%91s-problems) (fetched).
- The wiki notes that a primarily AI-generated solution may lack the context a human would supply, reducing its mathematical usefulness even when it technically resolves the stated problem. Source: [wiki] (search summary of the same page).
- A 2026 arXiv study of about 700 "Open" problems found: 63 AI candidate solutions were technically correct, but only 13 addressed the intended problem statement; the authors flag "subconscious plagiarism" risk. Source: [arXiv 2601.22401](https://arxiv.org/pdf/2601.22401) (search snippet only, not fetched; treat counts as single-source).
- OpenAI announced in October 2025 that GPT-5 had identified ten "Open" problems on the Erdos site that were already resolved in the literature. Source: search summary, secondary (no primary URL retrieved).
- AMS: January 2024 white paper "Harnessing the Power of Artificial Intelligence with Mathematics" (Carlsson and Saxe), urging Congress toward AI legislation and workforce work. Source: [AMS PDF](https://www.ams.org/government/AmerMathSocArtificialIntelligenceJan2024FINAL.pdf) (URL from search; not fetched). The AMS Committee on Publications has adopted a COPE statement on AI use in research publications, and an ad hoc Advisory Group on AI and the Mathematical Community exists (URL: https://ams.org/about-us/governance/committees/ai-charge). Source: search summaries only.
- The AMS journal policy page "Use of Artificial Intelligence" (https://ams.org/publications/journals/policies/UseofArtificialIntelligence) returned HTTP 403 and could not be read. Its terms are a gap.
- Leiden Declaration (see Verification section) is endorsed by the IMU, which makes it the closest thing to an international-union norm, but it is a declaration, not a binding policy.

### Inferences
- The arXiv trajectory (review-paper gate, then a penalty for unchecked content) suggests that for mathematics the operative norm is "the human author must have checked it," enforced after the fact, not "disclose or ban."
- Because the ban is keyed to visible errors (hallucinated references, leftover prompts), enforcement is likely to catch sloppy papers and miss subtle mathematical errors. That gap is what the Leiden and Tao material addresses.

### Gaps
- Springer Nature, Elsevier, Annals, Acta and other math-journal AI policies were not verified in this session. From background knowledge only (unverified, dated before this search): major publishers have said AI cannot be an author and that AI use should be disclosed in methods or acknowledgments. Check each journal's current author guidelines.
- No mathematics-specific arXiv or journal rule was found for AI-generated proofs as such.
- The erdosproblems.com site's own AI policy was not found.
- MathOverflow's policy on AI-generated answers was not searched.
- AMS journal AI policy text (403).

## Disclosure and Credit Norms

### Takeaway
The emerging consensus is: name human authors, who alone receive credit and bear responsibility; disclose tool use (AI and proof assistants) in a dedicated section; cite prior literature that made the result possible. AI is not an author. "AI-proved" claims are treated as premature unless the statement, the proof and its verification are public and independently checked.

### Cited Findings
- Leiden Declaration (dated 2 June 2026; site reports 4,449 signatories and IMU endorsement) recommends disclosure of tool use, including AI systems and proof assistants, in a dedicated section of papers; says credit and responsibility "continue to belong to humans"; asks authors to actively credit prior work; asks for public communication of AI-assisted results. Source: [leidendeclaration.ai](https://leidendeclaration.ai/) (fetched).
- The declaration names premature public claims of breakthroughs as a risk and asks that press releases and blogs play only a supporting role, with peer-reviewed publication the main venue. Source: same, plus search summary [The Next Web](https://thenextweb.com/news/leiden-declaration-ai-mathematics-proof-attribution).
- Leiden Declaration origin: a September 2025 workshop at the Lorentz Center, Leiden; 16 authors from 15 universities at publication (per Gizmodo summary). Sources: [Lorentz Center](https://www.lorentzcenter.nl/leiden-declaration-on-ai-in-mathematics-traces-its-origins-to-lorentz-center-workshop.html); [Leiden University news, June 2026](https://www.universiteitleiden.nl/en/news/2026/06/leiden-declaration-warns-ai-is-challenging-the-core-values-of-mathematics).
- Tao's ICM 2026 essay "Mathematics in the Age of AI" (arXiv 2608.16753, submitted 17 Aug 2026) asks what the community should require if AI can do research mathematics, using problem-solving as a case study. Source: [arXiv 2608.16753](https://arxiv.org/abs/2608.16753) (fetched; abstract only).
- Secondary summary of the essay says Tao would block publication unless the author can give a clear expert-level talk on their own AI-assisted result, and would require disclosure of any tool use. Source: [AI Weekly](https://aiweekly.co/alerts/taos-icm-2026-essay-sets-ground-rules-for-ai-in-mathematics) (secondary; not verified against full text).
- Tao's Erdos wiki classification (above) is the most concrete public credit taxonomy so far, separating standalone AI results from human-AI collaboration and from results later found in the literature.

### Inferences
- The "credit to humans" norm plus "disclose the tool" is converging across Leiden, Tao's wiki and arXiv's responsibility rule. The contested part is authorship of AI-only results: Leiden says credit belongs to humans, which implies no AI authorship, but it does not settle what a human who merely prompted a result is owed.
- "AI-proved" as a claim is effectively being restricted to results whose proof is public, checkable without proprietary tools (Leiden's "transparency and verifiability" value), and independently checked.

### Gaps
- No verified 2026 journal-level data on how often AI disclosure statements actually appear in math papers.
- Full text of Tao's ICM essay was not read; the blocking-publication rule rests on one secondary summary.

## Verification Norms (Lean, refereeing, blueprints, "independent verification")

### Takeaway
The community is converging on: informal AI proofs need expert refereeing plus a human-readable summary; formalization in Lean is strongly encouraged and is the strongest check; "independently verified" is used for a result that someone other than the claimant has checked (ideally formally). Formal verification is not yet a requirement for publication in mainstream math journals as far as found.

### Cited Findings
- Leiden Declaration recommends for organizations: "human-readable summaries of key arguments, formal verification where appropriate, and independent checks" for automated results; recommends authors "provide formal proofs where feasible." Source: [leidendeclaration.ai](https://leidendeclaration.ai/) (fetched).
- Leiden Declaration names "plausible but incorrect proofs" as a core risk and lists "proof and certainty" as a core value (proofs give the strongest assurance and explain why results hold). Source: same.
- Erdos wiki: "We encourage formalizations of AI proofs in a formal language such as Lean." Source: [wiki](https://github.com/teorth/erdosproblems/wiki/AI-contributions-to-Erd%C5%91s-problems) (fetched).
- Tao (March 2026, IPAM, per secondary coverage): models are "ready for primetime" in math and theoretical physics; he proposes Lean-based formal verification to keep AI output honest. Source: [OpenAI Forum repost of the March 2026 coverage](https://forum.openai.com/public/blogs/terence-tao-ai-is-ready-for-primetime-in-math-and-theoretical-physics-2026-03-10) (secondary; not fetched, and the host is an OpenAI forum, so treat as a reposting).
- Tao, on the Erdos wiki's labeling practice: AI-generated proofs should be formalized for additional correctness guarantees. Source: [wiki](https://github.com/teorth/erdosproblems/wiki/AI-contributions-to-Erd%C5%91s-problems).
- Lean FRO (per its about and roadmap pages): runs "Tau Ceti," an AI-agent project in which AI writes proofs for mathematician-chosen targets, with AI reviewers checking each pull request against open rubrics. Roadmap for Sept 2026 to Feb 2027 covers Mathlib scalability. Sources: [Lean FRO about](https://lean-lang.org/fro/about/); [Lean FRO Year 4 roadmap](https://lean-lang.org/fro/roadmap/y4-1) (search summaries, not fetched).
- Leo de Moura (Lean FRO) states that every medal-level IMO AI system with formal proofs has used Lean (AlphaProof, Harmonic's Aristotle, ByteDance Seed Prover named). Mathlib: over 200,000 theorems (May 2026 talk). Source: search summary of de Moura slides [Stanford FMI 2026](https://leodemoura.github.io/static/stanford-fmi-2026/) (not fetched).
- First Proof (research-level unpublished problems): second batch results published 10 June 2026; best model solved 6 of 10 per Nature coverage; 30 mathematicians graded; models "not matching top human mathematicians"; hallucination was a noted failure mode. Sources: [arXiv 2606.18119](https://arxiv.org/html/2606.18119); [Nature coverage PDF](https://people.math.harvard.edu/~williams/Nature-SecondBatch.pdf) (search summary). The February 2026 first round was not officially graded. Tao cites a different tally (seven of ten problems got at least one passing grade). The two numbers are from different rounds or grading rules and should not be merged.
- FLT formalization (see Practitioners): Anthropic reported a computer-checked Lean proof of Fermat's Last Theorem, built over 11 days, largely autonomously, with about 13 million lines of Lean and roughly 29,500 intermediate theorems (counts differ across secondary sources). Buzzard reportedly compiled the repository and ran the standard checker; it uses only Lean's three standard axioms; a comparator checked that the theorem matches the Mathlib statement. None of the code can enter Mathlib as things stand. Source: [Anthropic research post](https://www.anthropic.com/research/formalizing-fermats-last-theorem) (URL from search; not fetched; treat specifics as company-reported until checked).

### Inferences
- "Independently verified" in 2026 discussions most plausibly means: checked by a party other than the author, with the strongest form being a Lean check that a referee can re-run. Lean compilation establishes that the stated theorem follows from the axioms; it does not establish that the formal statement is the intended one, which is why the comparator/statement-matching step matters.
- Blueprints (Buzzard's FLT project style) are the human-facing layer that makes large formal projects reviewable; no 2026 norm specific to blueprints for AI output was found.

### Gaps
- No verified journal policy requiring Lean for AI-assisted papers.
- Refereeing practice for informal AI proofs: no published referee guideline found.
- Formal Lean statements of many AI results have not been checked for faithfulness (search results only hint at this via comparator tooling).

## Recommended Workflows from Prominent Practitioners

### Takeaway
Tao's stated practice is the most detailed: AI for routine calculation, literature search and proof-strategy suggestions; Lean as the check; a human who can explain their own AI-assisted result. Litt has moved from doubt toward expecting AI to reach top-mathematician research level sooner, and argues human understanding is the field's real value. Buzzard's FLT work is the key test case for AI formalization. Gowers, Avigad and Riehl were not researched in this session (gap).

### Cited Findings
- Tao (ICM essay, per secondary summary): would block publication if authors cannot give an expert talk on their own AI-assisted result; requires disclosure of tool use. Source: [AI Weekly](https://aiweekly.co/alerts/taos-icm-2026-essay-sets-ground-rules-for-ai-in-mathematics) (secondary).
- Tao (May 2026 interview, per secondary summary): uses language models for routine calculations, literature searches, and suggesting proof strategies. Source: search summary of [Simons Foundation, 13 Aug 2026 video page](https://www.simonsfoundation.org/2026/08/13/fields-medalist-terence-tao-on-artificial-intelligence-and-why-we-do-math/) (page fetch returned 404; only the search snippet was seen).
- Tao argues AI-generated proofs may accumulate faster than they can be verified. Source: search summary of the ICM essay coverage (secondary).
- Tao's Erdos wiki identifies AI "standalone" results as those with little comparable prior literature and non-significant human involvement, and puts "AI collaborating with humans" in its own category. Source: [wiki](https://github.com/teorth/erdosproblems/wiki/AI-contributions-to-Erd%C5%91s-problems) (fetched).
- Buzzard (FLT, Sept 2026, per secondary coverage): reviewed the Claude-produced Lean proof and called it a possible step toward automatic formalization of mathematics more broadly; said the proof rests on "no assumptions other than the axioms of mathematics." He notes it is not new mathematics (Wiles, 1995) and is not a replacement for his own community FLT project. Sources: [Anthropic post](https://www.anthropic.com/research/formalizing-fermats-last-theorem); [The Next Web](https://thenextweb.com/news/anthropic-claude-fermat-last-theorem-lean-buzzard) (search summaries).
- Conflict: one search summary says Buzzard's FLT project began in 2024 at Imperial; another says it was "just a few weeks ago" that a team "had initiated" the project with a five-year expected timeline. Treat the start date as unresolved.
- Litt (Feb 2026, quoting his own remark): "I am skeptical that there is any mystical aspect of mathematics research intrinsically inaccessible to models." Source: [Marginal Revolution, Feb 2026](https://marginalrevolution.com/marginalrevolution/2026/02/daniel-litt-on-ai-and-math.html) (search summary).
- Litt (March 2026, The World): admits he was "pretty skeptical just a year or two ago" that AI could do autonomous research at top-mathematician level; now expects it sooner, though not practical across all areas soon. Source: [The World, 12 Mar 2026](https://theworld.org/stories/2026/03/12/ai-is-rapidly-changing-math-and-mathematicians-are-defining-their-role-in-the-equation).
- Litt (Sept 2026 essay "A beginning for mathematics," per BestHub summary): AI that consistently beats humans on most math tasks may arrive soon; the field's value is in human understanding; expects a "mathematics explosion" of AI-generated results; worries current incentives misprice AI-generated results and could cause duplication and eroded trust. Source: [BestHub summary](https://www.besthub.dev/articles/ai-conquers-100-math-problems-why-human-understanding-matters-more-than-ever-1363f5a4ab21) (secondary; original essay not read).
- Leiden Declaration's workflow recommendations for individual mathematicians: disclose tools; give complete references; provide formal proofs where feasible; keep up with computer-aided tools; weigh whether a tool fits the declaration and whether a smaller or open system would suffice. Source: [leidendeclaration.ai](https://leidendeclaration.ai/) (fetched).
- Common practitioner rule across these sources: never trust an unchecked AI proof; use AI for literature search, computation, and strategy, with verification as a separate step.

### Inferences
- The practitioners' workflows converge on a division of labor: AI proposes (strategies, literature, counterexamples, code, formalization drafts); Lean or an expert referee checks; a human writes the summary and takes responsibility. That is consistent with the Leiden "human responsibility" value and Tao's expert-talk test.
- Litt's position is a moving target, which matters for any note that labels him "skeptic" in 2026 without date.

### Gaps
- Gowers, Avigad (beyond his ICARM role), Emily Riehl and others: not searched. Their 2026 positions are not in these notes.
- Tao's Mathstodon and blog posts were not read directly (blog fetch redirected; no post-level citations).
- Litt's original essays and interviews were not read directly.

## Institutional Programs and Funding

### Takeaway
Major funders are now explicitly funding AI-for-math: DARPA expMath (a three-year program run by Patrick Shafto, with 11 TA1 and 2 TA2 teams), NSF plus Simons-supported ICARM at Carnegie Mellon (Avigad, about $6.6M), and the Lean FRO with a large 2026 corporate gift. The Renaissance Philanthropy and XTX Markets AI for Math Fund could not be verified (rate-limited).

### Cited Findings
- DARPA expMath (Exponentiating Mathematics): goal is an AI "co-author" (described as a "super intelligence" collaborator) that proposes and proves useful abstractions. TA1 builds collaborators that decompose proofs into lemmas and auto(in)formalize; TA2 evaluates against professional mathematics (research papers and graduate textbooks). Teams listed on the DARPA page: TA1 at Caltech, CMU, Harvard, Johns Hopkins, MIT, NYU, Princeton, Stanford, UC Berkeley, UCLA, University of Maryland; TA2 at Cornell and UC Irvine. Kickoff March 2026 (Arlington, VA; more than 130 attendees). Solicitation HR001125S0010 and Special Notice DARPA-SN-25-44. PM Patrick Shafto (IPTO). Source: [DARPA expMath page](https://www.darpa.mil/research/programs/expmath-exponential-mathematics) (fetched).
- Date conflict: a search summary says the kickoff was March 2025. The DARPA page says March 2026. The DARPA page is the primary source; prefer it.
- Kickoff presenters (Harmonic, Axiom, Principia Labs, Math Inc., Logical Intelligence) are listed on DARPA's page as presenters, not confirmed performers. Source: same DARPA page.
- ICARM (Institute for Computer-Aided Reasoning in Mathematics), Carnegie Mellon: NSF award 2425401, about $6.6M, PI Jeremy Avigad; announced August 2025; supported by NSF and Simons; described as a three-year pilot (end around 2028); programs include summer schools and workshops. Sources: [NSF award record via ai-analytics](https://api.ai-analytics.org/grant/nsf/2425401); [CMU news, Aug 2025](https://www.cmu.edu/news/stories/archives/2025/august/new-nsf-institute-at-cmu-will-help-mathematicians-harness-ai-and-advance-discoveries) (search summaries).
- Lean FRO: July 2026 gift from Amazon Automated Reasoning, described by the FRO timeline as its largest donation. Three AI projects, including Tau Ceti. Sources: [Lean FRO about](https://lean-lang.org/fro/about/) (search summary).
- Simons Foundation hosted a June 2026 explainer on Lean and verification ("From Trust to Verification"). Source: [Simons Foundation, 23 Jun 2026](https://www.simonsfoundation.org/2026/06/23/from-trust-to-verification-leans-impact-on-mathematics/) (search result only).
- AI for Math Fund (Renaissance Philanthropy and XTX Markets): NOT VERIFIED. One search attempt was rate-limited. Background from memory only: launched to fund AI-for-math tools with an initial pool of roughly $9M. Check the funders' websites for current rounds.

### Inferences
- The funding landscape is shifting from "AI for math as a side topic" to formalization-centered infrastructure (Lean, Mathlib, formal verification), with both government (DARPA) and philanthropic and corporate money behind it.
- The DARPA TA2 role (independent evaluation against graduate-level and research-level benchmarks) mirrors the First Proof benchmark approach, so evaluation norms are being set by funded evaluators, not only by journals.

### Gaps
- AI for Math Fund: current rounds and recipients not verified.
- NSF or EPSRC programs beyond ICARM not verified in this session.
- Major 2026 conferences or workshops that set standards (beyond ICM 2026 and the Leiden Declaration workshop lineage) not verified.
- DARPA expMath performer outputs or awards: not found.

## Education Angle (brief, for Calc_Theory)

### Takeaway
Instructors are moving away from blanket AI bans toward task-based policies, and a 2026 study of more than 31,000 syllabi supports that shift. No calculus-specific 2026 norm was found. A few math departments have drafted AI policies (e.g., University of Colorado math, draft for Fall 2026).

### Cited Findings
- A February 2026 working paper analyzed over 31,000 syllabi (2021-2025) at a large research university; instructors are moving from outright bans toward task-based approaches; faculty attitudes warming to AI. Source: [Berkeley CSHE, node 1819](https://cshe.berkeley.edu/node/1819) (search summary).
- University of Colorado math course page lists an AI policy in draft (Fall 2026). Source: [math.colorado.edu](https://math.colorado.edu/~kearnes/Teaching/Courses/AI.html) (search summary).
- UIC teaching center: a course-wide "No AI" policy is hard to enforce unless assignments are completed in supervised settings. Source: [UIC CATE guide](https://teaching.uic.edu/cate-teaching-guides/digital-learning/creating-ai-policies-for-teaching-and-learning/) (search summary).
- Yeshiva University policy: instructor course policy overrides the university document where they differ. Source: [YU policy PDF](https://www.yu.edu/sites/default/files/inline-files/yu_undergraduate_ai_policy_final.pdf) (search summary).

### Inferences
- For a calculus or analysis course, the defensible pattern from these sources is: AI-permitted for checking, computation and explanation, with assessed work done under supervision or via oral checks, since unsupervised bans are hard to enforce.

### Gaps
- No calculus- or analysis-specific 2026 policy or study found.

## Summary of Changes Over 2025-2026
- Oct 2025: arXiv CS requires peer review for review and position papers (CS only).
- Late 2025: arXiv closed or restricted its review category amid AI flood (single-source secondary; exact date uncertain).
- Jan 2026: arXiv 2601.17036 argues review-paper restriction is insufficient; Erdos open-problem study (arXiv 2601.22401).
- Feb 2026: First Proof first round (not officially graded); 31,000-syllabus study.
- Mar 2026: DARPA expMath kickoff (per DARPA page); Tao at IPAM says models "ready for primetime"; Litt shifts toward expecting AI research parity sooner; Lean-based Mathlib growth.
- May 2026: arXiv one-year ban for unchecked LLM content (reported 20 May 2026).
- Jun 2026: Leiden Declaration (2 June, IMU-endorsed); First Proof second batch (10 June, best 6/10); Erdos wiki last updated with data to 30 June; Simons Lean explainer (23 June).
- Jul 2026: Amazon gift to Lean FRO.
- Aug 2026: Tao ICM essay arXiv 2608.16753 (17 Aug).
- Sep 2026: Anthropic-reported Lean formalization of FLT (secondary-sourced; company claim, verify); Litt essay "A beginning for mathematics" (secondary).

## Open Items for the Report Writer
- Verify directly: AMS journal AI policy (403 blocked), LMS Leiden page (DNS failure), Renaissance/XTX AI for Math Fund, erdosproblems.com policy, MathOverflow policy, Springer/Elsevier/Annals/Acta policies, Gowers and Riehl statements, Tao's blog and Mathstodon, the Anthropic FLT post.
- Treat as single-source or secondary: the Tao ICM blocking-publication rule; the 7-of-10 First Proof tally; the arXiv "November 2025 review closure"; the 63/13 Erdos open-problem counts; the FLT counts and timeline.
