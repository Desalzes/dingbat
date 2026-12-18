# Equality-edge flattening: an introductory exact-arithmetic control

This educational example is a bounded computational check, not a novel theorem, a formal proof, or an independent replication. It uses one separate half-edge index per incident edge, not one shared index per vertex.

For a finite simple undirected graph, put a d-by-d identity/equality factor on each edge and group the half-edge indices at each vertex. Across a vertex cut with b crossing edges, the expected matrix rank is d^b. Internal edges produce a nonzero vector on one side; crossing edges give an identity factor. The tensor product rank argument is a proof sketch only; formal and independent review remain pending.

Frozen toy scope: empty graph, single edge, path of length two, triangle, two disjoint edges; all 16 subsets of a four-vertex label set; d in {1,2,3}; prime fields F_2, F_3, F_5, F_7. Expected 960 comparisons including repeated cuts. Build dense flattenings from explicit index equality, then compute rank by modular row elimination. Additional zero, rank-one and identity controls and invalid input cases. No performance claim; no extrapolation to general vertex tensors or asymptotic contraction complexity.

Run from scaffold root: node --test research/examples/equality-edge/control.test.mjs

No external dependencies, no keys, no GPU. Independent reproduction should report Node version, command and test output. A mismatch is a result to report, not a reason to silently change the scope.
