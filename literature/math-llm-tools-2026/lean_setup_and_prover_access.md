# Lean 4 setup for calculus and real analysis, and AI prover access (as of 2026-11-17)

## Key Question 1: Current stable Lean release and Mathlib's toolchain

### Takeaway
The latest stable Lean release on the GitHub releases page is v4.36.0, dated 16 Nov (year shown only as the page's site footer, 2026). Mathlib's master `lean-toolchain` file pins `leanprover/lean4:v4.36.0`. Earlier conflicting values (v4.32.2, 4.33.1, 4.35.0-rc1) are superseded: the release list shows v4.34.0 (14 Sep), v4.34.1 (24 Sep), v4.35.0 (12 Oct), v4.36.0 (16 Nov).

### Cited Findings
- Release list, newest first: v4.36.0 (16 Nov, marked Latest, 486 commits on master since), v4.36.0-rc2 (27 Oct), v4.36.0-rc1 (14 Oct), v4.35.0 (12 Oct), v4.35.0-rc4 (6 Oct), v4.35.0-rc3 (24 Sep), v4.34.1 (24 Sep), v4.35.0-rc2 (16 Sep), v4.35.0-rc1 (15 Sep), v4.34.0 (14 Sep) - [GitHub releases](https://github.com/leanprover/lean4/releases) (fetched; dates shown without year)
- v4.36.0 tag page is marked Latest, dated 16 Nov; the page body does not include release notes, which are at https://lean-lang.org/doc/reference/latest/releases/v4.36.0/ (not fetched) - [v4.36.0 tag](https://github.com/leanprover/lean4/releases/tag/v4.36.0)
- Mathlib master `lean-toolchain` contains exactly `leanprover/lean4:v4.36.0` - [mathlib4 lean-toolchain](https://github.com/leanprover-community/mathlib4/blob/master/lean-toolchain) (fetched; this can move, so re-check before pinning)
- lean-lang.org homepage does not state a version number on the fetched page - [lean-lang.org](https://lean-lang.org/)

### Inferences
- A new project should use `leanprover/lean4:v4.36.0` (or whatever `lean-toolchain` in current mathlib4 says at setup time). Do not hand-pick a toolchain that differs from Mathlib's pin, or the Mathlib cache will not match and you will be compiling Mathlib from source.

### Gaps
- Year on the release dates is inferred from the page context, not printed on the release list.
- Release notes contents for v4.36.0 not read.

## Key Question 2: Commands, VS Code, and project templates

### Takeaway
The official install path is elan plus the VS Code extension `leanprover.lean4`. The Mathlib project page's legacy command `lake +v4.24.0 new my_project math` is old; I could not fetch a current verbatim command for elan or `lake new` from the official pages in this session, so the commands below marked UNVERIFIED must be checked before use.

### Cited Findings
- VS Code route on lean-lang.org: install VS Code, install the "Lean 4" extension from the Marketplace, open the extension's setup guide. Extension ID is `leanprover.lean4` - [lean-lang.org/install](https://lean-lang.org/install/) (fetched); extension ID from the Marketplace link on [lean-lang.org](https://lean-lang.org/) (fetched)
- Mathlib's project page (legacy instructions, fetched): `lake +v4.24.0 new my_project math`, then `lake update`, then `lake exe cache get` from the project root, then `code .`. Notes that `+v4.24.0` only selects a recent `lake` and does not set the Lean version. `lake exe cache get!` forces re-download of failed files. If `lake` is not found after install, `source ~/.profile` or `source ~/.bash_profile` - [leanprover-community install/project](https://leanprover-community.github.io/install/project.html) (fetched)
- The same page says to update an existing project by copying the `lean-toolchain` from mathlib4 and running `lake update`. For projects using leanblueprint or doc-gen: `lake -R -Kenv=dev update`.
- The lean-lang.org quickstart URL redirects to `https://lean-lang.org/lean4/doc/quickstart.html`; the redirected page was not returned in this session.
- Mathlib's undergrad page has moved to https://mathlib.org/undergrad.html (fetched; see Q3).

### Commands for a fresh Ubuntu setup (partly UNVERIFIED in this session)
UNVERIFIED (from general knowledge of the elan installer; confirm against https://lean-lang.org/install/manual/ or the quickstart):
```
curl https://elan.lean-lang.org/elan-init.sh -sSf | sh
source ~/.elan/env
```
UNVERIFIED for the current template syntax (the legacy form above was fetched; modern Mathlib docs typically show the same `lake new <name> math` form, so run `lake new --help` to confirm):
```
lake new calc_lean math
cd calc_lean
lake update
lake exe cache get
code .
```
Then in VS Code open the project folder itself (not a subfolder) and wait for the Lean server to finish building before reading diagnostics.

### Inferences
- Use the VS Code extension for interactive goals; the Lean server takes a long time on the first `lake exe cache get`, so run it before opening the file.
- Reservoir (reservoir.lean-lang.org) was not checked in this session.

### Gaps
- Could not verify the exact elan curl line or the `lake new` syntax from a fetched current page.
- Did not check for a 2026 change in project templates.

## Key Question 3: Mathlib coverage for calculus and real analysis

### Takeaway
Mathlib has a broad, documented base for single-variable and multivariable calculus, uniform convergence, Fourier series and transforms, and distributions, and a partial base for ODEs. The fetched undergrad page lists Picard-Lindelof only indirectly (via Cauchy-Lipschitz), does not name improper integrals or the FTC by those names, and does not list PDE. The page's "not yet in mathlib" list was not reached in this session.

### Cited Findings
- Listed as formalized, from [mathlib.org/undergrad.html](https://mathlib.org/undergrad.html) (fetched; no date shown on page):
  - Single variable real analysis: derivatives (at a point and higher order), mean value theorem, Rolle's theorem, Taylor's theorem with integral and Lagrange remainders.
  - Integration: Riemann sums, change of variables, integration by parts, "antiderivative of a continuous function" (the closest entry to FTC; improper integrals not named).
  - Numerical series: geometric, p-series, series-integral comparison, alternating series. No ratio or root test named.
  - Sequences and series of functions: pointwise and uniform convergence, continuity and differentiability of limits and sums.
  - Multivariable: differentiability, chain rule, inverse and implicit function theorems, C^k functions.
  - Differential equations (under multivariable): Cauchy-Lipschitz theorem and Gronwall's lemma; Picard-Lindelof named only via a link.
  - Fourier analysis: Fourier series, Riemann-Lebesgue lemma, Parseval, Fourier transform on L^1 and L^2, Plancherel, Fourier inversion.
  - Distribution calculus: test functions, distributions, Schwartz space, tempered distributions with Fourier transform.
- Mathlib ODE folder has Picard-Lindelof existence via a contraction; uniqueness via Gronwall-type results in `Mathlib/Analysis/ODE/Gronwall.lean` - [Brown/ICERM docs and mathlib doc pages surfaced by search](https://imperialcollegelondon.github.io/FLT/docs/Mathlib/Analysis/ODE/PicardLindelof.html) (search snippet and doc page, not fetched in full)
- A May 2026 ICERM slide lists smooth dependence on initial conditions as still in progress; a Zulip thread says Peano existence also appears missing - [ICERM slides](https://app.icerm.brown.edu/assets/583/10870/10870_6143_Rothgang_051120261100_Slides.pdf) and [Zulip thread](https://leanprover-community.github.io/archive/stream/217875-Is-there-code-for-X%3F/topic/differential.20equations.html) (search snippets only)
- PDE: no PDE topics appear on the fetched undergrad page.

### Inferences
- For a calculus/real-analysis course, expect to formalize improper integrals, the FTC in its textbook form, ratio/root tests, and most PDE theory yourself or find them in recent Mathlib files. Check with `#check` and `exact?` before assuming a theorem is absent.
- Mathlib's own names are the reliable way to check coverage: `HasDerivAt`, `fderiv`, `intervalIntegral`, `TendstoUniformly`, `ODE_solution_unique`.

### Gaps
- The "undergrad topics not yet in mathlib" page was linked but not fetched.
- Improper integral and FTC coverage was not confirmed by a fetched source.
- Fourier series completeness in late 2026 not confirmed; a 2026 isoperimetric formalization built its own Fourier foundations, suggesting gaps at the time (search snippet only).

## Key Question 4: Hammers and automation status

### Takeaway
LeanHammer (2025, Carnegie Mellon and Mistral AI) is the main published Lean hammer and is recommended for trying; lean-auto and duper are its components. Built-in grind, canonical, aesop, and `try?` were not verified in this session.

### Cited Findings
- LeanHammer: first end-to-end, domain-general hammer for Lean; neural premise selection feeding Aesop, lean-auto translation to Zipperposition, Duper reconstructs proofs; authors report 21% more goals solved than existing premise selectors - [arXiv 2506.07477](https://arxiv.org/abs/2506.07477) (search snippet; the arXiv abstract page itself was not fetched)
- HammerRank, a 2026 NeurIPS submission, proposes symbolic learning-to-rank premise selection; reports 33.3% vs 31.9% (LeanPremise) on the LeanHammer benchmark, with two versions giving different numbers, so preliminary - [NeurIPS 2026 page](https://neurips.cc/virtual/2026/168515) (search snippet)
- lean-lsp-mcp exposes search tools including LeanSearch, Loogle, Lean Finder, and Lean Hammer - [oOo0oOo/lean-lsp-mcp](https://github.com/oOo0oOo/lean-lsp-mcp) (fetched)

### Inferences
- Treat LeanHammer as the reference point. Expect it to work best on algebraic and first-order subgoals, and to fail on analysis goals needing epsilon-delta bookkeeping; this is inference, not measured here.

### Gaps
- Latest release and maintenance state of LeanHammer, duper, and lean-auto repos were not fetched.
- Built-in `grind` (version and capability in v4.36.0) not checked; the v4.36.0 release page had no notes.
- Canonical and `try?` status not checked.

## Key Question 5: lean-lsp-mcp and LeanDojo

### Takeaway
lean-lsp-mcp is active enough to be installable (uvx) but labelled beta; no release date is visible. LeanDojo (the original library) is officially deprecated in favour of LeanDojo-v2.

### Cited Findings
- lean-lsp-mcp (github.com/oOo0oOo/lean-lsp-mcp): install with `uvx lean-lsp-mcp`; for Claude Code `claude mcp add lean-lsp uvx lean-lsp-mcp`; needs `uv`; README says the server "is currently in beta". Page shows 738 commits, 557 stars, 85 forks, 1 open issue, 1 open PR; no release tag or last-commit date visible - [repo](https://github.com/oOo0oOo/lean-lsp-mcp) (fetched)
- LeanDojo (github.com/lean-dojo/LeanDojo): README says "This original LeanDojo library is deprecated. Please use LeanDojo-v2 for all new projects." Compatible with Lean 4 v4.3.0-rc2 or later; legacy branch for Lean 3 - [repo](https://github.com/lean-dojo/LeanDojo) (fetched)
- LeanAgent is not mentioned on the LeanDojo page.

### Inferences
- For a new setup, use lean-lsp-mcp and skip LeanDojo; check LeanDojo-v2 separately if you need data extraction.

### Gaps
- No dates for last release or last commit for either repo.
- LeanDojo-v2 repo not checked.

## Key Question 6: AI prover access (verified from vendor pages where noted)

### Takeaway
Only a few systems are publicly usable in 2026: Harmonic's Aristotle (pay-as-you-go web product, pricing not stated), Axiom's AXLE verification service (free, with an API key), and open-weight models on Hugging Face. Math Inc's Gauss is in limited beta. AlphaProof and AxiomProver have no public access found.

### Cited Findings

Harmonic Aristotle
- Harmonic's Aristotle page: "Pay for what you use, with no seats or licenses," with enterprise pricing on request. No free tier, prices, or usage caps stated. Lean and Mathlib versions not stated. Says it "runs on private cloud or on-prem" - [harmonic.fun/aristotle](https://www.harmonic.fun/aristotle/) (fetched). The domain aristotle.harmonic.fun redirects here.
- A third-party directory says there is a public API with a Python SDK (`aristotlelib`) and free access; not verified against Harmonic's own page - [search snippet](https://providers.apievangelist.com/providers/harmonic/) (UNVERIFIED)

Axiom
- AXLE: Axiom's post dated March 5, 2026 says "AXLE is now available as a free service," with an interactive sandbox and API, and an "API capacity interest form" for higher capacity. No pricing tiers stated - [axiommath.ai/research/releasing-axle](https://axiommath.ai/research/releasing-axle) (fetched)
- AXLE docs (search snippet only): API keys from axle.axiommath.ai/app/console, `AXLE_API_KEY`; unauthenticated requests limited to 10 concurrent; `pip install axiom-axle` - [AXLE docs](https://api.axle.axiommath.ai/v1/docs/) (snippet; not fetched). One snippet says the recommended environment is lean-4.28.0 and older pages cite lean-4.26.0; these are inconsistent with v4.36.0 and should be checked against the live docs.
- AxiomProver: credited with 12/12 on Putnam 2025 in the AXLE post; no public access route found - [axiommath.ai](https://axiommath.ai/) (fetched homepage lists it no further; AXLE page mentions it)

Math Inc Gauss
- Search snippet: Math Inc has Gauss in limited form; beta testing with a select group, with early-access registration on its site - [search results](https://www.math.inc/gauss) (snippet; the page could not be fetched, DNS failed; math.inc homepage fetched and did not mention Gauss)
- OpenGauss (math-inc/OpenGauss) returned HTTP 404 when fetched directly, though a mirror appeared in search; treat its existence as unconfirmed.
- Gauss relies on natural-language scaffolding from human mathematicians, per search snippet (UNVERIFIED primary).

AlphaProof and DeepMind
- AlphaProof Nexus (paper arXiv 2605.22763, May 21, 2026 per search snippet): nine Erdos problems solved; formal Lean proofs in github.com/google-deepmind/alphaproof-nexus-results (snippet; not fetched). Treat as public results, not as a public prover.
- Original 2024 AlphaProof: no public API or weights found; sources conflict on whether the paper was published in Nature.
- AlphaProof Code (November 2026, per search snippet): verifies Signal protocol implementation; artifacts to be open-sourced.

Open-weight provers
- Leanstral 1.5 (mistralai/Leanstral-1.5-119B-A6B, fetched): Apache 2.0, 119B total parameters with about 6.5B active (MoE, 128 experts, 4 active), text and image input, 256k context. No Lean or Mathlib version stated; benchmark numbers only in an image. Example serving needs vLLM 0.24.0+ with `--tensor-parallel-size 4`. Not realistic on one consumer GPU.
- Pythagoras-Prover-4B (Pythagoras-LM/Pythagoras-Prover-4B, fetched): Apache 2.0, 4B, base Qwen3-4B, LoRA SFT then RL. MiniF2F-Test: pass@32 86.07%, pass@1024 88.11% (self-reported). Evaluation uses Lean 4.9.0-rc1, which is far behind v4.36.0, so expect porting work. Arxiv 2606.12594 (June 2026). Weights in BF16 about 8 GB; community GGUF quantizations linked from the card.
- DeepSeek-Prover-V2 (7B and 671B) remains the established baseline; 671B reports 88.9% pass ratio on MiniF2F-test (search snippet and model page, not fetched) - [HF page](https://huggingface.co/deepseek-ai/DeepSeek-Prover-V2-671B)
- Kimina-Prover, Goedel-Prover-V2, Seed-Prover 2.x: not checked in this session.

### Inferences
- Best option for a single consumer GPU among fetched sources: Pythagoras-Prover-4B, quantized, with the caveat that its benchmark uses an old Lean version. Verify on a small Lean v4.36 file before relying on it.
- For real analysis proofs, a general-purpose frontier model with a Lean checker loop (the workflow Anthropic used) is more practical than a 4B prover; this is inference.

### Gaps
- Aristotle's Lean version, free tier, and API terms not confirmed from primary pages.
- Gauss access and OpenGauss status unverified.
- Seed-Prover 2.x and Goedel/Kimina 2026 releases not checked.

## Key Question 7: Anthropic Lean formalization of Fermat's Last Theorem

### Takeaway
Anthropic published a Lean formalization of FLT on 4 Sep 2026 (its research page) and a follow-up on 9 Nov 2026 (Fable 5.2 model announcement). Kevin Buzzard checked the first proof and reported it compiles and uses only standard axioms, but says it adds no new mathematics and follows the older Darmon-Diamond-Taylor route, and that it proves FLT only for primes p >= 17 in his reading. Mathlib does not currently accept AI-generated review, so the proof is not in Mathlib.

### Cited Findings
- Anthropic research page (dated Sep 4, 2026): proof of FLT in Lean, "no positive integers a, b, c satisfy a^n + b^n = c^n for any n > 2"; follows a simplified Wiles proof from Darmon, Diamond and Taylor; 11 days, "working largely autonomously"; "dozens of Claude agents"; ~13 million lines of Lean (over 5x Mathlib); 30,300 computer-verifiable theorems, 29,500 used in final proof; about six billion output tokens from an internal model "roughly comparable to Claude Fable 5.1"; "it uses just Lean's three standard axioms"; a comparator "confirmed that the theorem's statement matches Mathlib's own statement of FLT"; tooling Prove2Me plus a Claude Code multi-agent harness; human input "occasional high-level instructions"; earlier failed attempts contributed about 7% of non-boilerplate lines; proof is on GitHub, builds on Mathlib; page does not say it is in Mathlib - [anthropic.com/research/formalizing-fermats-last-theorem](https://www.anthropic.com/research/formalizing-fermats-last-theorem) (fetched)
- Anthropic Fable 5.2 announcement (dated 9 Nov 2026, with an 11 Nov edit): earlier "unreleased research version of Claude" took 11 days with a purpose-built harness and a human researcher. A 1,000-agent Fable 5.2 team formalized FLT in about 30 hours with minimal human intervention, using 60 statements, a one-sentence sketch, definitions, and 47 lemmas from the earlier run, and a proof seven times shorter with about one third of the action tokens. Opus 5.5 with the same setup reached 26% in 18 hours. Single run per model. Fable 5.2 API model `claude-fable-5-2`, $8/M input, $40/M output - [anthropic.com/claude-fable-and-mythos-5-2](https://www.anthropic.com/claude-fable-and-mythos-5-2) (fetched). The page does not say whether the 30-hour proof is public.
- Buzzard, Xena blog post "FLT: Anthropic has beaten me to it" (4 Sep 2026): "I am on record as saying that I am 99.9% sure that the proof of FLT is OK." Compiled and ran comparator, "it checks out"; exceeds 13.4 million lines. "mathematically this work of anthropic tells us essentially nothing." Says it "only works for p >= 17" because the repo proves no Frey curve has a point of order p >= 17; FLT for odd regular primes already formalized by Best et al. Says it achieves "some of the aims" of his EPSRC-funded FLT project; Mathlib "will not currently accept AI reviews" - [xenaproject.wordpress.com](https://xenaproject.wordpress.com/2026/09/04/flt-anthropic-has-beaten-me-to-it/) (fetched). Note: a search summary attributes "extraordinary autoformalization achievement" to Buzzard; this quote was not confirmed on the fetched post.
- Xena follow-up posts: "How to Formalize All of Mathematics" (16 Oct 2026); "...and the proof is checked in Lean" (12 Nov 2026), which lists checks for statement correctness, compilation, standard axioms, and kernel soundness - [xenaproject.wordpress.com](https://xenaproject.wordpress.com/) (fetched)
- The FLT repo (github.com/ImperialCollegeLondon/FLT) is ongoing, "Blueprint: WIP", 1,713 commits on main, with no mention of Anthropic on the page - [repo](https://github.com/ImperialCollegeLondon/FLT) (fetched)

### Inferences
- Status: a complete Lean proof of FLT exists (per Anthropic and Buzzard's check). Its mathematical novelty is low, and its scope per Buzzard is p >= 17 with the classical reduction handled by the existing literature. The human Imperial project continues for the modern proof.
- The result should be described as "autoformalization of a classical proof, checked by Lean and a comparator, reviewed by Buzzard," not as a new theorem.

### Gaps
- The Nature coverage mentioned in one source was not checked.
- Whether the 30-hour Fable 5.2 proof is public, and its Lean version, was not confirmed.
- Buzzard's exact "extraordinary autoformalization" quote was not found on the fetched Xena post.
- The Zulip discussion was not fetched.

## Practical starting plan (what to do today)

1. Install elan and VS Code with `leanprover.lean4`. Verify the current elan command at https://lean-lang.org/install/manual/ first.
2. Create a project with Mathlib, confirm `lean-toolchain` says `leanprover/lean4:v4.36.0` (or the current mathlib4 pin), run `lake exe cache get`.
3. Install lean-lsp-mcp (`uv` then `claude mcp add lean-lsp uvx lean-lsp-mcp`) for agent use with goal states.
4. Check coverage with `#check` and `exact?` on improper integrals, FTC, and Picard-Lindelof before writing proofs.
5. For AI help: use a general frontier model with the Lean checker loop; optionally try AXLE (free, API key) for compile-and-verify; try Aristotle only after checking its pricing page; for local open models use Pythagoras-Prover-4B quantized, and test on v4.36 yourself.

## Source status
- Fetched directly this session: GitHub Lean releases and v4.36.0 tag; mathlib4 lean-toolchain; leanprover-community install/project page; lean-lang.org homepage and install page; mathlib.org undergrad; Anthropic FLT research page; Anthropic Fable 5.2 page; Xena FLT post and index; ImperialCollegeLondon/FLT; oOo0oOo/lean-lsp-mcp; lean-dojo/LeanDojo; harmonic.fun/aristotle; axiommath.ai releasing-axle and homepage; Leanstral 1.5 and Pythagoras-Prover-4B model pages; DeepSeek-Prover-V2 link.
- Search snippets only (not fetched): LeanHammer arXiv, HammerRank, AXLE docs, AlphaProof Nexus, AlphaProof Code, Gauss beta, OpenGauss 404.
- Not checked: Reservoir, Duper, lean-auto, Canonical, Kimina, Goedel, Seed-Prover 2.x, LeanDojo-v2, Math Inc Gauss primary page.
