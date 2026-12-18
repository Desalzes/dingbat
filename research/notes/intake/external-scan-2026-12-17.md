# External scan, 17 Dec 2026 (four ChatGPT research streams, checked by Claude)

Four read-only ChatGPT chats in the Calc_Theory project searched for external material dated 1 Nov 2026 or later: RH and Lean (roadmap P0, P3), discrete logs (P5), algebra, tensors and ISP-LP (P4, P5), and AI-for-math infrastructure (P1, P2). Chats: [stream 1]([private ChatGPT link removed]), [stream 2]([private ChatGPT link removed]), [stream 3]([private ChatGPT link removed]), [stream 4]([private ChatGPT link removed]).

Checking: Claude queried the arXiv API and the GitHub API (metadata only: title, authors, dates, stars, license, release dates) and grepped the hub for each item. Nobody read the papers' mathematics. `SOURCE_CHECKED` below means the metadata matched; every mathematical claim is `UNVERIFIED` unless stated.

## Errors in ChatGPT's reports (do not propagate)

| Reported | What the APIs show |
| --- | --- |
| Pajo audit of the invariant-subspace formalizations is `arXiv:2612.02338v1` | That ID is "Weighted Steiner Tree in Subexponential Time" (Hajiaghayi, Mittal). Paper not found on arXiv by title; ID unknown. Locate via hexagonmath.org before citing. |
| `oritwoen/kangaroo` v0.1.0 released 12 Dec 2026 | v0.1.0 is 2025-12-12; the repo is at v0.8.0 (2026-04-01), last push 2026-04-02. Not new. |
| AutoformBench "26 Nov 2026 manuscript" (`2611.33165`) | arXiv v1 is dated 2026-10-04, before the window. Repo last push 2026-11-15. |
| "Tensor Degenerations for Matrix Multiplication" is `26010.13971` | Typo. It is `2610.13971v1`, Zhi-Wei Sun, 2026-09-14, before the window. Its claim (omega = 2) is extraordinary and unchecked here: `UNVERIFIED`. |
| `kzoacn/math` code is MIT | GitHub reports `NOASSERTION`. Binary-field v1.3 is released 2026-12-15, not 16 Dec. |
| `jakobmoosbauer/flips` registered 28 Nov 2026 | Repo last pushed 2025-12-09; only the artifact-registry record is recent. Not new. |

## New and metadata-checked (not in the hub before today)

| Item | Date | Why it matters | Status |
| --- | --- | --- | --- |
| QED_LEAF, a release gate for Lean 4 (Bajpai, Rheinbach), `arXiv:2612.17783v1` | 2026-12-10 | Receipt integrity and replay gates (P1, P2); re-checked 70,418 modules of an RH development | metadata `SOURCE_CHECKED`, claims `UNVERIFIED` |
| "Proof or Hack?" (Lin, Belkin), `arXiv:2612.15466v1` | 2026-12-09 | Detecting verifier exploits in AI-generated proofs (P1) | metadata `SOURCE_CHECKED` |
| Alternative proof of ERH for Dedekind zeta (Baiying Liu), `arXiv:2612.21460v2` | 2026-12-14, v2 12-15 | Proof alternative to compare with the ERH formalizations; author says Lean is in progress | metadata `SOURCE_CHECKED`, proof `UNVERIFIED` |
| RL for flip-graph matrix multiplication (Fu, Mortazavi), `arXiv:2612.14593v1` | 2026-12-09 | Learned search for tensor decompositions (P5); small formats only | metadata `SOURCE_CHECKED` |
| `kzoacn/math` binary-dlog v1.3, deterministic polynomial-time DLP in binary fields (Kaiyi Zhang) | 2026-12-15 | Extraordinary claim, same author as the sqrt(12) preprint already audited; reports Lean proofs of correctness and polynomial time | release `SOURCE_CHECKED`, claim `UNVERIFIED` (treat as high overstatement risk) |
| `mrubinst/openai-rh-explained` (Rubinstein, Waterloo), 1 star, no license | pushed 2026-12-14 | Readable guide to OpenAI's ERH release | repo `SOURCE_CHECKED` |
| `lefttosolve2/open-math-agents`, 398 stars | created 2026-11-25, pushed 12-18 | Proof provenance and dependency pinning discussions (P1, P2); the issue number ChatGPT cited was not checked | repo `SOURCE_CHECKED` |
| `facebookresearch/autoformbench` and `arXiv:2611.33165` | paper 2026-10-04, repo push 11-15 | 341-task Lean formalization benchmark, relevant to MW-005 | `SOURCE_CHECKED`, slightly before the window |
| `arhancanli/quantavane-fmm-records`, 0 stars | pushed 2026-11-21 | Claims 640 and 708 multiplications for 9x10x11 and 9x11x11 products, from the project's own timeline | repo exists; claims `UNVERIFIED` |

Also reported, not checked by Claude (web pages): FrontierMath Erdos results (Epoch AI), mathfell.com, vibemathlab.com tracker, the "Lean and AI Formalization" commentary, the PNAS Erdos unit-distance paper (DOI 10.1073/pnas.2621541123), MIT readable edition page. All `UNVERIFIED` by Claude.

## Already in the hub (ChatGPT listed them as new)

`josusanmartin/riemann` (P3 mapping note), `mccorvie/riemann-masullo`, `AndrewVSutherland/alpoge-anon-claude` and the MIT overview (ABC note), Dian Chen's `arXiv:2612.13952` (RH survey), Zhang's lattice-Gaussian-sum material (sqrt(12) intake).

## Negative results worth keeping

No new certified zeta-zero table or height record, no new Weil positivity constants, no new unconditional zero-free region, no Isabelle or Coq RH formalization, no LeanCert replacement, no new GPU Groebner source, no new post-November quantum ECDLP estimate and no newer receipt standard than `cert-receipt/v1` were found. These are coverage gaps of ChatGPT's search, not proof that none exist.

## Open follow-ups (none started)

1. Find the real Pajo audit paper (ISP-LP relevance, P4) and read its four-layer audit method.
2. Read the QED_LEAF paper against `cert-receipt/v1` and the MW release gate (P1, P2).
3. Zhang binary-field claim: the hub's sqrt(12) audit method applies; decide whether it is worth an audit given the author's record.
