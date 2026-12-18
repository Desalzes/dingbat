# AC-001 | Algebraic circuit complexity and tensor geometry (2026-11-26)

Status: source-scope intake and synthetic positive control executed; upstream proof verification open. No cryptographic application claimed.

## Sources and scope

- Anthropic release: https://github.com/anthropics/formal-math/tree/11b6c7e3c927df2658f513b6b68ea7f8929c62c5/vp-vnp (reference pin from prior intake; direct fetch blocked this session).
- OpenAI: repository head reported by connector 3344da59991ed94f9ba711217b29c1d760badfa6; scope https://github.com/openai/math/blob/main/lean/docs/379.md and history https://github.com/openai/math/blob/main/history.md inspected. November 24 hierarchy and circuit papers supersede November 23 result. Exact strict VF/VBP/VP/VNP inclusions, finite-dimensional tensor prices and characteristic-specific superpolynomial circuit bounds are reported formalized; infinite-dimensional extension and stronger quantitative grid/permanent bounds are not. Do not equate reported exact-circuit and border-circuit claims.
- External audit https://carlostoledo.co/vp-vnp/ reports 18/23 checks passed as of November 24 03:15 UTC, three checker implementations, two machines, standard axioms only for five main theorems, two blind statement bridges; no expert review. Remark N.6 follow-up not fully checked. It is external evidence, not our own replay.
- MM-001 overlaps on spectral geometry; share dependency extraction rather than duplicate it.

## Elementary transferable invariant (not a novelty claim)

Let G be a finite simple undirected graph and d a positive integer. Give each edge an equality tensor delta(i,j) on d labels; group incident half-edge indices into one mode per vertex. For a vertex bipartition S|T, let b be its number of crossing edges. The flattening rank of this tensor over ANY field is d^b. Proof: reorder modes and half-edge indices. Each crossing edge becomes an identity matrix of size d. Each internal edge contributes a nonzero vector on its own side (a rank-one factor). Kronecker product ranks multiply, giving the identity. In particular characteristic and label count need not agree. This is an exact graph-tensor identity, not a lower bound on arbitrary circuits, contracted scalar evaluations or arbitrary weighted tensors. It is an elementary positive control independent of the new conjectured theory.

## Executed experiment

Standalone Python oracle enumerates nonzero entries from edge labels, constructs sparse flattening rows and eliminates modulo p. All 192 tests passed: path4, star4, grid2; d=2,3 independently of p=2,3; all 16 cuts per graph. Exhaustive subset DP computes minimum peak boundary size for binary merging and linear prefix orders, including singleton inputs for both. Results (binary,linear): path4 (2,2), star4 (3,3), grid2 (2,2), path9 (2,2), tree7 (3,3), grid3 (4,4). No separation observed in these small examples. Width measures index capacity in an edge-local dense representation only; no runtime or arithmetic-gate inference. Initial inconsistent treatment of input singleton widths was corrected before reporting. No preregistration: exploratory control, not a confirmatory experiment.

Reproduce with python3 research_notes/ac001_graph_tensor_control.py. No Lean/Lake on execution host; no upstream proof build. No local checkout status verified. No historical Calc verdict changed.

## Next acceptance gate

1. Independently construct the formal statement for the edge-tensor rank identity; obtain elaborated dependencies and axiom closure, and use the existing Calc audit. Pin upstream repositories and comparator statements; rebuild independently before importing claims.
2. Before testing nontrivial weighted tensors, freeze graph families, coefficient distributions, finite fields, seeds and thresholds; compare boundary count, actual flattening rank and exact operation counts. Include zero and separable tensors as negative controls: a graph boundary alone is not a lower bound on their rank.
3. Test whether rank predicts compression of synthetic state sums better than graph width alone. Report null results and keep preprocessing separate. Do not reopen refuted BTN/algebraic-relation routes without model-specific evidence.
