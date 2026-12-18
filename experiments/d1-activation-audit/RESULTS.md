# D.1 activation audit: results

Subject: whether the saving promised by OpenAI's Boolean tensor contraction theorem (Theorem D.1) switches on at any network size we can test. It does not. Date 2026-12-18. Not committed.

## What was run

    cd <engine-checkout>/experiments/d1-activation-audit
    systemd-run --user --scope -q -p MemoryMax=2G -p MemorySwapMax=0 nice -n 15 timeout 600 python3 audit.py | tee run.log

Seed 20261218 (Python `random`). One core. Wall time 0.28 s total (cap was 600 s, 2 GB). Output in `run.log`. `audit.py` reads no release file; constants (r = 64, epsilon = 2^-17, u_d, a_d, L, D_arr, Delta, H) are copied from the cited lines in SPEC.md.

## Numbers

Activation predicate at the root (C = 1, lambda = ceil(log2 s)); first lambda where each holds, by exact integer bisection, not brute force:

| condition | first lambda |
|---|---|
| u_0 >= 1 (recursion nontrivial, a >= 2) | 131072 = 2^17 |
| M > H, M >= 2 D_arr^2 Delta, M >= L D_arr, 2L <= Delta, L and D_arr <= s^(1/1000), a <= 4 epsilon lambda | 2 to 10 (hold trivially once a >= 1) |
| all of the above together | 131072 = 2^17, so s > 2^131071 (about 39,456 decimal digits) |
| also the literal asymptotic bound lambda^(4/5) <= u_0 | 38685626227668133590597632 = 2^85, so log2(log2 s) about 85 |

Testable sizes: for s = 6, 8, 12, 16, 20, 64, 1024, 10^6, 10^9, 2^64 edges, lambda is 3 to 64, u_0 = 0, so the predicate is false and the release prescribes direct summation (leaf rule, and its "fixed finite range of smaller sizes is handled by direct summation").

Exhaustive contraction on random bipartite networks (E edges, E/2 + E/2 vertices, random entries mod 1000003). The fast vectorised sum matched an independent pure-Python sum for E <= 12. Operation count (table lookups plus multiplies) is 2^E * |V| * 2 exactly:

| E | ops |
|---|---|
| 6 | 768 |
| 10 | 20,480 |
| 14 | 458,752 |
| 20 | 41,943,040 (0.12 s) |

## Conclusion and limits

At every size that can be tested, and at every size up to 2^131071 edges, the release's own parameters give u_0 = 0, so the recursion is inactive and the algorithm is plain 2^E enumeration. The first size where the formulas give a real recursion is about 2^131072 edges; under the stricter literal reading of eq. tensor-parameter-bounds it is about 2^(2^85). Both are astronomically beyond any cryptographic network (a b-bit curve gives networks of order 10^3 to 10^5 edges).

This audit cannot prove or disprove D.1. It only addresses finite-size usefulness: the saving, if the theorem is true, is vacuous at every size one can actually build. It says nothing about asymptotic correctness, and the hidden O-constants mean even above 2^131072 a real saving over 2^s is not shown here. It also does not test the hub's earlier 689x / 5390x measurements, which concern a different (exact-contraction) implementation.

## Evidence labels

- SOURCE_CHECKED: theorem statement and its hypotheses; parameter formulas and the "sufficiently large s" and "fixed finite range handled by direct summation" sentences; no numeric threshold or constant in the release (SPEC.md).
- REPLICATED: threshold values in the table, predicate false at the listed small sizes, exhaustive op counts and the fast/slow agreement for E <= 12 (`run.log`).
- UNVERIFIED: that the 2^17 reading (u_0 >= 1) is the authors' intended activation point rather than a weaker or stronger one; that C = 1 is representative (larger C only changes the packing conditions, which have enormous slack); the PDF page numbers (taken from the Bochum paper and the earlier notes, not re-checked in the PDF); correctness of D.1 itself; the recursion was not implemented.
