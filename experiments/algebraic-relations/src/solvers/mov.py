"""MOV reduction: reduced Tate pairing on supersingular y^2 = x^3 + b curves.

The reduced Tate pairing e(P, Q) = f_{ell,P}(Q)^((p^2 - 1)/ell) is computed by the FULL Miller
loop with denominators. Denominators cannot be dropped here: for Q = psi(P) the evaluation
v_S(Q) = x_Q - x_S is not in F_p, so the final exponentiation does not eliminate them. Two bugs
are avoided explicitly: (1) re-read R after the doubling before the add step, and (2) the final
add R = (ell - 1)P = -P is a vertical line, handled as l = x_Q - x_R with v = 1 and no division.

With the distortion psi(x, y) = (zeta x, y), e(P, psi(P)) is a primitive ell-th root of unity in
F_{p^2} \\ F_p and bilinear, so e(kP, psi(P)) = e(P, psi(P))^k: the curve DLP Q = kP becomes the
field DLP g^k = h in F_{p^2}^* with g = e(P, psi(P)), h = e(Q, psi(P)).

F_{p^2} arithmetic is charged to OpCounters via FP2_WEIGHTS (schoolbook, stated per operation).
"""
from __future__ import annotations

from src.curve.ops import OpCounters
from src.curve.tiny import Curve
from src.curves.cm_supersingular import Fp2, distortion_map, is_prime
from src.solvers.modular_rank import scalar_mul

FP2_WEIGHTS = {
    "fp2_add": dict(field_add=2),
    "fp2_sub": dict(field_add=2),
    "fp2_mul": dict(field_mul=4, field_add=2),
    "fp2_sq": dict(field_sq=2, field_mul=2, field_add=2),
    "fp2_inv": dict(field_inv=1, field_sq=2, field_mul=2, field_add=1),
}


def _add(a, b, c: OpCounters):
    c.field_add += 2
    return a + b


def _sub(a, b, c: OpCounters):
    c.field_add += 2
    return a - b


def _mul(a, b, c: OpCounters):
    c.field_mul += 4
    c.field_add += 2
    return a * b


def _sq(a, c: OpCounters):
    c.field_sq += 2
    c.field_mul += 2
    c.field_add += 2
    return a * a


def _inv(a, c: OpCounters):
    c.field_inv += 1
    c.field_sq += 2
    c.field_mul += 2
    c.field_add += 1
    return a.inv()


def _div(a, b, c: OpCounters):
    return _mul(a, _inv(b, c), c)


def _pow(a, k, c: OpCounters):
    r = Fp2(a.p, a.d, 1, 0)
    b = a
    while k:
        if k & 1:
            r = _mul(r, b, c)
        b = _sq(b, c)
        k >>= 1
    return r


def miller_loop(P, Q, ell: int, d: int, c: OpCounters) -> Fp2:
    """Full Miller loop f_{ell,P}(Q) with denominators; P, Q are Fp2-coordinate points."""
    p = P[0].p
    A = Fp2(p, d, 0, 0)
    three = Fp2(p, d, 3, 0)
    two = Fp2(p, d, 2, 0)
    f = Fp2(p, d, 1, 0)
    R = P
    for i in range(ell.bit_length() - 2, -1, -1):
        xR, yR = R
        lam = _div(_add(_mul(_mul(three, xR, c), xR, c), A, c), _mul(two, yR, c), c)
        x2 = _sub(_sub(_sq(lam, c), xR, c), xR, c)
        l = _sub(_sub(Q[1], yR, c), _mul(lam, _sub(Q[0], xR, c), c), c)
        v = _sub(Q[0], x2, c)
        f = _div(_mul(_sq(f, c), l, c), v, c)
        R = (x2, _sub(_mul(lam, _sub(xR, x2, c), c), yR, c))
        if (ell >> i) & 1:
            xR, yR = R  # fix 1: re-read R after the doubling
            if R == P:
                lam = _div(_add(_mul(_mul(three, xR, c), xR, c), A, c), _mul(two, yR, c), c)
                x3 = _sub(_sub(_sq(lam, c), xR, c), xR, c)
            elif xR == P[0]:  # fix 2: R == -P, vertical line
                l = _sub(Q[0], xR, c)
                f = _mul(f, l, c)
                R = None
                continue
            else:
                lam = _div(_sub(P[1], yR, c), _sub(P[0], xR, c), c)
                x3 = _sub(_sub(_sq(lam, c), xR, c), P[0], c)
            l = _sub(_sub(Q[1], yR, c), _mul(lam, _sub(Q[0], xR, c), c), c)
            v = _sub(Q[0], x3, c)
            f = _div(_mul(f, l, c), v, c)
            R = (x3, _sub(_mul(lam, _sub(xR, x3, c), c), yR, c))
    return f


def reduced_tate_pairing(P_fp, Qdist, ell: int, d: int, c: OpCounters) -> Fp2:
    """Reduced Tate pairing e(P, Qdist) with P over F_p and Qdist an Fp2-coordinate point."""
    p = Qdist[0].p
    P = (Fp2(p, d, P_fp[0], 0), Fp2(p, d, P_fp[1], 0))
    f = miller_loop(P, Qdist, ell, d, c)
    return _pow(f, (p * p - 1) // ell, c)


def check_mov_applicable(curve: Curve, ell: int, P, Q) -> None:
    """Applicability: a prime order ell | p + 1 on a supersingular p == 11 (mod 12) curve."""
    p = curve.p
    if curve.a != 0 or p % 12 != 11:
        raise ValueError(f"MOV needs a supersingular p == 11 (mod 12) curve, got {curve}")
    if ell <= 3 or not is_prime(ell) or (p + 1) % ell != 0:
        raise ValueError(f"ell = {ell} is not a prime divisor of p + 1 = {p + 1}")
    if P is None or Q is None or scalar_mul(curve, ell, P) is not None or scalar_mul(curve, ell, Q) is not None:
        raise ValueError("P and Q must be nonidentity points of order ell")


def mov_solve(curve: Curve, ell: int, P, Q, seed: int = 0, B: int | None = None) -> dict:
    """Recover k with Q = kP via the MOV reduction to a field DLP in F_{p^2}^*."""
    if Q is None:
        raise ValueError("expected nonidentity target point")
    check_mov_applicable(curve, ell, P, Q)
    p = curve.p
    d = -1
    counts = OpCounters()
    psiP = distortion_map(p, P)

    # Setup: the generator-side pairing g = e(P, psi(P)) and the field-DLP precomputation.
    setup_start = counts.copy()
    g = reduced_tate_pairing(P, psiP, ell, d, counts)
    from src.solvers.field_index_calculus import FieldIndexCalculus
    fic = FieldIndexCalculus(p, ell, g)
    precompute = fic.precompute(B=B, seed=seed)
    setup_counts = counts.delta_since(setup_start)

    # Query: the target-side pairing h = e(Q, psi(P)) and the individual log.
    search_start = counts.copy()
    h = reduced_tate_pairing(Q, psiP, ell, d, counts)
    recovered, individual = fic.log(h, seed=seed)
    search_counts = counts.delta_since(search_start)

    if g ** recovered != h:
        raise ValueError("MOV field-DLP verification failed")
    if scalar_mul(curve, recovered, P) != Q:
        raise ValueError("MOV scalar_mul verification failed")
    return dict(
        recovered_scalar=recovered,
        verified=True,
        retries=0,
        work_units=ell.bit_length(),
        setup_counts=setup_counts.to_dict(),
        search_counts=search_counts.to_dict(),
        total_counts=counts.to_dict(),
        field_dlp=dict(precompute=precompute, individual=individual),
        pairing_primitive=(g ** ell == Fp2(p, d, 1, 0)) and g != Fp2(p, d, 1, 0) and g.v != 0,
    )
