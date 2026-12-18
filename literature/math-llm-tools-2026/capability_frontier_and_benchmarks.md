# AI in mathematics: capability frontier and benchmarks, as of November 2026

Research date: 2026-11-17. Source quality is marked on each claim: [primary] means I read the page itself, [secondary] means an aggregator or news report of it, [vendor] means the lab's own claim, [independent] means checked by someone outside the lab. Several headline numbers below conflict across sources; those conflicts are flagged, not resolved.

## Key Question 1: Benchmarks, top scores, saturation and contamination

### Takeaway
Competition-style and proof benchmarks are near saturation for the strongest models (MathArena USAMO 2026 about 95 to 98%, PutnamBench reportedly near 100% for Lean provers, FrontierMath Tier 4 reportedly saturated at the top, per secondary reports). Tiers 1-3 current scores and a per-subject HLE math score could not be verified. Treat any single top score as a snapshot from one aggregator until checked on the source leaderboard.

### Cited Findings

**FrontierMath (Epoch AI)**
- Tier 4 first record, 2026-01-23: GPT-5.2 Pro, run manually by Epoch on the ChatGPT website, solved 15 of 48 Tier 4 problems (31%), up from a previous high of 19%. Pass@any-model across all Tier 4 problems ever solved: 17 of 48 (35%). OpenAI has exclusive access to 28 Tier 4 problems; Epoch holds out 20. GPT-5.2 Pro solved 5 of 28 non-held-out problems (18%) and 10 of 20 held-out (50%); Epoch says this shows no evidence of overfitting. [primary] https://epochai.substack.com/p/new-record-on-frontiermath-tier-4 (Epoch-run)
- Epoch's hub page lists FrontierMath (general) as "Epoch-administered, using a custom Inspect implementation," with the top model and score not shown on the page as fetched. Epoch's "FrontierMath Erdos" benchmark launched 2026-09-03; the page says GPT-6.1 Sol leads with 3 of 68 problems (4%) "so far." Epoch's Capabilities Index (not math-specific) lists Claude Fable 5.2 as a record as of 2026-11-09. Also on the hub: MATH Level 5 is described by Epoch as "now reaching saturation," with contamination concerns from fine-tuning on overlapping math content. [primary] https://epoch.ai/benchmarks
- FrontierMath v2 / Tier 4 v2 (aggregators, conflicting): BenchLM lists GPT-6.1 Sol at 100.0%, GPT-6 Astra at 97.6%, Claude Opus 5.5 at 95.0% (page dated 2026-10-29 per search snippet). llm-stats lists GPT-5.6 Sol at 0.830 across 3 evaluated models, last updated July 2026. [secondary] https://benchlm.ai/benchmarks/frontierMathV2Tier4 ; https://llm-stats.com/benchmarks/frontiermath-tier-4-v2. One secondary report says Epoch concluded Tier 4 is saturated and that OpenAI's own announced score is 97.6%. I could not open an Epoch page confirming that. [secondary, unverified]
- v2 set (per secondary report): a private expansion of 43 research-level problems, released 2026-06-12, correcting 12 Tier 4 problems and removing 7. v1 and v2 scores are not directly comparable. [secondary]
- Google DeepMind's "AI co-mathematician" is reported at 48% on FrontierMath Tier 4. Self-reported and unverified. [secondary, vendor]
- Tiers 1-3 current top scores: not found. GAP.

**Humanity's Last Exam (HLE)**
- No per-subject math score for HLE was found. GAP. Aggregator snapshots (not verified against lastexam.ai): text-only with tools, DeepSeek-V4-Pro-0813 at 60.0% and GPT-6 Astra at 57.2%; full multimodal with tools, DeepSeek-V4.1-Flash at 63.9%. BenchLM states that by July 2026 fifteen models were above 50%, top tool-assisted score 64.7. HLE-Verified (cleaned set), table dated 2026-09-02: Gemini 3.8 Flash at 54.9%. HLE-Diamond (500 reasoning and 500 knowledge questions, not math-only), release 2026-09-22. [secondary] https://benchlm.ai/benchmarks/hle-diamond ; https://llm-stats.com/benchmarks/humanity's-last-exam-(with-tools,-text-only) ; official site https://lastexam.ai (not opened)

**MathArena (ETH Zurich / SRI Lab)**
- MathArena now covers proof-based competitions, research-level arXiv problems, and Lean formal proof generation. Platform paper reported as arXiv 2605.00674 (May 2026); I did not open the paper. Reported: GPT-5.5 at 98% on the 2026 USAMO and 74% on research-level questions. [secondary] https://icml.cc/virtual/2026/82577 (ICML 2026 listing for the platform paper)
- USAMO 2026 (6 problems): reported GPT-5.4 at 95%. The grading protocol is an LLM jury (GPT-5.4, Gemini-3.1-Pro, Opus-4.6), taking the minimum score when judges agree closely, with every solution also reviewed by hand. The original USAMO 2025 results had top models (Gemini-2.5-Pro, o3, o4-mini) below 25%. [primary, page title] https://matharena.ai/usamo/ (title and summary seen in search; body not fetched)
- Putnam 2025 on MathArena: see Key Question 2.

**PutnamBench (Lean formal proving, 672 problems)**
- Official leaderboard https://trishullab.github.io/PutnamBench could not be opened. Aggregator snapshot (benchmarklist, older): Aleph at 668 solved, dated 2026-05-27.
- Logical Intelligence (Aleph): claims all 672 solved, first place as of 2026-08-25, with results submitted to the PutnamBench authors for verification on 2026-08-25. [vendor, verification unconfirmed] https://logicalintelligence.com/blog/aleph-solves-putnambench
- NEAR AI: reported an open-source Lean agent solved all 672 for about $111, announced 2026-09-06. [secondary, single source, vendor] https://cryptobriefing.com/near-ai-lean-agent-putnam-bench-111-dollars/
- Meta FAIR "h1" (thin Lean 4 harness, GPT-5.5): reported 670 of 672. [secondary] https://aiweekly.co/alerts/meta-fair-h1-solves-670672-putnam-beats-alphaproof-nexus
- Inference: PutnamBench is effectively saturated for top provers. Lean-verified solutions are checked by the Lean kernel, but statement fidelity to the original problem is a separate question (see Key Question 3, Lean caveats).

**miniF2F**: not researched. GAP.

**ProofBench / proof-grading benchmarks**: QEDBench (272 expert-curated university-level proof problems, more than 1,300 AI-generated proofs, seven AI judges, five solvers, over 1,000 expert hours) is a 2026 proof-grading benchmark measuring LLM judge leniency. Preprint arXiv 2602.20629 (Feb 2026, v2 March 2026); listed as an ICML 2026 poster. [primary-ish, from search snippets] https://arxiv.org/abs/2602.20629 . ProofBench as such: not found. GAP.

**First Proof (research-level lemma challenge, 11 mathematicians)** [primary] https://1stproof.org
- Batch 1: problems released 2026-02-05; solutions 2026-02-13. Anyone could run their preferred model; outcomes were never formally validated.
- Batch 2: announced 2026-03-14; results published 2026-06-10. Secondary reports: six to seven of 10 problems answered essentially correctly by at least one AI; the best model got about six or seven basically right; no model matched a top human mathematician by one report. Graders: a panel of experts (the site says graduate students and postdocs were paid by industry donations, not named).
- Community experiment weeks: 2026-06-17 and 2026-07-01 starts.
- Batch 3: announced 2026-08-25; results published 2026-10-14.
- Round problem counts and per-model scores are on the results pages, which I did not fetch. GAP for exact scores. One secondary report (Scientific American, "AI scores a C-minus on its hardest math test yet") is the source for the grade framing, not verified.

**Recent-research benchmarks (2026)**: FrontierMath Erdos (Epoch, 2026-09-03, see above); First Proof (above); MathArena research-level set (above). Contamination: Epoch and MathArena both state that they use uncontaminated or held-out sets; FrontierMath Tier 4 holdout is 20 of 48 problems (Epoch).

### Inferences
- The benchmarks that still separate top models are the newest ones (FrontierMath Erdos at about 4%, First Proof batch 3, research-level arXiv sets). Competition-style sets are saturated.
- Scores on FrontierMath v2 and Tier 4 cannot be compared with the Tier 4 v1 record of January 2026 without adjusting for the problem-set change.

### Gaps
- Current official FrontierMath Tier 1-3 top scores: not found.
- Official Epoch Tier 4 v2 leaderboard: not opened. The 100% figure from BenchLM and the saturation claim are unverified.
- HLE math-subset score: not found.
- miniF2F and ProofBench current status: not researched.
- PutnamBench official leaderboard: not opened.

## Key Question 2: Competitions (IMO 2025, IMO 2026, Putnam 2025, others)

### Takeaway
IMO 2025 gold-level AI results (Google DeepMind officially certified; OpenAI self-reported) are established. IMO 2026 (67th IMO, Shanghai, exam days 2026-07-15 and 16) has an official 42/42 AI score for two systems per AFP reporting, while several other 42/42 claims are self-graded by Claude-based graders. Putnam 2025: the AXIOM 12/12 claim is vendor-reported and conflicts with the MathArena/Putnam organizer grading report; no official AI perfect score on Putnam 2025 is confirmed in what I read.

### Cited Findings

**IMO 2025**
- Google DeepMind's advanced Gemini with Deep Think: 35 of 42 (five of six problems), gold-level; IMO officially certified the result (per IMO president Gregor Dolinar, as reported). Natural language, within the 4.5-hour limit; three former IMO medalists graded. [independent/official, as reported] https://www.tweaktown.com/news/106536/googles-gemini-deep-think-ai-wins-gold-at-the-international-mathematical-olympiad/index.html ; https://www.neowin.net/news/googles-gemini-matches-openai-securing-gold-medal-standard-at-math-olympiad
- OpenAI reported gold-level performance the same year; IMO did not officially certify it (per the same reporting). [vendor] same sources.

**IMO 2026**
- The 67th IMO, Shanghai, exam papers July 15-16, 2026. Of 666 human contestants, 7 scored 42/42. [secondary, citing AFP 2026-07-23] https://www.digitalapplied.com/blog/imo-2026-perfect-scores-ai-benchmark-saturation
- Officially IMO-graded 42/42 AI results: Huawei Celia and Xiaohongshu (RedNote) dots-note-3.0; the article says problems were released only after humans finished, time-limited, no human intervention. [secondary, citing AFP] https://www.digitalapplied.com/blog/imo-2026-perfect-scores-ai-benchmark-saturation ; search also cites https://techcentral.co.za/ai-gold-at-international-maths-olympiad/267117/ and https://www.36kr.com/p/3907377789719938 (Chinese-language coverage, not read)
- Self-administered 42/42 claims, graded by Claude-based agents (not IMO officials): Claude Fable 5 (42/42 first pass); GPT-5.6 Sol (39 then 42 after repair rounds); Kimi K3 (36 then 42 after repair rounds). Axiom Math AxiomProver: 42/42 with Lean 4 proofs, no evidence of official sign-off. Source: Deedy Das's repo, whose README says "Graders are Claude-based agents, not human medalists; treat scores as strong but not authoritative." [self-reported] https://github.com/deedy/imo-2026 (cited by the digitalapplied article; not opened)
- NVIDIA Nemotron 3 Ultra: 30 of 42, IMO-graded, above the reported 29-point gold threshold. [secondary]
- A Cline blog post reports that a DeepSeek V4 Flash run reached gold for about 12 cents across eight models with blind grading. Small self-run test. [secondary, vendor-like] https://cline.bot/blog/deepseek-wins-imo-gold-on-12-cents
- Google DeepMind 2026 IMO result: I found no reliable report. Some pages label the 2025 Gemini result as 2026. GAP.
- OpenAI 2026 IMO official result: not found. The digitalapplied article states no official announcement from Anthropic or OpenAI as of its publication (July 23, 2026).

**Putnam 2025 (exam December 2025, the 86th competition)**
- MathArena's Putnam 2025 evaluation was graded by the Putnam organizers: MathArena submitted anonymized PDFs; AI solutions were graded in a second round for top-scoring solutions, using the same rubrics and graders as humans. Reported scores (article dated 2026-02-26): DeepSeek-v3.2-Speciale agent 85.83% (about 103/120); Gemini Deep Think 3 83.33% (about 100); GPT-5-Pro 77.5% (about 93); Gemini-3-Pro non-agentic 75.83% (91); GPT-5.1 48.33%. [primary] https://matharena.ai/putnam/ (the fetched article; the page the search returned is the same)
- The same article says no system was reported to have a perfect score on Putnam 2025 at that time. AxiomMath: solved 9 of 12 in Lean during the competition weekend (per its X post); later results "even stronger," no figures given.
- Axiom Math (AxiomProver, Lean-based): company claims 12/12 (120/120), with 8 solved during the exam window and 4 in the following days, all 12 proofs released on GitHub with per-problem generation time and token count. Company says the problems arrived section by section from a proctor. Sources differ on the in-exam count (8 vs 9). Company profile, investor materials and secondary coverage repeat the 12/12 figure. [vendor] https://wal.sh/research/axiomprover-2026/ (secondary summary; primary Axiom research page https://axiommath.ai/research/from-seeing-why-to-checking-everything is dated January 8, 2026 and was not read for this point)
- Numina-Lean-Agent: described as a perfect score using GPT-5.2 (not available at the time of MathArena's own run); no official grading details. [secondary, vendor]
- Conflict: the MathArena/organizer account and the Axiom 12/12 claim cannot both be the full picture for official grading. The 12/12 figure has no independent confirmation from the Putnam organizers in what I read.

**Other 2026 competition milestones**: USAMO 2026 (MathArena, above). Not researched further. GAP.

### Inferences
- IMO 2026 suggests the official, organizer-graded bar is now met by at least two systems. Self-graded or LLM-graded 42/42 claims should be ranked below the official ones.
- Putnam 2025 is a case where the vendor claim (12/12, Lean) and the organizer-graded evaluation (no perfect score reported, top non-Lean system about 103/120) diverge. Verify before citing either.

### Gaps
- Official IMO 2026 AI results list: not opened (imo2026 site not fetched).
- Official Putnam 2025 result list from the Mathematical Association of America: not fetched.
- Whether Axiom's Putnam 12/12 was submitted to organizers: not found.

## Key Question 3: Research-level results produced or assisted by AI (2025-2026)

### Takeaway
Three tiers of evidence: (a) Erdős problems: many "solved" entries were literature rediscovery, but a smaller set are genuine new AI-assisted or AI-autonomous proofs; (b) AlphaEvolve gave small verified-by-construction bound improvements; (c) OpenAI's 2026 releases (unit-distance disproof in May, and the openai/math repository in October) are the largest claims and have mixed verification status. Lean formalization covers a minority to about half of OpenAI's manuscripts, with conflicting counts.

### Cited Findings

**Erdős problems**
- Scientific American (Feb 2026, via secondary): AI tools helped move about 100 Erdős problems to "solved" since October 2025, mostly by literature search. TechCrunch (Jan 2026): 15 problems moved from "open" to "solved" since Christmas, 11 crediting AI. Tao's GitHub wiki counted eight problems where AI made meaningful autonomous progress (per secondary). [secondary] https://www.techcrunch.com/2026/01/14/ai-models-are-starting-to-crack-high-level-math-problems/
- Literature rediscovery controversy: late-2025 OpenAI-linked claims turned out to be already-published results; Tao and Thomas Bloom clarified this (per Heise). [secondary] https://heise.de/-11276442
- Problem #728: Tao called it a near-autonomous solution not reproduced in the literature (per Gigazine). [secondary] https://gigazine.net/gsc_news/en/20260114-gpt-5-2-pro-solved-erdos-problem
- Problem #1196: an amateur (Liam Price) reportedly solved it with one prompt to GPT-5.4 Pro; Physics World (May 2026) describes it as a problem humans had worked on for about 60 years. [secondary] https://physicsworld.com/?p=128449
- Google DeepMind's Aletheia (Gemini Deep Think agent), arXiv paper Feb 2026, run on about 700 open problems in Bloom's database; its verifier narrowed to 212 possibly correct responses; lists autonomous resolutions of problems 652 and 1051; authors followed Tao's advice to emphasize figures for transparency. [primary per search snippet] https://arxiv.org/abs/2601.22401 (not fetched in full)
- Tao's caution: survivor bias, since only successes are reported. Bloom: still no evidence AI generates ideas humans could not. [secondary]
- Official erdosproblems.com counts and Tao's wiki: not fetched. Counts above conflict by source and date. GAP for a single authoritative count.

**AlphaEvolve (Google DeepMind)**
- Background paper arXiv 2511.02864 (Nov 2025; Georgiev, Gómez-Serrano, Tao, Wagner): tested on 67 problems across analysis, combinatorics, geometry, number theory. [primary] https://arxiv.org/abs/2511.02864
- Matrix multiplication exponent: paper dated 2026-08-17 reports omega < 2.371177, down from omega < 2.371339, with AlphaEvolve as a final refinement step. Gain at the fifth decimal place. [secondary] https://aiweekly.co/alerts/alphaevolve-helps-push-matrix-multiplication-to-2371177 (arXiv note not opened)
- Ramsey numbers R(s,t): a March 14, 2026 report of new lower bounds from AlphaEvolve; primary source not found. [secondary, unverified]
- Erdős minimum overlap upper bound: from about 0.380927 to 0.380924, with a new step-function construction; the record had stood since 2016. [secondary]
- Production-results milestone dated 2026-04-21: no details. [vendor-style, thin]

**OpenAI 2026 math releases**
- Unit-distance conjecture disproof: OpenAI announced 2026-05-20 that a model disproved a central conjecture in discrete geometry (Erdos unit-distance question, lower bound n^(1+delta) for infinitely many n); companion paper by Alon, Bloom, Gowers, Litt, Sawin, Shankar, Tsimerman, Wang, Wood (human-digested proof). [vendor announcement; companion paper reported as independent; not opened] (source per the skill file; verify on arXiv before citing)
- The openai/math repository: released 2026-10-06 per search coverage (the GitHub page as fetched gives no date). The live page (fetched 2026-11-17) says "721 manuscripts organized into 373 families," and "~42% top-line results formalized," and "not all have accompanying Lean formalizations." Search-based coverage says 722 manuscripts in 372 families. Decrypt says only 162 of 722 papers have a computer-checked main result. [primary GitHub page; secondary press] https://github.com/openai/math ; https://decrypt.co/380366 ; https://www.developersdigest.tech/blog/openai-math-repo-lean-proofs-what-they-verify-2026
- Headline claimed results (per the repository): quasi-Riemann hypothesis for Dirichlet L-functions (Re s > 7/8 zero-free, Lean-linked; not the Riemann hypothesis); BSD results for some curves and twists (no Lean link); Hilbert's tenth problem over Q resolved negatively (no Lean link); Unique Games Conjecture (Lean); matrix multiplication exponent at most 9/4 (Lean); faster integer multiplication with tiny exponents (no Lean link). [vendor] Several "headline" lists differ between press and repository; use the repository.
- OpenAI's own caveats (repository): "different stages of verification"; "some of the unformalized results could have issues"; "best understood as a form of raw research data, rather than polished academic papers"; OpenAI defers to the math community on credit and precedence.
- Lean formalization is about the scope of each file, not necessarily the whole paper. The repository's Comparator challenges provide reference statements for checking statement fidelity.
- Independent verification of openai/math families by outside mathematicians: not found beyond the repository's own notes. GAP.

**Google DeepMind and Anthropic other claims**: AlphaEvolve and Aletheia above. Anthropic math research claims: not found in my sources (the post-cutoff skill cites an August-September 2026 Lean-verified blow-up result by Buckmaster and Alpöge, Anthropic; secondary only, unverified). GAP.

**Post-cutoff skill (local, starting point only)**: The local skill post-cutoff-math-breakthroughs lists nine 2025-2026 results (Kakeya 3D, Hilbert's sixth, Mizohata-Takeuchi, unknotting additivity, Rupert/Noperthedron, cubic fourfold, Talagrand, unit-distance, real sum-product), with a per-item judgment that almost all were not LLM-solvable end-to-end as of their cutoffs. It also summarizes the openai/math release with counts 722/372 and 235 Lean-linked families (the Lean count differs from the live repository page's "~42%" and 162-paper catalogue). Those counts should be treated as conflicting, not authoritative. I did not re-verify the nine items individually.

### Inferences
- Lean-verified results are checkable for statement-to-kernel correctness; the bottleneck is now human checking of statement fidelity, referee time, and comprehension (per the skill file's framing, which matches the primary repository caveats).
- AI contributions to Erdős problems are concentrated in literature search and in a handful of problems with short proofs; the autonomous share is small relative to the 100 "solved" count.

### Gaps
- Current official erdosproblems.com AI-credit statistics: not fetched.
- Verified independent confirmation of the openai/math families: none found.
- Google DeepMind 2026 AlphaEvolve primary papers (matrix multiplication, Ramsey): not opened.
- Anthropic math result verification: not found.

## Key Question 4: Strongest frontier models for math (November 2026) and head-to-head evidence

### Takeaway
Named leaders vary by source. The strongest evidence I found: GPT-6.1 Sol leads FrontierMath Erdos (Epoch, 3 of 68), GPT-6 Astra and GPT-6.1 Sol lead aggregator FrontierMath v2 Tier 4 tables, Claude Fable 5 reportedly reached 42/42 on IMO 2026 under Claude-agent grading, and GPT-5.5 led MathArena research-level questions (74%). No single independent head-to-head across all models was found. Treat leadership claims as vendor- or aggregator-dependent.

### Cited Findings
- FrontierMath Erdos (Epoch, launched 2026-09-03): GPT-6.1 Sol leads with 3 of 68 (4%), "so far." [primary] https://epoch.ai/benchmarks
- Epoch Capabilities Index (composite): Claude Fable 5.2 reported as a record as of 2026-11-09. [primary] https://epoch.ai/benchmarks
- FrontierMath v2 Tier 4 aggregator table (2026-10-29): GPT-6.1 Sol 100%; GPT-6 Astra 97.6%; Claude Opus 5.5 95%. [secondary, unverified] https://benchlm.ai/benchmarks/frontierMathV2Tier4
- HLE text-only with tools (aggregator): DeepSeek-V4-Pro-0813 60.0%; GPT-6 Astra 57.2%. [secondary] https://benchlm.ai/benchmarks/hle-diamond (aggregator; check lastexam.ai)
- MathArena USAMO 2026: GPT-5.4 at 95% (reported); GPT-5.5 at 98% (reported, in the platform paper summary). [secondary]
- MathArena research-level questions: GPT-5.5 at 74%. [secondary]
- IMO 2026 self-graded: Claude Fable 5 42/42 first pass; GPT-5.6 Sol 42/42 after repairs; Kimi K3 42/42 after repairs. [self-reported, Claude-agent grading] https://github.com/deedy/imo-2026 (cited by digitalapplied; not opened)
- Putnam 2025 organizer-graded (Feb 2026 article): DeepSeek-v3.2-Speciale agent (about 103/120) and Gemini Deep Think 3 (about 100) led; GPT-5-Pro about 93. [primary-ish, fetched article] https://matharena.ai/putnam/ ,  these are older models; the article predates the 2026 releases.
- Lean provers: Axiom (AxiomProver), Logical Intelligence (Aleph), NEAR AI agent, Meta FAIR h1 (GPT-5.5 harness) claim near-complete PutnamBench. [vendor/secondary]

### Inferences
- Models named as leaders in 2026 sources include GPT-5.5, GPT-5.6 Sol, GPT-6 Astra, GPT-6.1 Sol, Claude Fable 5 / 5.2, Claude Opus 5.5, Gemini Deep Think 3, Gemini 3.8 Flash (HLE-Verified), DeepSeek V4 variants, Kimi K3, Qwen not checked. Model names come from aggregators and need checking against vendor release notes.
- No head-to-head under a shared protocol (same scaffold, same grading, same time budget) was found for Gemini Deep Think vs GPT-6-class vs Claude on the same set.

### Gaps
- Qwen and Grok math results for late 2026: not researched.
- A controlled head-to-head: not found.
- Official model names and release dates for GPT-6 family and Claude Fable 5: not verified against vendor pages.

## Key Question 5: Known weaknesses (hallucinated proofs, overconfidence, citation fabrication, long proofs, LLM judge reliability)

### Takeaway
The documented failure modes are: LLM judges that pass flawed proofs at high rates; self-graded results inflating scores; literature rediscovery presented as discovery; and statements that a Lean proof does not match. Hallucinated-proof rates for the newest models were not quantified in sources I read.

### Cited Findings
- QEDBench (arXiv 2602.20629, Feb 2026, ICML 2026): an "Alignment Gap" where LLM judges pass flawed proofs at high rates; Llama 4 Maverick had a 74.8% false-positive leniency rate (most extreme figure); frontier evaluators such as Claude Opus 4.5 inflate scores by up to +0.18; stricter rubrics do not fully fix it. [primary-ish, from abstract and search snippets] https://arxiv.org/abs/2602.20629
- MathArena USAMO 2026 practice: replaced single judge with a jury and took the minimum score when judges agreed closely, because LLM judges tend to be overly generous; every solution also hand-reviewed. [secondary, from search snippet of matharena.ai/usamo]
- Self-graded IMO 2026 claims rest on Claude-based graders: the repository itself warns they are "not authoritative." [self-reported]
- Erdős "solved" counts: literature rediscovery (late 2025 OpenAI claims, Tao and Bloom clarified). [secondary]
- Survivor bias in reported successes (Tao). [secondary]
- openai/math caveats: unformalized results "could have issues"; mixed verification stages; Lean scope narrower than paper in some families (family 003 example, per the skill file's reading of the repository; not independently checked). [primary GitHub README, secondary for the family 003 example]
- Lean statement fidelity: Lean checks proof against formal statement, not against the paper's intent. Repository's Comparator challenges address this. [primary, per repository per skill file]
- Long proofs: no specific 2026 measurement found. GAP.
- Citation fabrication: not researched in any source. GAP.

### Inferences
- LLM judges are not reliable as the sole grader for proof benchmarks. Use human expert grading, jury-of-judges with minimum-score rules, or formal checking.
- Self-reported scores with model-graded rubrics should not be compared with organizer-graded results.

### Gaps
- Hallucinated-proof rate for frontier models in 2026: no quantified source found.
- Citation fabrication: not researched.
- Long-proof failure measurements: not found.

## Source conflicts and verification flags (summary)

- openai/math counts: 722 manuscripts / 372 families (press, skill file) vs 721 / 373 (live GitHub page fetched 2026-11-17). Lean-linked families: 235 (skill file) vs "~42% top-line" (GitHub) vs 162 papers (Decrypt; GitHub catalogue). Use the live repository for current counts.
- Putnam 2025 Axiom: 12/12 (vendor) vs 9/12 during the weekend (Axiom X post, per organizer-graded article) vs no perfect score reported (organizer-graded article). Organizer grading does not show Axiom's 12/12.
- FrontierMath Tier 4 v2: BenchLM 100% for GPT-6.1 Sol vs llm-stats 0.830 for GPT-5.6 Sol; neither is an Epoch-run leaderboard that I could open.
- IMO 2026 official 42/42: AFP-reported via digitalapplied; not checked on imo2026.com.
- The Erdős "solved" count varies from about 15 to about 100 by source and date.
- Local skill "post-cutoff-math-breakthroughs": reference only; its claims about openai/math counts conflict with the live repository.

## Items not done (for the report writer)
- miniF2F, ProofBench (as named), HLE math subset, FrontierMath Tiers 1-3 current scores.
- Official Epoch FrontierMath leaderboard, MathArena live leaderboard, PutnamBench official leaderboard, IMO 2026 official site, erdosproblems.com, Tao's wiki.
- Qwen, Grok, DeepSeek math results beyond aggregators.
- Verification status of the August 2026 OpenAI Astra results and the September 2026 Navier-Stokes claim (secondary reports only; not checked against primary sources).
