# CAS, Numerics and Literature Tools for Coding Agents, and Practitioner AI Workflows (as of 2026-11-17)

Scope note: Wolfram, Maple, Overleaf, Typst, Mathpix and arXiv policy are excluded per the brief. Items marked "(snippet)" come from search snippets or aggregators and were not opened. Items marked "(PyPI JSON)" or "(GitHub page)" were read through a fetch of that page. Fetch-based claims are the strongest available here. The run used about 10 tool calls, so coverage is partial; the Gaps sections say where.

## Key question 1: Versions of open-source math and numerics packages (checked Nov 2026)

### Takeaway
SymPy's last stable is still 1.14.0 (April 2025), but 1.15.0 release candidates were uploaded to PyPI on 15 to 17 Nov 2026. SciPy is at 1.18.1, NumPy at 2.5.5, mpmath at 1.4.1 (stable), and SageMath's latest stable on GitHub is 10.10 (see conflict note). Julia's current stable is 1.13.0 (Sep 2026).

### Cited Findings
- SymPy stable: 1.14.0, uploaded 2025-04-27; latest PyPI `info.version` is 1.14.0 - [PyPI JSON](https://pypi.org/pypi/sympy/json) (PyPI JSON)
- SymPy pre-releases in 2026: 1.15.0rc1 (2026-11-15), 1.15.0rc2 (2026-11-15), 1.15.0rc3 (2026-11-17) - [PyPI JSON](https://pypi.org/pypi/sympy/json) (PyPI JSON; the list was truncated, so earlier 2026 uploads may exist)
- SymPy 1.14.0 final announcement - [SymPy google group](https://groups.google.com/g/sympy/c/RDrd-Mv-Obc) (snippet)
- NumPy latest `info.version` is 2.5.5; upload date not extracted - [PyPI JSON](https://pypi.org/pypi/numpy/json) (PyPI JSON)
- SciPy latest `info.version` is 1.18.1; upload date not extracted - [PyPI JSON](https://pypi.org/pypi/scipy/json) (PyPI JSON)
- python-flint ("Bindings for FLINT") latest `info.version` is 0.9.0; the README compatibility table gives 3 Jul 2026 for 0.9.0 (this is a README date, not a PyPI upload time). Earlier per README: 0.8.0 on 29 Aug 2025, 0.7.0 on 16 Mar 2025 - [python-flint PyPI JSON](https://pypi.org/pypi/python-flint/json) (PyPI JSON)
- mpmath: latest stable 1.4.1, uploaded 2026-03-15. Prereleases 1.5.0a0 (2026-06-24), 1.5.0a1 (2026-08-21), 1.5.0a2 (2026-10-30). Stable 1.4.0 was 2026-02-23 - [mpmath PyPI JSON](https://pypi.org/pypi/mpmath/json) (PyPI JSON)
- SageMath: GitHub releases page shows "Latest" 10.10 released 28 Sep (year in asset timestamps, copyright 2026), and 11.0.beta6 on 08 Nov - [SageMath releases](https://github.com/sagemath/sage/releases) (GitHub page). Conflict: a release tracker lists 10.9 as stable on 4 May 2026 after rc2 on 1 May - [releasealert.dev](https://releasealert.dev/github/sagemath/sage) (snippet). The 10.10 date is plausibly Sep 2026, but the year is not shown explicitly; verify before citing.
- SageMath 10.9 mailing list post: release contained no changes from rc2; a macOS user reported it does not build out of the box - [sage-release](https://groups.google.com/g/sage-release/c/VkV6l9jBEa4/m/suDQnXelAQAJ) (snippet)
- Julia: 1.12 released 8 Oct 2025, with patch releases; 1.12.7 announced 15 Aug 2026; 1.13.0 announced 10 Sep 2026; 1.14.0-alpha2 announced 26 Oct 2026 - [Julia Discourse announcements](https://discourse.julialang.org/c/announce/25) and [endoflife.date/julia](https://endoflife.date/julia) (snippets; the Julia download page was not fetched)
- Jupyter MCP Server (Datalayer): GitHub page shows about 1.3k stars, BSD-3-Clause, badge "Built on MCP 2 in v2.0.0", and an empty Releases section. The README install is `pip install "jupyter-mcp-server>=1.5.0" "code-sandboxes>=1.1.1"`, which conflicts with the v2.0.0 badge. Features: real-time notebook control, execution that retries on cell failure, image and plot output, multi-notebook support, JupyterLab integration, OpenTelemetry. Tool groups: server/sandbox, notebooks, cells, execution; sandbox lifecycle tools need an optional extension - [datalayer/jupyter-mcp-server](https://github.com/datalayer/jupyter-mcp-server) (GitHub page)
- Jupyter MCP README: Claude Code plugin installed with `/plugin marketplace add datalayer/jupyter-mcp-server`, adding `/datalayer:notebook`, `/datalayer:run`, `/datalayer:status`; OAuth 2.1 for agents; hosted endpoint offered - same GitHub page (GitHub page). A search snippet says Datalayer hosts it at mcp.datalayer.run/mcp (snippet). Older third-party mirrors say "room" was renamed to "document" in 0.11.0 and that v1.1.0 dropped some external sandboxes (snippet; not verified).

### Inferences
- A SymPy 1.15 final is probably imminent given three RCs in three days, but no final date is announced in what was read. Pin SymPy to 1.14.0 for reproducibility until 1.15.0 final.
- For a Claude Code or Codex setup that edits notebooks, Jupyter MCP is the most mature option found: it has a plugin, an agent-oriented README, and active development.

### Gaps
- No primary checks of SageMath's MCP options, PARI/GP (cypari2, pari-mcp), GAP, or any Julia MCP server. These were not searched.
- The NumPy and SciPy upload dates and the last three releases were not extracted (the pages were truncated).
- python-flint 0.9.0 PyPI upload date was not extracted.
- The SageMath 10.10 year needs confirmation on the release page itself.

## Key question 2: MCP servers and agent integrations for CAS, numerics and notebooks

### Takeaway
Among CAS and numerics tools, only Jupyter has a verified, maintained agent integration in this pass. Community MCP servers exist for Semantic Scholar, OEIS, and LMFDB (LMFDB is official-looking and read-only). No official MCP server for SymPy, SageMath, PARI, GAP or Julia was found.

### Cited Findings
- Jupyter MCP: see Key question 1 (GitHub page)
- Lean 4 workflow pack for coding agents: `cameronfreer/lean4-skills`, MIT. Claude Code gets a native plugin with `/lean4:*` commands, hooks and subagents. Codex gets a plugin with hooks but no command parity. Other hosts get a skill-only install that the page says is not CI-verified. SKILL.md is at `plugins/lean4/skills/lean4/SKILL.md`. Axiom checking is part of a `checkpoint` workflow. The page does not state a sorry-scanning check. No releases are listed; the repo has 590 commits and a CHANGELOG.md - [cameronfreer/lean4-skills](https://github.com/cameronfreer/lean4-skills) (GitHub page)
- LMFDB MCP server: read-only access to the LMFDB, hosted at `https://mcp.lmfdb.org/`, can be added as a custom connector. Source: `AndrewVSutherland/lmfdb-mcp` on GitHub - [mcp.lmfdb.org](https://mcp.lmfdb.org/) (snippet; the page was not fetched)
- OEIS options: `mcp-oeis` (community Python, pip, MIT, STDIO, no auth) - [PyPI mcp-oeis](https://pypi.org/project/mcp-oeis/) (snippet). LODA API MCP server (official LODA project, Node.js, can run in HTTP mode) - [loda-lang/loda-mcp](https://glama.ai/mcp/servers/loda-lang/loda-mcp) (snippet). No single server covers both LMFDB and OEIS.
- Semantic Scholar: several unofficial MCP servers. One claims 200M+ papers with search filters and lookup by S2 ID, DOI, arXiv ID or PubMed ID; one is built on the Academic Graph API and handles arXiv IDs; one from FujishigeTemma documents DOI, arXiv, PubMed and Corpus ID formats; one TypeScript version reports 16 tools with full-text search. Unauthenticated limit is cited as 100 requests per 5 minutes; a free API key is recommended - [Glama Semantic Scholar listing](https://glama.ai/mcp/servers/v73ab0s94o), [FujishigeTemma/semantic-scholar-mcp](https://mcpservers.org/servers/FujishigeTemma/semantic-scholar-mcp) (snippets)
- arXiv MCP: no standalone server confirmed. One listing describes arXiv search and full-text extraction via a Semantic Scholar-style server (snippet).
- zbMATH Open API or MCP: no results found in this pass.

### Inferences
- For an agent workflow, the practical stack is: Jupyter MCP for running code, the LMFDB and OEIS servers for lookup, Semantic Scholar for literature, and the Lean skill for formal checks.
- Community servers vary in quality. Pin versions, check licenses, and review before running them with keys.

### Gaps
- No verification of OpenAlex, MathSciNet (paywalled, likely no public API), zbMATH Open, or any citation-checking tool that flags hallucinated references. These are not covered.
- No SymPy, SageMath, PARI, GAP or Julia MCP server verified. Searches were not run.
- Lean skill CI: no public example repo found that checks for `sorry` or axioms in CI. Gap.

## Key question 3: Practitioner workflows (primary sources where possible)

### Takeaway
Tao's own 2026 writing is the strongest primary source (his essay arXiv:2608.16753 exists and is by him), but the full text was not read, so his concrete recommendations are not extracted here. The AlphaEvolve paper (Georgiev, Gómez-Serrano, Tao, Wagner) is confirmed by its arXiv listing. Gowers, Riehl, Avigad, Buzzard and Litt were searched only lightly; Buzzard's 2026 views are secondhand.

### Cited Findings
- Tao, "Mathematics in the age of AI," arXiv:2608.16753 [math.HO], submitted 17 Aug 2026, based on his ICM 2026 public lecture. It frames the question as values and goals of research rather than capability; uses problem-solving as a case study - [arXiv abstract](https://arxiv.org/abs/2608.16753) (fetched; abstract only)
- Secondary coverage of the essay (snippet): it coins "proof indigestion" for AI proofs piling up faster than verification; cites the First Proof evaluation (7 of 10 novel problems got at least one passing grade); proposes disclosure of tool use; proposes that a result an author cannot explain at expert level should not be published. Sources: [aiweekly.co](https://aiweekly.co/alerts/taos-icm-2026-essay-sets-ground-rules-for-ai-in-mathematics), [besthub.dev](https://www.besthub.dev/articles/terence-tao-25-fields-medalists-warn-ai-math-breakthroughs-cause-proof-indigestion-f0133e851e71) (snippets; NOT verified against the PDF). Secondary sources also disagree on framing.
- AlphaEvolve paper: "Mathematical exploration and discovery at scale," arXiv:2511.02864, by Bogdan Georgiev, Javier Gómez-Serrano, Terence Tao, Adam Zsolt Wagner; submitted 3 Nov 2025, v3 dated 22 Dec 2025. Tests on 67 problems in analysis, combinatorics, geometry and number theory; rediscovers best-known results in most cases and improves several. Method: evolutionary coding agent that pairs LLM generation with automated evaluation - [arXiv:2511.02864](https://arxiv.org/abs/2511.02864) (snippet from search; the abstract page was not fetched). Wagner's count of about 20 improved solutions is from a snippet.
- Tao blog ("What's New") recent posts (fetched index, 5 to 13 Nov 2026): "Introducing MathHelm: A Place to discuss AI-generated papers" (13 Nov 2026), "Lean Grimoire" (11 Nov 2026, a Lean-proof visualization game made with a coding agent), "Our Survey of Early Career Mathematicians" (9 Nov), "What should we teach our (undergraduate) students?" (8 Nov), "More posts" (6 Nov, links on AI and math including a guide on AI use in research), "Futures of Maths Launch" (5 Nov), "Doctoral Advising Guidelines by the AHM" (3 Nov, includes AI use). Source: [terrytao.wordpress.com](https://terrytao.wordpress.com/) (fetched index; posts not opened). Older AI-related titles in the same index: "Math 2.0" (10 Oct 2026), "A Severe Misalignment of AI in Mathematics" (11 Sep 2026), "Mathematics has changed. Let's act like it" (1 Nov 2026). URLs: `terrytao.wordpress.com/2026/11/13/introducing-mathhelm-a-place-to-discuss-ai-generated-papers/`, `terrytao.wordpress.com/2026/09/11/a-severe-misalignment-of-ai-in-mathematics/`, `terrytao.wordpress.com/2026/10/10/math-2-0/`.
- Tao, Lean video (March 2026, secondary): Claude Code used to formalize a proof in Lean; a secondary summary says he uses Claude Code as a "red team" against Mathlib style (snippet from gentic.news and a Reddit-derived summary; not verified).
- Tao, 11 Jul 2026 blog post (secondary): migrating his web pages to a repository "using modern AI assistance," with a warning that coding agents can create "blatant or subtle bugs" (snippet; the post was not opened, and it is not in the Nov index).
- Buzzard, Xena Project, 20 Jul 2026, "Human mathematicians are being outcounterexampled" (secondary aggregator): three long-open conjectures disproved by AI in two months, each with a Lean-verified counterexample. Treat as unverified until the original at xenaproject.wordpress.com is read (not fetched).
- Buzzard, Lean Zulip, Feb 2026 (snippet): questioned the value of an unreadable sorry-free AI-generated library and said key definitions must be human-verified.
- Lean Zulip, Jan 2026 (commenter, not Buzzard): suggests the `lean4-skills` plugin for filling sorries, then golfing the proof.

### Inferences
- The concrete recurring practices across these sources are: human verification of definitions and statements; formal checking (Lean) of AI-produced proofs; disclosure of tool use; agent-driven refactors that still need review; and counterexample search as a strength of current systems.
- Tao's own AI-workflow notes sit in his blog and Mathstodon, which were only indexed here, not read. A follow-up pass should open the Nov 2026 posts and the arXiv PDF (`arxiv.org/pdf/2608.16753`) to extract exact steps.

### Gaps
- Gowers, Riehl, Avigad and Litt: not searched in this pass.
- Tao's 11 Jul 2026 blog post, the March 2026 Lean video, and the AlphaEvolve PDF: not opened.
- Concrete recommended steps from Tao's essay: not extracted (only the abstract was read).
- Buzzard's Xena posts: not opened.

## Key question 4: Renaissance Philanthropy and XTX Markets AI for Math Fund

### Takeaway
The fund has committed funds beyond its first $18M and expanded for 2026 grants. The primary fund announcement (5 Mar 2026) says $13.5M was added, bringing the total to $31.5M. Search snippets give a different total of $35.1M (with $17.1M added); the primary page is the more reliable source, and the conflict is noted. Few funded projects were described as open-source tools.

### Cited Findings
- Announcement (Renaissance Philanthropy insight page, dated Mar 5, 2026 with listing "Mar 4"): additional $13.5M, of which $10.5M is a new grant round and $3M goes to micro-grants and field-building; cumulative $31.5M built on an initial $18M; applications close March 30, 2026 at 11:59 pm PT; first round launched 2025, funding 29 projects - [Renaissance Philanthropy](https://www.renaissancephilanthropy.org/insights/renaissance-philanthropy-and-xtx-markets-additional-13-million) (fetched)
- Launch (snippet): initial fund about $9.2M, announced late 2024, grants up to $1M for up to 24 months - [Renaissance AI for Math Fund page](https://www.renaissancephilanthropy.org/ai-for-math-fund) (snippet; the fetch failed on DNS, EAI_AGAIN)
- Snippet totals conflict: $17.1M added for 2026, $35.1M total, 470+ applications, Core Grants round of $10.5M expanded, grants $100K to $1M for 12 to 24 months, abstract deadline 30 Mar 2026, fellows embedded in project teams. Source: [EdTech Innovation Hub](https://www.edtechinnovationhub.com/news/ai-for-math-fund-expands-to-351m-as-new-grants-back-open-tools-theorem-proving-and-ai-generated-proofs) (snippet)
- Projects named in snippets: University of Sheffield leads a $1M AI theorem-proving project (snippet); Cambridge and Imperial College project announcements; UCLA award (Raghu Meka) (snippets). No open-source tool release was confirmed from these.
- XTX and Alex Gerko also committed over $35M to Mathlib, Formal Frontier and the Lean FRO (snippet from the same aggregator)

### Inferences
- The 2026 round deadline (30 March 2026) has passed, so 2026 awards are presumably made or in progress. Check the fund page for announced grantees before citing 2026 awards.

### Gaps
- Exact 2026 grant list and grantee names: not fetched (the fund page DNS failed).
- Whether any funded project released open-source tools: not verified.
- Resolution of $31.5M vs $35.1M: not resolved.

## Key question 5: Public math repos configured for coding agents

### Takeaway
One concrete public example was found: `cameronfreer/lean4-skills`, which has SKILL.md, Claude Code and Codex plugins, and an axiom check. No math-specific CLAUDE.md or AGENTS.md repo was verified, and no CI for sorry checks was found.

### Cited Findings
- `cameronfreer/lean4-skills`: see Key question 2 (GitHub page)
- Lean Zulip thread "Lean Skill for Claude Code" (snippet): discussion of using the skill with Claude Code - [Lean Zulip archive](https://leanprover-community.github.io/archive/stream/219941-Machine-Learning-for-Theorem-Proving/topic/Lean.20Skill.20for.20Claude.20Code.html) (snippet; not opened)
- Jupyter MCP Claude Code plugin with slash commands: see Key question 1 (GitHub page)

### Inferences
- A math project can be configured with CLAUDE.md or AGENTS.md (the same instructions as these notes) plus a Lean-checking CI job. The job should fail on `sorry` and on `axiom` declarations outside an allowlist, since `lean4-skills` describes axiom checking but not sorry checking.

### Gaps
- No public math repo with CLAUDE.md, AGENTS.md or SKILL.md was verified beyond `lean4-skills`.
- No Lean CI example that rejects `sorry` was verified.

## Source list (fetched unless marked)
- https://arxiv.org/abs/2608.16753 (fetched, abstract)
- https://arxiv.org/abs/2511.02864 (snippet)
- https://pypi.org/pypi/sympy/json (fetched)
- https://pypi.org/pypi/numpy/json (fetched, truncated)
- https://pypi.org/pypi/scipy/json (fetched, truncated)
- https://pypi.org/pypi/python-flint/json (fetched, truncated)
- https://pypi.org/pypi/mpmath/json (fetched)
- https://github.com/sagemath/sage/releases (fetched)
- https://github.com/datalayer/jupyter-mcp-server (fetched)
- https://github.com/cameronfreer/lean4-skills (fetched)
- https://terrytao.wordpress.com/ (fetched index)
- https://www.renaissancephilanthropy.org/insights/renaissance-philanthropy-and-xtx-markets-additional-13-million (fetched)
- https://www.renaissancephilanthropy.org/ai-for-math-fund (fetch failed, DNS)
- Julia Discourse and endoflife.date (snippets)
- Semantic Scholar MCP listings, LMFDB MCP and OEIS MCP (snippets)
