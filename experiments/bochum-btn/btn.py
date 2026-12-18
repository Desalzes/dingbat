"""Core Boolean Tensor Network (BTN) data structures and exact contraction/verification."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Iterable, Sequence


@dataclass(frozen=True)
class Vertex:
    """A vertex in a Boolean Tensor Network with a Boolean predicate P_v."""

    name: str
    edges: tuple[int, ...]
    pred: Callable[[tuple[int, ...]], int]
    # Optional deterministic propagation helper: given a partial assignment dict,
    # if it can deduce forced bit values for some edges, return {edge_idx: bit}.
    # This is purely an accelerator for exact contraction; `pred` remains ground truth.
    propagator: Callable[[dict[int, int]], dict[int, int] | None] | None = None

    @property
    def degree(self) -> int:
        return len(self.edges)


@dataclass
class BTN:
    """Boolean Tensor Network (G, {P_v}_{v in V}) with named interface bit-slices."""

    num_edges: int = 0
    vertices: list[Vertex] = field(default_factory=list)
    # Maps logical word/bit names to tuples of edge indices (LSB first).
    interfaces: dict[str, tuple[int, ...]] = field(default_factory=dict)
    # Optional solver-only propagators (do not modify graph G or stats).
    aux_propagators: list[
        tuple[tuple[int, ...], Callable[[dict[int, int]], dict[int, int] | None | bool]]
    ] = field(default_factory=list)

    def alloc_edges(self, count: int) -> tuple[int, ...]:
        """Allocate `count` fresh edge indices."""
        start = self.num_edges
        self.num_edges += count
        return tuple(range(start, start + count))

    def alloc_word(self, name: str | None, width: int) -> tuple[int, ...]:
        """Allocate a `width`-bit word of edges, optionally registering it as an interface."""
        edges = self.alloc_edges(width)
        if name is not None:
            if name in self.interfaces:
                raise ValueError(f"Interface {name!r} already exists")
            self.interfaces[name] = edges
        return edges

    def add_vertex(
        self,
        name: str,
        edges: Sequence[int],
        pred: Callable[[tuple[int, ...]], int],
        propagator: Callable[[dict[int, int]], dict[int, int] | None] | None = None,
    ) -> Vertex:
        v = Vertex(name=name, edges=tuple(edges), pred=pred, propagator=propagator)
        self.vertices.append(v)
        return v

    @property
    def max_degree(self) -> int:
        return max((v.degree for v in self.vertices), default=0)

    def is_satisfying(self, assignment: Sequence[int]) -> bool:
        """Check whether a full assignment x in {0,1}^|E| satisfies every vertex predicate."""
        if len(assignment) != self.num_edges:
            raise ValueError(f"Expected {self.num_edges} bits, got {len(assignment)}")
        for v in self.vertices:
            bits = tuple(assignment[e] for e in v.edges)
            if v.pred(bits) != 1:
                return False
        return True

    def stats(self) -> dict[str, int]:
        return {
            "edges": self.num_edges,
            "vertices": len(self.vertices),
            "max_degree": self.max_degree,
        }


def int_to_bits(val: int, width: int) -> tuple[int, ...]:
    """Convert non-negative integer `val` to `width` bits (LSB first)."""
    if val < 0 or val >= (1 << width):
        raise ValueError(f"Value {val} does not fit in {width} bits")
    return tuple((val >> i) & 1 for i in range(width))


def bits_to_int(bits: Sequence[int]) -> int:
    """Convert LSB-first bit sequence to non-negative integer."""
    out = 0
    for i, b in enumerate(bits):
        out |= (b & 1) << i
    return out


def make_functional_propagator(
    in_edges: Sequence[int],
    out_edges: Sequence[int],
    func: Callable[[tuple[int, ...]], tuple[int, ...]],
) -> Callable[[dict[int, int]], dict[int, int] | None]:
    """Create a propagator that computes `out_edges` once all `in_edges` are known."""
    in_t = tuple(in_edges)
    out_t = tuple(out_edges)

    def prop(assign: dict[int, int]) -> dict[int, int] | None:
        if not all(e in assign for e in in_t):
            return None
        in_bits = tuple(assign[e] for e in in_t)
        expected = func(in_bits)
        updates: dict[int, int] = {}
        for e, bit in zip(out_t, expected):
            if e in assign:
                if assign[e] != bit:
                    return False  # Contradiction
            else:
                updates[e] = bit
        return updates

    return prop


def _propagate(
    btn: BTN,
    assign: dict[int, int],
    edge_to_verts: list[list[int]],
    stats: dict[str, int] | None = None,
) -> dict[int, int] | None:
    """Run fixpoint constraint propagation. Returns updated dict or None on contradiction.

    If `stats` is given, it accumulates `vertex_visits` (queue pops) and `pred_evals`
    (ground-truth predicate calls, including local domain narrowing).
    """
    if stats is None:
        stats = {}
    visits = 0
    evals = 0
    cur = dict(assign)
    queue = list(range(len(btn.vertices)))
    in_queue = [True] * len(btn.vertices)

    while queue or True:
        if not queue:
            # Run aux_propagators once vertex queue drains
            aux_changed = False
            for watch_edges, prop_fn in btn.aux_propagators:
                if all(e in cur for e in watch_edges):
                    res = prop_fn(cur)
                    if res is False:
                        _bump(stats, visits, evals)
                        return None
                    if res:
                        for e, b in res.items():
                            if e in cur:
                                if cur[e] != b:
                                    _bump(stats, visits, evals)
                                    return None
                            else:
                                cur[e] = b
                                aux_changed = True
                                for nvi in edge_to_verts[e]:
                                    if not in_queue[nvi]:
                                        queue.append(nvi)
                                        in_queue[nvi] = True
            if not aux_changed:
                break
            continue
        vi = queue.pop()
        in_queue[vi] = False
        visits += 1
        v = btn.vertices[vi]

        # 1. If all edges of v are assigned, check ground-truth predicate.
        if all(e in cur for e in v.edges):
            bits = tuple(cur[e] for e in v.edges)
            evals += 1
            if v.pred(bits) != 1:
                _bump(stats, visits, evals)
                return None
            continue

        # 2. Try custom propagator if present.
        if v.propagator is not None:
            res = v.propagator(cur)
            if res is False:
                _bump(stats, visits, evals)
                return None
            if res is not None:
                # Check for contradiction against already-assigned edges if propagator returned {}.
                # Note: make_functional_propagator checks conflicts; we handle conflicts explicitly below.
                changed = False
                for e, b in res.items():
                    if e in cur:
                        if cur[e] != b:
                            _bump(stats, visits, evals)
                            return None
                    else:
                        cur[e] = b
                        changed = True
                        for nvi in edge_to_verts[e]:
                            if not in_queue[nvi]:
                                queue.append(nvi)
                                in_queue[nvi] = True
                # Re-check if v is now fully assigned.
                if all(e in cur for e in v.edges):
                    bits = tuple(cur[e] for e in v.edges)
                    evals += 1
                    if v.pred(bits) != 1:
                        _bump(stats, visits, evals)
                        return None
                if changed:
                    continue

        # 3. For small unassigned degree (<= 6), do exact local domain narrowing.
        unassigned = [idx for idx, e in enumerate(v.edges) if e not in cur]
        if len(unassigned) <= 6:
            valid_vals: list[int] | None = None
            forced: list[int | None] = [None] * len(unassigned)
            any_sat = False
            base = [cur.get(e, 0) for e in v.edges]
            evals += 1 << len(unassigned)
            for mask in range(1 << len(unassigned)):
                for k, pos in enumerate(unassigned):
                    base[pos] = (mask >> k) & 1
                if v.pred(tuple(base)) == 1:
                    if not any_sat:
                        any_sat = True
                        for k, pos in enumerate(unassigned):
                            forced[k] = base[pos]
                    else:
                        for k, pos in enumerate(unassigned):
                            if forced[k] is not None and forced[k] != base[pos]:
                                forced[k] = -1  # Not forced
            if not any_sat:
                _bump(stats, visits, evals)
                return None
            for k, pos in enumerate(unassigned):
                val = forced[k]
                if val is not None and val >= 0:
                    e = v.edges[pos]
                    if e in cur:
                        if cur[e] != val:
                            _bump(stats, visits, evals)
                            return None
                    else:
                        cur[e] = val
                        for nvi in edge_to_verts[e]:
                            if not in_queue[nvi]:
                                queue.append(nvi)
                                in_queue[nvi] = True
    _bump(stats, visits, evals)
    return cur


def _bump(stats: dict[str, int], visits: int, evals: int) -> None:
    stats["vertex_visits"] = stats.get("vertex_visits", 0) + visits
    stats["pred_evals"] = stats.get("pred_evals", 0) + evals


class NodeLimitExceeded(Exception):
    """Raised by find_witness/contract when the DFS node budget is exhausted."""


def contract(
    btn: BTN,
    fixed_edges: dict[int, int] | None = None,
    branch_order: Sequence[int] | None = None,
    limit: int | None = None,
    stats: dict[str, int] | None = None,
    max_nodes: int | None = None,
) -> int:
    """Compute exact Contract(BTN) (or capped at `limit`) under optional fixed edges.

    `stats`, if given, accumulates `nodes` (DFS calls), `vertex_visits` and `pred_evals`.
    `max_nodes` raises NodeLimitExceeded once that many DFS nodes have been expanded.
    """
    if stats is None:
        stats = {}
    edge_to_verts: list[list[int]] = [[] for _ in range(btn.num_edges)]
    for vi, v in enumerate(btn.vertices):
        for e in set(v.edges):
            edge_to_verts[e].append(vi)

    order = list(branch_order) if branch_order is not None else list(range(btn.num_edges))
    init = dict(fixed_edges) if fixed_edges else {}

    def dfs(assign: dict[int, int]) -> int:
        stats["nodes"] = stats.get("nodes", 0) + 1
        if max_nodes is not None and stats["nodes"] > max_nodes:
            raise NodeLimitExceeded(stats["nodes"])
        prop = _propagate(btn, assign, edge_to_verts, stats)
        if prop is None:
            return 0
        # Find next unassigned edge in branch_order, or any unassigned edge.
        next_e = None
        for e in order:
            if e not in prop:
                next_e = e
                break
        if next_e is None:
            for e in range(btn.num_edges):
                if e not in prop:
                    next_e = e
                    break
        if next_e is None:
            # Full assignment: verify ground-truth predicates.
            full = [prop[e] for e in range(btn.num_edges)]
            return 1 if btn.is_satisfying(full) else 0

        total = 0
        for bit in (0, 1):
            prop[next_e] = bit
            total += dfs(prop)
            if limit is not None and total >= limit:
                return total
        del prop[next_e]
        return total

    return dfs(init)


def find_witness(
    btn: BTN,
    fixed_edges: dict[int, int] | None = None,
    branch_order: Sequence[int] | None = None,
    stats: dict[str, int] | None = None,
    max_nodes: int | None = None,
) -> list[int] | None:
    """Find a single satisfying assignment for BTN under optional fixed edges, or None.

    `stats`, if given, accumulates `nodes` (DFS calls), `vertex_visits` and `pred_evals`.
    `max_nodes` raises NodeLimitExceeded once that many DFS nodes have been expanded.
    """
    if stats is None:
        stats = {}
    edge_to_verts: list[list[int]] = [[] for _ in range(btn.num_edges)]
    for vi, v in enumerate(btn.vertices):
        for e in set(v.edges):
            edge_to_verts[e].append(vi)

    order = list(branch_order) if branch_order is not None else list(range(btn.num_edges))
    init = dict(fixed_edges) if fixed_edges else {}

    def dfs(assign: dict[int, int]) -> list[int] | None:
        stats["nodes"] = stats.get("nodes", 0) + 1
        if max_nodes is not None and stats["nodes"] > max_nodes:
            raise NodeLimitExceeded(stats["nodes"])
        prop = _propagate(btn, assign, edge_to_verts, stats)
        if prop is None:
            return None
        next_e = None
        for e in order:
            if e not in prop:
                next_e = e
                break
        if next_e is None:
            for e in range(btn.num_edges):
                if e not in prop:
                    next_e = e
                    break
        if next_e is None:
            full = [prop[e] for e in range(btn.num_edges)]
            return full if btn.is_satisfying(full) else None

        for bit in (0, 1):
            prop[next_e] = bit
            res = dfs(prop)
            if res is not None:
                return res
        del prop[next_e]
        return None

    return dfs(init)
