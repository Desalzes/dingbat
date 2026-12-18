# Computational, Literature and Writing Tools for a Mathematician's Workflow (state as of November 2026)

Scope: the non-formal-proof side of the toolchain. Searches were run 2026-11-17. Items marked "background, unverified" come from prior knowledge and were not confirmed by a source in this session. Items marked "secondary" rely on blogs or aggregators rather than the vendor page.

## Computer algebra and symbolic tools

### Takeaway
Mathematica/Wolfram Language 15 (June 2026) and Maple 2026 both ship built-in AI assistants and MCP-style hooks, with official vendor integrations. SymPy and SageMath remain open-source and have no vendor AI layer found in this search. Newest SymPy release found is 1.14.0 (April 2025); SageMath 10.8 (December 2025) is the newest Sage release found.

### Cited Findings
- SymPy 1.14.0 final was announced on the SymPy mailing list; the Zenodo record is dated April 27, 2025 - [SymPy 1.14.0 final released](https://groups.google.com/g/sympy/c/RDrd-Mv-Obc); [Zenodo record](https://zenodo.org/records/15292153). No SymPy 1.15 or other 2026 release was found in search; packaging trackers still list 1.14.0 - [Debian tracker](https://tracker.debian.org/pkg/sympy). Caveat: one search could not rule out a release after the index date.
- mpmath 1.4.0 was announced on the SymPy mailing list, reported as February 2026 (secondary, date from search summary) - [mpmath 1.4.0 released](https://groups.google.com/g/sympy/c/qRdOIuOSohg).
- SageMath 10.8 final was reported as released December 18, 2025 (secondary date from search summary), following 10.8.beta series in Aug-Nov 2025 and 10.8.rc0 on Dec 2, 2025 - [Sage 10.8 release announcement](https://groups.google.com/g/sage-release/c/7GPPTuTR2J8); [changelog](https://www.sagemath.org/changelogs/sage-10.8.txt). Changelog lists 68 contributors per the search summary; the changelog itself was not fetched.
- Wolfram Language / Mathematica 14.3 shipped August 5, 2025 (Stephen Wolfram's launch post, official) - [Wolfram blog, 14.3](https://writings.stephenwolfram.com/2025/08/new-features-everywhere-launching-version-14-3-of-wolfram-language-mathematica/). It introduced the Notebook Assistant workflow (vague request turned into Wolfram Language code) and LLMGraph-based agentic features (per a secondary summary).
- Wolfram Language / Mathematica 15 launched June 2026 (official Stephen Wolfram post). It adds a chatbar in new notebooks giving access to an AI Assistant, with tiers Basic, Pro and Research. Existing Notebook Assistant users move to AI Assistant Pro (per release post as summarized). 15.0.1 followed in July 2026 with bug, stability and security fixes - [Wolfram blog, Version 15](https://writings.stephenwolfram.com/2026/06/launching-version-15-of-wolfram-language-mathematica-built-in-useful-ai-lots-of-new-core-functionality/); [quick revision history](https://www.wolfram.com/language/quick-revision-history/).
- Wolfram MCP has two forms. The local server runs on the user's machine against an installed Wolfram Engine, Mathematica or Wolfram|One, and its tools cover evaluating code, searching Wolfram docs, reading and writing notebooks, and running tests. The Cloud server needs an internet connection - [Wolfram MCP server page](https://www.wolfram.com/artificial-intelligence/mcp-server); [local](https://wolfram.com/artificial-intelligence/mcp/local/); [cloud](https://wolfram.com/artificial-intelligence/mcp/cloud/). Setup for AI coding apps (Claude Code and similar) is documented in the Wolfram Agent Tools paclet - [Quick Start for AI Coding Applications](https://reference.wolfram.com/language/Wolfram/AgentTools/tutorial/QuickStartforAICodingApplications.html). Official, vendor-supported.
- Subscription note: the MCP Service is reported as separate from Notebook Assistant + LLM Kit, but WolframContext is reported to need an LLM Kit subscription for full function. Secondary community source; check the current terms - [Wolfram Community thread](https://community.wolfram.com/groups/-/m/t/3648303).
- A Wolfram Community post reports that the AI Assistant docs describe Front End appearances that do not exist in 15.x, and that the bug was not fixed in 15.0.1 (reported, not verified) - [Wolfram Community](https://community.wolfram.com/groups/-/m/t/3766621).
- Maple 2026 is out. Its headline is an integrated AI Assistant that works in the Maple environment. Maplesoft says computation stays with the Maple engine, not the language model. The Assistant is listed as an Elite Maintenance Program (EMP) benefit. Maple 2026 also adds AI-based document import (PDF, Word, EPUB, PPTX, ODT) into live Maple documents, and a "Maple MCP" that lets outside LLMs call the Maple engine, also an EMP benefit. Official vendor claims, largely marketing-level - [Maple 2026 history](https://jp.maplesoft.com/products/maple/history/); [AI-Powered Assistance PDF](https://www.maplesoft.com/products/maple/new_features/Maple2026/PDFs/Maple2026-AIPoweredAssistance.pdf); [MaplePrimes announcement](https://www.mapleprimes.com/posts/234338-Maple-2026-Is-Here).
- Maple 2026.1 added an option to exclude worksheet content from AI Assistant processing; Maple 2026.1.1 has since shipped - [Maple 2026.1 update](https://cn.maplesoft.com/support/downloads/m2026_1update.aspx).
- FLINT / Arb / Calcium: FLINT 3.0.0 (October 2023) merged Arb, Calcium and Antic into FLINT - [FLINT 3.0.0 announcement](https://groups.google.com/g/flint-devel/c/pDVgut-EOoI). Arblib.jl wraps the Arb part of FLINT and references FLINT 3.1 - [Arblib.jl releases](https://github.com/kalmarek/Arblib.jl/releases). No 2026 FLINT, Calcium, Nemo or Julia release was found in search.

### Inferences
- For Mathematica and Maple, MCP access is the vendor-backed route for a Claude Code session on Linux (local Wolfram MCP needs a local Wolfram install). SymPy and SageMath need no vendor AI layer; a Claude Code session drives them directly through Python or the shell.
- Wolfram's 15.x AI Assistant docs and the community bug report disagree; treat the in-notebook AI description as unverified until tested.

### Gaps
- PARI/GP, GAP, Macaulay2, Magma and Maxima: no searches run this session. Background, unverified: PARI/GP is standard in computational number theory, GAP in group theory, Macaulay2 in algebraic geometry and commutative algebra, Magma is commercial and widely used in number theory and algebra, Maxima is GPL and used for general symbolic work. Need current versions and any MCP or AI integrations.
- Whether Maple's Maple MCP is available outside EMP, and its exact Linux support: not checked.
- SageMath AI or MCP integration: not searched.

## Numerical and scientific computing

### Takeaway
No searches run on NumPy, SciPy, JAX or Julia this session, so no current versions are confirmed. For validated numerics, FLINT 3 (with Arb merged in) is the live project; no 2026 release was found.

### Cited Findings
- Arb is merged into FLINT 3 and is the basis of Arblib.jl and other wrappers, including Nemo and ArbNumerics.jl per the Arblib.jl announcement - [Arblib.jl announcement](https://discourse.julialang.org/t/ann-arblib-jl/106160); [ArbNumerics.jl update](https://discourse.julialang.org/t/arbnumerics-jl-library-update/128591).
- Calcium 0.3 (2021) added unevaluated symbolic expressions and LaTeX output (older, dated) - [Calcium 0.3](https://groups.google.com/g/flint-devel/c/xwYbxMwcv2I).

### Inferences
- For computer-assisted proofs on Linux, FLINT 3 is the validated-arithmetic base; Arblib.jl is the Julia route. Exact version pins should be checked on flintlib.org.

### Gaps
- NumPy, SciPy, mpmath (beyond 1.4.0), JAX, Julia version numbers and symbolic packages (Symbolics.jl and similar): not searched.
- Any MCP or agent integration for numerical stacks: not searched.

## Notebooks and reproducible environments

### Takeaway
Not researched this session. No sourced findings on Jupyter, marimo, Quarto or CoCalc.

### Cited Findings
- None sourced.

### Inferences
- None sourced.

### Gaps
- Jupyter, marimo, Quarto, CoCalc: current versions, agent integrations (MCP servers, Jupyter MCP, marimo's agent features), and how agents execute notebooks: not searched. Re-run a targeted search before relying on this section.
- Wolfram's notebook environment is covered above, since its notebooks are the main proprietary competitor.

## Literature search and discovery

### Takeaway
arXiv tightened its AI-content policy in 2025 and 2026, with a one-strike, one-year submission ban announced May 2026. For zbMATH Open, the only AI integration found is a community MCP server, not an official one. Elicit, Consensus, Semantic Scholar, MathSciNet, Google Scholar and the deep-research features were not searched.

### Cited Findings
- In May 2026 arXiv introduced a one-strike penalty for unchecked AI-generated content, such as hallucinated references or leftover chatbot text. Authors can face a one-year submission ban. The policy is arXiv-wide, announced by Thomas Dietterich; the evidentiary bar is high, and using AI for drafting and editing is allowed with the author responsible for the output - [CASRAI on one-year ban](https://casrai.org/news/arxiv-one-year-ban-unchecked-ai-content); [AlternativeTo, May 2026](https://alternativeto.net/news/2026/5/arxiv-will-now-ban-authors-for-a-year-if-they-submit-low-quality-ai-generated-papers/).
- Enforcement: suspected papers are flagged by a detection algorithm and readers can file complaints. Reinstatement is possible but not guaranteed - [CERN Courier](https://cerncourier.com/a/arxivs-one-strike-rule-on-ai/). Experts reportedly doubt the policy can be policed at scale; arXiv received more than 30,000 submissions in March 2026 - [Times Higher Education](https://www.timeshighereducation.com/node/743014).
- Earlier changes: October 2025 required documented prior peer review for Computer Science survey and position papers. January 2026 ended institutional email alone as sufficient for endorsement - [CASRAI on 2026 endorsement changes](https://casrai.org/news/arxiv-2026-endorsement-english-ai-policy-changes).
- zbMATH Open: no official MCP server or new AI API found. A community project, zbmath-mcp (by iwaokimura), exposes the zbMATH Open REST API as MCP tools (publications, author profiles, software) and installs with uv or pip, with a `claude mcp add` command - [zbmath-mcp tool listing (Glama)](https://glama.ai/mcp/servers/iwaokimura/zbmath-mcp/tools/get_author). Community, unverified against its repo. The REST API covers only a subset of the data (third-party abstracts may be withheld) - [zbMATH Open API paper](https://ar5iv.arxiv.org/html/2106.04664).
- zbMATH Open: a March 30, 2026 Cambridge talk "AI at zbMATH Open" covered current and planned AI use - [Cambridge talk listing](https://talks.cam.ac.uk/talk/index/245692/). Digitised reviews were processed into production at the start of 2026 (secondary, EMS Magazine summary).

### Inferences
- Any AI-drafted citation list needs manual DOI and zbMATH checks given the arXiv policy's focus on hallucinated references.

### Gaps
- Elicit, Consensus, Semantic Scholar API and MCP, Google Scholar, MathSciNet and vendor deep-research features (OpenAI, Google, Anthropic) for math literature: not searched.
- Citation-existence checkers: not searched.
- Whether the arXiv policy's 2026 details (the exact effective date) match the CASRAI summary: not verified against arXiv's own announcement.

## Mathematical databases and sources for agents

### Takeaway
The Erdos problems database is the most active AI-math target in 2026, and its counts differ across sources. OEIS, LMFDB, House of Graphs, nLab and MathOverflow were not searched.

### Cited Findings
- erdosproblems.com was launched by Thomas Bloom in 2023 as a central catalog of Erdos problems. An early-2026 arXiv paper (2601.22401) describes AI work on it, including a Google DeepMind system run against open problems. The paper's count is 1,179 problems with 483 (41%) solved, at the time of writing - [arXiv 2601.22401](https://arxiv.org/abs/2601.22401).
- Terence Tao's community wiki tracks AI-assisted progress; the underlying data is on GitHub at teorth/erdosproblems - [teorth/erdosproblems](https://github.com/teorth/erdosproblems) (linked from search results, not fetched).
- Bloom reportedly said some October 2025 AI headlines reflected literature search that found existing solutions in old papers, not new proofs - [Quanta Magazine, August 3, 2026](https://www.quantamagazine.org/how-ai-tore-through-a-mathematical-community-20260803/) (secondary summary of Quanta).
- Third-party dashboard snapshot dated October 17, 2026: 576 resolved problems, 313 with Lean-formalized solutions, unresolved count 645 (from 640), database growth of 229 problems - [Jason Willems dashboard](https://www.jasonwillems.com/sites/erdos/). Third-party, unofficial.
- A prediction-market page cites an earlier count of 1,217 problems with 565 (46%) solved - [Manifold](https://manifold.markets/JimMcMillan/how-many-erdos-problems-will-be-mar). Earlier snapshot, unofficial.
- An early-2026 report counted at least 15 problems marked solved, 11 explicitly noting AI involvement (secondary).

### Inferences
- The counts are not comparable: the sources use different dates and definitions of "solved." Any agent work on this database should pin a snapshot date and read erdosproblems.com or the GitHub data directly.

### Gaps
- OEIS, LMFDB, House of Graphs, nLab, MathOverflow, Wikipedia: no searches run. Background, unverified: OEIS is run by the OEIS Foundation and offers a search API; LMFDB is the L-functions and modular forms database. Needs current API and MCP status.
- Whether the Erdos database offers an official API or MCP: not verified.

## Writing and typesetting

### Takeaway
Overleaf has an official built-in AI, Overleaf AI, with an official blog post (July 2, 2026), though sources conflict on which tiers include it. Typst 0.15.0 (June 15, 2026) adds MathML output, variable fonts and multiple bibliographies, but Typst is still described as not at LaTeX parity for publishing workflows. Mathpix has recent API changes. TeX Live 2026, TikZ and quiver were not searched.

### Cited Findings
- Overleaf AI is the umbrella name for Overleaf's built-in AI tools. The chat AI Assistant answers LaTeX questions, generates code for tables and equations, reviews citations, and polishes prose. A new institutional tier, Overleaf Commons AI, gives university members higher usage plus the AI Assistant - [Overleaf blog, July 2, 2026](https://www.overleaf.com/blog/overleaf-ai-now-a-part-of-overleaf-plans). Official.
- A third-party directory says AI features are in all Overleaf plans including free, which conflicts with the official blog. Check the pricing page - [Stork.ai](https://www.stork.ai/en/overleaf-ai). Secondary, conflicting.
- Citation Reviewer is reported to scan for unsupported claims and suggest papers from Dimensions - [Stork.ai](https://www.stork.ai/en/overleaf-ai). Secondary.
- Community Overleaf extensions: Ageaf adds a Claude Code or Codex CLI agent panel to Overleaf in Chrome - [Ageaf on GitHub](https://github.com/onireimu/ageaf). Overleaf Assistant is a separate Chrome extension for AI insertion at the cursor - [Chrome Web Store listing](https://chromewebstore.google.com/detail/overleaf-assistant/lcdajenmgdajomlngmamamfojedchbgm). Both community, unverified.
- Typst 0.15.0 was released June 15, 2026 (per official GitHub project records, as reported in a secondary article). It adds MathML output for equations, variable fonts, multiple bibliographies and several PDF standards - [Braindetox analysis of Typst 0.15](https://braindetox.kr/en/posts/typst_0_15_lwn_big_strides_2026.html) (secondary; an LWN article covers the same release at https://lwn.net/Articles/1043312/, not fetched).
- A 2026 IJIMAI paper reports Typst adoption growing steadily, with case studies in physics, math and computer science - [IJIMAI Voynov 2026](https://repositorio.aemet.es/bitstream/20.500.11765/17953/1/ijimai_Voynov_2026.pdf). No mathematician-specific usage numbers were found. Anecdotal forum evidence: a PhD thesis written in Typst, and users saying LaTeX is still the standard for collaboration and journal submission - [Julia Discourse thread](https://discourse.julialang.org/t/typst-and-other-alternatives-to-latex/121652).
- Mathpix Convert API handles math, text and handwriting from images, and a strokes endpoint recognizes handwriting from pen-stroke coordinates. 2026 changes (official changelog): April 24, 2026 added real page breaks in DOCX, LaTeX and PDF output; July 17, 2026 added SuperNet-200 processing for the text, PDF and Files endpoints and changed table output to `\begin{tabular}` (tables no longer returned through latex_styled); `include_diagram_text` was removed - [Mathpix changelog](https://mathpix.com/docs/convert/changelog). Official.
- Mathpix pricing: a third-party page dated November 2026 lists a Free tier and a Pro plan from $4.99 per month with OCR API access. Unverified; check mathpix.com/pricing - [Mathpix](https://mathpix.com/).

### Inferences
- For a Linux user with agent workflows, Overleaf's AI is web-based and reaches only projects hosted there. Local TeX Live plus an agent that edits .tex files is the route that works offline. Typst's CLI is a standalone binary (background, unverified).
- The Overleaf tier conflict matters for whether a student can rely on the built-in AI.

### Gaps
- TeX Live 2026 release date and contents: not searched.
- TikZ and quiver (commutative diagram tool): not searched. Background, unverified: quiver is a web-based tool for commutative diagrams and exports TikZ-cd.
- Markdown-plus-math tools (Quarto, Pandoc, Obsidian): not searched.
- Official MCP servers or agent integrations for LaTeX (TeX Live, latexmk) and for Typst: not searched.

## Integration status: which tools have first-class agent integrations in late 2026

### Takeaway
Confirmed official, vendor-supported agent integrations: Wolfram (MCP server, Agent Tools paclet, and in-notebook AI in 15.x), Maple (Maple MCP and AI Assistant, 2026), Overleaf (built-in AI, July 2026, web-only). Community-only, from this search: zbMATH Open (zbmath-mcp), Overleaf agent extensions (Ageaf). No official integration found for SymPy, SageMath, FLINT, Typst, Mathpix (beyond its REST API), arXiv or erdosproblems.com.

### Cited Findings
- Wolfram MCP (official): [Wolfram MCP server page](https://www.wolfram.com/artificial-intelligence/mcp-server).
- Maple MCP (official, EMP benefit): [Maple 2026 AI PDF](https://www.maplesoft.com/products/maple/new_features/Maple2026/PDFs/Maple2026-AIPoweredAssistance.pdf).
- Overleaf AI (official): [Overleaf blog](https://www.overleaf.com/blog/overleaf-ai-now-a-part-of-overleaf-plans).
- zbMATH Open MCP (community): [zbmath-mcp](https://glama.ai/mcp/servers/iwaokimura/zbmath-mcp/tools/get_author).

### Inferences
- For a Claude Code workflow, the strongest current pairing is a local Wolfram or Maple install with its MCP server for symbolic work, plus Python (SymPy, mpmath) for scripted checks. SymPy and SageMath are driven through the shell.

### Gaps
- No searches on Jupyter, marimo, Quarto, CoCalc, PARI, GAP, Macaulay2, Magma, Maxima, Julia, JAX, LMFDB, OEIS, House of Graphs, Elicit, Consensus, Semantic Scholar, MathSciNet, Google Scholar, TeX Live 2026, TikZ, quiver. Each needs its own check before the report is final.

## Linux and analysis/calculus notes

### Takeaway
Not verified in this session. Notes below are background only.

### Cited Findings
- None sourced.

### Inferences
- Wolfram MCP local needs a local Wolfram install on Linux; the cloud variant needs only internet access (per the Wolfram MCP pages above).
- Maple's Maple MCP and AI Assistant are EMP-gated (per Maplesoft), so budget for that if the workflow depends on them.

### Gaps
- Linux installer support and versions for Maple 2026, Mathematica 15, SageMath 10.8 and SymPy 1.14.0 on Ubuntu: not checked.
- Calculus and real-analysis specific tools (Desmos, GeoGebra, numerical ODE packages, Lean-free verification): not searched.

## Caveats on sources
- Most AI-feature information comes from vendor marketing pages or secondary aggregators. Vendor pages are treated as official claims, not as independently verified behavior.
- Dates taken from search summaries are marked as secondary where the primary page was not fetched.
- No primary release notes were fetched for SymPy, SageMath, FLINT or Typst. Verify exact version numbers on those project sites before quoting them.
