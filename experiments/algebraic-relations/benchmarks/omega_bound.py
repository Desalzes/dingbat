"""AR-026: does a smaller matrix multiplication exponent change any recorded verdict?

OpenAI's openai/math family 107 (2026-10-02, upper bound) and family 379 (2026-11-24, matching
lower bound claim) put the square matrix multiplication exponent at omega = 9/4. This module
bounds what any omega could do for the one experiment whose counted cost is dense-style
elimination, AR-020 (F4 on symmetrized S_4).

For each `f4_grevlex` row of the AR-020 `collector_scaling` suite it charges only the peak
Macaulay matrix (r x c) at `min(r, c)^(omega - 1) * max(r, c)` field ops, the echelon-form cost
at exponent omega with constant 1, and divides by the measured `s3_mitm` field ops at the same
`(p, base_size)`. Constant 1, and ignoring F4's other degree steps, FGLM and root finding, all
favour F4, so a ratio above 1 means no implementation at that omega can beat `s3_mitm`.

Other routes need no bound: `OpCounters.total_field_ops` excludes `linalg_ops`, so every
index-calculus comparison against Pollard rho (AR-004 to AR-005b, AR-014) already charged the
relation-matrix solve nothing.

Run: python3 -m benchmarks.omega_bound
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

OMEGAS = (3.0, 2.371339, 2.25, 2.0)
DEFAULT_IN = Path("results/macaulay-sym-summary.jsonl")
DEFAULT_OUT = Path("results/omega-bound-summary.json")


def elimination_bound(rows: int, cols: int, omega: float) -> float:
    """Echelon-form cost of a rows x cols matrix at exponent omega, constant 1."""
    lo, hi = sorted((rows, cols))
    return lo ** (omega - 1) * hi


def log_slope(xs: list[float], ys: list[float]) -> float:
    """Least-squares slope of log y against log x."""
    lx = [math.log(x) for x in xs]
    ly = [math.log(y) for y in ys]
    mx, my = sum(lx) / len(lx), sum(ly) / len(ly)
    return sum((a - mx) * (b - my) for a, b in zip(lx, ly)) / sum((a - mx) ** 2 for a in lx)


def bound_rows(records: list[dict], omegas: tuple[float, ...] = OMEGAS) -> list[dict]:
    """One row per f4_grevlex collector_scaling run with its bound / s3_mitm ratio per omega."""
    scal = [r for r in records if r.get("suite") == "collector_scaling" and "base_size" in r]
    mitm = {(r["p"], r["base_size"]): r["total_field_ops"] for r in scal if r["solver"] == "s3_mitm"}
    out = []
    for r in scal:
        key = (r["p"], r["base_size"])
        if r["solver"] != "f4_grevlex" or "peak_matrix_rows" not in r or key not in mitm:
            continue
        rows, cols = r["peak_matrix_rows"], r["peak_matrix_cols"]
        out.append(
            {
                "p": r["p"],
                "m": r["base_size"],
                "peak_rows": rows,
                "peak_cols": cols,
                "f4_measured_field_ops": r["total_field_ops"],
                "mitm_field_ops": mitm[key],
                "bound_over_mitm": {
                    f"{w:g}": round(elimination_bound(rows, cols, w) / mitm[key], 4) for w in omegas
                },
            }
        )
    return sorted(out, key=lambda x: (x["p"], x["m"]))


def summarize(rows: list[dict], m_min: int = 6, omegas: tuple[float, ...] = OMEGAS) -> dict:
    """Per prime: smallest bound/mitm ratio and its log-log slope in m, over m >= m_min."""
    per_p = {}
    for p in sorted({r["p"] for r in rows}):
        sel = [r for r in rows if r["p"] == p and r["m"] >= m_min]
        if len(sel) < 3:
            continue
        ms = [float(r["m"]) for r in sel]
        per_p[str(p)] = {
            "m_range": [int(min(ms)), int(max(ms))],
            "min_ratio": {f"{w:g}": min(r["bound_over_mitm"][f"{w:g}"] for r in sel) for w in omegas},
            "ratio_slope_in_m": {
                f"{w:g}": round(log_slope(ms, [r["bound_over_mitm"][f"{w:g}"] for r in sel]), 3)
                for w in omegas
            },
        }
    return {"m_min": m_min, "omegas": [f"{w:g}" for w in omegas], "per_prime": per_p}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--input", type=Path, default=DEFAULT_IN)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    records = [json.loads(line) for line in args.input.read_text().splitlines() if line.strip()]
    rows = bound_rows(records)
    result = {"source": str(args.input), "rows": rows, "summary": summarize(rows)}
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    for p, s in result["summary"]["per_prime"].items():
        print(f"p={p} m={s['m_range']} min bound/mitm {s['min_ratio']} slope {s['ratio_slope_in_m']}")


if __name__ == "__main__":
    main()
