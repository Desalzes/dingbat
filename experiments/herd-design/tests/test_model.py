"""Pre-registered reference values for the hazard model (PROJECT.md, "Model")."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402

from model import (Design, Herd, constant, family_floor, gs_centered_design, jensen_floor,  # noqa: E402
                   sotav2_design)


def test_sotav2_reproduces_published_constant():
    c = constant(sotav2_design())
    assert abs(c - 1.1217) <= 0.001, c


def test_sotav2_family_floor_is_sqrt_3pi_over_8():
    fl = family_floor(2, [(0, None), (1, 0)], [1 / 3, 2 / 3])
    assert abs(fl - math.sqrt(3 * math.pi / 8)) < 1e-9, fl
    # Jensen on the actual SOTAv2 densities lies between the family floor and the constant
    jf = jensen_floor(sotav2_design())
    assert fl - 1e-6 <= jf <= constant(sotav2_design())


def test_gs_centered_reference_values():
    """kangaroo-n's asymptote for gs_equiv_centered at tame_width 0.1 (about 1.275). The tame
    block [0.2, 0.3] straddles the wild set's edge at 0.25, so the fold of the wild class set near
    the middle of the range brings no net gain and only the edge loss for |k| > 0.45 remains:
    sqrt(pi/2) (0.9 + 0.2 * 2 (1 - 1/sqrt 2)) = 1.2749."""
    c = constant(gs_centered_design(0.1))
    assert abs(c - 1.275) <= 0.005, c
    closed = math.sqrt(math.pi / 2) * (0.9 + 0.2 * 2 * (1 - 1 / math.sqrt(2)))
    assert abs(c - closed) <= 0.002, (c, closed)
    # tame width 0.12 -> about 1.280 (kangaroo-n PROJECT.md)
    assert abs(constant(gs_centered_design(0.12)) - 1.280) <= 0.005


def test_brainstorm_floor_table_rows():
    # ceil.py table rows (PROJECT.md hypothesis H2)
    assert abs(family_floor(4, [(0, 0), (1, 0), (2, 2)], [0.30, 0.25, 0.45]) - 1.0604) < 0.001
    assert abs(family_floor(2, [(0, None), (1, 0)], [0.35, 0.65]) - 1.0857) < 0.001


def test_residue_restriction_doubles_wild_wild_rate():
    """Without the parity trick (wild unrestricted) the SOTAv2 wild-wild term halves."""
    x = 1 / 32
    d_par = sotav2_design()
    d_none = Design("nopar", 1, [Herd(0, None, 1 / 3, [0, x], [1]), Herd(1, None, 2 / 3, [-x, 33 * x], [1])])
    assert constant(d_none) > constant(d_par) + 0.05


def test_uniform_wild_matches_closed_form():
    """One wild herd, no tame: q(k) = 2 w^2 (f*f)(2k) with f uniform on [0, 1], i.e.
    q = 2 min(2k, 2 - 2k). Compared on the model's own k grid (the integrand is singular at the
    ends, so the quadrature must match)."""
    from model import DEFAULT_STEP, hazard
    d = Design("w", 2, [Herd(1, 0, 1.0, [0.0, 1.0], [1.0])])
    K, Q = hazard(d)
    q_ref = 2 * np.minimum(2 * K, 2 - 2 * K)
    assert np.max(np.abs(Q[0] - q_ref)) < 2e-3, np.max(np.abs(Q[0] - q_ref))
    assert np.max(np.abs(Q[1] - q_ref)) < 2e-3
    ref = float(np.mean(np.sqrt(math.pi / (2 * q_ref))))
    assert abs(constant(d) - ref) < 0.002, (constant(d), ref)
