# TRUST MODEL — EF-COMPAT-001

What is trusted, what is checked, and what is never trusted.

## Never trusted (hard rules, inherited from the hub)

- `native_decide`, `sorry`, custom axioms, or unproved statements in any experiment-produced proof. Any new invariant must be a frozen `Prop` with its theorem, kernel-checked.
- An upstream theorem "because it was checked under another Lean version". Truth does not transfer across toolchains; only certificate data does.
- README or chat claims. Everything is CLAIMED until reproduced here (Phase 1).
- Prose equivalences between definitions. Bridges must be proved (Phase 3).

## Per component

| Component | Trusted | Checked here |
|---|---|---|
| zeta23 (A) | Nothing beyond Lean kernel + Mathlib axioms actually used by the imported closure; `#print axioms` output is recorded, not assumed | Minimal import closure rebuilds; axiom audit A2; statement inspected (zero configuration, analytic multiplicity) |
| LeanCert (B) | Lean kernel only, in `trust := kernel` mode; native mode is out of scope for certificates | `#print axioms` on every fixture; no native fallback allowed; fixtures LC-01..LC-05 |
| zeta-lab (C) | Lean kernel for its height-100 theorems | Count-29, completeness/multiplicity, and — critically — whether certified ordinate brackets are exposed (C3); a count alone cannot feed a weighted zero sum |
| zeta/Mercuri (D) | Not on the critical path; independent comparison only | Built separately; Enclosure results compared against B/C |

## Trust boundaries between components

- Certificate data (rational/dyadic interval witnesses) may cross toolchain boundaries as data; the receiving environment must re-check it with its own kernel before use.
- Any bridge module must prove: same zeta definition, same zero carrier, analytic order equals certificate multiplicity, same counted interval and endpoint convention, correct negative-ordinate reconstruction, certified brackets enclose actual zeros, Fourier sign/2π normalization, and that the numerical checker bounds the actual analytic expression.
- Off-critical-line simplifications valid at low height must not be extended to the infinite tail without proof.

## Provenance rules

- Every pinned input: URL, full SHA, timestamp, toolchain, license in `sources.lock.json` (captured by local `git rev-parse`, 2026-12-13).
- Every result recorded in `STATUS.md` with the command that produced it and the log file in `logs/`. Failures and timeouts are recorded, never deleted.
- ChatGPT-authored design decisions are labeled as such in `EXPERIMENT.md`; they are research design, not established results.
