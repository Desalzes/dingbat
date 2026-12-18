# ECDLP upstream crosswalk — 2026-12-06

Follow-up to [frontier intake](ecdlp-frontier-intake-2026-12-06.md), under existing MW-003/004/005 workflow gates. Source metadata, selected source text and documentation retrieved from GitHub. No proof execution or imports.

## Immutable reference inventory

| Repository | Commit | Commit date UTC | GitHub license metadata | Disposition |
|---|---|---|---|---|
| [fast-ecdlp](https://github.com/kaarelkaarelson/fast-ecdlp/tree/d1deb5abe008e981206ed58cbd83012b6afc3740) | d1deb5abe008e981206ed58cbd83012b6afc3740 | 2026-11-02 | Apache-2.0 | isolated reference; verifier pattern |
| [ecdlp-lean-verification](https://github.com/KeyAIGit/ecdlp-lean-verification/tree/dd03dcf0bbb5071e084983d9356c9f70a54c07db) | dd03dcf0bbb5071e084983d9356c9f70a54c07db | 2026-12-03 | Apache-2.0 | theorem inventory; provenance crosswalk |
| [subexponential-ecdl-hillclimb](https://github.com/rohanarun/subexponential-ecdl-hillclimb/tree/e033209b72b888683d305152c482c85de11caebd) | e033209b72b888683d305152c482c85de11caebd | 2026-10-30 | MIT | claim/evidence workflow reference |
| [openai/math](https://github.com/openai/math/tree/231fff3d84657fd4e36282e32c099d048bbe6b68) | 231fff3d84657fd4e36282e32c099d048bbe6b68 | 2026-12-05 | Apache-2.0 | existing reference; compare with old pin |
| [Bochum](https://github.com/bochum-crypto/subexponential-ecdl/tree/de03d4b7e49c94086d2132d87af71a3fbb7b528d) | de03d4b7e49c94086d2132d87af71a3fbb7b528d | 2026-12-02 | not reported | existing reference; no copying pending rights review |

License metadata is not an audit of notices, third-party dependencies, or all files. No code vendored. Recursive trees returned complete for the first three sources. Dates refer to latest retrieved commit, not necessarily publication date.

## Source receipts

| Origin | Path | Git blob SHA |
|---|---|---|
| Calc master at read | CalcTheory/Counting.lean | 7e02c24950c835dd3389b10580ec3dca1a302d49 |
| Calc master at read | docs/mw003-registry.md | db3e0c40aabdeefc9b63269c481b0ec299277399 |
| KeyAI pinned above | Ecdlp/Proved/SemaevThreePoint.lean | c5eddfcd33c2150d954e3a0188d62f687178ca1d |
| KeyAI | VERIFIED.md | b715f0e82a4e9cc9c4c7a39a56765eb646b3a84b |
| KeyAI | TRUST_REPORT.md | 0d55dacc4889f872a36027e10427cc09b24e726e |
| fast-ecdlp | VERIFICATION.md | f1f3c1d9531efbec3d921f1573dd119ed1e532ca |
| fast-ecdlp | docs/CLAIMS.md | b4ec6ee525360859639ff120be4f9f10136a6cdc |
| hillclimb | CLAIMS.md | 3efd6d38ac90ccfa8b130ce128d0e0f467b781a1 |

## S3 statement-level crosswalk

Reviewed actual source signatures, not just README claims. All matches are retrieval suggestions, not formal equivalence or accepted imports.

- Calc `CalcTheory.Statements.s3_ordered_affine_triple_count`: finite additive commutative group; counts pairs of nonzero elements with nonzero sum. Cardinality statement, not an elliptic-curve coordinate identity.
- Calc `s3_rational_xtriple_count_even`: integer divisibility of the sum of two consecutive-integer products.
- Calc `s3_zero_count_union_overlap`: conditional integer identity under three cardinality relations. It is not by itself the full finite-field zero-set theorem.
- KeyAI `Ecdlp.Semaev.S₃_eq_addSubMap`: short-normal-form Weierstrass curve over a commutative ring; polynomial identity with Mathlib addSubMap.
- KeyAI `S₃_eq_zero_of_add_add_eq_zero`: field, three nonsingular affine points, zero group sum implies S3 vanishes.
- KeyAI `S₃_eq_zero_iff_exists_point`: field, first two nonsingular rational affine points; existence of a third nonsingular point satisfying one of two signed sum relations.
- KeyAI `S₃_eq_zero_iff_signed_sum`: field, all three nonsingular affine points supplied; S3 zero iff appropriate signed sum is zero.

These are complementary, not duplicates. The latter statements concern already supplied rational points (or two supplied points); they do not directly count all ordered field-coordinate triples, including coordinates that lift only on a twist. No assertion that the upstream repository lacks some other count theorem: the comparison covers only the inspected module. The standalone local S3 count draft and its prior-art Rybakov attribution are recorded in the roadmap but its separate checkout was not inspected. Characteristic-three and curve model hypotheses require exact elaborated comparison before any reuse.

## Verification lessons

1. KeyAI's trust report explicitly distinguishes kernel-only proofs from compiler-dependent native_decide results. Calc's strict rule rejects native_decide, so an upstream proved label is insufficient. Only import into the existing registry as EXPORTED_UNREVIEWED; no trust promotion without the local policy gate.
2. fast-ecdlp reports 42 standard-axiom audit lines, a clean Lean 4.35 build, and Comparator with a second kernel (nanoda). Its intentional sorry in the challenge is a specification, not an accepted proof. The separately checked solution is reported to match the challenge. Actual CI receipts not fetched/replayed here. Its claims table separates the formally checked theorem from broader paper arguments, and explicitly does not claim deployed-curve performance.
3. Hillclimb's CLAIMS.md uses status-specific evidence and explicit dependency IDs. Its assumption policy is weaker than Calc's strict proof policy, and a conditional node is not a theorem verified without hypotheses. Adopt the dependency/status vocabulary, not its promotion rule verbatim.

## Integration acceptance queue

- MW-003: retain existing registry rather than creating a new database; reference the immutable sources above as unreviewed discovery records. Add a separate receipt with origin commit, blob, declaration, original statement identity, exact elaborated statement identity, toolchain/lockfile, build log, dependency closure, allowed axioms, verifier identity and independent alignment review.
- MW-004: evaluate Comparator on a harmless finite-group cardinality fixture only after existing local environment and dependency approval; positive fixture and negative mismatch, compiler-trust, and unproved-target controls. Do not modify Calc's existing strict Lean audit or toolchain.
- MW-005: assess promotion errors using the already frozen synthetic targets. Report false acceptances, conditional-vs-unconditional errors, provenance completeness and reproducibility.
- No solver integration, real-target tests, key material, compute purchases, installs or changes to project priority. Local and remote divergence must be reconciled by manager before local pulls; never force push.

Status: documentation/source crosswalk completed, source pins captured, licensing and actual proof/CI replay remain open. All implementation and acceptance gates remain open.
