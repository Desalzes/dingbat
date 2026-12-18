# Receipt v2 examples

Placeholder illustrations for `schemas/cert-receipt-v2.schema.json`. All digests are hashes of
placeholder labels, not of real artifacts, and the runner id is invented. Nothing here is a
verified result.

- `valid-dual-kernel.json`: passes with both authorities supplied.
- `invalid-inconclusive-secondary.json`: claims `DUAL_KERNEL_VERIFIED` while the second checker run is
  `INCONCLUSIVE`; fails with `DUAL_KERNEL_VERIFIED requires two distinct PASS checker runs` and an
  unsupported-level error.
- `challenge-manifest.json`: stand-in for the maintainer's frozen challenge manifest (authority for
  the statement hash).
- `trusted-runners.json`: stand-in for the trusted-runner list (authority for runner attestations).

```
node tools/research/cert-receipt.mjs research/receipt-v2-examples/valid-dual-kernel.json \
  --challenge-manifest research/receipt-v2-examples/challenge-manifest.json \
  --trusted-runners research/receipt-v2-examples/trusted-runners.json
```

Without `--challenge-manifest` the result is `UNAUTHENTICATED` (exit 3), never a plain OK. Without
`--trusted-runners` a kernel-level claim fails: an unattested receipt may carry at most
`EMPIRICAL_NUMERIC`. Exit codes: 0 OK, 1 failed, 2 usage, 3 unauthenticated.

Digest rule for `definitions.sha256` (key = `name`) and `evidence_manifest.sha256` (key = `path`):
SHA-256 over lines `<key><TAB><sha256><LF>`, sorted by line. `review.evidence_manifest_sha256` must equal
`evidence_manifest.sha256`.
