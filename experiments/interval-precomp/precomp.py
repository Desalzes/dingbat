import ctypes
from pathlib import Path

Q = (1 << 61) - 1

_LIB_PATH = Path(__file__).resolve().parent / "_precomp.so"
_lib = ctypes.CDLL(str(_LIB_PATH))

_lib.build_table.argtypes = [
    ctypes.c_uint64,  # gen
    ctypes.c_uint64,  # N
    ctypes.c_size_t,  # target_T
    ctypes.c_int,     # dp_bits
    ctypes.c_uint64,  # mean_jump
    ctypes.c_int,     # jmp_cnt
    ctypes.c_int,     # use_neg
    ctypes.c_uint64,  # seed
]
_lib.build_table.restype = ctypes.c_void_p

_lib.build_table_ex.argtypes = [
    ctypes.c_uint64,  # gen
    ctypes.c_uint64,  # N
    ctypes.c_size_t,  # cap_T (stop at this many distinct DPs)
    ctypes.c_int,     # dp_bits
    ctypes.c_uint64,  # mean_jump
    ctypes.c_int,     # jmp_cnt
    ctypes.c_int,     # use_neg
    ctypes.c_uint64,  # seed
    ctypes.c_uint64,  # budget_ops (0 = no budget)
    ctypes.c_size_t,  # keep_T (0 = keep all)
    ctypes.c_int,     # walk_cap_mult
]
_lib.build_table_ex.restype = ctypes.c_void_p

_lib.get_build_stats.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint64), ctypes.c_int]
_lib.get_build_stats.restype = None

_lib.get_entry_weight.argtypes = [ctypes.c_void_p, ctypes.c_uint64, ctypes.POINTER(ctypes.c_uint64)]
_lib.get_entry_weight.restype = ctypes.c_uint64

_lib.get_table_keys.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint64), ctypes.c_size_t]
_lib.get_table_keys.restype = ctypes.c_size_t

STAT_NAMES = (
    "walks", "walks_new", "walks_dup", "walks_abort", "walks_cut",
    "ops_new", "ops_dup", "ops_abort", "ops_cut", "ops_setup", "pool", "cap_hit",
)

_lib.free_table.argtypes = [ctypes.c_void_p]
_lib.free_table.restype = None

_lib.get_precomp_ops.argtypes = [ctypes.c_void_p]
_lib.get_precomp_ops.restype = ctypes.c_uint64

_lib.get_table_count.argtypes = [ctypes.c_void_p]
_lib.get_table_count.restype = ctypes.c_size_t

_lib.solve_target.argtypes = [
    ctypes.c_void_p,                 # tbl
    ctypes.c_uint64,                 # target
    ctypes.c_uint64,                 # max_ops
    ctypes.c_uint64,                 # seed
    ctypes.POINTER(ctypes.c_uint64), # out_k
    ctypes.POINTER(ctypes.c_uint64), # out_ops
]
_lib.solve_target.restype = ctypes.c_int


class PrecompTable:
    """Wrapper around C PrecompTable for interval DLP with optional negation.

    Default arguments reproduce the 2026-11-18 build exactly (stop at target_T distinct
    DPs, keep all, walk cap 16 * 2^dp_bits + 64). Extensions (2026-11-24):
      budget_ops > 0  stop once the build has spent this many group ops (target_T is then
                      only an entry cap; stats["cap_hit"] says whether it bound).
      keep_T > 0      keep the keep_T DPs with the largest Bernstein-Lange weight (total
                      length of the walks reaching the DP plus 4 * 2^dp_bits per walk).
      walk_cap_mult   walk cap multiplier, used by both the build and the query restarts.
    """

    def __init__(self, gen: int, N: int, target_T: int, dp_bits: int,
                 mean_jump: int, jmp_cnt: int = 64, use_neg: bool = False, seed: int = 1,
                 budget_ops: int = 0, keep_T: int = 0, walk_cap_mult: int = 16):
        if budget_ops == 0 and keep_T == 0 and walk_cap_mult == 16:
            self._ptr = _lib.build_table(
                int(gen), int(N), int(target_T), int(dp_bits),
                int(mean_jump), int(jmp_cnt), 1 if use_neg else 0, int(seed),
            )
        else:
            self._ptr = _lib.build_table_ex(
                int(gen), int(N), int(target_T), int(dp_bits),
                int(mean_jump), int(jmp_cnt), 1 if use_neg else 0, int(seed),
                int(budget_ops), int(keep_T), int(walk_cap_mult),
            )
        if not self._ptr:
            raise MemoryError("Failed to build PrecompTable")
        buf = (ctypes.c_uint64 * len(STAT_NAMES))()
        _lib.get_build_stats(self._ptr, buf, len(STAT_NAMES))
        self.stats = {name: int(buf[i]) for i, name in enumerate(STAT_NAMES)}
        self.gen = int(gen)
        self.N = int(N)
        self.use_neg = bool(use_neg)
        self.precomp_ops = int(_lib.get_precomp_ops(self._ptr))
        self.count = int(_lib.get_table_count(self._ptr))

    def keys(self):
        n = self.count
        buf = (ctypes.c_uint64 * max(1, n))()
        m = _lib.get_table_keys(self._ptr, buf, n)
        return [int(buf[i]) for i in range(m)]

    def entry_weight(self, key: int):
        hits = ctypes.c_uint64()
        w = _lib.get_entry_weight(self._ptr, int(key), ctypes.byref(hits))
        return int(w), int(hits.value)

    def solve(self, target: int, max_ops: int, seed: int = 1):
        out_k = ctypes.c_uint64()
        out_ops = ctypes.c_uint64()
        ok = _lib.solve_target(
            self._ptr, int(target), int(max_ops), int(seed),
            ctypes.byref(out_k), ctypes.byref(out_ops),
        )
        return (bool(ok), int(out_k.value) if ok else None, int(out_ops.value))

    def __del__(self):
        ptr = getattr(self, "_ptr", None)
        if ptr:
            _lib.free_table(ptr)
            self._ptr = None


def is_prime_u64(n: int) -> bool:
    """Deterministic Miller-Rabin for n < 3.3e24 (bases are the first 13 primes)."""
    if n < 2:
        return False
    small = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41)
    for p in small:
        if n % p == 0:
            return n == p
    d, s = n - 1, 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for a in small:
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def check_group(gen: int, N: int, q: int = Q) -> int:
    """Check the subgroup order of the synthetic group (Z/q, +) generated by gen.

    q prime and gen != 0 mod q give ord(gen) = q; N <= q makes the log unique in [0, N).
    Returns the order; raises ValueError otherwise.
    """
    if not is_prime_u64(q):
        raise ValueError("group modulus is not prime")
    if gen % q == 0:
        raise ValueError("generator is the identity")
    order = q
    if (order * gen) % q != 0:
        raise ValueError("order check failed")
    if N > order:
        raise ValueError("interval longer than the subgroup order")
    return order
