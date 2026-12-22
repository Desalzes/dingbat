# Dingbat

**Open, falsification-first mathematical research in bounded capsules that a mathematician, engineer, or AI coding agent can pick up in 15 minutes.**

AI systems now generate millions of lines of Lean and thousand-page preprints faster than humans can read them. Dingbat turns spare human judgment and AI compute into **independently verifiable mathematical audits, reproductions, counterexamples, and Lean 4 formalizations** -- where catching a subtle statement mismatch or proving a clean negative result is credited just as highly as proving a theorem.

Dingbat is the mathematical sibling of [Wingnut](https://github.com/Desalzes/wingnut) (open computing architecture) and builds on standalone verified components such as [semaev-s3-zero-count](https://github.com/Desalzes/semaev-s3-zero-count).

## Highlights: Proofs, Catches & Refutations

Evidence status and formal status are distinct, and independent replay, referee review and novelty are recorded separately ([docs/research-standards.md](docs/research-standards.md)). A passing Lean build alone does not establish statement fidelity or maintainer acceptance. The open and closed pull requests referenced below contain reported checks that are not necessarily accepted into `main`.

| Item | Mathematical Question | Current Finding | Status & Verification |
| :--- | :--- | :--- | :--- |
| **Semaev $S_3$ & Curve Invariants** ([`formal/calc-theory/`](formal/calc-theory/)) | Exact zero count of Semaev's 3rd summation polynomial over odd $\mathbb{F}_q$, Gaudry-Schost collision recovery, Vélu conservation, GRH non-residue bound | **21 invariant theorems** proved with zero `sorry` and standard axioms only; the exact Semaev zero-count formula is verified separately in [semaev-s3-zero-count](https://github.com/Desalzes/semaev-s3-zero-count) | Replayed here (Lean `v4.36.0` + `#audit_project`) |
| **Explicit-Formula Bridge (`EF-001`)** ([`research/problems/EF-001/`](research/problems/EF-001/CAPSULE.md)) | Unify 3 Lean zeta libraries (`zeta23`, `LeanCert`, `zeta-lab`) to certify explicit-formula sums over the first 29 zeta zero brackets | Same-project replay reported in [PR #5](https://github.com/Desalzes/dingbat/pull/5) (closed, unmerged); documented support-radius mismatch: `IntervalBridge` proves $a = 4/5$ vs. frozen spec $a = 1/2$ | Recorded G1/G2 receipts; independent replay and radius alignment open |
| **Subexponential ECDLP & D.1 Audit (`ECD-001`)** ([`experiments/d1-activation-audit/`](experiments/d1-activation-audit/RESULTS.md)) | Do late-2026 Boolean tensor network and $L_q[1/2, \sqrt{12}]$ preprints speed up concrete elliptic-curve discrete logs? | **Finite-size vacuous:** Theorem D.1 recursion activates only above $s > 2^{131,071}$ edges; supplementary Lean build assumes 7 unproved `Schedule` cost bounds ([PR #6](https://github.com/Desalzes/dingbat/pull/6)) | Reported D.1 audit · [PR #6](https://github.com/Desalzes/dingbat/pull/6) under review |
| **Reflexive $L^p$ Invariant Subspaces (`ISP-001`)** ([`research/problems/ISP-001/`](research/problems/ISP-001/CAPSULE.md)) | Clean-room kernel replay and statement audit of bounded operators without nontrivial closed invariant subspaces (`arXiv:2612.12033`) | Isolated Lean `v4.34.1` build (8,938 modules) passes standard-axiom audit + fault-injected `sorry` negative control ([PR #4](https://github.com/Desalzes/dingbat/pull/4)) | Build and audit reported in open PR; statement referee still needed |
| **GLV $C_6$ Folding Geometry** ([PR #7](https://github.com/Desalzes/dingbat/pull/7), [`experiments/herd-design/`](experiments/herd-design/PROJECT.md)) | Can 6-fold endomorphisms $\{\pm P, \pm\lambda P, \pm\lambda^2 P\}$ drop `secp256k1` interval Kangaroo below $\sqrt{3\pi/8}\sqrt{N} \approx 1.0854\sqrt{N}$? | **1D impossible** ($\lvert I \cap \lambda I \rvert \le 7$ for $W \le 2^{128}$); **2D square-box corrected** to $\sqrt{3\pi/16}\sqrt{N} \approx 0.7675\sqrt{N}$ via 6-petal $1.5\lvert B\rvert$ hull ($0.6267\sqrt{N}$ holds on $C_6$ hexagons) | `EXPLORATORY` (reported checks; branch not merged) |

## Pick How You Want to Contribute (5 Minutes to Deep Lean)

You do not need to read the entire roadmap or compile 10 GB of Mathlib to make a credited contribution:

1. **5 Minutes · Browser Only (Zero Install) -- Be a Blind Statement Referee:**
   Open any active capsule under [`research/problems/`](research/problems/), compare the plain-English mathematical statement in `CAPSULE.md` against the pinned paper or Lean theorem signature, and flag hidden hypotheses, parameter drift, or uncited prior literature.
2. **60 Seconds · Zero-Dependency Python & Repository Gate Check:**
   ```bash
   git clone https://github.com/Desalzes/dingbat && cd dingbat

   # 1. Run a self-contained pure-Python verification (< 1 second, stdlib only)
   python3 experiments/d1-activation-audit/audit.py

   # 2. Validate capsule schemas, evidence pins, receipts & negative controls (Node 22, Python 3 + jsonschema)
   bash scripts/check.sh
   bash scripts/check.sh --experiments   # Builds C extensions & runs synthetic known-answer suites
   bash scripts/check.sh --lean          # Builds Lean 4.36.0 invariants & runs strict axiom audit
   ```
3. **30–90 Minutes · Claim a Bounded Capsule Assignment:**
   Pick one lettered assignment below, reproduce existing evidence ([docs/reproducing.md](docs/reproducing.md)), and open a pull request touching only `research/problems/<ID>/submissions/<handle>-<assignment>/` with at least one fault-injected negative control ([CONTRIBUTING.md](CONTRIBUTING.md)).
4. **60 Seconds · Point an AI Coding Agent (`Claude Code`, `Codex`, `Gemini CLI`, `Cursor`) at a Capsule:**
   > *"Read `AGENTS.md`, `docs/capsule-standard.md`, and `research/problems/ISP-001/CAPSULE.md`. Take Assignment B (statement-to-paper alignment). Work only inside `research/problems/ISP-001/submissions/<handle>-B/`, pin every source, include a negative control, and report exact claim-level statuses."*

## Open Capsules & Assignments

| Capsule | Mathematical Problem | Open Assignments | Toolchain & Resource Footprint |
| :--- | :--- | :--- | :--- |
| **[`EF-001`](research/problems/EF-001/CAPSULE.md)** | Explicit-formula certificate compatibility (`zeta23` + `LeanCert` + `zeta-lab`) | Align $a = 1/2$ frozen statement vs. $a = 4/5$ `IntervalBridge`; independent clean-checkout G2/G3 replay | Lean `v4.35.0-rc2` · ~7.1 GB peak RAM (`IntervalBridgeData`) |
| **[`ISP-001`](research/problems/ISP-001/CAPSULE.md)** | Reflexive $L^p$ operator without closed invariant subspaces (`arXiv:2612.12033`) | **B:** Paper-to-Lean statement & `IsQuasinilpotent` audit (no build needed) · **C:** Prior-art check vs. $\ell^2$ construction | **B/C:** Browser / Markdown only · **A:** Lean `v4.34.1` (~10 GB RAM) |
| **[`ECD-001`](research/problems/ECD-001/CAPSULE.md)** | Dependency & constant audit of claimed $L_q[1/2, \sqrt{12}]$ ECDLP preprint | **B:** Dependency DAG · **C:** Single-tape cost derivation · **D:** Concrete crossover vs. Pollard rho on synthetic curves | Python 3 + Markdown (no Lean build required for B–D) |
| **[`AC-001`](research/problems/AC-001/problem.json)** | Equality-edge tensor flattening rank identity ($d^b$) | Formalization & independent referee pass on `problem.json` proof graph | Python 3 / Lean 4 (`v4.36.0`) |

## Recognition, Refereeing & Funding Pledge ([`CHARTER.md`](CHARTER.md))

Every accepted contribution is intended to be recorded in [`results/contribution-ledger.json`](results/contribution-ledger.json) across six first-class credit types: **Reproduction**, **Formalization**, **Falsification**, **Correction**, **Review** (blind hostile refereeing that catches a flaw or changes a classification), and **Authorship consideration**.

- **Strict Three-Role Separation ([`GOVERNANCE.md`](GOVERNANCE.md)):** Author, blind referee (who inspects the statement, pinned sources, and evidence without seeing the author's chain-of-thought), and classifying maintainer are never the same person or agent run.
- **Signal Over Volume:** Unreviewed AI proof dumps earn zero credit. A 20-line counterexample, non-vacuity check, or parameter-mismatch catch that saves the next researcher a week earns permanent attribution.
- **Transparent Funding Priority ([`CHARTER.md`](CHARTER.md)):** Ledger credits are open-source attribution records, never equity, shares, or tokens. If sponsorships or grants arrive, the charter states a discretionary allocation intention (not a promise of payment): (1) public replay compute for heavy Lean and exact-arithmetic builds, (2) retroactive bonuses to verified ledger contributors, and (3) posted capsule bounties.

## Repository Map & Provenance

| Path | Contents |
| :--- | :--- |
| [`formal/calc-theory/`](formal/calc-theory/) | Lean 4 (`v4.36.0`, Mathlib) invariants: Semaev $S_3$, Gaudry-Schost recovery, curve automorphisms, Vélu conservation, GRH non-residue bound, and `#audit_project` |
| [`research/problems/`](research/problems/) | Bounded problem capsules (`EF-001`, `ISP-001`, `ECD-001`, `AC-001`), `cert-receipt/v1` kernel receipts, blind referee reports, and submissions |
| [`research/notes/`](research/notes/) & [`research/riemann-study/`](research/riemann-study/SYNTHESIS.md) | Dated technical audits, constant extractions, and the 2026 Riemann-hypothesis formalization synthesis |
| [`experiments/`](experiments/README.md) | Synthetic known-answer experiments: `EF-COMPAT-001`, `weil` (exact $\text{LDL}^T$ positivity), `d1-activation-audit`, `bochum-btn`, `herd-design`, `interval-precomp`, `extfield-ecdl`, `algebraic-relations` |
| [`tools/`](tools/) & [`schemas/`](schemas/) | Validators for `problem-v1`, `cert-receipt` v1/v2 ([`research/receipt-v2-examples/`](research/receipt-v2-examples/README.md)), evidence pinning, proof DAGs, and the experiment registry |
| [`docs/`](docs/roadmap.md) & [`results/`](results/README.md) | Live [roadmap](docs/roadmap.md), [capsule standard](docs/capsule-standard.md), [provenance & migration boundaries](docs/provenance.md), [reproduction guide](docs/reproducing.md), and [contribution ledger](results/contribution-ledger.json) |

## Scope Rails & Licenses

- **Synthetic Known-Answer Instances Only:** Every cryptographic and discrete-log experiment runs strictly on synthetic instances with a known answer. This repository holds and accepts **zero** real cryptocurrency keys, wallets, addresses, or puzzle material. Report any suspected secret material via [SECURITY.md](SECURITY.md), never in a public issue.
- **Provenance Boundary:** Seeded with a clean allowlisted history on 2026-12-18 ([DECISIONS.md](DECISIONS.md)); migrated claims carry only the verification status explicitly documented in [docs/provenance.md](docs/provenance.md) and [docs/roadmap.md](docs/roadmap.md).
- **Licenses:** Code is licensed under **Apache-2.0** ([LICENSE](LICENSE)); documentation, notes, and capsules under **CC BY 4.0** ([LICENSE-docs.md](LICENSE-docs.md)). Upstream works are cited by pinned source and never relicensed ([THIRD_PARTY.md](THIRD_PARTY.md), [docs/attribution-and-ai-disclosure.md](docs/attribution-and-ai-disclosure.md)).

