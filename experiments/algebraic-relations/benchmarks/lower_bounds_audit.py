"""Validate stated ECDLP lower-bound models against small-case benchmarks."""
import argparse
import json
from pathlib import Path

from src.solvers.lower_bounds import (
    fit_log_log_slope,
    ggm_birthday_steps,
    k_point_max_sums,
    min_base_for_k_coverage,
    multi_target_breakeven,
    simulate_ggm_birthday,
)


def _load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def audit_ggm_and_setup_distortion(root: Path) -> list[dict]:
    """Compare AR-004/AR-006 empirical slopes (total vs search-only) and GGM simulation."""
    ar004 = _load_jsonl(root / "results/ecdlp-comparison-summary.jsonl")
    ar006 = _load_jsonl(root / "results/endomorphism-summary.jsonl")

    out = []
    # 1. Check GGM birthday simulation vs observed rho/automorphism steps on AR-006.
    for row in ar006:
        if row["family"] != "j0":
            continue
        equiv = {"dp_vanilla": 1, "dp_neg": 2, "dp_aut6": 6}.get(row["solver"])
        if equiv is None:
            continue
        sim = simulate_ggm_birthday(row["order"], equiv_size=equiv, trials=300, seed=20261117)
        out.append(
            dict(
                kind="ggm_check",
                order=row["order"],
                solver=row["solver"],
                equiv_size=equiv,
                observed_work_units=row["work_units_mean"],
                observed_search_group_ops=row["search_group_ops_mean"],
                observed_total_field_ops=row["query_field_ops_mean"],
                ggm_theory_steps=sim["theory_steps"],
                ggm_sim_steps=sim["sim_mean_steps"],
                work_over_ggm_theory=round(row["work_units_mean"] / sim["theory_steps"], 3),
                search_gops_over_ggm=round(row["search_group_ops_mean"] / sim["theory_steps"], 3),
            )
        )

    # 2. Check log-log scaling slopes (total vs search-only) across AR-004 and AR-006.
    for tag, rows, solvers, total_key, search_key in (
        (
            "AR-004",
            ar004,
            ("pollard_rho", "semaev_quadratic", "pair_table"),
            "query_field_ops_mean",
            "search_field_ops_mean",
        ),
        (
            "AR-006_j0",
            [r for r in ar006 if r["family"] == "j0"],
            ("dp_vanilla", "dp_neg", "dp_aut6", "pair_table_aut6"),
            "query_field_ops_mean",
            "search_field_ops_mean",
        ),
    ):
        for solver in solvers:
            batch = sorted((r for r in rows if r["solver"] == solver), key=lambda r: r["order"])
            orders = [float(r["order"]) for r in batch]
            tot_fit = fit_log_log_slope(orders, [float(r[total_key]) for r in batch])
            search_fit = fit_log_log_slope(orders, [float(r[search_key]) for r in batch])
            work_fit = fit_log_log_slope(orders, [float(r["work_units_mean"]) for r in batch])
            out.append(
                dict(
                    kind="scaling_slope",
                    dataset=tag,
                    solver=solver,
                    orders=[int(x) for x in orders],
                    total_query_slope=tot_fit["slope"],
                    total_query_r2=tot_fit["r2"],
                    search_only_slope=search_fit["slope"],
                    search_only_r2=search_fit["r2"],
                    work_units_slope=work_fit["slope"],
                    work_units_r2=work_fit["r2"],
                )
            )
    return out


def audit_spacetime_and_factor_base_bounds(root: Path) -> list[dict]:
    """Check multi-target break-even K*, GGM space-time product S*T^2/n, and k-sum bounds."""
    ar004 = _load_jsonl(root / "results/ecdlp-comparison-summary.jsonl")
    ar006 = _load_jsonl(root / "results/endomorphism-summary.jsonl")
    ar002 = _load_jsonl(root / "results/factor-base-summary.jsonl")

    out = []
    # Check AR-004 pair_table vs pollard_rho single-target and multi-target break-even.
    rho_by_n = {r["order"]: r for r in ar004 if r["solver"] == "pollard_rho"}
    for r in ar004:
        if r["solver"] not in ("semaev_quadratic", "pair_table"):
            continue
        n = r["order"]
        rho = rho_by_n[n]
        pre = r["precompute"]["field_ops"]
        q = r["query_field_ops_mean"]
        single_ratio = round((pre + q) / rho["query_field_ops_mean"], 3)
        k_star = multi_target_breakeven(pre, q, rho["query_field_ops_mean"])
        m = r["base_size"]
        # Space-time product M * (query_group_ops)^2 / n for pair_table (M = m^2).
        st2_over_n = round((m * m) * (r["query_group_ops_mean"] ** 2) / n, 3) if r["solver"] == "pair_table" else None
        out.append(
            dict(
                kind="spacetime_bound",
                dataset="AR-004",
                order=n,
                solver=r["solver"],
                base_size=m,
                single_target_vs_rho=single_ratio,
                breakeven_targets=round(k_star, 2) if k_star is not None else None,
                m2_t2_over_n=st2_over_n,
            )
        )

    # Same check on AR-006 j=0 pair_table_aut6 vs dp_aut6.
    aut6_by_n = {r["order"]: r for r in ar006 if r["family"] == "j0" and r["solver"] == "dp_aut6"}
    for r in ar006:
        if r["solver"] != "pair_table_aut6":
            continue
        n = r["order"]
        base_rho = aut6_by_n[n]
        pre = r["endo_precompute"]["total_field_ops"] + r["table_precompute"]["field_ops"]
        q = r["query_field_ops_mean"]
        k_star = multi_target_breakeven(pre, q, base_rho["query_field_ops_mean"])
        out.append(
            dict(
                kind="spacetime_bound",
                dataset="AR-006_j0",
                order=n,
                solver=r["solver"],
                base_size=r["base_size"],
                single_target_vs_rho=round((pre + q) / base_rho["query_field_ops_mean"], 3),
                breakeven_targets=round(k_star, 2) if k_star is not None else None,
                m2_t2_over_n=round(r["table_precompute"]["table_classes"] * (r["query_group_ops_mean"] ** 2) / n, 3),
            )
        )

    # Check combinatorial k=2 factor-base coverage bound on AR-002 exact census.
    for row in ar002:
        n = row["order"]
        m = row["base_size"]
        max_sums = k_point_max_sums(m, 2)
        min_m = min_base_for_k_coverage(n, 2)
        out.append(
            dict(
                kind="k_sum_bound",
                order=n,
                base_size=m,
                max_signed_2sums=max_sums,
                nonidentity_targets=n - 1,
                combinatorial_full_coverage_possible=(max_sums >= n - 1),
                observed_full_coverage_bases=row["full_coverage_bases"],
                min_combinatorial_m=min_m,
            )
        )
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    args = parser.parse_args()
    rows = audit_ggm_and_setup_distortion(args.root) + audit_spacetime_and_factor_base_bounds(args.root)
    for row in rows:
        print(json.dumps(row))


if __name__ == "__main__":
    main()
