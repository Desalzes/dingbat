# Formal Theorem Proving and AI Proof Automation (state as of 2026-11-17)

Search-based research, about 15 tool calls. Several sources are search-engine snippets, not full fetches; those are flagged. Vendor claims are marked "vendor-claimed". Anything not confirmed is in Gaps.

## Q1. Lean 4, Mathlib, toolchain, and tactics

### Takeaway
Lean 4 is the dominant formal-proof platform in 2026. The latest stable release I could confirm is v4.32.2 (2026-07-28), but the official index I saw was inconsistent about the newest version, and a 4.33.1 (2026-08-21) entry and 4.35.0-rc1 (2026-09-15) RC appeared, so the current stable line as of 2026-11-17 is unconfirmed. Mathlib has roughly 220k theorems on the official stats page (snapshot date not shown).

### Cited Findings
- Lean release index lists 4.27.0 (2026-01-24), 4.28.0 (2026-02-17), 4.29.0 (2026-03-27), 4.30.0 (2026-05-26), 4.31.0 (2026-06-13), 4.32.0 (2026-07-13), 4.32.1 (2026-07-22), 4.32.2 (2026-07-28), 4.33.1 (2026-08-21) (search snippet of [Lean release notes index](https://lean-lang.org/doc/reference/latest/releases/) and [4.32.2 notes](https://lean-lang.org/doc/reference/4.32.2/releases/)). Listings conflict on the newest stable; RCs seen for 4.33.0-rc2 (2026-08-03), 4.34.0 (2026-09-14 per one listing) and 4.35.0-rc1 (2026-09-15) ([4.35.0-rc1 page](https://lean-lang.org/doc/reference/4.35.0-rc1/releases/)).
- The Lean FRO now plans in six-month roadmaps; the current one is Year 4 Part 1, covering Sep 2026 to Feb 2027, with Mathlib scalability as a stated focus ([Lean FRO Year 4 Part 1 roadmap](https://lean-lang.org/fro/roadmap/y4-1)). Search snippet only; I did not read the full page.
- `grind` (SMT-style tactic) shipped in v4.22, August 2025. v4.28.0 added a `+locals` option, and `try?` runs several grind variants in parallel (search snippet of [Lean FRO roadmap page](https://lean-lang.org/fro/roadmap/y4-1) and [Lean Together 2026 slides](https://leodemoura.github.io/files/LeanTogether2026.pdf)). Usage: 2,800+ occurrences in Mathlib (Lean Together 2026 slides) and 4,000+ (April 2026 talk), per the same snippets.
- Official Mathlib stats page: 107,386 definitions, 220,675 theorems, 588 contributors; no snapshot date shown ([Mathlib statistics](https://leanprover-community.github.io/mathlib_stats.html)).
- Network-analysis dashboard for a Feb 2026 commit (534cf0b): 308,129 declarations, 7,563 modules; theorems are 69% of declarations, giving about 212k theorems ([Mathlib network report](https://mathlib-network.pages.dev/)). Dataset with 236,200 theorems and 294,096 declarations, undated ([TheoremGraph, arXiv 2606.25363](https://arxiv.org/pdf/2606.25363), which itself reports 351,397 declarations across v4.27 to v4.29).
- Verification tooling docs: the Lean reference "Validating Proofs" chapter covers Comparator, lean4checker, and related checks ([Lean reference, 4.29.0-rc1](https://lean-lang.org/doc/reference/4.29.0-rc1/ValidatingProofs/)). See Q5.

### Inferences
- A Lean project set up in late 2026 almost certainly uses elan (toolchain manager) plus lake (build tool), with a `lean-toolchain` file pinned to the release matching the Mathlib version, and Mathlib's prebuilt cache (`lake exe cache get`). This is my background knowledge, not verified in this session.
- For Calc_Theory, grind and the Mathlib analysis and measure-theory libraries are the relevant parts, but I could not check their coverage of ODEs or PDEs (see Gaps).

### Gaps
- Could not confirm the latest stable Lean release as of Nov 2026, since the index was inconsistent. Check [lean-lang.org/doc/reference/latest/releases/](https://lean-lang.org/doc/reference/latest/releases/) directly.
- Could not read the VS Code extension, lake, or elan current docs. Not verified.
- Mathlib coverage of real analysis, calculus, measure theory, ODEs, and PDEs: not researched. Check `Mathlib/Analysis/ODE`, `Mathlib/Analysis/Calculus`, `Mathlib/MeasureTheory` directly in the repo.
- Hammer tactics (LeanHammer, duper, lean-auto) and their maintenance status: not researched.
- Aesop, omega, simp variants, polyrith, canonical: not researched in this session.

## Q2. Search and retrieval for Lean

### Takeaway
Loogle is the most clearly maintained (run by the Lean FRO). Moogle, LeanSearch, and LeanExplore have no recent release that I could find, so maintenance status is unconfirmed.

### Cited Findings
- Loogle: hosted by the Lean FRO at [loogle.lean-lang.org](https://loogle.lean-lang.org/), developed by Joachim Breitner (source at nomeata/loogle). The Lean community's learning page describes it as a search tool for Lean and Mathlib definitions and lemmas, usable on the web, via CLI, or through IDE extensions ([Lean community blog: searching for theorems in Mathlib](https://leanprover-community.github.io/blog/posts/searching-for-theorems-in-mathlib)).
- Moogle: LLM-based semantic search for Mathlib by Morph Labs. The Lean community blog calls it somewhat outdated (same blog link as above). Still referenced in LeanSearchClient docs.
- LeanSearch: natural-language search for Mathlib tactics and theorems, credited to the BICMR AI for Mathematics team at PKU (same blog). Still supported by LeanSearchClient.
- LeanExplore: search engine for Lean 4 declarations by Justin Asher, with a website, Python API, and downloadable database for self-hosting ([LeanExplore, arXiv 2506.11085](https://arxiv.org/html/2506.11085v1)).

### Inferences
- The `exact?` / `apply?` tactics are built into Lean/Mathlib, and I believe they remain the in-editor default, but I did not verify this in 2026 sources.

### Gaps
- No release, commit, or announcement found for Moogle, LeanSearch, or LeanExplore in 2026. Check their GitHub repos and the Lean Zulip before depending on them.
- LeanDojo, LeanAgent, and lean-lsp-mcp: not searched. Recommended next check: their GitHub repos for last-commit dates.
- Premise-selection tools beyond these: not researched.

## Q3. Automated provers and their access

### Takeaway
By late 2026, benchmark leadership claims are mostly vendor-reported. The most-cited formal results are Aleph (Logical Intelligence) at 672/672 on PutnamBench (vendor-claimed, Aug 2026), NEAR AI's open agent at 672/672 (vendor-claimed, Sep 2026), AxiomProver at 12/12 on Putnam 2025 (vendor-claimed, Dec 2025), and Seed-Prover (ByteDance, July 2025 paper, 331/657 on PutnamBench). I could not confirm the official leaderboard contents.

### Cited Findings

**Harmonic, Aristotle**
- Aristotle paper (arXiv 2510.01346, submitted 1 Oct 2025): combines Lean proof search, an informal reasoning system, and a geometry solver; reports gold-medal-equivalent performance at IMO 2025 with formal Lean 4 / Mathlib solutions to 5 of 6 problems. Authors count a problem solved only with a complete Lean proof ([arXiv 2510.01346](https://arxiv.org/html/2510.01346v1)).
- Harmonic raised a $120M Series C at a $1.45B valuation, Nov 2025 (secondary source, [implicator.ai](https://www.implicator.ai/ai-cracked-research-math-harmonic-just-priced-the-consequence-at-1-45-billion.md)).
- An Alex Best (Harmonic) talk on Aristotle was listed for January 2026 ([Lean seminar listing](https://researchseminars.org/talk/LT2026/39/)).
- Public access model: not confirmed. The harmonic.fun fetch failed (DNS error), so app, API, and pricing details are Gaps.

**Math Inc, Gauss**
- Gauss completed a Lean formalization of the strong Prime Number Theorem, the challenge Tao and Kontorovich posed in January 2024. Math Inc says the work took three weeks (vendor-claimed). Repository (mirror): 25k+ lines, 1.1k theorems and definitions, complex-analysis infrastructure ([math-inc/strongpnt](https://gh.r-mj.com/math-inc/strongpnt), mirror of the GitHub repo).
- A human community "medium" version reached in July 2025, about 18 months after the challenge (secondary source, Chinese summary).
- Math Inc says a newer model reproduced the PNT result in 2-3 days, and that Gauss autoformalized the 24-dimensional sphere-packing case in about two weeks (vendor-claimed, reported in a Wired-style article as cited by a secondary source).
- Gwern archived a March 2026 Math Inc post on completing the formal proof of higher-dimensional sphere packing ([gwern.net archive](https://gwern.net/doc/math/2026-03-mathinc-completingtheformalproofofhigherdimensionalspherepacking.html)). I did not read the body.
- Caveat: Gauss depends on human-written natural-language blueprint and expert guidance.

**Logical Intelligence, Aleph**
- Vendor-claimed PutnamBench progression: 637/672 (Dec 2025), 668/672 (Jan 2026), 672/672 (Aug 25, 2026), with results sent to PutnamBench authors for verification on Aug 25 ([Aleph Prover blog](https://logicalintelligence.com/blog/aleph-prover-tops-leading-benchmarks), [Aleph solves PutnamBench](https://logicalintelligence.com/blog/aleph-solves-putnambench)).
- Its own comparison table lists Seed-Prover 1.5 at 86% and Apple's Hilbert at 69% (before its newer runs).

**NEAR AI**
- Open-source Lean agent reported 672/672 on PutnamBench at about $111 total cost, announced Sep 6, 2026 (vendor-claimed, [CryptoBriefing](https://cryptobriefing.com/near-ai-lean-agent-putnam-bench-111-dollars/)). Secondary news source; treat cost and scoring as unverified.

**Axiom Math, AxiomProver**
- Solved 12/12 Putnam 2025 problems in Lean; 8 within the exam window, 4 in following days, with asterisks marking post-exam solves. Some reports note a Lean 4.21.0 build ([Axiom research post, Jan 8, 2026](https://axiommath.ai/research/from-seeing-why-to-checking-everything), [Putnam2025 repo on Reservoir](https://reservoir.lean-lang.org/@AxiomMath/Putnam2025)).
- AXLE (Axiom Lean Engine) released publicly on March 5, 2026 ([Axiom AXLE post](https://axiommath.ai/research/releasing-axle)).
- Criticism exists (a Medium critique), not independently verified.

**ByteDance Seed-Prover**
- Paper arXiv 2507.23726 (July 31, 2025; v2 Aug 1, 2025). Lemma-style whole-proof prover with Lean-feedback iteration. Reported: miniF2F 99.6% test, 100% valid (medium inference); PutnamBench 331/657 (prior SOTA 86/657); IMO 2025 5/6; past IMO 121/155 ([arXiv 2507.23726](https://arxiv.org/pdf/2507.23726v1), [ByteDance Seed page](https://seed.bytedance.com/public_papers/seed-prover-deep-and-broad-reasoning-for-automated-theorem-proving)). Code: github.com/ByteDance-Seed/Seed-Prover. Seed-Prover 1.5 and 2.x: numbers only as cited by Aleph; not read directly.
- Figures are self-reported. miniF2F is largely saturated (see Q6 caveat).

**DeepSeek-Prover, Goedel-Prover, Kimina-Prover (open models, all 2025)**
- DeepSeek-Prover-V2 (arXiv 2504.21801, April 2025): 671B model, 88.9% on miniF2F-test at large budget, 82.4% at pass@32 (numbers as cited in the Goedel paper).
- Goedel-Prover-V2 (arXiv 2508.03613, Aug 2025, Princeton): 8B model about 84.6% pass@32 on miniF2F, 90.2% at 8192 samples; self-correction variant 86.7% (8B) per the paper table, with secondary sources quoting 90.4% for 32B ([arXiv 2508.03613](https://arxiv.org/pdf/2508.03613)).
- Kimina-Prover (Moonshot/Numina): 84.0% pass@32 and 87.7% at 1024 samples; 92.2% with test-time RL (size label 70B vs 72B inconsistent in sources). Figures as cited in the Goedel paper.
- No DeepSeek-Prover successor after V2 was confirmed.

### Inferences
- Miniaturized open models (8B) reached near-parity with 671B models on miniF2F in 2025. Competition benchmarks (PutnamBench) moved far more in 2026, and the leading 2026 numbers come from closed, vendor-run systems.
- Open-weights status for Seed-Prover, Aleph, Aristotle, Gauss, and AxiomProver: not confirmed for any 2026 system except where a public repo is cited.

### Gaps
- AlphaProof (DeepMind): not searched in this session. The 2024 Nature paper and its access model are not verified here.
- Kimina-Prover, Goedel-Prover-V2 2026 successors: not checked.
- Aristotle public access (app, API, pricing, waitlist): not confirmed (fetch failed).
- Gauss external availability: not confirmed.
- Whether Aleph's 672/672 and NEAR AI's 672/672 are on the official PutnamBench leaderboard: not verified. The leaderboard page I fetched did not list entries (see Q6).
- Any "newer entrants in 2026" beyond Aleph, NEAR AI, Axiom: not searched.

## Q4. Autoformalization pipelines and blueprint workflows

### Takeaway
Blueprint-style projects (natural-language plan, then Lean) are now the main method for large formalizations. Math Inc's Gauss and similar agents generate much of the Lean from human-written blueprints. The Equational Theories Project (ETP) is the best-documented completed collaborative project, but it used little AI.

### Cited Findings
- ETP finished its main goal on 14 April 2025: determined all implications among 4,694 magma equational laws (22,028,942 ordered pairs), each proof or refutation formalized in Lean (search snippet from [ETP, arXiv 2512.07087v2](https://arxiv.org/html/2512.07087v2)). Preprint December 2025.
- Terence Tao wrote that modern AI tools did not play a major role in ETP because most work was done in 2024 and older automated provers handled most implications (search snippet, original post not fetched). Tao began a blueprint chapter on "hard implications" (same snippet source).
- The Gauss PNT project used human-written blueprint and expert guidance (see Q3).

### Inferences
- In late 2026, "AI does the Lean, humans write the blueprint and check critical lemmas" is the common division of labor for large projects.

### Gaps
- FLT (Fermat's Last Theorem) formalization progress, PFR, and sphere-packing (human or AI) progress: searched once, nothing returned. Check the Lean community site and project blueprints directly.
- leanblueprint tool status: not searched.

## Q5. Other proof assistants

### Takeaway
Lean is the most active platform for AI proving work. Rocq (formerly Coq) and Isabelle remain active and maintained, with release cadence intact in 2026. Agda, Metamath, and HOL Light were not researched.

### Cited Findings
- Rocq Prover 9.2.0 released March 27, 2026 (changelog dated 2026-03-30; 486 merged PRs, 80 issues closed) ([Rocq 9.2.0 changelog](https://rocq-prover.org/changelog/2026-03-30-rocq-9.2.0)). Rocq 9.1 was released September 15, 2025 ([Rocq 9.1 changelog](https://rocq-prover.org/changelog/2025-09-15-rocq-9.1)). A Rocq Platform release mentioning Rocq 9.1 appeared in July 2026 ([Rocq discourse](https://discourse.rocq-prover.org/t/rocq-platform-release-2026-07-0-with-rocq-9-1/3079)).
- Isabelle: Isabelle2025-2 (January 2026) listed as current in one search snippet; Sledgehammer is Isabelle's hammer and gets improvements in that release notes list ([Isabelle homepage](https://isabelle.in.tum.de/)).
- Sledgehammer is not part of Rocq; no source linked the two.
- PutnamBench's total counts (see Q6) show Isabelle (640 problems) and Coq (412 or 417, inconsistent) as benchmark targets, but few results in those languages.

### Inferences
- For AI-driven proof automation in late 2026, Lean has the most tooling and the most benchmark attention. Isabelle is the main alternative for hammer-style automation.

### Gaps
- Agda, Metamath, HOL Light: not researched.
- Relative AI-prover capability on Isabelle or Rocq in 2026: not researched.

## Q6. Verification standards and exploits

### Takeaway
"Formally verified" in 2026 means: the Lean kernel accepts the proof, no `sorry`, the statement is the intended one (semantic check, which is the weak point), and axioms are restricted (`#print axioms`). `native_decide` is the main trust gap. Comparator is the strictest checker, and lean4checker and SafeVerify are weaker. Community reports describe kernel-level exploits that fooled lean4checker and SafeVerify.

### Cited Findings
- The Lean reference "Validating Proofs" chapter describes Comparator as a trusted checker that runs builds in a sandbox and checks against a conservative axiom set. It describes lean4checker as reading `.olean` files without validating their format, so crafted invalid files can fool it; the docs recommend it mainly as extra protection and a deterrent ([Lean reference, 4.29.0-rc1](https://lean-lang.org/doc/reference/4.29.0-rc1/ValidatingProofs/); search snippet only).
- `native_decide` expands the trusted base beyond the kernel via the `Lean.ofReduceBool` axiom; known native-codegen and `implemented_by` bugs have produced proofs of False (2026 arXiv paper cited in a search snippet, paper not read in full).
- Zulip reports: a Comparator run caught a kernel-level exploit that fooled lean4checker and SafeVerify, because Comparator exports the environment to a string and reparses it (community report, [Zulip SafeVerify thread](https://leanprover-community.github.io/archive/stream/270676-lean4/topic/SafeVerify-passing.20kernel.20soundness.20exploit.html)). SafeVerify reports an error when `native_decide` appears; some uses are benign (for example, finite gcd facts).
- LeanParanoia: newer tool combining dependency analysis with lean4checker replay, flags `Lean.ofReduceBool` (search snippet, [reservoir listing](https://reservoir.lean-lang.org/@oOo0oOo/paranoia)).
- "Faults in Our Formal Benchmarking" (arXiv 2606.29493): dataset defects and evaluation failures in Lean theorem-proving benchmarks (title and existence confirmed by search; contents not read).

### Inferences
- A sorry-free, `#print axioms`-clean proof can still prove the wrong statement. A third-party blog makes this point; treat as a critique, not a finding.
- Any AI-prover claim should be checked with Comparator or equivalent, and with the statement read by a human.

### Gaps
- Exact list of known AI-prover exploits and whether any specific 2026 system was caught: not verified beyond the community reports above.
- Current Comparator repo, version, and install steps: not verified.
- PutnamBench leaderboard: the site ([trishullab.github.io/PutnamBench](https://trishullab.github.io/PutnamBench/)) returned no leaderboard entries and no date. It lists 1724 total problems (672 Lean, 640 Isabelle, 412 Coq, with 417 Coq in another place on the same page) and a BibTeX year of 2024. The leaderboard is a separate page not reached in this session.
- miniF2F-v2 caveat: a revised harder version (arXiv 2511.03108, "miniF2F-Lean Revisited") shows lower accuracy for all provers, e.g. Goedel-V2 74.2% on v2 versus 82.0% on v1-test. Strongly suggests miniF2F v1 is saturated.

## Calc_Theory relevance (summary)
- Use Lean 4 with Mathlib for analysis work; Mathlib is the main library with calculus and measure theory. ODE/PDE coverage not verified.
- Search: Loogle first (maintained by Lean FRO); other search tools need a maintenance check.
- AI provers: 2026 claims are mostly vendor-reported; no public access path confirmed for the top systems. Open 2025 models (Goedel-Prover-V2 8B, DeepSeek-Prover-V2, Kimina-Prover) are the verifiable open options.
- Verification: run `#print axioms` and avoid `native_decide` for anything you intend to trust. Use Comparator for adversarial checking.

## Priority gaps for a follow-up search
1. Latest stable Lean release and Mathlib analysis/ODE/PDE coverage (repo check).
2. Aristotle public access and pricing; Gauss availability.
3. Official PutnamBench leaderboard entries and verification status.
4. AlphaProof access; 2026 successors to DeepSeek-Prover, Goedel, Kimina.
5. Maintenance status of LeanDojo, LeanHammer, lean-lsp-mcp, Moogle, LeanSearch, LeanExplore (GitHub last-commit dates).
6. FLT and sphere-packing formalization status in 2026.
