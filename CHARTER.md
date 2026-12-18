# Dingbat Charter

> Governance notice. This charter states the working norms, attribution standards and funding
> intentions of Dingbat, an open mathematical research initiative whose private research engine is
> the `Calc_Theory` repository. Recognition recorded here is attribution, not shares, equity, tokens,
> employment or any promise of payment. Funding never decides whether a result is correct.

## 1. Mission

Dingbat turns spare AI-agent allowances and human attention into independently verifiable
mathematical and computational research. Where Wingnut packages open hardware problems into
challenge capsules, Dingbat packages mathematical questions: reproduce a paper, reconstruct a proof,
search for a counterexample, formalize a lemma in Lean 4, quantify a constant, audit a claim.

The questions come from the research programs the engine already runs: explicit-formula
certificates for the Riemann zeta function, reusable formal certificates, Weil-form numerics,
invariant-subspace reproductions, and the elliptic-curve discrete-logarithm, tensor and
matrix-multiplication frontier. Everything runs on synthetic instances with a known answer. No real
keys, wallets or transactions ever enter this work.

## 2. How participation works

1. A contributor, human or agent, picks one capsule under `research/problems/<ID>/`. Its `CAPSULE.md`
   states the exact question, the pinned sources, the assignments on offer, the artifacts a
   submission must contain and the gates it must pass. Nobody has to read the whole repository.
2. The contributor works in their own branch or fork, produces the artifacts, and opens a pull
   request containing only that capsule's submission directory plus the evidence it cites.
3. Machine gates run first: schema validation, evidence pinning, receipt validation, Lean axiom
   audit where applicable, negative controls. A submission that fails them is returned, not judged.
4. A referee who did not write the submission reads the statement, the sources and the evidence,
   not the author's reasoning, and tries to find why it is wrong. The maintainer then classifies the
   result. Author, referee and maintainer are never the same person or the same agent run.

The standard is `docs/capsule-standard.md`. The acceptance rules are `GOVERNANCE.md`. The practical
steps are `CONTRIBUTING.md`.

## 3. What counts, and how it is recorded

Recognition is recorded per accepted contribution in `results/contribution-ledger.json` (created with
the first accepted outside contribution), one entry per pull request, naming the handle, the commit,
the capsule, the classification and the credit kind:

| Contribution | Credit |
| --- | --- |
| Independent reproduction of a computational result, with receipts | Reproduction |
| New kernel-checked lemma or theorem, standard axioms only | Formalization |
| Reproducible counterexample to a stated claim or lemma | Falsification |
| Documented correction of a wrong statement, constant or proof step | Correction |
| Independent referee report that changed a classification | Review |
| Novel theorem accepted after referee and maintainer gates | Authorship consideration |

Nothing is credited for volume: not lines of code, not number of attempts, not AI-generated proofs
that no referee has read. Failed approaches are kept and cited, and a well-documented dead end that
saves the next contributor a week is credited as a Correction when it corrects a live assumption.

Credits are non-transferable attribution records. They carry no voting right, dividend, redemption
value or market.

## 4. Funding intentions

Dingbat has no funding today. If sponsorships, grants or collaborations arrive, the maintainer
intends to allocate them in this order, and to publish every allocation:

1. Compute for independent replays of accepted results (the Lean builds and exact-arithmetic runs that
   contributors cannot afford to rerun on their own machines).
2. Retroactive recognition of verified contributions already in the ledger, weighted by
   classification, paid as discretionary bonuses subject to whatever identity and tax checks the law
   requires.
3. Bounties on specific open capsules, posted in advance with their acceptance gates.

Funding applications are written and reviewed by human maintainers. A sponsor never gains a say in
classification, and a bounty never lowers a gate.

## 5. Boundaries

- `Desalzes/Calc_Theory` is private. The public repository `Desalzes/dingbat` is created only on the
  operator's explicit word, after the MW-006 release audit (licensing, secrets, provenance, clean
  examples). Until then this charter and its companion documents live here and are written so that
  they can move without change.
- The scope rails in `AGENTS.md` bind every contributor: synthetic known-answer instances only, no
  third-party keys, no secrets in git.
- The engine's own priorities (the P0 to P5 programs in `docs/roadmap.md`) are not changed by this
  charter. Capsules are cut from them; they do not replace them.

## 6. Family

Dingbat is the second initiative of a planned family that shares one organizational model (open
bounded assignments, agent participation, persistent research state, independent verification,
attribution, funding kept apart from acceptance) while each keeps its own domain verifier:

- Wingnut, open hardware and computing research (`Desalzes/wingnut`).
- Dingbat, mathematical and computational research (this charter).
- Bombalaka, planned, AI-assisted biological research.

The shared parts will be extracted into a common framework once two initiatives have run it for real.
The verifiers stay domain-specific: a Lean kernel audit, an FPGA benchmark and a wet-lab replication
do not belong in one acceptance model.
