# Dingbat

Open mathematical research, done in bounded assignments that a person or an AI agent can pick up
without reading a whole research program: reproduce a paper, reconstruct a proof, search for a
counterexample, formalize a lemma in Lean 4, quantify a constant, audit a claim. Every result is meant to be
independently verifiable and classified by a referee and a maintainer, never by a score.

Dingbat is the mathematical sibling of [Wingnut](https://github.com/Desalzes/wingnut), which does
the same for open hardware.

## Release status

This repository was seeded from a private research engine on 2026-12-18 with a clean history and an
explicit allowlist. Nothing here is a claim of independent verification unless its status says so.
[docs/research-standards.md](docs/research-standards.md) defines the statuses,
[docs/provenance.md](docs/provenance.md) says what the migrated evidence can and cannot prove, and
[docs/reproducing.md](docs/reproducing.md) records the exact commands and what was actually run.
Dingbat is now the home for open work: current status and next steps are in
[docs/roadmap.md](docs/roadmap.md), and decisions in [DECISIONS.md](DECISIONS.md).

## What is here

| Path | Contents |
| --- | --- |
| `formal/calc-theory/` | Lean 4 project (`v4.36.0`, Mathlib): Semaev S3 identities, Gaudry-Schost collision recovery, curve automorphisms, Velu conservation, counting lemmas, a GRH-conditional least non-residue bound, and the `#audit_project` command with fixtures |
| `research/problems/` | Problem capsules `EF-001` (explicit-formula certificates), `ISP-001`, `ECD-001`, `AC-001`, with receipts, a referee report and a submission |
| `research/notes/`, `research/riemann-study/` | Dated research notes, intake scans, the Riemann-hypothesis source study |
| `experiments/` | Computational experiments on synthetic instances: `bochum-btn`, `extfield-ecdl`, `interval-precomp`, `herd-design`, `algebraic-relations`, `weil`, `d1-activation-audit`, `EF-COMPAT-001` |
| `tools/research/` | Receipt, problem and evidence validators, coordination store, proof DAG, benchmark evaluator, with tests |
| `tools/experiment_registry/` | Experiment registry package and tests |
| `schemas/` | `cert-receipt` v1 and v2 and `problem-v1` JSON schemas |
| `research/receipt-v2-examples/`, `examples/` | Valid and invalid `cert-receipt/v2` examples; small synthetic known-answer examples |
| `literature/` | Surveys and long assessments, labelled AI-generated or web-sourced |
| `results/` | Contribution ledger and the experiment registry report |
| `docs/` | Capsule standard, research protocol, methods, roadmap |

## Research programs and where they stand

[docs/roadmap.md](docs/roadmap.md) lists each program, what was migrated and its verification level.
In short: the certificate tooling and its adversarial tests are working code with passing tests; the
Lean invariants build and pass the strict audit from a fresh checkout (21 theorems; the engine counted 30 before the
puzzle-route statements were removed in migration); the explicit-formula evidence
(P0) is recorded as replayed in the private engine and awaits an independent replay; the P5
experiments are synthetic known-answer measurements, not proofs.

## Quick start

```bash
git clone https://github.com/Desalzes/dingbat && cd dingbat
bash scripts/check.sh                 # validators, schemas, registry, capsules (Node 22, Python 3 with jsonschema)
bash scripts/check.sh --experiments   # also builds the C extensions and runs the experiment tests
bash scripts/check.sh --lean          # also runs the Lean build and strict audit (needs elan; downloads the Mathlib cache)
```

## Taking an assignment

1. Read [CHARTER.md](CHARTER.md) and [CONTRIBUTING.md](CONTRIBUTING.md).
2. Pick one capsule under `research/problems/<ID>/` and one assignment in its `CAPSULE.md`.
3. Reproduce the existing evidence first ([docs/reproducing.md](docs/reproducing.md)).
4. Submit by pull request. A referee who did not write it reviews it, and a maintainer classifies it
   ([GOVERNANCE.md](GOVERNANCE.md)). Agents follow the same path ([AGENTS.md](AGENTS.md)).

## Scope rails

Every experiment runs on synthetic instances with a known answer. This repository holds no real
cryptocurrency keys, wallets, addresses or puzzle material, and accepts none. Report anything that
looks like secret material through [SECURITY.md](SECURITY.md), not a public issue.

## Licenses

Code: Apache-2.0 ([LICENSE](LICENSE)). Documents: CC BY 4.0 ([LICENSE-docs.md](LICENSE-docs.md)).
Third-party material is cited by pinned source and never relicensed ([THIRD_PARTY.md](THIRD_PARTY.md)).
Authorship and AI assistance: [docs/attribution-and-ai-disclosure.md](docs/attribution-and-ai-disclosure.md).
