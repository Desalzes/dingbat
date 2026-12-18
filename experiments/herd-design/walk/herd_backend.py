"""ctypes driver for walk/_herd_walk.c: SOTAv2's walk with pluggable herds (Stage C)."""
from __future__ import annotations

import ctypes
import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(_DIR.parent))
from model import Design, sotav2_design  # noqa: E402

_C_PATH = _DIR / "_herd_walk.c"
_SO_PATH = _DIR / "_herd_walk.so"


class _CResult(ctypes.Structure):
    _fields_ = [
        ("x", ctypes.c_int64), ("ops", ctypes.c_uint64), ("restarts", ctypes.c_uint64),
        ("dps_stored", ctypes.c_uint64), ("cycles", ctypes.c_uint64), ("merges", ctypes.c_uint64),
        ("setup_ops", ctypes.c_uint64), ("table_ops", ctypes.c_uint64), ("dp_rejected", ctypes.c_uint64),
        ("solved_i", ctypes.c_int), ("solved_j", ctypes.c_int), ("solved_same", ctypes.c_int),
    ]


@dataclass
class WalkResult:
    x: int | None
    ops: int
    restarts: int
    dps_stored: int
    cycles: int
    merges: int
    setup_ops: int
    table_ops: int
    dp_rejected: int
    solved_i: int
    solved_j: int
    solved_same: int


_LIB = None


def _load():
    global _LIB
    if _LIB is not None:
        return _LIB
    if not _SO_PATH.exists() or _SO_PATH.stat().st_mtime < _C_PATH.stat().st_mtime:
        subprocess.run(["gcc", "-O3", "-shared", "-fPIC", str(_C_PATH), "-o", str(_SO_PATH), "-lm"], check=True)
    lib = ctypes.CDLL(str(_SO_PATH))
    lib.solve_herd_c.argtypes = [
        ctypes.c_uint64, ctypes.c_uint64, ctypes.c_uint64, ctypes.c_uint64,
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_double,
        ctypes.c_uint64, ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int64), ctypes.POINTER(ctypes.c_int64),
        ctypes.POINTER(ctypes.c_double),
    ]
    lib.solve_herd_c.restype = _CResult
    _LIB = lib
    return lib


@dataclass
class HerdSpec:
    """Integer herd specification for one N (shifted coordinates, see _herd_walk.c)."""
    m: int
    a: list[int]
    r: list[int]
    cnt: list[int]
    bin_off: list[int]
    bin_lo: list[int]
    bin_hi: list[int]
    bin_cum: list[float]


def herd_spec(design: Design, N: int, kang_cnt: int) -> HerdSpec:
    """Scale a model design (offsets in units of N, secret on [0, 1)) to integers.
    The interval length is rounded down to a multiple of 32 (N_eff = 32 x32) so that SOTAv2's
    edges land exactly on x32 multiples; herd i's offsets are shifted by a_i x32."""
    x32 = max(2, N >> 5)
    N_eff = 32 * x32
    a, r, cnt, off, lo, hi, cum = [], [], [], [0], [], [], []
    used = 0
    for i, h in enumerate(design.herds):
        a.append(h.a)
        rr = -1 if h.r is None else (h.r + h.a * x32) % design.m
        r.append(rr)
        c = int(h.w * kang_cnt) if i < len(design.herds) - 1 else kang_cnt - used
        used += c
        cnt.append(c)
        acc = 0.0
        for b in range(len(h.p)):
            l_ = int(round(h.edges[b] * N_eff)) + h.a * x32
            u_ = int(round(h.edges[b + 1] * N_eff)) + h.a * x32
            if u_ <= l_:
                u_ = l_ + 1
            acc += float(h.p[b])
            lo.append(l_)
            hi.append(u_)
            cum.append(acc)
        for b in range(off[-1], off[-1] + len(h.p)):
            cum[b] /= acc
        off.append(off[-1] + len(h.p))
    return HerdSpec(design.m, a, r, cnt, off, lo, hi, cum)


def solve_herd(N: int, x_secret: int, mix_key: int, seed: int, design: Design, *,
               kang_cnt: int, dp_bits: int, jmp_cnt: int, old_len: int = 16, start_cost: int = 2,
               budget_factor: float = 15.0, dp_cap: int = 0) -> WalkResult:
    lib = _load()
    sp = herd_spec(design, N, kang_cnt)
    H = len(sp.a)
    nb = len(sp.bin_lo)
    arr_i = lambda xs: (ctypes.c_int * len(xs))(*xs)  # noqa: E731
    res = lib.solve_herd_c(
        N, x_secret, mix_key, seed, int(kang_cnt), int(dp_bits), int(jmp_cnt), int(old_len),
        int(start_cost), float(budget_factor), int(dp_cap), int(sp.m), H,
        arr_i(sp.a), arr_i(sp.r), arr_i(sp.cnt), arr_i(sp.bin_off),
        (ctypes.c_int64 * nb)(*sp.bin_lo), (ctypes.c_int64 * nb)(*sp.bin_hi),
        (ctypes.c_double * nb)(*sp.bin_cum),
    )
    return WalkResult(
        x=None if res.x < 0 else int(res.x), ops=int(res.ops), restarts=int(res.restarts),
        dps_stored=int(res.dps_stored), cycles=int(res.cycles), merges=int(res.merges),
        setup_ops=int(res.setup_ops), table_ops=int(res.table_ops), dp_rejected=int(res.dp_rejected),
        solved_i=int(res.solved_i), solved_j=int(res.solved_j), solved_same=int(res.solved_same),
    )


def load_design(path_or_name) -> Design:
    if path_or_name == "sotav2":
        return sotav2_design()
    return Design.load(path_or_name)
