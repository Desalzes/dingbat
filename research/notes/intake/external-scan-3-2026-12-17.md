# External scan, round 3, 17 Dec 2026 (Lean checker survey, ISP-LP source check)

Follows [round 2](external-scan-2-2026-12-17.md). Three read-only ChatGPT chats: [ISP-LP source verification]([private ChatGPT link removed]) (results folded into round 2), [Lean statement-fidelity and checker tools survey]([private ChatGPT link removed]), and an IACR ePrint, ECCC and Zenodo sweep ([chat]([private ChatGPT link removed]), read and spot-checked, section below).

Checking: Claude queried GitHub metadata for every repo below and inspected the local Lean toolchain. Statuses follow `docs/research-protocol.md`.

## Result that changes the P0 and P1 plan: the unified toolchain already ships independent checkers

ChatGPT said Lean 4.35 bundles `leanchecker`, a `--paranoid` mode and the con-* kernels. Claude checked the toolchain the hub uses for G2 and G3 (`~/.elan/toolchains/leanprover--lean4---v4.35.0-rc2/bin`): it contains `leanchecker`, `leanchecker-paranoid`, `con-leche`, `con-ron`, `lean4lean`, `nanoda_bin` and `leanexport`, and `lake check [--from-export FILE] [--paranoid] [--inadvisably-no-sandbox]` is a real subcommand ("builds the default targets, exports them, replays the result through the kernel, erroring on any use of non-standard axioms"). `SOURCE_CHECKED` (local binaries and help text present; nothing was run).

Consequence: the G3 bridge modules and the six existing receipts can be replayed through several independent kernels at no cost, which is the route to the `DUAL_KERNEL_VERIFIED` level the receipt schema names and to the independent-replay gates in issue #11. This is a route only: nothing was run, so no certificate may be promoted on this note. Not run yet; the heaviest G3 module peaks near 7 GiB, so run it caged with free memory and not while [private sibling project] needs the machine.

## Tool inventory (ChatGPT's survey, repo metadata checked by Claude)

| Tool | Repo (metadata checked) | What it adds | Caveat |
| --- | --- | --- | --- |
| Comparator | `leanprover/comparator`, Apache-2.0, last push 2026-10-14, **archived** | trusted challenge versus submitted solution statement comparison | archived (ChatGPT omitted this); ChatGPT says Lean 4.35 has integrated comparator functionality: `UNVERIFIED` |
| SafeVerify | `GasStationManager/SafeVerify`, Apache-2.0, push 2026-04-22 | checks submitted proofs against specs, metaprogramming defenses | indexed release targets Lean 4.27; v4.35 compatibility unverified |
| formal-conjectures | `google-deepmind/formal-conjectures`, Apache-2.0, push 2026-12-18, 1,552 stars | independently maintained formal statements to compare against | Lean 4.33.1 snapshot per ChatGPT |
| lean4checker | `leanprover/lean4checker`, archived, push 2026-03-25 | legacy replay of `.olean` | superseded by `leanchecker` |
| leanchecker, `lake check --paranoid` | bundled in the toolchain (verified locally) | replay and multi-kernel check | does not check statement fidelity |
| lean4lean | `digama0/lean4lean`, Apache-2.0, push 2026-12-14 | independent kernel written in Lean | shares design with the original kernel |
| con-leche, con-ron, con-agua | `leanprover/con-*`, Apache-2.0, push 2026-12-17 | formally related independent checkers (Lean, Rust, x86-64 assembly) | con-leche and con-ron are bundled (binaries present); con-agua is not in the toolchain bin |
| axiom-audit | `leanprover-community/axiom-audit`, Apache-2.0, push 2026-12-17, 9 stars | transitive axiom allowlist over the kernel environment | compatibility with v4.35 not established |
| lean4export | `leanprover/lean4export`, Apache-2.0, push 2026-11-30 | export format for external checkers | an exporter, not a verifier |

Everything about what each tool "checks" and "does not check" is ChatGPT's reading of repository documentation: `UNVERIFIED` beyond the metadata above. None of these tools checks that a formal statement matches the intended mathematics.

## IACR ePrint, ECCC, Zenodo sweep (ChatGPT, spot-checked by Claude)

ChatGPT reports IACR ePrint, Zenodo, OSF and HAL were blocked (no listings opened), so the discrete-log ePrint side is not covered at all; it did open the ECCC 2026 listing. It reports eight ECCC items, all tensor, algebraic-circuit or additive-combinatorics theory, none a new discrete-log algorithm. Claude fetched each report page with a browser user-agent: all eight (TR26-295, 298, 299, 300, 301, 359, 362, 377) resolve to real ECCC report pages (`SOURCE_CHECKED` for existence only; titles, authors and dates below are ChatGPT's and `UNVERIFIED` by Claude; the plain `curl` default user-agent is refused by ECCC).

| Report | Reported content (ChatGPT) | Relevance |
| --- | --- | --- |
| TR26-295 (3 Nov) Saraf, Shringi | deterministic low-rank tensor decomposition, runtime k^O(k^2) poly(n,d), over R and C | P5 tensor decomposition |
| TR26-298 (4 Nov) Li | semidirect sums of tensors and the omega <= 9/4 claim | P5, matrix multiplication exponent |
| TR26-299 (4 Nov) Agarwal et al. | approximate polynomial satisfiability in the counting hierarchy | P5 polynomial systems |
| TR26-300, TR26-301 (4 Nov) Arvind-Joglekar, Hrubes | noncommutative factor closure; asymptotic non-negative rank separations | background only |
| TR26-359 (3 Dec, rev. 9 Dec) Raz | exponential lower bounds for noncommutative circuits | background only |
| TR26-362 (6 Dec) Hosseini, Kelley, Lovett | Bogolyubov-Ruzsa improvements in F_2^n | background only |
| TR26-377 (16 Dec) Guo | deterministic depth-4 identity testing, fixed parameters, characteristic zero | background only |

None changes a roadmap item; TR26-295 and TR26-298 are the two worth reading for P5.

## Open follow-ups (none started)

1. Run `lake check --paranoid` (or `leanchecker --fresh` plus con-leche and con-ron) over the G3 bridge modules in `<engine-checkout>`, caged and niced; record the result as a receipt. This is Claude local work, needs the operator's go for the memory cost.
2. IACR ePrint, Zenodo, OSF and HAL were blocked for ChatGPT, so no discrete-log ePrint coverage exists yet; a different route (Claude fetching ePrint listings with a browser user-agent, or the operator's browser) is needed.
3. Decide whether `axiom-audit` or Comparator-style statement protection should enter the MW-006 release audit, given the QED_LEAF gap list in round 2.
