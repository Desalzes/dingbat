"""Boolean tensor network circuits and 3-point tensor-contraction ECDLP solver."""
from dataclasses import dataclass, field
from math import ceil, isqrt
import random

from src.curve.ops import InstrumentedCurve
from src.curve.tiny import Curve, Point
from src.relations.two_point import negate
from src.solvers.incremental_rank import IncrementalModularMatrix
from src.solvers.index_calculus import _build_pair_table, _lookup_pair_table
from src.solvers.modular_rank import scalar_mul


@dataclass
class Gate:
    """Boolean gate defining output wire as a function of input wires."""

    out: int
    op: str  # "XOR", "AND", "OR", "NOT", "MUX"
    inputs: tuple[int, ...]


class BooleanCircuit:
    """Pure Boolean gate netlist with constant propagation for modular arithmetic."""

    def __init__(self):
        self.next_wire = 0
        self.const_zero = self._new_wire()
        self.const_one = self._new_wire()
        self.constants: dict[int, int] = {self.const_zero: 0, self.const_one: 1}
        self.input_wires: list[int] = []
        self.gates: list[Gate] = []

    def _new_wire(self) -> int:
        w = self.next_wire
        self.next_wire += 1
        return w

    def add_input_bus(self, width: int) -> list[int]:
        wires = [self._new_wire() for _ in range(width)]
        self.input_wires.extend(wires)
        return wires

    def const_bus(self, value: int, width: int) -> list[int]:
        return [self.const_one if (value >> i) & 1 else self.const_zero for i in range(width)]

    def gate_not(self, a: int) -> int:
        if a in self.constants:
            return self.const_one if self.constants[a] == 0 else self.const_zero
        w = self._new_wire()
        self.gates.append(Gate(w, "NOT", (a,)))
        return w

    def gate_and(self, a: int, b: int) -> int:
        ca = self.constants.get(a)
        cb = self.constants.get(b)
        if ca == 0 or cb == 0:
            return self.const_zero
        if ca == 1:
            return b
        if cb == 1:
            return a
        if a == b:
            return a
        w = self._new_wire()
        self.gates.append(Gate(w, "AND", (a, b)))
        return w

    def gate_or(self, a: int, b: int) -> int:
        ca = self.constants.get(a)
        cb = self.constants.get(b)
        if ca == 1 or cb == 1:
            return self.const_one
        if ca == 0:
            return b
        if cb == 0:
            return a
        if a == b:
            return a
        w = self._new_wire()
        self.gates.append(Gate(w, "OR", (a, b)))
        return w

    def gate_xor(self, a: int, b: int) -> int:
        ca = self.constants.get(a)
        cb = self.constants.get(b)
        if ca is not None and cb is not None:
            return self.const_one if (ca ^ cb) else self.const_zero
        if ca == 0:
            return b
        if cb == 0:
            return a
        if ca == 1:
            return self.gate_not(b)
        if cb == 1:
            return self.gate_not(a)
        if a == b:
            return self.const_zero
        w = self._new_wire()
        self.gates.append(Gate(w, "XOR", (a, b)))
        return w

    def gate_mux(self, sel: int, when_one: int, when_zero: int) -> int:
        cs = self.constants.get(sel)
        if cs == 1:
            return when_one
        if cs == 0:
            return when_zero
        if when_one == when_zero:
            return when_one
        w = self._new_wire()
        self.gates.append(Gate(w, "MUX", (sel, when_one, when_zero)))
        return w

    def add_bits(self, xs: list[int], ys: list[int], cin: int | None = None) -> tuple[list[int], int]:
        carry = self.const_zero if cin is None else cin
        out = []
        for x, y in zip(xs, ys):
            s1 = self.gate_xor(x, y)
            out.append(self.gate_xor(s1, carry))
            carry = self.gate_or(self.gate_and(x, y), self.gate_and(carry, s1))
        return out, carry

    def sub_bits(self, xs: list[int], ys: list[int]) -> tuple[list[int], int]:
        """Compute xs - ys via xs + ~ys + 1; returns (diff, borrow_out)."""
        inv_y = [self.gate_not(y) for y in ys]
        diff, cout = self.add_bits(xs, inv_y, cin=self.const_one)
        return diff, self.gate_not(cout)

    def add_mod_p(self, xs: list[int], ys: list[int], p: int) -> list[int]:
        width = len(xs)
        sum_bits, carry = self.add_bits(xs, ys)
        p_bits = self.const_bus(p, width + 1)
        diff, borrow = self.sub_bits([*sum_bits, carry], p_bits)
        return [self.gate_mux(borrow, sum_bits[i], diff[i]) for i in range(width)]

    def sub_mod_p(self, xs: list[int], ys: list[int], p: int) -> list[int]:
        width = len(xs)
        diff, borrow = self.sub_bits(xs, ys)
        p_bits = self.const_bus(p, width)
        fixed, _ = self.add_bits(diff, p_bits)
        return [self.gate_mux(borrow, fixed[i], diff[i]) for i in range(width)]

    def mul_mod_p(self, xs: list[int], ys: list[int], p: int) -> list[int]:
        width = len(xs)
        acc = self.const_bus(0, width)
        for bit in reversed(ys):
            doubled = self.add_mod_p(acc, acc, p)
            added = self.add_mod_p(doubled, xs, p)
            acc = [self.gate_mux(bit, added[i], doubled[i]) for i in range(width)]
        return acc

    def is_zero(self, xs: list[int]) -> int:
        acc = self.const_zero
        for x in xs:
            acc = self.gate_or(acc, x)
        return self.gate_not(acc)

    def evaluate(self, input_values: dict[int, int]) -> dict[int, int]:
        vals = dict(self.constants)
        vals.update(input_values)
        for gate in self.gates:
            ins = [vals[w] for w in gate.inputs]
            if gate.op == "NOT":
                vals[gate.out] = 1 - ins[0]
            elif gate.op == "AND":
                vals[gate.out] = ins[0] & ins[1]
            elif gate.op == "OR":
                vals[gate.out] = ins[0] | ins[1]
            elif gate.op == "XOR":
                vals[gate.out] = ins[0] ^ ins[1]
            elif gate.op == "MUX":
                vals[gate.out] = ins[1] if ins[0] else ins[2]
            else:
                raise ValueError(f"unknown gate op {gate.op}")
        return vals


def build_add_mod_p_circuit(p: int) -> tuple[BooleanCircuit, list[int], list[int], list[int]]:
    """Construct Boolean circuit computing (x + y) mod p on b-bit inputs."""
    width = p.bit_length()
    circ = BooleanCircuit()
    xs = circ.add_input_bus(width)
    ys = circ.add_input_bus(width)
    out = circ.add_mod_p(xs, ys, p)
    return circ, xs, ys, out


def build_mul_mod_p_circuit(p: int) -> tuple[BooleanCircuit, list[int], list[int], list[int]]:
    """Construct Boolean circuit computing (x * y) mod p on b-bit inputs."""
    width = p.bit_length()
    circ = BooleanCircuit()
    xs = circ.add_input_bus(width)
    ys = circ.add_input_bus(width)
    out = circ.mul_mod_p(xs, ys, p)
    return circ, xs, ys, out


def build_s3_slice_circuit(
    p: int, a: int, b: int, x3: int
) -> tuple[BooleanCircuit, list[int], list[int], int]:
    """Construct Boolean circuit returning 1 iff S3(x1, x2, x3) == 0 (mod p)."""
    width = p.bit_length()
    circ = BooleanCircuit()
    x1 = circ.add_input_bus(width)
    x2 = circ.add_input_bus(width)
    x3_bus = circ.const_bus(x3 % p, width)
    a_bus = circ.const_bus(a % p, width)
    b_bus = circ.const_bus(b % p, width)
    four_bus = circ.const_bus(4 % p, width)

    xy = circ.mul_mod_p(x1, x2, p)
    pair_sum = circ.add_mod_p(x1, x2, p)
    s1 = circ.add_mod_p(pair_sum, x3_bus, p)
    s2 = circ.add_mod_p(xy, circ.mul_mod_p(pair_sum, x3_bus, p), p)
    s3_prod = circ.mul_mod_p(xy, x3_bus, p)

    t1 = circ.sub_mod_p(s2, a_bus, p)
    lhs = circ.mul_mod_p(t1, t1, p)
    rhs_inner = circ.add_mod_p(s3_prod, b_bus, p)
    rhs = circ.mul_mod_p(four_bus, circ.mul_mod_p(s1, rhs_inner, p), p)
    diff = circ.sub_mod_p(lhs, rhs, p)
    return circ, x1, x2, circ.is_zero(diff)


def _active_gates(circ: BooleanCircuit, outputs: list[int]) -> list[Gate]:
    """Prune gates unreachable from outputs."""
    by_out = {g.out: g for g in circ.gates}
    needed: set[int] = set(outputs)
    stack = list(outputs)
    while stack:
        w = stack.pop()
        g = by_out.get(w)
        if g is None:
            continue
        for inp in g.inputs:
            if inp not in needed:
                needed.add(inp)
                stack.append(inp)
    return [g for g in circ.gates if g.out in needed]


def _gate_table(gate: Gate) -> tuple[tuple[int, ...], set[tuple[int, ...]]]:
    """Boolean indicator tensor for a gate's valid truth-table assignments."""
    vars_ = (*gate.inputs, gate.out)
    k = len(gate.inputs)
    rows = set()
    for bits in range(1 << k):
        ins = [(bits >> i) & 1 for i in range(k)]
        if gate.op == "NOT":
            out = 1 - ins[0]
        elif gate.op == "AND":
            out = ins[0] & ins[1]
        elif gate.op == "OR":
            out = ins[0] | ins[1]
        elif gate.op == "XOR":
            out = ins[0] ^ ins[1]
        elif gate.op == "MUX":
            out = ins[1] if ins[0] else ins[2]
        else:
            raise ValueError(f"unknown gate op {gate.op}")
        rows.add((*ins, out))
    return vars_, rows


def min_fill_contraction_stats(
    circ: BooleanCircuit, outputs: list[int], keep_wires: list[int] | None = None
) -> dict:
    """Estimate exact tensor contraction width and ops via min-fill over eliminated wires."""
    gates = _active_gates(circ, outputs)
    keep_set = set(keep_wires or ())
    factors: list[set[int]] = []
    for g in gates:
        scope = (set(g.inputs) | {g.out}) - set(circ.constants)
        if scope:
            factors.append(scope)

    all_vars = {w for f in factors for w in f}
    eliminate_wires = sorted(all_vars - keep_set)
    adj: dict[int, set[int]] = {w: set() for w in all_vars}
    for f in factors:
        for u in f:
            adj[u].update(v for v in f if v != u)

    remaining = set(eliminate_wires)
    max_clique = max((len(f) for f in factors), default=0)
    contraction_ops = 0

    def eliminate_var(w: int) -> None:
        nonlocal max_clique, contraction_ops
        nbrs = list(adj[w])
        clique_size = len(nbrs) + 1
        if clique_size > max_clique:
            max_clique = clique_size
        contraction_ops += 1 << min(clique_size, 60)
        for u in nbrs:
            adj[u].discard(w)
        for i in range(len(nbrs)):
            u = nbrs[i]
            adj[u].update(nbrs[i + 1 :])
            for v in nbrs[i + 1 :]:
                adj[v].add(u)
        del adj[w]
        remaining.remove(w)

    while remaining:
        # Greedily eliminate degree <= 2 vertices (always 0 or <= 1 fill, fast chain collapse).
        low_deg = [w for w in remaining if len(adj[w]) <= 2]
        if low_deg:
            for w in low_deg:
                if w in remaining and len(adj[w]) <= 2:
                    eliminate_var(w)
            continue

        best_w = None
        best_score = None
        for w in remaining:
            nbrs = list(adj[w])
            deg = len(nbrs)
            fill = 0
            for i in range(deg):
                ni_adj = adj[nbrs[i]]
                for j in range(i + 1, deg):
                    if nbrs[j] not in ni_adj:
                        fill += 1
                if best_score is not None and (fill, deg) >= best_score[:2]:
                    break
            score = (fill, deg, w)
            if best_score is None or score < best_score:
                best_score = score
                best_w = w
                if fill == 0:
                    break
        assert best_w is not None
        eliminate_var(best_w)

    treewidth = max(0, max_clique - 1)
    return dict(
        active_gates=len(gates),
        total_vars=len(all_vars),
        eliminated_vars=len(eliminate_wires),
        kept_wires=len(keep_set),
        treewidth=treewidth,
        peak_tensor_entries=(1 << treewidth) if treewidth < 60 else None,
        estimated_contraction_ops=contraction_ops,
    )


def contract_boolean_tensor(
    circ: BooleanCircuit,
    outputs: list[int],
    keep_wires: list[int],
    pinned: dict[int, int] | None = None,
) -> tuple[set[tuple[int, ...]], dict]:
    """Actually contract the Boolean gate tensor network over all internal wires."""
    gates = _active_gates(circ, outputs)
    pinned_vals = dict(circ.constants)
    if pinned:
        pinned_vals.update(pinned)
    factors: list[tuple[tuple[int, ...], set[tuple[int, ...]]]] = []
    for g in gates:
        scope, rows = _gate_table(g)
        if pinned_vals:
            filtered = []
            keep_idx = [i for i, w in enumerate(scope) if w not in pinned_vals]
            pin_checks = [(i, pinned_vals[w]) for i, w in enumerate(scope) if w in pinned_vals]
            for r in rows:
                if all(r[i] == v for i, v in pin_checks):
                    filtered.append(tuple(r[i] for i in keep_idx))
            scope = tuple(scope[i] for i in keep_idx)
            rows = set(filtered)
        factors.append((scope, rows))

    keep_set = set(keep_wires)
    internal = sorted({w for scope, _ in factors for w in scope} - keep_set)
    peak_table_rows = max((len(rows) for _, rows in factors), default=0)
    contraction_ops = 0

    # Eliminate lowest-degree internal wires first.
    while internal:
        w = min(
            internal,
            key=lambda var: (
                len({u for scope, _ in factors if var in scope for u in scope}),
                sum(var in scope for scope, _ in factors),
                var,
            ),
        )
        internal.remove(w)
        with_w = [f for f in factors if w in f[0]]
        without_w = [f for f in factors if w not in f[0]]
        if not with_w:
            continue
        merged_scope = tuple(sorted({u for scope, _ in with_w for u in scope}))
        pos = {u: idx for idx, u in enumerate(merged_scope)}
        # Join factors sharing w sequentially by shared keys.
        cur_scope, cur_rows = with_w[0]
        for nxt_scope, nxt_rows in with_w[1:]:
            shared = [u for u in cur_scope if u in nxt_scope]
            cur_shared_idx = [cur_scope.index(u) for u in shared]
            nxt_shared_idx = [nxt_scope.index(u) for u in shared]
            nxt_extra = [(i, u) for i, u in enumerate(nxt_scope) if u not in cur_scope]
            buckets: dict[tuple[int, ...], list[tuple[int, ...]]] = {}
            for r in nxt_rows:
                key = tuple(r[i] for i in nxt_shared_idx)
                buckets.setdefault(key, []).append(tuple(r[i] for i, _ in nxt_extra))
            joined = set()
            for r in cur_rows:
                key = tuple(r[i] for i in cur_shared_idx)
                for tail in buckets.get(key, ()):
                    joined.add(r + tail)
                    contraction_ops += 1
            cur_scope = cur_scope + tuple(u for _, u in nxt_extra)
            cur_rows = joined
            peak_table_rows = max(peak_table_rows, len(cur_rows))
        # Project out w.
        w_idx = cur_scope.index(w)
        proj_scope = cur_scope[:w_idx] + cur_scope[w_idx + 1 :]
        proj_rows = {r[:w_idx] + r[w_idx + 1 :] for r in cur_rows}
        peak_table_rows = max(peak_table_rows, len(proj_rows))
        factors = without_w + [(proj_scope, proj_rows)]

    # Join remaining factors over keep_wires.
    cur_scope, cur_rows = factors[0]
    for nxt_scope, nxt_rows in factors[1:]:
        shared = [u for u in cur_scope if u in nxt_scope]
        cur_shared_idx = [cur_scope.index(u) for u in shared]
        nxt_shared_idx = [nxt_scope.index(u) for u in shared]
        nxt_extra = [(i, u) for i, u in enumerate(nxt_scope) if u not in cur_scope]
        buckets = {}
        for r in nxt_rows:
            key = tuple(r[i] for i in nxt_shared_idx)
            buckets.setdefault(key, []).append(tuple(r[i] for i, _ in nxt_extra))
        joined = set()
        for r in cur_rows:
            key = tuple(r[i] for i in cur_shared_idx)
            for tail in buckets.get(key, ()):
                joined.add(r + tail)
                contraction_ops += 1
        cur_scope = cur_scope + tuple(u for _, u in nxt_extra)
        cur_rows = joined
        peak_table_rows = max(peak_table_rows, len(cur_rows))

    reorder = [cur_scope.index(w) for w in keep_wires]
    projected = {tuple(r[i] for i in reorder) for r in cur_rows}
    return projected, dict(
        peak_table_rows=peak_table_rows,
        contraction_ops=contraction_ops,
        solution_rows=len(projected),
    )


class Tensor3PointSolver:
    """Factorized 3-point tensor contraction solver (P1 + P2 + P3 = T over bond u)."""

    def __init__(
        self,
        curve: Curve,
        order: int,
        generator: tuple[int, int],
        base_reps: dict[int, tuple[int, int]],
    ):
        if order <= 2 or any(order % d == 0 for d in range(2, isqrt(order) + 1)):
            raise ValueError(f"expected odd prime order, got {order}")
        if not base_reps:
            raise ValueError("expected nonempty factor base")
        self.curve = curve
        self.order = order
        self.generator = generator
        self.base_reps = dict(base_reps)
        self.base_xs = list(self.base_reps)
        self.base_idx = {x: i for i, x in enumerate(self.base_xs)}
        self.pair_tensor: dict[int, tuple[tuple[int, int], list[dict[int, int]]]] | None = None
        self.base_dlogs: dict[int, int] | None = None

    def _contract_target(
        self, ic: InstrumentedCurve, target: tuple[int, int]
    ) -> list[dict[int, int]]:
        """Contract L[u] with target slice R^{(T)} = {T - s3 * P_i3} over bond u = x(U)."""
        assert self.pair_tensor is not None
        p = self.curve.p
        results: list[dict[int, int]] = []
        # Check direct 2-point hit on target first.
        for coeffs in _lookup_pair_table(self.pair_tensor, target):
            results.append(coeffs)
        # Contract 3rd base point P_i3 across x-bond u.
        for x3, p3 in self.base_reps.items():
            for sign3, signed_p3 in ((1, p3), (-1, negate(p, p3))):
                rem = ic.add(target, negate(p, signed_p3))
                if rem is None:
                    # target == signed_p3 directly gives a 1-point relation!
                    results.append({x3: sign3})
                    continue
                for pair_coeffs in _lookup_pair_table(self.pair_tensor, rem):
                    ic.counts.linalg_ops += 1
                    merged = dict(pair_coeffs)
                    merged[x3] = merged.get(x3, 0) + sign3
                    merged = {x: c for x, c in merged.items() if c}
                    if merged:
                        results.append(merged)
        return results

    def precompute(self, seed: int, max_attempts: int = 8) -> dict:
        ic = InstrumentedCurve(self.curve)
        m = len(self.base_xs)
        rng = random.Random(seed)

        setup_start = ic.counts.copy()
        self.pair_tensor = _build_pair_table(ic, self.base_reps)
        tensor_entries = sum(len(entry[1]) for entry in self.pair_tensor.values())
        construct_counts = ic.counts.delta_since(setup_start)

        rel_start = ic.counts.copy()
        matrix = IncrementalModularMatrix(m, self.order)
        probes = 0
        hits = 0
        retries = 0
        probe_cap = max(128, 30 * self.order // max(1, m))

        for _ in range(max_attempts):
            alpha = rng.randrange(1, self.order)
            delta = rng.randrange(1, self.order)
            target = ic.scalar_mul(alpha, self.generator)
            step_pt = ic.scalar_mul(delta, self.generator)
            attempt_probes = 0

            while matrix.rank < m and attempt_probes < probe_cap:
                probes += 1
                attempt_probes += 1
                if target is not None:
                    decomps = self._contract_target(ic, target)
                    if decomps:
                        hits += 1
                    for coeffs in decomps:
                        row = [0] * m
                        for x, c in coeffs.items():
                            row[self.base_idx[x]] = c % self.order
                        matrix.add_row(row, rhs=alpha)
                        if matrix.rank == m:
                            break
                if matrix.rank == m:
                    break
                target = ic.add(target, step_pt)
                alpha = (alpha + delta) % self.order

            if matrix.rank == m:
                break
            retries += 1

        if matrix.rank != m:
            raise RuntimeError(f"3-point tensor precompute failed at rank {matrix.rank}/{m}")

        recovered = matrix.solve()
        ic.counts.linalg_ops += matrix.ops
        self.base_dlogs = {x: d for x, d in zip(self.base_xs, recovered)}
        for x, d in self.base_dlogs.items():
            if scalar_mul(self.curve, d, self.generator) != self.base_reps[x]:
                raise ValueError(f"tensor base log check failed at x={x}")

        contract_counts = ic.counts.delta_since(rel_start)
        return dict(
            base_size=m,
            tensor_buckets=len(self.pair_tensor),
            tensor_entries=tensor_entries,
            probes=probes,
            hits=hits,
            retries=retries,
            construct_counts=construct_counts.to_dict(),
            contract_counts=contract_counts.to_dict(),
            total_counts=ic.counts.to_dict(),
        )

    def solve_target(self, target: tuple[int, int], seed: int, max_probes: int | None = None) -> dict:
        if self.base_dlogs is None or self.pair_tensor is None:
            raise RuntimeError("call precompute() before solve_target()")
        ic = InstrumentedCurve(self.curve)
        rng = random.Random(seed)
        probe_limit = max_probes or max(256, 30 * self.order)

        offset = 0
        shifted = target
        step_delta = rng.randrange(1, self.order)
        step_pt = ic.scalar_mul(step_delta, self.generator)

        for probe in range(1, probe_limit + 1):
            if shifted is None:
                recovered = (-offset) % self.order
                if scalar_mul(self.curve, recovered, self.generator) != target:
                    raise ValueError("identity hit verification failed")
                return dict(
                    recovered_scalar=recovered,
                    verified=True,
                    probes=probe,
                    counts=ic.counts.to_dict(),
                )
            decomps = self._contract_target(ic, shifted)
            if decomps:
                coeffs = decomps[0]
                dlog_shifted = sum(c * self.base_dlogs[x] for x, c in coeffs.items()) % self.order
                recovered = (dlog_shifted - offset) % self.order
                if scalar_mul(self.curve, recovered, self.generator) != target:
                    raise ValueError("3-point tensor target verification failed")
                return dict(
                    recovered_scalar=recovered,
                    verified=True,
                    probes=probe,
                    counts=ic.counts.to_dict(),
                )
            shifted = ic.add(shifted, step_pt)
            offset = (offset + step_delta) % self.order

        raise RuntimeError(f"3-point tensor solver failed within {probe_limit} probes")
