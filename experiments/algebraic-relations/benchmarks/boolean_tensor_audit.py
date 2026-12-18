"""Audit Boolean tensor-network conditional assumptions and 3-point tensor contraction ECDLP."""
import argparse
import json
import math
import platform
import statistics
import time
import tracemalloc
from pathlib import Path

from benchmarks.ecdlp_comparison import target_scalars_for_fixture
from src.baselines.pollard_rho import pollard_rho_solve
from src.curve.tiny import Curve
from src.relations.rank_validation import select_bases, verified_curve_data
from src.solvers.boolean_tensor import (
    Tensor3PointSolver,
    build_add_mod_p_circuit,
    build_mul_mod_p_circuit,
    build_s3_slice_circuit,
    min_fill_contraction_stats,
)
from src.solvers.modular_rank import scalar_mul


def _timed(fn, profile: bool):
    if not profile:
        return fn()
    tracemalloc.start()
    start = time.perf_counter_ns()
    result = fn()
    elapsed_ns = time.perf_counter_ns() - start
    peak_bytes = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    result["elapsed_ns"] = elapsed_ns
    result["peak_traced_bytes"] = peak_bytes
    return result


def audit_circuit_treewidth(primes=(5, 11, 17, 31, 61, 107)) -> list[dict]:
    """Measure min-fill tensor contraction width across bit-widths for mod-p arithmetic."""
    rows = []
    for p in primes:
        bits = p.bit_length()
        # Pick deterministic nonsingular curve coefficients over F_p.
        a, b = next(
            (aa, bb)
            for aa in range(1, p)
            for bb in range(1, p)
            if (4 * aa**3 + 27 * bb**2) % p != 0
        )
        add_circ, _, _, add_out = build_add_mod_p_circuit(p)
        mul_circ, _, _, mul_out = build_mul_mod_p_circuit(p)
        s3_circ, _, _, s3_out = build_s3_slice_circuit(p, a, b, 1)
        for label, circ, outputs in (
            ("add_mod_p", add_circ, add_out),
            ("mul_mod_p", mul_circ, mul_out),
            ("s3_zero_slice", s3_circ, [s3_out]),
        ):
            stats = min_fill_contraction_stats(circ, outputs, keep_wires=[])
            rows.append(dict(kind="circuit_treewidth", p=p, bits=bits, circuit=label, **stats))
    return rows


def compare_fixture(fixture: dict, config: dict, profile: bool = False) -> dict:
    """Compare 3-point factorized tensor contraction (m ~ n^(1/4) and n^(1/3)) vs Pollard rho."""
    seed = config["seed"]
    curve = Curve(fixture["p"], fixture["a"], fixture["b"])
    order = fixture["order"]
    generator = tuple(fixture["generator"])
    curve_data = verified_curve_data(curve, order, generator)
    scalars = target_scalars_for_fixture(order, config["targets_per_curve"], seed)
    targets = [(k, scalar_mul(curve, k, generator)) for k in scalars]

    m_quarter = max(3, math.ceil(order ** 0.25))
    m_third = fixture["base_size"]
    configs = [("tensor3_n14", m_quarter), ("tensor3_n13", m_third)]

    precomputes = []
    solvers = {}
    for label, m in configs:
        base_xs = select_bases(curve_data, m, seed + order + m)["random_no_g"]
        base_reps = {x: curve_data.reps[x] for x in base_xs}
        solver = Tensor3PointSolver(curve, order, generator, base_reps)
        pre = _timed(lambda s=solver: s.precompute(seed=seed + order), profile)
        pre.update(kind="precompute", solver=label, p=curve.p, order=order, base_size=m)
        precomputes.append(pre)
        solvers[label] = solver

    target_rows = []
    for idx, (true_k, target_pt) in enumerate(targets):
        run_seed = seed + order * 100 + idx
        rho_res = _timed(
            lambda s=run_seed, t=target_pt: pollard_rho_solve(
                curve, order, generator, t, seed=s, branches=config["pollard_branches"]
            ),
            profile,
        )
        if rho_res["recovered_scalar"] != true_k:
            raise ValueError("Pollard rho scalar mismatch")
        target_rows.append(
            dict(
                kind="query",
                p=curve.p,
                order=order,
                base_size=0,
                target_index=idx,
                true_scalar=true_k,
                recovered_scalar=rho_res["recovered_scalar"],
                solver="pollard_rho",
                verified=rho_res["verified"],
                work_units=rho_res["walk_steps"],
                setup_field_ops=rho_res["setup_counts"]["total_field_ops"],
                query_field_ops=rho_res["search_counts"]["total_field_ops"],
                total_field_ops=rho_res["total_counts"]["total_field_ops"],
                query_group_ops=rho_res["search_counts"]["total_group_ops"],
                contraction_ops=0,
                **({k: rho_res[k] for k in ("elapsed_ns", "peak_traced_bytes")} if profile else {}),
            )
        )
        for label, m in configs:
            res = _timed(lambda s=solvers[label], t=target_pt, rs=run_seed: s.solve_target(t, seed=rs), profile)
            if res["recovered_scalar"] != true_k:
                raise ValueError(f"{label} scalar mismatch")
            target_rows.append(
                dict(
                    kind="query",
                    p=curve.p,
                    order=order,
                    base_size=m,
                    target_index=idx,
                    true_scalar=true_k,
                    recovered_scalar=res["recovered_scalar"],
                    solver=label,
                    verified=res["verified"],
                    work_units=res["probes"],
                    setup_field_ops=0,
                    query_field_ops=res["counts"]["total_field_ops"],
                    total_field_ops=res["counts"]["total_field_ops"],
                    query_group_ops=res["counts"]["total_group_ops"],
                    contraction_ops=res["counts"]["linalg_ops"],
                    **({k: res[k] for k in ("elapsed_ns", "peak_traced_bytes")} if profile else {}),
                )
            )
    return dict(precomputes=precomputes, queries=target_rows)


def summarize_queries(precomputes: list[dict], queries: list[dict]) -> list[dict]:
    summaries = []
    pre_map = {(r["order"], r["solver"]): r for r in precomputes}
    seen_orders = list(dict.fromkeys(r["order"] for r in queries))
    for order in seen_orders:
        for solver in ("pollard_rho", "tensor3_n14", "tensor3_n13"):
            batch = [r for r in queries if r["order"] == order and r["solver"] == solver]
            entry = dict(
                kind="summary",
                p=batch[0]["p"],
                order=order,
                solver=solver,
                base_size=batch[0]["base_size"],
                targets=len(batch),
                verified=sum(r["verified"] for r in batch),
                mean_work_units=round(statistics.mean(r["work_units"] for r in batch), 2),
                mean_query_field_ops=round(statistics.mean(r["query_field_ops"] for r in batch), 1),
                mean_total_field_ops=round(statistics.mean(r["total_field_ops"] for r in batch), 1),
                mean_contraction_ops=round(statistics.mean(r["contraction_ops"] for r in batch), 1),
            )
            pre = pre_map.get((order, solver))
            if pre:
                entry["precompute_field_ops"] = pre["total_counts"]["total_field_ops"]
                entry["tensor_entries"] = pre["tensor_entries"]
                entry["precompute_probes"] = pre["probes"]
                if "elapsed_ns" in pre:
                    entry["precompute_ms"] = round(pre["elapsed_ns"] / 1e6, 3)
                    entry["precompute_peak_bytes"] = pre["peak_traced_bytes"]
            if "elapsed_ns" in batch[0]:
                entry["mean_query_ms"] = round(statistics.mean(r["elapsed_ns"] for r in batch) / 1e6, 3)
                entry["max_query_peak_bytes"] = max(r["peak_traced_bytes"] for r in batch)
                entry["python"] = platform.python_version()
            summaries.append(entry)
    return summaries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/ecdlp-comparison.json"))
    parser.add_argument("--rows", type=argparse.FileType("w"))
    parser.add_argument("--profile", action="store_true")
    args = parser.parse_args()

    tw_rows = audit_circuit_treewidth()
    for r in tw_rows:
        print(json.dumps(r))

    config = json.loads(args.config.read_text())
    all_pre, all_queries = [], []
    for fixture in config["fixtures"]:
        out = compare_fixture(fixture, config, profile=args.profile)
        all_pre.extend(out["precomputes"])
        all_queries.extend(out["queries"])
        if args.rows:
            for r in out["precomputes"] + out["queries"]:
                print(json.dumps(r, separators=(",", ":")), file=args.rows)

    for s in summarize_queries(all_pre, all_queries):
        print(json.dumps(s))


if __name__ == "__main__":
    main()
