# Ramanujan research track

Status: exploratory. All conjectures are unverified until independently reproduced and proved.

## Goal
Evaluate automated conjecture discovery, continued fractions, integer relations, q-series, modular forms, and proof certificates for use in Calc Theory. Keep this track separate from ECDLP experiments and do not imply a direct breakthrough on existing conjectures.

## Public repositories to evaluate
- https://github.com/RamanujanMachine/ramanujantools — symbolic matrices, recurrences, polynomial continued fractions.
- https://github.com/RamanujanMachine/RamanujanMachine — conjecture generation.
- https://github.com/RamanujanMachine/LIReC — integer-relation discovery.
- https://github.com/RamanujanMachine/Ramanujans-Dreams — automated mathematical exploration.
- https://github.com/RamanujanMachine/new-directions-in-irrationality — proof/certificate approaches.
- https://github.com/dozenalist/ModularFormsMod — Lean modular forms and congruences.
- https://github.com/tomdif/RamanujanLean — Lean q-series/partition examples.
- https://github.com/mag-and-krotons/ramanujan-machine-proofs — external claims requiring independent review.

## First reproducible milestone
1. Record upstream revisions, licenses, dependencies, and actual maintained state.
2. Reproduce a known continued-fraction identity using exact arithmetic; compare with an independent implementation.
3. Generate one candidate relation; distinguish numerical agreement from proof.
4. Produce a small, standalone Lean 4 theorem or certificate checker compatible with this repository's Mathlib version, if feasible.
5. Benchmark runtime and memory; record failures as well as successes.
6. Keep generated artifacts, source attribution, commands, expected outputs, and results in this directory.

## Acceptance criteria
- Runnable reproducibility instructions and tests.
- No unverified conjecture labeled as theorem.
- One independently checked mathematical result or a documented blocker.
- Evidence-backed recommendation on integration, with no modification to ECDLP production paths.

## Proposed structure
`research/ramanujan/`: README, experiments, certificates, benchmarks, reports (create subdirectories as needed).
