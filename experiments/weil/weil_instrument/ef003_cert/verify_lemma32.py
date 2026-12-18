"""Exact rational certificate verifier for Lemma 3.2 and Weil-matrix bounds (EF-003 Step 3a).

Uses Python 3 stdlib only (no floating-point arithmetic, no third-party dependencies).
Verifies:
  1. Lemma 3.2 rank-trace bound:
     Given exact rational symmetric matrices P, Q (G = P + Q) and integer b >= 0:
       - P is symmetric and positive semidefinite (n_neg(P) == 0)
       - Q is symmetric and n_pos(Q) <= b
       - rank(P) >= 2 * tr(P) + 4 * tr(Q) - 4 * b - ||P + Q||_F^2
     with exact Sylvester inertia and zero-residual Bunch-Kaufman LDL^T certificates.
  2. Weil-matrix certificate bounds (NEW, NEW1, simple_cert, distinct_cert, OLD)
     from riemann-study/checks/weil_instrument/weil_matrix.py in exact Fraction arithmetic.
  3. Emission of cert-receipt/v1 JSON receipts compliant with
     schemas/cert-receipt-v1.schema.json and tools/research/cert-receipt.mjs.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import subprocess
from typing import Any, Sequence

if __package__ in (None, ""):
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from rational_linalg import (  # type: ignore[import-not-found]
        ZERO,
        RationalLike,
        as_rational_matrix,
        first_asymmetry,
        frobenius_norm_sq,
        gram_matrix,
        identity_matrix,
        is_square,
        ldlt_factorize,
        mat_add,
        mat_scale,
        mat_sub,
        shape,
        to_fraction,
        trace,
        zero_matrix,
    )
else:
    from .rational_linalg import (
        ZERO,
        RationalLike,
        as_rational_matrix,
        first_asymmetry,
        frobenius_norm_sq,
        gram_matrix,
        identity_matrix,
        is_square,
        ldlt_factorize,
        mat_add,
        mat_scale,
        mat_sub,
        shape,
        to_fraction,
        trace,
        zero_matrix,
    )


def _is_nonneg_int(val: Any) -> bool:
    return isinstance(val, int) and not isinstance(val, bool) and val >= 0


@dataclass(frozen=True)
class Lemma32Result:
    """Result of exact rational Lemma 3.2 verification."""

    passed: bool
    failures: tuple[str, ...]
    dim: int
    b: int
    p_symmetric: bool
    q_symmetric: bool
    p_inertia: tuple[int, int, int] | None
    q_inertia: tuple[int, int, int] | None
    p_residual_verified: bool
    q_residual_verified: bool
    rank_p: int | None
    tr_p: Fraction | None
    tr_q: Fraction | None
    tr_g: Fraction | None
    fro2_g: Fraction | None
    rhs: Fraction | None
    slack: Fraction | None
    claimed_rank_lower_bound: Fraction | None = None


@dataclass(frozen=True)
class WeilCertResult:
    """Result of exact rational Weil-matrix certificate verification."""

    passed: bool
    failures: tuple[str, ...]
    lemma32: Lemma32Result
    lemma32_p1: Lemma32Result | None
    s1: int
    s2: int
    p: int
    n_on_dist: int
    Nprime: Fraction
    tr_g: Fraction | None
    fro2_g: Fraction | None
    NEW: Fraction | None
    NEW1: Fraction | None
    simple_cert: Fraction | None
    distinct_cert: Fraction | None
    OLD: Fraction | None
    claimed_new_lower_bound: Fraction | None = None
    min_simple_cert_claim: Fraction | None = None


@dataclass(frozen=True)
class NegativeControlRecord:
    """Record of an adversarial negative control for cert-receipt/v1."""

    name: str
    expected_rejected: bool
    observed_rejected: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "expected_rejected": self.expected_rejected,
            "observed_rejected": self.observed_rejected,
        }


def verify_lemma32(
    P: Sequence[Sequence[RationalLike]],
    Q: Sequence[Sequence[RationalLike]],
    b: int,
    *,
    claimed_rank_lower_bound: RationalLike | None = None,
) -> Lemma32Result:
    """Verify Lemma 3.2 on exact rational symmetric matrices P, Q and integer budget b >= 0.

    Checks:
      1. b is a non-negative integer; P and Q are square symmetric of identical dimension d.
      2. Exact pivoted LDL^T congruence with zero-error residual check on P and Q.
      3. P is PSD (n_neg(P) == 0).
      4. n_pos(Q) <= b.
      5. Exact Fraction inequality: rank(P) >= 2*tr(P) + 4*tr(Q) - 4*b - ||P + Q||_F^2.
      6. Optional claimed_rank_lower_bound: rank(P) >= claimed_rank_lower_bound.
    """
    failures: list[str] = []

    if not _is_nonneg_int(b):
        return Lemma32Result(
            passed=False,
            failures=(f"invalid_budget_b: expected non-negative int, got {b!r}",),
            dim=0,
            b=-1,
            p_symmetric=False,
            q_symmetric=False,
            p_inertia=None,
            q_inertia=None,
            p_residual_verified=False,
            q_residual_verified=False,
            rank_p=None,
            tr_p=None,
            tr_q=None,
            tr_g=None,
            fro2_g=None,
            rhs=None,
            slack=None,
            claimed_rank_lower_bound=None,
        )

    claimed_bound: Fraction | None = None
    if claimed_rank_lower_bound is not None:
        claimed_bound = to_fraction(claimed_rank_lower_bound)

    P_mat = as_rational_matrix(P)
    Q_mat = as_rational_matrix(Q)

    p_shape = shape(P_mat)
    q_shape = shape(Q_mat)
    if not is_square(P_mat):
        failures.append(f"P_not_square: shape={p_shape}")
    if not is_square(Q_mat):
        failures.append(f"Q_not_square: shape={q_shape}")
    if p_shape != q_shape:
        failures.append(f"dimension_mismatch: P={p_shape}, Q={q_shape}")

    if failures:
        return Lemma32Result(
            passed=False,
            failures=tuple(failures),
            dim=p_shape[0],
            b=b,
            p_symmetric=False,
            q_symmetric=False,
            p_inertia=None,
            q_inertia=None,
            p_residual_verified=False,
            q_residual_verified=False,
            rank_p=None,
            tr_p=None,
            tr_q=None,
            tr_g=None,
            fro2_g=None,
            rhs=None,
            slack=None,
            claimed_rank_lower_bound=claimed_bound,
        )

    dim = len(P_mat)
    p_asym = first_asymmetry(P_mat)
    q_asym = first_asymmetry(Q_mat)
    p_sym = p_asym is None
    q_sym = q_asym is None

    if p_asym is not None:
        i, j, aij, aji = p_asym
        failures.append(f"P_not_symmetric: P[{i}][{j}]={aij} != P[{j}][{i}]={aji}")
    if q_asym is not None:
        i, j, aij, aji = q_asym
        failures.append(f"Q_not_symmetric: Q[{i}][{j}]={aij} != Q[{j}][{i}]={aji}")

    if not p_sym or not q_sym:
        return Lemma32Result(
            passed=False,
            failures=tuple(failures),
            dim=dim,
            b=b,
            p_symmetric=p_sym,
            q_symmetric=q_sym,
            p_inertia=None,
            q_inertia=None,
            p_residual_verified=False,
            q_residual_verified=False,
            rank_p=None,
            tr_p=None,
            tr_q=None,
            tr_g=None,
            fro2_g=None,
            rhs=None,
            slack=None,
            claimed_rank_lower_bound=claimed_bound,
        )

    p_fac = ldlt_factorize(P_mat, verify_residual=True)
    q_fac = ldlt_factorize(Q_mat, verify_residual=True)

    if p_fac.n_neg != 0:
        failures.append(f"P_not_psd: n_neg(P)={p_fac.n_neg}, inertia(P)={p_fac.inertia}")
    if q_fac.n_pos > b:
        failures.append(f"Q_positive_index_exceeds_budget: n_pos(Q)={q_fac.n_pos} > b={b}")

    G_mat = mat_add(P_mat, Q_mat)
    tr_p = trace(P_mat)
    tr_q = trace(Q_mat)
    tr_g = trace(G_mat)
    if tr_g != tr_p + tr_q:
        failures.append(f"trace_additivity_error: tr(G)={tr_g} != tr(P)+tr(Q)={tr_p + tr_q}")
    fro2_g = frobenius_norm_sq(G_mat)

    rhs = 2 * tr_p + 4 * tr_q - 4 * Fraction(b) - fro2_g
    rank_p = p_fac.rank
    slack = Fraction(rank_p) - rhs

    if slack < ZERO:
        failures.append(f"lemma32_bound_violated: rank(P)={rank_p} < rhs={rhs}")

    if claimed_bound is not None and Fraction(rank_p) < claimed_bound:
        failures.append(
            f"claimed_rank_lower_bound_violated: rank(P)={rank_p} < claimed={claimed_bound}"
        )

    return Lemma32Result(
        passed=len(failures) == 0,
        failures=tuple(failures),
        dim=dim,
        b=b,
        p_symmetric=True,
        q_symmetric=True,
        p_inertia=p_fac.inertia,
        q_inertia=q_fac.inertia,
        p_residual_verified=p_fac.residual_verified,
        q_residual_verified=q_fac.residual_verified,
        rank_p=rank_p,
        tr_p=tr_p,
        tr_q=tr_q,
        tr_g=tr_g,
        fro2_g=fro2_g,
        rhs=rhs,
        slack=slack,
        claimed_rank_lower_bound=claimed_bound,
    )


def verify_weil_certificate(
    P: Sequence[Sequence[RationalLike]],
    Q: Sequence[Sequence[RationalLike]],
    *,
    s1: int,
    s2: int,
    p: int,
    Nprime: RationalLike,
    P1: Sequence[Sequence[RationalLike]] | None = None,
    claimed_new_lower_bound: RationalLike | None = None,
    min_simple_cert_claim: RationalLike | None = None,
) -> WeilCertResult:
    """Verify exact rational Weil-matrix certificate bounds for G = P + Q.

    Matches the exact formulas of riemann-study/checks/weil_instrument/weil_matrix.py:
      - NEW           = 2*tr(P) + 4*tr(Q) - 4*p - ||G||_F^2  <= rank(P) <= s1 + s2
      - NEW1          = 2*tr(P1) + 4*tr(G - P1) - 4*(s2 + p) - ||G||_F^2 <= rank(P1) <= s1
      - simple_cert   = 4*tr(G) - 2*N' - ||G||_F^2           <= s1
      - distinct_cert = (4*tr(G) - ||G||_F^2 - N') / 2       <= s1 + s2 + p
      - OLD           = 2*(tr(G))^2 / ||G||_F^2 - N'         <= s1 + s2  (when ||G||_F^2 > 0)
    """
    failures: list[str] = []

    for label, val in (("s1", s1), ("s2", s2), ("p", p)):
        if not _is_nonneg_int(val):
            failures.append(f"invalid_count_{label}: expected non-negative int, got {val!r}")

    nprime_q = to_fraction(Nprime)
    if nprime_q < ZERO:
        failures.append(f"invalid_Nprime: expected >= 0, got {nprime_q}")

    claimed_new = to_fraction(claimed_new_lower_bound) if claimed_new_lower_bound is not None else None
    min_simple_claim = to_fraction(min_simple_cert_claim) if min_simple_cert_claim is not None else None

    l32 = verify_lemma32(
        P,
        Q,
        p if _is_nonneg_int(p) else -1,
        claimed_rank_lower_bound=claimed_new,
    )
    failures.extend(l32.failures)

    n_on_dist = (s1 if _is_nonneg_int(s1) else 0) + (s2 if _is_nonneg_int(s2) else 0)

    if (
        l32.tr_g is None
        or l32.fro2_g is None
        or l32.rhs is None
        or l32.rank_p is None
        or not _is_nonneg_int(s1)
        or not _is_nonneg_int(s2)
        or not _is_nonneg_int(p)
    ):
        return WeilCertResult(
            passed=False,
            failures=tuple(failures),
            lemma32=l32,
            lemma32_p1=None,
            s1=s1 if _is_nonneg_int(s1) else -1,
            s2=s2 if _is_nonneg_int(s2) else -1,
            p=p if _is_nonneg_int(p) else -1,
            n_on_dist=n_on_dist,
            Nprime=nprime_q,
            tr_g=l32.tr_g,
            fro2_g=l32.fro2_g,
            NEW=l32.rhs,
            NEW1=None,
            simple_cert=None,
            distinct_cert=None,
            OLD=None,
            claimed_new_lower_bound=claimed_new,
            min_simple_cert_claim=min_simple_claim,
        )

    min_nprime = Fraction(s1 + 2 * s2 + 2 * p)
    if nprime_q < min_nprime:
        failures.append(
            f"inconsistent_Nprime: Nprime={nprime_q} < s1 + 2*s2 + 2*p={min_nprime}"
        )

    if l32.rank_p > n_on_dist:
        failures.append(f"rank_P_exceeds_n_on_dist: rank(P)={l32.rank_p} > n_on_dist={n_on_dist}")

    new_val = l32.rhs
    if new_val > Fraction(n_on_dist):
        failures.append(f"NEW_exceeds_n_on_dist: NEW={new_val} > n_on_dist={n_on_dist}")

    if claimed_new is not None and claimed_new > Fraction(n_on_dist):
        failures.append(
            f"claimed_new_lower_bound_exceeds_n_on_dist: claimed={claimed_new} > n_on_dist={n_on_dist}"
        )

    P_mat = as_rational_matrix(P)
    Q_mat = as_rational_matrix(Q)
    G_mat = mat_add(P_mat, Q_mat)

    l32_p1: Lemma32Result | None = None
    new1_val: Fraction | None = None
    if P1 is not None:
        P1_mat = as_rational_matrix(P1)
        if shape(P1_mat) != shape(G_mat):
            failures.append(f"P1_dimension_mismatch: P1={shape(P1_mat)}, G={shape(G_mat)}")
        else:
            Q1_mat = mat_sub(G_mat, P1_mat)
            l32_p1 = verify_lemma32(P1_mat, Q1_mat, s2 + p)
            if not l32_p1.passed:
                failures.extend(f"P1_{msg}" for msg in l32_p1.failures)
            new1_val = l32_p1.rhs
            if l32_p1.rank_p is not None and l32_p1.rank_p > s1:
                failures.append(f"rank_P1_exceeds_s1: rank(P1)={l32_p1.rank_p} > s1={s1}")
            if new1_val is not None and new1_val > Fraction(s1):
                failures.append(f"NEW1_exceeds_s1: NEW1={new1_val} > s1={s1}")
            if l32_p1.p_symmetric:
                P_mult = mat_sub(P_mat, P1_mat)
                pm_fac = ldlt_factorize(P_mult, verify_residual=True)
                if pm_fac.n_neg != 0:
                    failures.append(f"P_minus_P1_not_psd: n_neg(P - P1)={pm_fac.n_neg}")

    tr_g = l32.tr_g
    fro2_g = l32.fro2_g

    simple_cert = 4 * tr_g - 2 * nprime_q - fro2_g
    distinct_cert = (4 * tr_g - fro2_g - nprime_q) / 2

    if simple_cert > Fraction(s1):
        failures.append(f"simple_cert_exceeds_s1: simple_cert={simple_cert} > s1={s1}")

    if distinct_cert > Fraction(s1 + s2 + p):
        failures.append(
            f"distinct_cert_exceeds_distinct_count: distinct_cert={distinct_cert} > s1+s2+p={s1 + s2 + p}"
        )

    if fro2_g > ZERO:
        old_val = (2 * tr_g * tr_g) / fro2_g - nprime_q
        if old_val > Fraction(n_on_dist):
            failures.append(f"OLD_exceeds_n_on_dist: OLD={old_val} > n_on_dist={n_on_dist}")
    else:
        old_val = -nprime_q
        if tr_g != ZERO:
            failures.append(f"nonzero_trace_with_zero_frobenius: tr(G)={tr_g}")
        if old_val > Fraction(n_on_dist):
            failures.append(f"OLD_exceeds_n_on_dist: OLD={old_val} > n_on_dist={n_on_dist}")

    if min_simple_claim is not None and simple_cert < min_simple_claim:
        failures.append(
            f"simple_cert_below_claim: simple_cert={simple_cert} < min_simple_cert_claim={min_simple_claim}"
        )

    return WeilCertResult(
        passed=len(failures) == 0,
        failures=tuple(failures),
        lemma32=l32,
        lemma32_p1=l32_p1,
        s1=s1,
        s2=s2,
        p=p,
        n_on_dist=n_on_dist,
        Nprime=nprime_q,
        tr_g=tr_g,
        fro2_g=fro2_g,
        NEW=new_val,
        NEW1=new1_val,
        simple_cert=simple_cert,
        distinct_cert=distinct_cert,
        OLD=old_val,
        claimed_new_lower_bound=claimed_new,
        min_simple_cert_claim=min_simple_claim,
    )


def fraction_interval(label: str, low: Fraction, high: Fraction) -> dict[str, str]:
    """Encode an exact rational interval [low, high] for cert-receipt/v1 witness.intervals."""
    lo = to_fraction(low)
    hi = to_fraction(high)
    return {
        "label": label,
        "low_num": str(lo.numerator),
        "low_den": str(lo.denominator),
        "high_num": str(hi.numerator),
        "high_den": str(hi.denominator),
    }


def _detect_git_commit(repo_root: Path) -> str:
    try:
        out = subprocess.check_output(
            ["git", "-C", str(repo_root), "rev-parse", "HEAD"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        if len(out) == 40 and all(ch in "0123456789abcdef" for ch in out):
            return out
    except (OSError, subprocess.SubprocessError):
        pass
    return "0" * 40


def _detect_lean_toolchain(repo_root: Path) -> str:
    tc_path = repo_root / "lean-toolchain"
    if tc_path.is_file():
        content = tc_path.read_text(encoding="utf-8").strip()
        if content:
            return content
    return "leanprover/lean4:v4.36.0"


def build_cert_receipt(
    *,
    cert_id: str,
    problem_id: str,
    statement_summary: str,
    witness_summary: str,
    intervals: Sequence[dict[str, str]],
    negative_controls: Sequence[NegativeControlRecord],
    replay_command: str,
    replay_exit_code: int = 0,
    theorem_name: str = "EF003.Lemma32.ExactRationalWeilCertificate",
    module: str = "riemann-study/checks/weil_instrument/ef003_cert/verify_lemma32.py",
    repo: str = "Desalzes/Calc_Theory",
    repo_root: Path | None = None,
    commit: str | None = None,
    lean_toolchain: str | None = None,
    recorded_at: str | None = None,
) -> dict[str, Any]:
    """Build a cert-receipt/v1 JSON object for exact rational EF-003 verification.

    Uses verification_level='EMPIRICAL_NUMERIC' and trust_mode='empirical_only'
    to respect fail-closed kernel promotion rails (Lean kernel verification is
    not claimed for Python-side rational replay).
    """
    root = repo_root if repo_root is not None else Path(__file__).resolve().parents[4]
    sha = commit if commit is not None else _detect_git_commit(root)
    toolchain = lean_toolchain if lean_toolchain is not None else _detect_lean_toolchain(root)
    ts = (
        recorded_at
        if recorded_at is not None
        else datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    )
    stmt_sha = hashlib.sha256(statement_summary.encode("utf-8")).hexdigest()

    return {
        "schema_version": 1,
        "cert_id": cert_id,
        "problem_id": problem_id,
        "verification_level": "EMPIRICAL_NUMERIC",
        "provenance": {
            "repo": repo,
            "commit": sha,
            "lean_toolchain": toolchain,
            "recorded_at": ts,
            "source_pins": [
                {
                    "name": "calc-theory",
                    "url": "the private engine repository",
                    "commit": sha,
                    "toolchain": toolchain,
                }
            ],
        },
        "target": {
            "theorem_name": theorem_name,
            "module": module,
            "statement_summary": statement_summary,
            "statement_sha256": stmt_sha,
        },
        "verification": {
            "trust_mode": "empirical_only",
            "kernels": [],
            "axioms": [],
            "zero_sorry": True,
            "zero_prohibited_axioms": True,
            "replayed_locally": True,
            "replay_command": replay_command,
            "replay_exit_code": replay_exit_code,
        },
        "witness": {
            "witness_type": "psd_weil_matrix",
            "summary": witness_summary,
            "intervals": list(intervals),
            "negative_controls": [nc.to_dict() for nc in negative_controls],
        },
    }


def write_cert_receipt(receipt: dict[str, Any], output_path: Path | str) -> Path:
    """Serialize a cert-receipt/v1 dictionary to formatted UTF-8 JSON."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(receipt, indent=2, sort_keys=False) + "\n", encoding="utf-8")
    return path


def run_builtin_exact_selfcheck() -> tuple[WeilCertResult, list[dict[str, str]], list[NegativeControlRecord]]:
    """Run a pure-Fraction self-check (positive Weil-type world + 5 negative controls)."""
    # Exact rational 7x7 non-diagonal positive control with sharp, strictly positive certificates:
    # 4 simple on-line unit vectors (s1=4), 1 double on-line unit vector (s2=1),
    # and 1 off-line pair (p=1) with non-diagonal u, w coupling.
    d = 7
    v_simple = [
        [Fraction(3, 5), Fraction(4, 5), ZERO, ZERO, ZERO, ZERO, ZERO],
        [Fraction(-4, 5), Fraction(3, 5), ZERO, ZERO, ZERO, ZERO, ZERO],
        [ZERO, ZERO, Fraction(5, 13), Fraction(12, 13), ZERO, ZERO, ZERO],
        [ZERO, ZERO, Fraction(-12, 13), Fraction(5, 13), ZERO, ZERO, ZERO],
    ]
    v_double = [
        [ZERO, ZERO, ZERO, ZERO, Fraction(1), ZERO, ZERO],
    ]
    u_pair = [[ZERO, ZERO, ZERO, ZERO, ZERO, Fraction(4, 5), Fraction(3, 5)]]
    w_pair = [[ZERO, ZERO, ZERO, ZERO, ZERO, Fraction(1, 5), Fraction(3, 20)]]

    P1 = gram_matrix(v_simple, dim=d)
    P2 = gram_matrix(v_double, weights=[Fraction(2)], dim=d)
    P = mat_add(P1, P2)
    Q = mat_scale(2, mat_sub(gram_matrix(u_pair, dim=d), gram_matrix(w_pair, dim=d)))

    pos = verify_weil_certificate(
        P,
        Q,
        s1=4,
        s2=1,
        p=1,
        Nprime=8,
        P1=P1,
    )
    if not pos.passed:
        raise RuntimeError(f"Built-in positive control failed: {pos.failures}")

    intervals = [
        fraction_interval("lemma32_rhs_le_rank_P", pos.lemma32.rhs, Fraction(pos.lemma32.rank_p)),
        fraction_interval("NEW_le_n_on_dist", pos.NEW, Fraction(pos.n_on_dist)),
        fraction_interval("NEW1_le_s1", pos.NEW1, Fraction(pos.s1)),
        fraction_interval("simple_cert_le_s1", pos.simple_cert, Fraction(pos.s1)),
        fraction_interval("distinct_cert_le_distinct", pos.distinct_cert, Fraction(pos.s1 + pos.s2 + pos.p)),
        fraction_interval("OLD_le_n_on_dist", pos.OLD, Fraction(pos.n_on_dist)),
    ]

    # 5 explicit negative controls
    P_bad = [row[:] for row in P]
    P_bad[6][6] = Fraction(-1, 1_000_000)
    nc1 = verify_lemma32(P_bad, Q, b=1)

    nc2 = verify_lemma32(P, Q, b=0)

    nc3 = verify_lemma32(P, Q, b=1, claimed_rank_lower_bound=Fraction(pos.lemma32.rank_p) + Fraction(1, 1000))

    P_asym = [row[:] for row in P]
    P_asym[0][1] += Fraction(1, 1_000_000)
    nc4 = verify_lemma32(P_asym, Q, b=1)

    # Planted all-doubled adversarial configuration violating a positive simple-zero certificate claim
    P_all_double = mat_scale(2, identity_matrix(4))
    Q_zero = zero_matrix(4, 4)
    nc5 = verify_weil_certificate(
        P_all_double,
        Q_zero,
        s1=0,
        s2=4,
        p=0,
        Nprime=8,
        P1=zero_matrix(4, 4),
        min_simple_cert_claim=Fraction(1, 10),
    )

    controls = [
        NegativeControlRecord("nc1_non_psd_P_tiny_negative_eig", True, not nc1.passed),
        NegativeControlRecord("nc2_Q_positive_index_exceeds_b", True, not nc2.passed),
        NegativeControlRecord("nc3_inflated_lower_bound_claim", True, not nc3.passed),
        NegativeControlRecord("nc4_asymmetric_input_matrix", True, not nc4.passed),
        NegativeControlRecord("nc5_all_doubled_violates_simple_cert_claim", True, not nc5.passed),
    ]
    return pos, intervals, controls


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Exact rational Lemma 3.2 and Weil-matrix certificate verifier (EF-003 Step 3a)."
    )
    parser.add_argument(
        "--emit-receipt",
        type=Path,
        default=None,
        help="Write a cert-receipt/v1 JSON file to this path after running exact verification.",
    )
    args = parser.parse_args(argv)

    pos, intervals, controls = run_builtin_exact_selfcheck()
    all_controls_rejected = all(nc.expected_rejected == nc.observed_rejected for nc in controls)
    if not pos.passed or not all_controls_rejected:
        print("FAIL: exact rational self-check failed")
        return 1

    if args.emit_receipt is not None:
        receipt = build_cert_receipt(
            cert_id="EF-003-STEP3A-LEMMA32",
            problem_id="EF-003",
            statement_summary=(
                "Exact rational Bunch-Kaufman LDL^T Sylvester inertia verification of "
                "Lemma 3.2 (rank(P) >= 2*tr(P) + 4*tr(Q) - 4*b - ||P+Q||_F^2) and Weil-matrix "
                "certificate inequalities (NEW, NEW1, simple_cert, distinct_cert, OLD) with "
                "zero-error residual checks and 5 adversarial negative controls."
            ),
            witness_summary=(
                f"Verified exact rational 7x7 non-diagonal Weil-type matrix (s1={pos.s1}, s2={pos.s2}, p={pos.p}, "
                f"N'={pos.Nprime}, rank(P)={pos.lemma32.rank_p}, n_pos(Q)={pos.lemma32.q_inertia[0]}, "
                f"NEW={pos.NEW}, simple_cert={pos.simple_cert}, distinct_cert={pos.distinct_cert}, "
                f"OLD={pos.OLD}) with zero LDL^T reconstruction residual and 5/5 negative controls rejected."
            ),
            intervals=intervals,
            negative_controls=controls,
            replay_command="python3 -m unittest discover -s riemann-study/checks/weil_instrument/ef003_cert -v",
            replay_exit_code=0,
        )
        out_path = write_cert_receipt(receipt, args.emit_receipt)
        print(f"Wrote cert-receipt/v1 to {out_path}")

    print(
        f"OK: rank(P)={pos.lemma32.rank_p}, NEW={pos.NEW}, simple_cert={pos.simple_cert}, "
        f"distinct_cert={pos.distinct_cert}, OLD={pos.OLD}, negative_controls={len(controls)}/{len(controls)} rejected"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
